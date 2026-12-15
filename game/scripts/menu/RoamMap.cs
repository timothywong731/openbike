using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Roam's start map: the route picker's London map (the overview's Thames, parks and main roads, the rideable network, every
/// preset route tinted orange) with a pin for each destination a roam can start from. The whole map shows the world-famous places
/// (importance 3, named), the others appear zooming in (MapPins.Shown); crowded pins show as one numbered pin that a tap zooms in on.
/// Any pin is named under the pointer. A tap on a pin picks that start (PinPicked); the picked pin is orange with a pulse. Wheel zooms,
/// a drag pans, Whole map or a double tap shows the whole map (RouteMap); Left/Right (Main) step the start through the pins shown.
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
  readonly Button _reset;
  Tween? _pulseTween;

  public RoamMap() {
    RouteInk = new Color(Ui.Orange, 0.78f); RouteWidth = 2.5f; ContextLabels = false; MaxZoomLevel = 30; // in to single landmarks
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
    _reset = Ui.Button("Whole map", () => ShowAll(), minW: 0, minH: 34); _reset.AddThemeFontSizeOverride("font_size", 14);
    _reset.TooltipText = "Show the whole map (or double-click it)";
    _reset.SetAnchorsAndOffsetsPreset(LayoutPreset.TopRight, LayoutPresetMode.KeepSize, 8); _reset.GrowHorizontal = GrowDirection.Begin;
    AddChild(_reset);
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

  /// <summary>Pins closer than this on screen show as one numbered pin; the whole map's principal places stay apart from the 4x zoom.</summary>
  const double ClusterPx = 18;
  /// <summary>Closer in, every pin shows on its own, overlapping or not.</summary>
  const double AllApartZoom = 12;

  /// <summary>What the pin layer shows: each a pin (Count 1) or a group of crowded pins under its most important (Lead), at P on screen
  /// with radius R. The picked pin is never grouped: it is last, on top.</summary>
  (int Lead, int Count, Vector2 P, float R)[] Marks() {
    var zoom = ZoomLevel; var frame = new Rect2(Vector2.Zero, Size).Grow(12);
    var shown = Enumerable.Range(0, _pins.Count).Where(i => i != _pinSel && MapPins.Shown(_pins[i].Importance, zoom))
      .Select(i => (i, P: S(_pins[i].E, _pins[i].N))).Where(x => frame.HasPoint(x.P)).ToArray();
    var groups = MapPins.Cluster([.. shown.Select(x => ((double)x.P.X, (double)x.P.Y, _pins[x.i].Importance))], zoom >= AllApartZoom ? 0 : ClusterPx);
    var marks = groups.Select(g => {
      var (i, p) = shown[g.Lead];
      var r = g.Members.Length > 1 ? 11f : (float)MapPins.RadiusPx(_pins[i].Importance);
      return (i, g.Members.Length, p, r);
    }).ToList();
    if (_pinSel >= 0) marks.Add((_pinSel, 1, S(_pins[_pinSel].E, _pins[_pinSel].N), 10.5f));
    return [.. marks];
  }

  void DrawPins() {
    if (_pins.Count == 0) return;
    var font = GetThemeDefaultFont();
    var zoom = ZoomLevel; var frame = new Rect2(Vector2.Zero, Size).Grow(12);
    var marks = Marks();
    var want = new List<(double X, double Y, double W, double H)>(); var texts = new List<(string Text, int Px, Color C)>();
    // Names, most important first: the picked, the hovered, then each pin or group's lead that is named at this zoom.
    var named = marks.Where(m => m.Lead == _pinSel || m.Lead == _pinHover).OrderBy(m => m.Lead == _pinSel ? 0 : 1)
      .Concat(marks.Where(m => MapPins.Named(_pins[m.Lead].Importance, zoom)).OrderByDescending(m => _pins[m.Lead].Importance)).DistinctBy(m => m.Lead).ToArray();
    var lead = named.Count(m => m.Lead == _pinSel || m.Lead == _pinHover);
    foreach (var (i, _, p, r) in named) {
      var d = _pins[i];
      var px = i == _pinSel || d.Importance >= 3 ? 15 : 13;
      var sz = font.GetStringSize(d.Name, HorizontalAlignment.Left, -1, px);
      want.Add((p.X + r + 3 + sz.X / 2 + 2, p.Y, sz.X + 4, px + 4)); // to the right of the pin
      texts.Add((d.Name, px, i == _pinSel ? Ui.Orange.Lightened(0.35f) : Colors.White));
    }
    // Then the parks, under the pins' names and clear of them and of the pins.
    foreach (var l in _parks) {
      if (zoom < 2 && !KeyParks.Contains(l.Text)) continue;
      var p = S(l.E, l.N); if (!frame.HasPoint(p)) continue;
      var sz = font.GetStringSize(l.Text, HorizontalAlignment.Left, -1, 13);
      want.Add((p.X, p.Y, sz.X + 4, 17)); texts.Add((l.Text, 13, ParkName));
    }
    var boxes = marks.Select(m => new ScreenBox(m.P.X - m.R - 1, m.P.Y - m.R - 1, m.P.X + m.R + 1, m.P.Y + m.R + 1)).ToList();
    var corner = new[] { new ScreenBox(_osm.Position.X, _osm.Position.Y, Size.X, Size.Y), new ScreenBox(_reset.Position.X - 4, 0, Size.X, _reset.Position.Y + _reset.Size.Y + 4) };
    // The picked and hovered pins' names first, clear of the pins where they can be, else over them; the rest clear of them, the pins,
    // the credit and the reset button.
    boxes.AddRange(corner);
    var clear = LabelLayout.Place(want[..lead], Size.X, Size.Y, boxes, [], 0);
    var over = LabelLayout.Place(want[..lead], Size.X, Size.Y, corner, [], 0);
    var first = clear.Select((q, i) => q ?? over[i]).ToArray();
    boxes.AddRange(first.Select((q, i) => q is { } c ? new ScreenBox(c.X - want[i].W / 2, c.Y - want[i].H / 2, c.X + want[i].W / 2, c.Y + want[i].H / 2) : default));
    var at = first.Concat(LabelLayout.Place(want[lead..], Size.X, Size.Y, boxes, [], 0)).ToArray();

    foreach (var (i, count, p, r0) in marks) {
      var d = _pins[i]; var hover = i == _pinHover;
      if (i == _pinSel) { _pinLayer.DrawCircle(p, 10.5f, Navy); _pinLayer.DrawCircle(p, 9, Colors.White); _pinLayer.DrawCircle(p, 7, Ui.Orange); continue; }
      var r = r0 + (hover ? 1.5f : 0);
      _pinLayer.DrawCircle(p, r + 1.6f, Navy);
      _pinLayer.DrawCircle(p, r, hover ? Ui.Orange.Lightened(0.45f) : Colors.White);
      if (count > 1) { // a group: how many pins, zoom in to see them
        var t = count.ToString(System.Globalization.CultureInfo.InvariantCulture);
        var w = font.GetStringSize(t, HorizontalAlignment.Left, -1, 13).X;
        _pinLayer.DrawString(font, p + new Vector2(-w / 2, 4.5f), t, HorizontalAlignment.Left, -1, 13, Navy);
      } else if (d.Importance >= 3) _pinLayer.DrawCircle(p, r * 0.42f, Navy);
    }
    for (var i = 0; i < at.Length; i++) {
      if (at[i] is not { } q) continue;
      var (text, px, c) = texts[i];
      var pos = new Vector2((float)(q.X - want[i].W / 2 + 2), (float)q.Y + px * 0.36f).Round();
      _pinLayer.DrawStringOutline(font, pos, text, HorizontalAlignment.Left, -1, px, 5, Navy);
      _pinLayer.DrawString(font, pos, text, HorizontalAlignment.Left, -1, px, c);
    }
  }

  /// <summary>The mark under the screen point, or -1.</summary>
  (int Lead, int Count, Vector2 P, float R)? MarkAt(Vector2 at) {
    var marks = Marks();
    return MapPins.HitTest([.. marks.Select(m => ((double)m.P.X, (double)m.P.Y, (double)m.R))], at.X, at.Y) is var k and >= 0 ? marks[k] : null;
  }

  /// <summary>A tap on a mark: a pin picks its start; a group eases the view in on it (at the closest zoom, picks its lead).</summary>
  void Tap((int Lead, int Count, Vector2 P, float R) m) {
    if (m.Count > 1 && ZoomLevel < MaxZoomLevel * 0.99) { FlyZoom(3, m.P); return; }
    SelectPin(_pins[m.Lead].Id); PinPicked?.Invoke(_pins[m.Lead].Id);
  }

  /// <summary>Left (-1) or right (+1) on the keyboard or D-pad: the start moves to the nearest pin shown that way (RoamMap shows more
  /// pins zoomed in). Returns its id, or null when there is none that way.</summary>
  public string? Step(int dir) {
    var zoom = ZoomLevel;
    var i = MapPins.Step(_pins, _pinSel, dir, k => MapPins.Shown(_pins[k].Importance, zoom));
    if (i < 0) return null;
    SelectPin(_pins[i].Id);
    return _pins[i].Id;
  }

  public override void _GuiInput(InputEvent ev) {
    switch (ev) {
      case InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true, DoubleClick: false } b: _down = b.Position; break;
      case InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: false } b when _down is { } d && (b.Position - d).Length() <= 8:
        _down = null;
        if (MarkAt(b.Position) is { } m) { Tap(m); AcceptEvent(); return; } // a pin, not the route under it
        break;
      case InputEventMouseMotion mm when mm.ButtonMask == 0:
        var h = MarkAt(mm.Position)?.Lead ?? -1;
        if (h != _pinHover) { _pinHover = h; _pinLayer.QueueRedraw(); }
        break;
    }
    base._GuiInput(ev);
    if (_pinHover >= 0) MouseDefaultCursorShape = CursorShape.PointingHand;
  }

  /// <summary>Dev (--roam-map-zoom, --roam-map-pick): destination <paramref name="id"/>'s pin on the map, in its own coordinates.</summary>
  internal Vector2 DevPinPoint(string id) => _pins.FirstOrDefault(d => d.Id == id) is { } d ? S(d.E, d.N) : Size / 2;
  internal void DevTapGroup() { if (Marks().FirstOrDefault(m => m.Count > 1) is { Count: > 1 } m) Tap(m); }
  internal string DevRoamState() => $"zoom={ZoomLevel:0.0}x marks={Marks().Length} groups={Marks().Count(m => m.Count > 1)} picked={(_pinSel >= 0 ? _pins[_pinSel].Id : "none")}";

  public override void _Notification(int what) {
    base._Notification(what);
    if (what == NotificationMouseExit && _pinHover >= 0) { _pinHover = -1; _pinLayer.QueueRedraw(); }
  }
}
