using System.Globalization;
using Godot;
using OpenBike.Core.Devices;

namespace OpenBike;

/// <summary>The pairing page: a row of big tiles, one per kind of reading. Power source (the trainer's watts), Cadence (its rpm: the
/// Atom sends both, so this tile follows the trainer), Heart rate (bpm) and Controls (the Atom's shifters change gear inside the bike, so
/// there is nothing to pair). Each shows a drawn icon, its live reading, the device's name and a strip under it: CONNECTED with a tick,
/// Search when none is chosen, or what the link is doing. Each tile is a navy card framed in its state's accent (green connected, orange
/// to search, amber connecting, red failed; Controls in the secondary blue). Tapping a tile asks
/// Main to scan for that kind of device. Below: the Simulated bike toggle, the not-found hint and a big LET'S GO. Readings arrive on the
/// connectors' threads and are only stored there; the page redraws four times a second on the main thread, and a reading older than
/// SensorStatus.StaleAfterS shows as "--".</summary>
public partial class PairingView : Control {
  /// <summary>A tile was tapped: scan for a trainer (true) or a heart-rate sensor (false).</summary>
  public event Action<bool>? Search;
  /// <summary>[Let's go] was pressed.</summary>
  public event Action? Ride;

  sealed class Tile {
    public Button Button = null!; public Label Value = null!, Name = null!, Strip = null!; public PanelContainer StripBox = null!; public Glyph Tick = null!;
    public SensorState Shown = (SensorState)(-1);
  }

  readonly Tile _bike = new(), _cad = new(), _hr = new();
  public Button BikeTile => _bike.Button;
  public Button HrTile => _hr.Button;
  public CheckButton SimToggle { get; private set; } = null!;
  Label _hint = null!; Button _ride = null!;
  IBikeConnector? _bikeSub; IHeartRateConnector? _hrSub;
  long _bikeAt, _hrAt; volatile int _watts, _rpm, _bpm; // written on the connectors' threads
  double _since = 1;

  const int TileW = 272, TileH = 268, StripH = 46;

