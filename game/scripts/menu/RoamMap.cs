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
  int _pinSel = -1, _pinHover = -1;
  Vector2? _down;
  readonly Node2D _pinLayer = new(), _pulse = new();
  readonly Label _loading;
  Tween? _pulseTween;

  public RoamMap() {
    RouteInk = new Color(Ui.Orange, 0.78f);
    _pinLayer.Draw += DrawPins; AddChild(_pinLayer);
    _pulse.Draw += () => { _pulse.DrawArc(Vector2.Zero, 10, 0, Mathf.Tau, 40, Ui.Orange, 3, true); };
    _pulse.Visible = false; AddChild(_pulse);
    var osm = Ui.Label("© OpenStreetMap contributors", "Small", new Color(1, 1, 1, 0.7f));
    osm.AddThemeFontSizeOverride("font_size", 12); osm.MouseFilter = MouseFilterEnum.Ignore;
    osm.SetAnchorsAndOffsetsPreset(LayoutPreset.BottomRight, LayoutPresetMode.KeepSize, 6); osm.GrowHorizontal = GrowDirection.Begin; osm.GrowVertical = GrowDirection.Begin;
    AddChild(osm);
    _loading = Ui.Label("Loading map…", "Heavy"); _loading.MouseFilter = MouseFilterEnum.Ignore;
    _loading.SetAnchorsAndOffsetsPreset(LayoutPreset.Center); _loading.GrowHorizontal = _loading.GrowVertical = GrowDirection.Both;
    AddChild(_loading);
  }

  /// <summary>The map's data (RoutePicker.MapData, read off the main thread) and the destinations to pin. The map draws itself once both are in.</summary>
  public void SetData(RouteMapModel m, MapOverview ctx, IReadOnlyList<Destination> pins) {
    base.SetData(m, ctx);
    _pins = [.. pins.OrderBy(d => d.Importance)]; // the important drawn last, on top
    _loading.Visible = false;
    _pinLayer.QueueRedraw(); PlacePulse();
  }

  public bool HasData => !_loading.Visible;

  /// <summary>Highlights the pin of destination <paramref name="id"/> (none when it has none); the view stays where it is.</summary>
  public void SelectPin(string? id) {
    _pinSel = _pins.Select((d, i) => (d, i)).FirstOrDefault(x => x.d.Id == id, (null!, -1)).Item2;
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
    var at = LabelLayout.Place(want, Size.X, Size.Y, [], [], 0);

    for (var i = 0; i < _pins.Count; i++) {
      if (i == _pinSel) continue;
      var d = _pins[i]; var p = S(d.E, d.N);
      if (!frame.HasPoint(p)) continue;
      var r = (float)MapPins.RadiusPx(d.Importance) + (i == _pinHover ? 1.5f : 0);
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

  public override void _Notification(int what) {
    base._Notification(what);
    if (what == NotificationMouseExit && _pinHover >= 0) { _pinHover = -1; _pinLayer.QueueRedraw(); }
  }
}
