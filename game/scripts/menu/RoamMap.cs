using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Roam's start map: the route picker's London map (the overview's Thames, parks and main roads, the rideable network, every
/// preset route tinted orange) with a pin for each destination a roam can start from. A world-famous place (importance 3) has a larger
/// pin and its name at every zoom, importance 2 is named zoomed in, any pin is named under the pointer. A tap on a pin picks that start
/// (PinPicked); the picked pin is orange with a pulse. Wheel zooms, a drag pans, a double tap shows the whole map (RouteMap).
/// The base layers are drawn once and moved and scaled; only the pins and names redraw with the view.</summary>
public partial class RoamMap : RouteMap {
  /// <summary>A tap on the map picked this destination's pin.</summary>
  public event Action<string>? PinPicked;

  IReadOnlyList<Destination> _pins = [];
  MapLabel[] _parks = []; // the overview's park names, the best known first
  int _pinSel = -1, _pinHover = -1;
  Vector2? _down;
  readonly Node2D _pinLayer = new(), _pulse = new();
  readonly Label _loading, _osm;
  Tween? _pulseTween;

  public RoamMap() {
    RouteInk = new Color(Ui.Orange, 0.78f); ContextLabels = false;
    _pinLayer.Draw += DrawPins; AddChild(_pinLayer);
    _pulse.Draw += () => { _pulse.DrawArc(Vector2.Zero, 10, 0, Mathf.Tau, 40, Ui.Orange, 3, true); };
    _pulse.Visible = false; AddChild(_pulse);
    var osm = _osm = Ui.Label("© OpenStreetMap contributors", "Small", new Color(1, 1, 1, 0.7f));
    osm.AddThemeFontSizeOverride("font_size", 12); osm.MouseFilter = MouseFilterEnum.Ignore;
    osm.SetAnchorsAndOffsetsPreset(LayoutPreset.BottomRight, LayoutPresetMode.KeepSize, 6); osm.GrowHorizontal = GrowDirection.Begin; osm.GrowVertical = GrowDirection.Begin;
    AddChild(osm);
    _loading = Ui.Label("Loading map…", "Heavy"); _loading.MouseFilter = MouseFilterEnum.Ignore;
    _loading.SetAnchorsAndOffsetsPreset(LayoutPreset.Center); _loading.GrowHorizontal = _loading.GrowVertical = GrowDirection.Both;
    AddChild(_loading);
  }

  /// <summary>The map's layers (RouteMap.Prepare, run off the main thread), its overview's park names and the destinations to pin.</summary>
  public void SetData(Layers layers, MapOverview ctx, IReadOnlyList<Destination> pins) {
    SetData(layers);
    _pins = [.. pins.OrderBy(d => d.Importance)]; // the important drawn last, on top
    _parks = [.. ctx.Labels.Where(l => l.Kind == "park").Select(l => l.Text switch {
        "The Regent's Park" => l with { Text = "Regent’s Park" }, "Royal Botanic Gardens, Kew" => l with { Text = "Kew Gardens" },
        "St. James's Park" => l with { Text = "St James’s Park" }, _ => l })
      .DistinctBy(l => l.Text).OrderBy(l => KeyParks.IndexOf(l.Text) is var k and >= 0 ? k : 99)];
    _loading.Visible = false;
    _pinLayer.QueueRedraw(); PlacePulse();
  }

  public bool HasData => !_loading.Visible;

  /// <summary>Highlights the pin of destination <paramref name="id"/> (none when it has none); the view eases to it when it is off the map.</summary>
  public void SelectPin(string? id) {
    _pinSel = _pins.Select((d, i) => (d, i)).FirstOrDefault(x => x.d.Id == id, (null!, -1)).Item2;
    if (_pinSel >= 0 && !new Rect2(Vector2.Zero, Size).Grow(-20).HasPoint(S(_pins[_pinSel].E, _pins[_pinSel].N))) FlyToPoint(_pins[_pinSel].E, _pins[_pinSel].N);
    _pinLayer.QueueRedraw(); PlacePulse();
  }

  protected override void ViewChanged() { _pinLayer.QueueRedraw(); PlacePulse(); }

  /// <summary>The pulse is drawn once round the origin and only moved, scaled and faded: no redraw a frame.</summary>
  void PlacePulse() {
    _pulse.Visible = _pinSel >= 0 && Size.X > 10;
    if (!_pulse.Visible) { _pulseTween?.Kill(); _pulseTween = null; return; }
    _pulse.Position = S(_pins[_pinSel].E, _pins[_pinSel].N);
    if (_pulseTween is not null) return;
    _pulseTween = CreateTween().SetLoops();
    _pulseTween.TweenMethod(Callable.From<float>(t => { _pulse.Scale = Vector2.One * (1 + 1.4f * t); _pulse.Modulate = new Color(1, 1, 1, 1 - t); }), 0f, 1f, 1.1);
  }

  /// <summary>Named at every zoom; the other parks once zoomed in 2x.</summary>
  static readonly List<string> KeyParks = ["Hyde Park", "Regent’s Park", "Richmond Park", "Kew Gardens", "Battersea Park", "Kensington Gardens", "The Green Park", "St James’s Park"];
  static readonly Color ParkName = new("b6ecb0");

  void DrawPins() {
    if (_pins.Count == 0) return;
    var font = GetThemeDefaultFont();
    var zoom = ZoomLevel; var frame = new Rect2(Vector2.Zero, Size).Grow(12);
    var want = new List<(double X, double Y, double W, double H)>(); var texts = new List<(string Text, int Px, Color C)>();
    // Names, most important first: the picked, the hovered, then importance 3, then 2 (zoomed in).
    IEnumerable<int> order = new[] { _pinSel, _pinHover }.Where(i => i >= 0)
      .Concat(Enumerable.Range(0, _pins.Count).OrderByDescending(i => _pins[i].Importance).Where(i => MapPins.Named(_pins[i].Importance, zoom)));
    foreach (var i in order.Distinct()) {
      var d = _pins[i]; var p = S(d.E, d.N);
      if (!frame.HasPoint(p)) continue;
      var px = i == _pinSel || d.Importance >= 3 ? 15 : 13;
      var sz = font.GetStringSize(d.Name, HorizontalAlignment.Left, -1, px);
      var r = (float)MapPins.RadiusPx(d.Importance) + 3;
      want.Add((p.X + r + sz.X / 2 + 2, p.Y, sz.X + 4, px + 4)); // to the right of the pin
      texts.Add((d.Name, px, i == _pinSel ? Ui.Orange.Lightened(0.35f) : Colors.White));
    }
    // Then the parks, under the pins' names and clear of them and of the world-famous pins.
    foreach (var l in _parks) {
      if (zoom < 2 && !KeyParks.Contains(l.Text)) continue;
      var p = S(l.E, l.N); if (!frame.HasPoint(p)) continue;
      var sz = font.GetStringSize(l.Text, HorizontalAlignment.Left, -1, 13);
      want.Add((p.X, p.Y, sz.X + 4, 17)); texts.Add((l.Text, 13, ParkName));
    }
    var pinBoxes = _pins.Where(d => d.Importance >= 3).Select(d => { var p = S(d.E, d.N); var r = MapPins.RadiusPx(d.Importance) + 1; return new ScreenBox(p.X - r, p.Y - r, p.X + r, p.Y + r); }).ToList();
    var credit = new ScreenBox(_osm.Position.X, _osm.Position.Y, Size.X, Size.Y);
    // The picked and hovered pins' names first, over any pin; the rest clear of them, the larger pins and the credit.
    var lead = new[] { _pinSel, _pinHover }.Where(i => i >= 0).Distinct().Count(i => frame.HasPoint(S(_pins[i].E, _pins[i].N)));
    var first = LabelLayout.Place(want[..lead], Size.X, Size.Y, [credit], [], 0);
    pinBoxes.Add(credit);
    pinBoxes.AddRange(first.Select((q, i) => q is { } c ? new ScreenBox(c.X - want[i].W / 2, c.Y - want[i].H / 2, c.X + want[i].W / 2, c.Y + want[i].H / 2) : default));
    var at = first.Concat(LabelLayout.Place(want[lead..], Size.X, Size.Y, pinBoxes, [], 0)).ToArray();

    for (var i = 0; i < _pins.Count; i++) {
      if (i == _pinSel) continue;
      var d = _pins[i]; var p = S(d.E, d.N);
      if (!frame.HasPoint(p)) continue;
      var r = (float)MapPins.RadiusPx(d.Importance) * (zoom >= 2 ? 1 : d.Importance == 1 ? 0.7f : d.Importance == 2 ? 0.8f : 1) + (i == _pinHover ? 1.5f : 0); // the minor pins small on the whole map
      _pinLayer.DrawCircle(p, r + 1.6f, Navy);
      _pinLayer.DrawCircle(p, r, i == _pinHover ? Ui.Orange.Lightened(0.45f) : Colors.White);
      if (d.Importance >= 3) _pinLayer.DrawCircle(p, r * 0.42f, Navy);
    }
    if (_pinSel >= 0) {
      var p = S(_pins[_pinSel].E, _pins[_pinSel].N);
      _pinLayer.DrawCircle(p, 10.5f, Navy); _pinLayer.DrawCircle(p, 9, Colors.White); _pinLayer.DrawCircle(p, 7, Ui.Orange);
    }
    for (var i = 0; i < at.Length; i++) {
      if (at[i] is not { } q) continue;
      var (text, px, c) = texts[i];
      var pos = new Vector2((float)(q.X - want[i].W / 2 + 2), (float)q.Y + px * 0.36f).Round();
      _pinLayer.DrawStringOutline(font, pos, text, HorizontalAlignment.Left, -1, px, 5, Navy);
      _pinLayer.DrawString(font, pos, text, HorizontalAlignment.Left, -1, px, c);
    }
  }

  public override void _GuiInput(InputEvent ev) {
    switch (ev) {
      case InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true, DoubleClick: false } b: _down = b.Position; break;
      case InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: false } b when _down is { } d && (b.Position - d).Length() <= 8:
        _down = null;
        if (MapPins.HitTest(_pins, View, b.Position.X, b.Position.Y) is var i and >= 0) {
          SelectPin(_pins[i].Id); PinPicked?.Invoke(_pins[i].Id); AcceptEvent(); return; // a pin, not the route under it
        }
        break;
      case InputEventMouseMotion m when m.ButtonMask == 0:
        var h = MapPins.HitTest(_pins, View, m.Position.X, m.Position.Y);
        if (h != _pinHover) { _pinHover = h; _pinLayer.QueueRedraw(); }
        break;
    }
    base._GuiInput(ev);
    if (_pinHover >= 0) MouseDefaultCursorShape = CursorShape.PointingHand;
  }

  /// <summary>Dev (--roam-map-zoom, --roam-map-pick): destination <paramref name="id"/>'s pin on the map, in its own coordinates.</summary>
  internal Vector2 DevPinPoint(string id) => _pins.FirstOrDefault(d => d.Id == id) is { } d ? S(d.E, d.N) : Size / 2;

  public override void _Notification(int what) {
    base._Notification(what);
    if (what == NotificationMouseExit && _pinHover >= 0) { _pinHover = -1; _pinLayer.QueueRedraw(); }
  }
}
