using System.Globalization;
using Godot;
using OpenBike.Core.Devices;

namespace OpenBike;

/// <summary>The pairing page: one big tile per sensor (Trainer: power and cadence, as the Atom sends both; Heart rate: bpm) with its live
/// reading, the device's name and a status strip (Connected, Connecting…, Not connected — retrying, Not found, or Tap to search when none
/// is chosen). Tapping a tile asks Main to scan for that kind of device (the existing scan list, unchanged). Below: the Simulated bike
/// toggle, the not-found hint and a big [Ride]. Readings arrive on the connectors' threads and are only stored there; the page redraws
/// four times a second on the main thread, and a reading older than SensorStatus.StaleAfterS shows as "--".</summary>
public partial class PairingView : Control {
  /// <summary>A tile was tapped: scan for a trainer (true) or a heart-rate sensor (false).</summary>
  public event Action<bool>? Search;
  /// <summary>[Ride] was pressed.</summary>
  public event Action? Ride;

  sealed class Tile {
    public Button Button = null!; public Label Value = null!, Unit = null!, Second = null!, Name = null!, Strip = null!; public PanelContainer StripBox = null!;
    public SensorState Shown = (SensorState)(-1);
  }

  readonly Tile _bike = new(), _hr = new();
  public Button BikeTile => _bike.Button;
  public Button HrTile => _hr.Button;
  public CheckButton SimToggle { get; private set; } = null!;
  Label _hint = null!; Button _ride = null!;
  IBikeConnector? _bikeSub; IHeartRateConnector? _hrSub;
  long _bikeAt, _hrAt; volatile int _watts, _rpm, _bpm; // written on the connectors' threads
  double _since = 1;