  public override void _Ready() {
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 12), ("bottom", 24) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 14); margin.AddChild(page);
    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(new Control { CustomMinimumSize = new Vector2(140, 0) }); // balances Close: the title sits centred
    var title = Ui.Title("Paired devices", 46); title.HorizontalAlignment = HorizontalAlignment.Center; title.SizeFlagsHorizontal = SizeFlags.ExpandFill; top.AddChild(title);
    top.AddChild(Ui.Button("Close", Close, minW: 140));

    var mid = new VBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill, Alignment = BoxContainer.AlignmentMode.Center }; mid.AddThemeConstantOverride("separation", 16);
    var tiles = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center }; tiles.AddThemeConstantOverride("separation", 22);
    tiles.AddChild(MakeTile(_bike, "Power source", Glyph.Kind.Bolt, "watts", () => Search?.Invoke(true), "TrainerTile"));
    tiles.AddChild(MakeTile(_cad, "Cadence", Glyph.Kind.Crank, "rpm", () => Search?.Invoke(true), "CadenceTile"));
    tiles.AddChild(MakeTile(_hr, "Heart rate", Glyph.Kind.Heart, "bpm", () => Search?.Invoke(false), "HeartRateTile"));
    tiles.AddChild(ControlsTile());
    mid.AddChild(tiles);
    var under = new VBoxContainer { CustomMinimumSize = new Vector2(720, 0), SizeFlagsHorizontal = SizeFlags.ShrinkCenter }; under.AddThemeConstantOverride("separation", 8);
    SimToggle = new CheckButton { Text = "Simulated bike (no hardware)", CustomMinimumSize = new Vector2(0, Ui.MinTap), FocusMode = FocusModeEnum.None, ButtonPressed = App.I.Settings.UseSimulatedBike };
    SimToggle.Toggled += on => { App.I.SetSimulated(on); _since = 1; AudioDirector.I?.PlaySting("ui_toggle", Ui.UiDb); };
    under.AddChild(Ui.Card(SimToggle));
    _hint = Ui.Label(Main.NotFoundText, "Num", wrap: true); _hint.HorizontalAlignment = HorizontalAlignment.Center; _hint.Visible = false; under.AddChild(_hint);
    mid.AddChild(under);
    page.AddChild(mid);
    var go = new CenterContainer(); _ride = Ui.Hero("Let's go", () => Ride?.Invoke(), minW: 480, minH: 76); _ride.AddThemeFontSizeOverride("font_size", 38); go.AddChild(_ride); page.AddChild(go);
  }

  /// <summary>A tile's frame: the heading, then <paramref name="content"/>, then the status strip.</summary>
  static VBoxContainer Frame(string heading, Control content, out PanelContainer stripBox, out Label strip, out Glyph tick) {
    var v = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; v.SetAnchorsPreset(LayoutPreset.FullRect); v.AddThemeConstantOverride("separation", 0);
    var m = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore, SizeFlagsVertical = SizeFlags.ExpandFill };
    foreach (var (side, px) in new[] { ("left", 16), ("right", 16), ("top", 10), ("bottom", 6) }) m.AddThemeConstantOverride("margin_" + side, px);
    var inner = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; inner.AddThemeConstantOverride("separation", 4); m.AddChild(inner);
    var head = Ui.Title(heading, 25); head.HorizontalAlignment = HorizontalAlignment.Center; inner.AddChild(head);
    content.SizeFlagsVertical = SizeFlags.ExpandFill; inner.AddChild(content);
    v.AddChild(m);
    stripBox = new PanelContainer { MouseFilter = MouseFilterEnum.Ignore, CustomMinimumSize = new Vector2(0, StripH) };
    var sh = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center, MouseFilter = MouseFilterEnum.Ignore }; sh.AddThemeConstantOverride("separation", 6);
    tick = new Glyph { Icon = Glyph.Kind.Tick, Tint = Ui.Ok, CustomMinimumSize = new Vector2(26, 26), SizeFlagsVertical = SizeFlags.ShrinkCenter }; sh.AddChild(tick);
    strip = Ui.Label("", "Heavy"); strip.VerticalAlignment = VerticalAlignment.Center; sh.AddChild(strip);
    stripBox.AddChild(sh); v.AddChild(stripBox);
    return v;
  }

  Control MakeTile(Tile t, string heading, Glyph.Kind icon, string unit, Action onTap, string name) {
    var b = t.Button = new Button { CustomMinimumSize = new Vector2(TileW, TileH), FocusMode = FocusModeEnum.None, Name = name };
    b.Pressed += () => { AudioDirector.I?.PlaySting("ui_click", Ui.UiDb); onTap(); };
    var body = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; body.AddThemeConstantOverride("separation", 2);
    var row = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore }; row.AddThemeConstantOverride("separation", 8);
    row.AddChild(new Glyph { Icon = icon, CustomMinimumSize = new Vector2(104, 104), SizeFlagsVertical = SizeFlags.ShrinkCenter });
    var vals = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore }; vals.AddThemeConstantOverride("separation", -10);
    t.Value = Ui.Label("--", "Big"); t.Value.HorizontalAlignment = HorizontalAlignment.Right; vals.AddChild(t.Value);
    var u = Ui.Label(unit, "Heavy"); u.HorizontalAlignment = HorizontalAlignment.Right; vals.AddChild(u);
    row.AddChild(vals); body.AddChild(row);
    t.Name = Ui.Label("", "Small"); t.Name.HorizontalAlignment = HorizontalAlignment.Right; t.Name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
    t.Name.CustomMinimumSize = new Vector2(10, 0); body.AddChild(t.Name);
    b.AddChild(Frame(heading, body, out t.StripBox, out t.Strip, out t.Tick));
    return b;
  }

  /// <summary>Controls: the Atom's shifters and buttons work inside the bike (the gear changes the resistance it applies to the gradient
  /// OpenBike sends whenever ERG is off), so this tile only says so; it is not a button.</summary>
  static Control ControlsTile() {
    var p = new PanelContainer { CustomMinimumSize = new Vector2(TileW, TileH), Name = "ControlsTile", TooltipText = "The Atom's shifters change gear inside the bike: in free rides, races and workouts with ERG off (press E). In ERG the trainer holds the target whatever the gear." };
    p.AddThemeStyleboxOverride("panel", CardStyle(Ui.Panel, Ui.Blue));
    var body = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore }; body.AddThemeConstantOverride("separation", 4);
    var g = new Glyph { Icon = Glyph.Kind.Shifter, CustomMinimumSize = new Vector2(84, 84), SizeFlagsHorizontal = SizeFlags.ShrinkCenter }; body.AddChild(g);
    var l = Ui.Label("Your Atom's shifters change gear inside the bike. They work whenever ERG is off.", "Small", wrap: true); l.HorizontalAlignment = HorizontalAlignment.Center; body.AddChild(l);
    var frame = Frame("Controls", body, out var box, out var strip, out var tick);
    strip.Text = "BUILT IN"; tick.Tint = Colors.White; box.AddThemeStyleboxOverride("panel", StripStyle(Ui.Blue));
    p.AddChild(frame);
    return p;
  }

  const int R = 16;
  static StyleBoxFlat StripStyle(Color c) => new() { BgColor = c, CornerRadiusBottomLeft = R, CornerRadiusBottomRight = R, AntiAliasing = true };
  /// <summary>An OpenBike card (translucent navy) framed in the state's accent; the strip, in the same accent, merges into the frame.</summary>
  static StyleBoxFlat CardStyle(Color fill, Color accent) { var b = Ui.Flat(fill, R); b.SetBorderWidthAll(3); b.BorderColor = accent; return b; }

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
    _bike.Value.Text = bikeFresh ? N(_watts) : "--"; _cad.Value.Text = bikeFresh ? N(_rpm) : "--";
    _hr.Value.Text = hrFresh ? N(_bpm) : "--";
    var bs = sim ? SensorStatus.Of(bike!.State, false) : SensorStatus.Of(App.I.BikeSlot?.State, App.I.BikeSlot?.NotFound ?? false);
    var hs = sim ? SensorStatus.Of(hr?.State, false) : SensorStatus.Of(App.I.HrSlot?.State, App.I.HrSlot?.NotFound ?? false);
    _bike.Name.Text = _cad.Name.Text = sim ? "Simulated bike" : App.I.BikeSlot is { } b ? (string.IsNullOrEmpty(s.BikeName) ? $"{b.Address:X12}" : s.BikeName) : "No trainer chosen";
    _hr.Name.Text = sim ? "Simulated heart rate" : App.I.HrSlot is { } h ? (string.IsNullOrEmpty(s.HrName) ? $"{h.Address:X12}" : s.HrName) : "No heart-rate sensor chosen";
    Paint(_bike, bs); Paint(_cad, bs); Paint(_hr, hs);
    _hint.Visible = bs == SensorState.NotFound || hs == SensorState.NotFound;
    _ride.Disabled = !App.I.CanRide;
    _ride.TooltipText = App.I.CanRide ? "" : "Choose a trainer or turn on Simulated bike";
  }

  // Every tile is an OpenBike navy card; the state is its accent, on the frame and the strip: connected green (CONNECTED and a tick),
  // none chosen orange, the action colour (Search), connecting amber, failed red. Dark text on the bright strips, white on orange as on
  // the pills.
  static void Paint(Tile t, SensorState st) {
    if (st == t.Shown) return;
    t.Shown = st;
    var accent = st switch { SensorState.Connected => Ui.Ok, SensorState.Search => Ui.Orange, SensorState.Connecting => Ui.Warn, _ => Ui.Bad };
    foreach (var (n, fill) in new[] { ("normal", Ui.Panel), ("hover", Ui.Second), ("pressed", Ui.SecondDown) }) t.Button.AddThemeStyleboxOverride(n, CardStyle(fill, accent));
    t.StripBox.AddThemeStyleboxOverride("panel", StripStyle(accent));
    t.Tick.Visible = st == SensorState.Connected; t.Tick.Tint = Ui.Navy;
    t.Strip.Text = st switch { SensorState.Connected => "CONNECTED", SensorState.Search => "Search", _ => SensorStatus.Label(st) };
    t.Strip.AddThemeColorOverride("font_color", st == SensorState.Search ? Colors.White : Ui.Navy);
  }
}