  public override void _Ready() {
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 16), ("bottom", 24) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 18); margin.AddChild(page);
    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(Ui.Label("Pair devices", "Mid", Ui.Navy));
    top.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    top.AddChild(Ui.Button("Close", Close, minW: 140));

    var mid = new VBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill, Alignment = BoxContainer.AlignmentMode.Center }; mid.AddThemeConstantOverride("separation", 16);
    var tiles = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center }; tiles.AddThemeConstantOverride("separation", 40);
    tiles.AddChild(MakeTile(_bike, "TRAINER", true));
    tiles.AddChild(MakeTile(_hr, "HEART RATE", false));
    mid.AddChild(tiles);
    var under = new VBoxContainer { CustomMinimumSize = new Vector2(720, 0), SizeFlagsHorizontal = SizeFlags.ShrinkCenter }; under.AddThemeConstantOverride("separation", 8);
    SimToggle = new CheckButton { Text = "Simulated bike (no hardware)", CustomMinimumSize = new Vector2(0, Ui.MinTap), FocusMode = FocusModeEnum.None, ButtonPressed = App.I.Settings.UseSimulatedBike };
    SimToggle.Toggled += on => { App.I.SetSimulated(on); _since = 1; AudioDirector.I?.PlaySting("ui_toggle", Ui.UiDb); };
    var simCard = Ui.Card(SimToggle); under.AddChild(simCard);
    _hint = Ui.Label(Main.NotFoundText, "Num", Ui.Navy, wrap: true); _hint.HorizontalAlignment = HorizontalAlignment.Center; _hint.Visible = false; under.AddChild(_hint);
    mid.AddChild(under);
    page.AddChild(mid);
    var go = new CenterContainer(); _ride = Ui.Hero("Ride", () => Ride?.Invoke()); go.AddChild(_ride); page.AddChild(go);
  }

  Control MakeTile(Tile t, string title, bool bike) {
    var b = t.Button = new Button { CustomMinimumSize = new Vector2(340, 270), FocusMode = FocusModeEnum.None, Name = bike ? "TrainerTile" : "HeartRateTile" };
    b.Pressed += () => { AudioDirector.I?.PlaySting("ui_click", Ui.UiDb); Search?.Invoke(bike); };
    var v = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; v.SetAnchorsPreset(LayoutPreset.FullRect); v.AddThemeConstantOverride("separation", 0);
    var m = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore, SizeFlagsVertical = SizeFlags.ExpandFill };
    foreach (var (side, px) in new[] { ("left", 18), ("right", 18), ("top", 12), ("bottom", 8) }) m.AddThemeConstantOverride("margin_" + side, px);
    var inner = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; inner.AddThemeConstantOverride("separation", 6); m.AddChild(inner);
    var head = Ui.Label(title, "Num"); head.HorizontalAlignment = HorizontalAlignment.Center; inner.AddChild(head);
    var row = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore }; row.AddThemeConstantOverride("separation", 12);
    row.AddChild(new Glyph { Heart = !bike, CustomMinimumSize = new Vector2(110, 110), SizeFlagsVertical = SizeFlags.ShrinkCenter });
    var vals = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore }; vals.AddThemeConstantOverride("separation", -6);
    t.Value = Ui.Label("--", "Big"); t.Value.HorizontalAlignment = HorizontalAlignment.Right; vals.AddChild(t.Value);
    t.Unit = Ui.Label(bike ? "watts" : "bpm", "Num"); t.Unit.HorizontalAlignment = HorizontalAlignment.Right; vals.AddChild(t.Unit);
    t.Second = Ui.Label(bike ? "-- rpm" : "", "Num", new Color(1, 1, 1, 0.8f)); t.Second.HorizontalAlignment = HorizontalAlignment.Right; vals.AddChild(t.Second);
    row.AddChild(vals); inner.AddChild(row);
    t.Name = Ui.Label("", "Small"); t.Name.HorizontalAlignment = HorizontalAlignment.Right; t.Name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
    t.Name.CustomMinimumSize = new Vector2(10, 0); inner.AddChild(t.Name);
    v.AddChild(m);
    t.StripBox = new PanelContainer { MouseFilter = MouseFilterEnum.Ignore, CustomMinimumSize = new Vector2(0, 46) };
    t.Strip = Ui.Label("", "Num"); t.Strip.HorizontalAlignment = HorizontalAlignment.Center; t.Strip.VerticalAlignment = VerticalAlignment.Center; t.StripBox.AddChild(t.Strip);
    v.AddChild(t.StripBox);
    b.AddChild(v);
    return b;
  }

  public void Open() { Visible = true; _since = 1; Ui.Sfx("ui_open"); }
  public void Close() { Visible = false; Subscribe(null, null); }

  public override void _UnhandledInput(InputEvent e) {
    if (Visible && e is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) { Close(); Ui.Sfx("ui_close"); GetViewport().SetInputAsHandled(); }
  }

  void Subscribe(IBikeConnector? bike, IHeartRateConnector? hr) {
    if (!ReferenceEquals(bike, _bikeSub)) {
      if (_bikeSub is not null) _bikeSub.Reading -= OnBike;
      _bikeSub = bike; _bikeAt = 0;
      if (bike is not null) bike.Reading += OnBike;
    }
    if (!ReferenceEquals(hr, _hrSub)) {
      if (_hrSub is not null) _hrSub.Reading -= OnHr;
      _hrSub = hr; _hrAt = 0;
      if (hr is not null) hr.Reading += OnHr;
    }
  }
  void OnBike(BikeReading r) { _watts = r.PowerW; _rpm = (int)Math.Round(r.CadenceRpm); Interlocked.Exchange(ref _bikeAt, r.Utc.Ticks); }
  void OnHr(HeartRateReading r) { _bpm = r.Bpm; Interlocked.Exchange(ref _hrAt, r.Utc.Ticks); }

  public override void _ExitTree() => Subscribe(null, null);

  public override void _Process(double delta) {
    if (!Visible || (_since += delta) < 0.25) return;
    _since = 0;
    var s = App.I.Settings; var sim = s.UseSimulatedBike;
    var (bike, hr) = sim ? App.I.RideDevices() : (App.I.Bike, App.I.Hr);
    Subscribe(bike, hr);
    var now = DateTime.UtcNow; static string N(int v) => v.ToString(CultureInfo.InvariantCulture);
    var bikeFresh = SensorStatus.Fresh(new DateTime(Interlocked.Read(ref _bikeAt), DateTimeKind.Utc), now);
    var hrFresh = SensorStatus.Fresh(new DateTime(Interlocked.Read(ref _hrAt), DateTimeKind.Utc), now);
    _bike.Value.Text = bikeFresh ? N(_watts) : "--"; _bike.Second.Text = (bikeFresh ? N(_rpm) : "--") + " rpm";
    _hr.Value.Text = hrFresh ? N(_bpm) : "--";
    var bs = sim ? SensorStatus.Of(bike!.State, false) : SensorStatus.Of(App.I.BikeSlot?.State, App.I.BikeSlot?.NotFound ?? false);
    var hs = sim ? SensorStatus.Of(hr?.State, false) : SensorStatus.Of(App.I.HrSlot?.State, App.I.HrSlot?.NotFound ?? false);
    _bike.Name.Text = sim ? "Simulated bike" : App.I.BikeSlot is { } b ? (string.IsNullOrEmpty(s.BikeName) ? $"{b.Address:X12}" : s.BikeName) : "No trainer chosen";
    _hr.Name.Text = sim ? "Simulated heart rate" : App.I.HrSlot is { } h ? (string.IsNullOrEmpty(s.HrName) ? $"{h.Address:X12}" : s.HrName) : "No heart-rate sensor chosen";
    Paint(_bike, bs); Paint(_hr, hs);
    _hint.Visible = bs == SensorState.NotFound || hs == SensorState.NotFound;
    _ride.Disabled = !App.I.CanRide;
    _ride.TooltipText = App.I.CanRide ? "" : "Choose a trainer or turn on Simulated bike";
  }

  // Connected: the accent tile with a green strip; none chosen: an orange tile asking to search; otherwise the strip says what the link is doing.
  static void Paint(Tile t, SensorState st) {
    if (st == t.Shown) return;
    t.Shown = st;
    var body = st == SensorState.Search ? Ui.Orange : new Color("2f5a90");
    var strip = st switch { SensorState.Connected => new Color("1f9d57"), SensorState.Search => new Color("e0741a"), SensorState.Connecting => new Color("b8860b"), _ => new Color("b3303d") };
    var box = Ui.Flat(body, 12);
    foreach (var n in new[] { "normal", "hover", "pressed" }) t.Button.AddThemeStyleboxOverride(n, n == "hover" ? Ui.Flat(body.Lightened(0.08f), 12) : box);
    t.StripBox.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = strip, CornerRadiusBottomLeft = 12, CornerRadiusBottomRight = 12 });
    t.Strip.Text = st switch { SensorState.Connected => "✓ Connected", SensorState.Search => "Tap to search", _ => SensorStatus.Label(st) };
  }

  /// <summary>OpenBike's own tile glyphs, drawn as geometry: a lightning bolt for power, a heart for heart rate.</summary>
  partial class Glyph : Control {
    public bool Heart;
    public Glyph() { MouseFilter = MouseFilterEnum.Ignore; }
    public override void _Draw() {
      var s = Math.Min(Size.X, Size.Y); var o = (Size - new Vector2(s, s)) / 2; var c = new Color(1, 1, 1, 0.92f);
      Vector2 P(float x, float y) => o + new Vector2(x, y) * s;
      if (!Heart) { DrawColoredPolygon([P(0.58f, 0.04f), P(0.2f, 0.56f), P(0.46f, 0.56f), P(0.38f, 0.96f), P(0.8f, 0.4f), P(0.54f, 0.4f)], c); return; }
      DrawCircle(P(0.3f, 0.36f), s * 0.22f, c); DrawCircle(P(0.7f, 0.36f), s * 0.22f, c);
      DrawColoredPolygon([P(0.09f, 0.44f), P(0.91f, 0.44f), P(0.5f, 0.9f)], c);
      var pulse = new[] { P(0.12f, 0.5f), P(0.36f, 0.5f), P(0.44f, 0.34f), P(0.54f, 0.68f), P(0.62f, 0.5f), P(0.88f, 0.5f) }; // a trace across it
      DrawPolyline(pulse, new Color(0, 0, 0, 0.4f), Math.Max(2, s * 0.05f), true);
    }
  }
}
