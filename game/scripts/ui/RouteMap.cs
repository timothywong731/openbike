using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>The route picker's map, north up, from our own OSM-derived data (no tiles): the overview's water, parks and main roads, the
/// network's roads and the place and road names, then every route in white and the selected one in orange on top (start flag, direction
/// chevrons every 500 m, U-turns). Wheel or pinch zooms 1x to 6x (1x shows the whole network), a drag pans, a tap picks the route under it (taps on a
/// road several routes share take turns), a double tap shows the whole network again.
/// The context is drawn once and then only moved and scaled as the view pans and zooms (Godot keeps a canvas item's draw commands); it
/// is redrawn when the scale has drifted past ±18% of the one it was drawn at, and once more when a fly or a zoom gesture comes to rest,
/// so widths are true at rest. The names and the routes, a few thousand points, are redrawn with the view: the names go where they
/// are clear of the edges, the selected route and its markers (LabelLayout).</summary>
public partial class RouteMap : Control {
  /// <summary>A tap on the map picked this route.</summary>
  public event Action<int>? Picked;
  /// <summary>The pointer is over this route on the map (-1: none).</summary>
  public event Action<int>? Hovered;

  public const double MaxZoom = 6, FitS = 0.3, MarginPx = 36, RouteMarginPx = 56; // a route's fit leaves room for its flag and U-turns
  const double TapPx = 22, HoverPx = 12, Redraw = 1.18, ChevronsM = 500;
  public static readonly Color Land = new("13243b");
  internal static readonly Color WaterC = new("2d6fb3"), ParkC = new("2c6a45"), CtxRoad = new("33465f"), NetRoad = new("a6b3c6"),
    Other = new(1, 1, 1, 0.6f), Outline = new("4d1f00"), Navy = new("0b1626");

  RouteMapModel? _m;
  MapBounds? _ctxBounds; MapBounds _clamp; (double E, double N) _origin; // the overview's box; where the view may go; the cached layers' origin
  Vector2[][] _fade = [];                                    // the overview's edge, faded into the land (its roads and parks stop there)
  (Vector2[] Pts, int[] Idx) _water = ([], []), _parks = ([], []); // map metres about the origin (x east, y south), triangulated once
  (Vector2[] Pairs, float W)[] _ctxRoads = [];
  Vector2[][] _net = [];
  (string Text, double E, double N, int Size, Color C, Vector2 Side)[] _labelList = []; // Side: off its road that way (screen, unit)
  (IReadOnlyList<(double E, double N, double HeadingRad, bool BothWays)> Chevrons, (double E, double N)[] UTurns, (double E, double N) Start)[] _marks = [];
  readonly Node2D _base, _routes, _labels; // Node2D: moving or scaling one keeps its drawing, and it is culled by what it drew
  Vector2[]? _labelSizes;                  // each label's text size (+ a little air), measured on the first draw

  MapView _view, _home, _from, _to; double _k0, _animT = -1, _settleIn = -1; bool _homed = true;
  int _sel = -1, _hover = -1;
  Vector2? _press; bool _dragged, _pinch; readonly Dictionary<int, Vector2> _touch = new();
  int _tapPrev = -1; ulong _tapMs; // what a tap that picked a new route replaced, and when: a double tap's first tap is undone

  /// <summary>How long the cached layers last took to draw (ms).</summary>
  public double CacheDrawMs { get; private set; }

  public event Action<string>? NodePicked;
  RouteDesigner? _draft;
  public void Preview(RouteDesigner? draft) {
    _draft = draft;
    SetHover(-1);
    if (draft is not null) _sel = -1;
    _labels.QueueRedraw(); _routes.QueueRedraw();
  }

  public RouteMap() {
    ClipContents = true; MouseFilter = MouseFilterEnum.Stop;
    Node2D Layer(Action<CanvasItem> draw) { var c = new Node2D(); c.Draw += () => draw(c); AddChild(c); return c; }
    _base = Layer(DrawBase); _labels = Layer(DrawLabels); _routes = Layer(DrawRoutes); // the routes over the labels: never hidden by text
  }

  /// <summary>Every route's line when not selected or hovered (the roam map tints them orange).</summary>
  protected Color RouteInk { get; init; } = Other;
  /// <summary>Their width in pixels (the roam map's are thinner, so the Thames shows beside the Embankment's).</summary>
  protected float RouteWidth { get; init; } = 4;
  /// <summary>How far in the view is: 1 is the whole network.</summary>
  protected double ZoomLevel => _home.PxPerM > 0 ? _view.PxPerM / _home.PxPerM : 1;
  protected MapView View => _view;
  /// <summary>False: no place or road names (the roam map lays out its own with its pins).</summary>
  protected bool ContextLabels { get; init; } = true;
  /// <summary>How far in the view may go (the roam map goes in to single landmarks).</summary>
  protected double MaxZoomLevel { get; init; } = MaxZoom;
  double ZoomLimit => _draft is null ? MaxZoomLevel : 60;

  public override void _Ready() => SetProcess(false); // (process is switched on at READY: off until a fly or a zoom needs it)

  /// <summary>The routes and the context to draw (an empty overview: the network's roads alone). Shows the whole network.</summary>
  public void SetData(RouteMapModel m, MapOverview ctx) => SetData(Prepare(m, ctx));

  /// <summary>The map's cached geometry in map metres about its origin: worked out by Prepare, which needs no node (any thread).</summary>
  public sealed record Layers(RouteMapModel M, MapBounds? CtxBounds, (double E, double N) Origin, Vector2[][] Fade, (Vector2[] Pts, int[] Idx) Water,
    (Vector2[] Pts, int[] Idx) Parks, (Vector2[] Pairs, float W)[] CtxRoads, Vector2[][] Net,
    (string Text, double E, double N, int Size, Color C, Vector2 Side)[] Labels,
    (IReadOnlyList<(double E, double N, double HeadingRad, bool BothWays)> Chevrons, (double E, double N)[] UTurns, (double E, double N) Start)[] Marks);

  /// <summary>Triangulates the water and parks and lays out the roads, names and route marks once (about 60 ms for London): the roam
  /// map runs it off the main thread.</summary>
  public static Layers Prepare(RouteMapModel m, MapOverview ctx) {
    var all = ctx.Bounds is { } b ? b.Union(m.Network) : m.Network;
    var origin = (all.CenterE, all.CenterN);
    Vector2 M(double e, double n) => new((float)(e - origin.CenterE), (float)(origin.CenterN - n));
    Vector2[][] fade = [];
    if (ctx.Bounds is { } x) { // a band 600 m wide inside each side, mitred at the corners so no two overlap
      const double f = 600;
      Vector2[] o = [M(x.E0, x.N1), M(x.E1, x.N1), M(x.E1, x.N0), M(x.E0, x.N0)], i = [M(x.E0 + f, x.N1 - f), M(x.E1 - f, x.N1 - f), M(x.E1 - f, x.N0 + f), M(x.E0 + f, x.N0 + f)];
      fade = [.. Enumerable.Range(0, 4).Select(k => new[] { o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k] })];
    }
    (Vector2[] Pairs, float W)[] ctxRoads = [.. new[] { ("tertiary", 1.2f), ("secondary", 1.8f), ("primary", 2.4f) }.Select(c => (ctx.Roads.Where(r => r.Cls == c.Item1)
      .SelectMany(r => r.Pts.Skip(1).Zip(r.Pts, (b, a) => new[] { M(a[0], a[1]), M(b[0], b[1]) }).SelectMany(x => x)).ToArray(), c.Item2))];
    // Labels by priority, each text once: the overview's places, then the network's road names (each beside the middle of its longest
    // road, on the upper side, so a route along it doesn't cover it).
    var roads = m.Routes[0].Graph.Edges.Values.Where(e => e.RoadName != "").GroupBy(e => e.RoadName).Select(g => g.MaxBy(e => e.LengthM)!)
      .Select(e => {
        var r = m.Roads[e.Id]; var j = r.Length / 2; var (a, b) = (r[Math.Max(j - 1, 0)], r[Math.Min(j + 1, r.Length - 1)]);
        var side = new Vector2((float)-(b.N - a.N), (float)-(b.E - a.E)).Normalized(); // the road's normal on screen (y south)
        return (e.RoadName, r[j].E, r[j].N, 12, new Color("a9b8cc"), side.Y > 0 ? -side : side);
      });
    return new Layers(m, ctx.Bounds, origin, fade, Tris(ctx.Water, M), Tris(ctx.Parks, M), ctxRoads,
      [.. m.Roads.Values.Select(p => p.Select(q => M(q.E, q.N)).ToArray())],
      [.. ctx.Labels.Select(l => (l.Text, l.E, l.N, 15, l.Kind switch { "park" => new Color("b6ecb0"), "landmark" => Colors.White, _ => new Color("d6e2f2") }, Vector2.Zero))
        .Concat(roads).DistinctBy(l => l.Item1.ToLowerInvariant())],
      [.. m.Routes.Select(t => { var s = t.Sample(0); return (RouteMapModel.Chevrons(t, ChevronsM), RouteMapModel.UTurns(t), (s.E, s.N)); })]);
  }

  /// <summary>Prepared layers to draw. Shows the whole network.</summary>
  public void SetData(Layers l) {
    (_m, _ctxBounds, _origin, _fade, _water, _parks, _ctxRoads, _net, _labelList, _marks) =
      (l.M, l.CtxBounds, l.Origin, l.Fade, l.Water, l.Parks, l.CtxRoads, l.Net, l.Labels, l.Marks);
    _labelSizes = null; _k0 = 0; _homed = true; Relayout();
  }

  internal static (Vector2[], int[]) Tris(double[][][] rings, Func<double, double, Vector2> m) {
    var pts = new List<Vector2>(); var idx = new List<int>();
    foreach (var r in rings) {
      var p = r.Select(x => m(x[0], x[1])).ToArray();
      if (p.Length > 3 && p[0] == p[^1]) p = p[..^1]; // closed ring: the triangulator wants each corner once
      var t = Geometry2D.TriangulatePolygon(p);
      if (t.Length == 0) continue; // ponytail: a ring that doesn't triangulate (self-crossing after simplifying) is left out
      idx.AddRange(t.Select(i => i + pts.Count)); pts.AddRange(p);
    }
    return ([.. pts], [.. idx]);
  }

  /// <summary>Highlights route <paramref name="i"/>; <paramref name="fit"/>: the view eases to it over FitS.</summary>
  public void Select(int i, bool fit) {
    _sel = i; _routes.QueueRedraw(); _labels.QueueRedraw();
    if (fit && _m is not null && Size.X > 10) { _homed = false; FlyTo(Clamp(MapView.Fit(_m.RouteBounds(i), Size.X, Size.Y, RouteMarginPx))); }
  }

  /// <summary>The whole network ("All routes", a double tap), eased or at once.</summary>
  public void ShowAll(bool ease = true) {
    _homed = true;
    if (Size.X <= 10) return;
    if (ease) FlyTo(_home); else { StopFly(); Jump(_home); }
  }

  /// <summary>Forgets fingers and presses: one lifted while the picker was hidden would otherwise leave taps and drags dead.</summary>
  public void ResetInput() { _touch.Clear(); _pinch = false; _press = null; _dragged = false; _tapPrev = -1; }

  /// <summary>The list's hover: brightens that route (-1: none), without raising Hovered.</summary>
  public void SetHover(int i) { if (i != _hover) { _hover = i; _routes.QueueRedraw(); } }

  public override void _Notification(int what) {
    if (what == NotificationResized) Relayout();
    if (what == NotificationMouseExit && _hover >= 0) { SetHover(-1); Hovered?.Invoke(-1); }
    if (what == NotificationVisibilityChanged) ResetInput();
  }

  void Relayout() {
    if (_m is null || Size.X <= 10 || Size.Y <= 10) return;
    _home = MapView.Fit(_m.Network, Size.X, Size.Y, MarginPx);
    var g = MarginPx / _home.PxPerM; var net = _m.Network;
    _clamp = new MapBounds(net.E0 - g, net.N0 - g, net.E1 + g, net.N1 + g); // room for a route's markers at the network's edge
    if (_ctxBounds is { } c) _clamp = _clamp.Union(c);
    Jump(_homed ? _home : Clamp(_view with { W = Size.X, H = Size.Y }));
  }

  /// <summary>Within the zoom limits, and kept over the map: each way the view is smaller than the map it stays inside it, else centred.</summary>
  MapView Clamp(MapView v) {
    var k = Math.Clamp(v.PxPerM, _home.PxPerM, _home.PxPerM * ZoomLimit);
    static double C(double c, double lo, double hi, double half) => hi - lo > 2 * half ? Math.Clamp(c, lo + half, hi - half) : (lo + hi) / 2;
    return v with { PxPerM = k, CenterE = C(v.CenterE, _clamp.E0, _clamp.E1, v.W / 2 / k), CenterN = C(v.CenterN, _clamp.N0, _clamp.N1, v.H / 2 / k) };
  }

  void SetView(MapView v) {
    _view = v;
    var s = _view.PxPerM / _k0;
    if (!(s >= 1 / Redraw && s <= Redraw)) { _k0 = _view.PxPerM; s = 1; _base.QueueRedraw(); }
    var (x, y) = _view.ToScreen(_origin.E, _origin.N);
    _base.Position = new Vector2((float)x, (float)y); _base.Scale = new Vector2((float)s, (float)s);
    _routes.QueueRedraw(); _labels.QueueRedraw(); ViewChanged();
  }

  /// <summary>The view moved or scaled: a subclass's screen-space layer redraws.</summary>
  protected virtual void ViewChanged() { }

  /// <summary>The view at once, the context redrawn at its scale.</summary>
  void Jump(MapView v) { SetView(v); Settle(); }

  /// <summary>At rest: the context redrawn at the view's own scale when it was left stretched (up to ±18%).</summary>
  void Settle() { _settleIn = -1; if (_view.PxPerM != _k0) { _k0 = 0; SetView(_view); } }

  /// <summary>Eases the view in by <paramref name="factor"/> about the screen point <paramref name="at"/>, which moves to the centre.</summary>
  protected void FlyZoom(double factor, Vector2 at) {
    if (_m is null || Size.X <= 10) return;
    var (e, n) = _view.ToMap(at.X, at.Y); _homed = false;
    FlyTo(Clamp(_view with { CenterE = e, CenterN = n, PxPerM = _view.PxPerM * factor }));
  }

  /// <summary>Eases the view's centre to (e, n), the scale kept.</summary>
  protected void FlyToPoint(double e, double n) { if (_m is null || Size.X <= 10) return; _homed = false; FlyTo(Clamp(_view with { CenterE = e, CenterN = n })); }

  void FlyTo(MapView to) { _from = _view; _to = to; _animT = 0; SetProcess(true); }
  void StopFly() { _animT = -1; SetProcess(_settleIn > 0); }

  public override void _Process(double delta) {
    if (_animT >= 0) {
      _animT = Math.Min(1, _animT + delta / FitS);
      SetView(MapView.Lerp(_from, _to, _animT * _animT * (3 - 2 * _animT))); // smoothstep
      if (_animT >= 1) { _animT = -1; Settle(); }
    }
    if (_settleIn > 0 && (_settleIn -= delta) <= 0) Settle(); // a zoom gesture (wheel notches, a pinch) has paused
    SetProcess(_animT >= 0 || _settleIn > 0);
  }

  // ---------- input ----------
  void Zoom(double factor, Vector2 at) {
    StopFly(); _homed = false;
    SetView(Clamp(_view.ZoomAt(factor, at.X, at.Y, _home.PxPerM, _home.PxPerM * ZoomLimit)));
    _settleIn = 0.15; SetProcess(true);
  }

  void Pan(Vector2 by) { StopFly(); _homed = false; SetView(Clamp(_view with { CenterE = _view.CenterE - by.X / _view.PxPerM, CenterN = _view.CenterN + by.Y / _view.PxPerM })); }

  // A tap on a road several routes share moves on to the next of them; a hover stays on the line drawn on top there (cycle false).
  int RouteAt(Vector2 p, double px, bool cycle = true) {
    if (_m is null) return -1;
    var (e, n) = _view.ToMap(p.X, p.Y);
    return _m.HitTest(e, n, px / _view.PxPerM, _sel, cycle);
  }

  void HoverAt(Vector2 p) { // the route drawn on top under the pointer
    if (_draft is not null) return;
    var h = RouteAt(p, HoverPx, cycle: false);
    if (h == _hover) return;
    SetHover(h); Hovered?.Invoke(h);
    MouseDefaultCursorShape = h >= 0 ? CursorShape.PointingHand : CursorShape.Arrow;
  }

  public override void _GuiInput(InputEvent ev) {
    switch (ev) {
      case InputEventMouseButton { ButtonIndex: MouseButton.WheelUp or MouseButton.WheelDown, Pressed: true } w:
        var f = Math.Pow(1.2, w.Factor > 0 ? w.Factor : 1);
        Zoom(w.ButtonIndex == MouseButton.WheelUp ? f : 1 / f, w.Position); AcceptEvent(); break;
      case InputEventMouseButton { ButtonIndex: MouseButton.Left } b:
        if (b.Pressed && b.DoubleClick && _draft is null) { // only resets the view: a route its first tap picked (on a shared road, the next one) is put back
          _press = null;
          if (_tapPrev >= 0 && Time.GetTicksMsec() - _tapMs < Platform.DoubleClickMs) Picked?.Invoke(_tapPrev); // the Windows setting, as the OS's double click
          _tapPrev = -1; ShowAll();
        } else if (b.Pressed) { _press = b.Position; _dragged = false; }
        else {
          if (_press is not null && !_dragged && !_pinch && _draft is not null && _m is not null) {
            var hit = _m.Routes[0].Graph.Nodes.Values.MinBy(n => S(n.E, n.N).DistanceSquaredTo(b.Position));
            if (hit is not null && S(hit.E, hit.N).DistanceTo(b.Position) <= TapPx) NodePicked?.Invoke(hit.Id);
          }
          else if (_press is not null && !_dragged && !_pinch && RouteAt(b.Position, TapPx) is var i and >= 0) {
            if (i != _sel) { _tapPrev = _sel; _tapMs = Time.GetTicksMsec(); }
            Picked?.Invoke(i);
          }
          _press = null;
        }
        // A pick (or a double tap putting one back) changes the line on top: no stale white route under the pointer. Touch has no
        // pointer: its emulated release (a pan or pinch ending on another route) must not light that route.
        if (b.Device != InputEvent.DeviceIdEmulation) HoverAt(b.Position);
        AcceptEvent(); break;
      case InputEventMouseMotion mm:
        if (_press is { } p && mm.ButtonMask.HasFlag(MouseButtonMask.Left)) {
          _dragged |= (mm.Position - p).Length() > 8;
          if (_dragged && !_pinch) Pan(mm.Relative);
        } else HoverAt(mm.Position);
        break;
      case InputEventMagnifyGesture g: Zoom(g.Factor, g.Position); AcceptEvent(); break;
      case InputEventPanGesture pg: Pan(-pg.Delta * 8); AcceptEvent(); break;
    }
  }

  // Pinch: two fingers (the GUI sees only the first, as an emulated mouse). Each move zooms by the change in their spread about their
  // middle and pans with the middle; the emulated drag and tap are ignored until every finger has lifted.
  public override void _Input(InputEvent ev) {
    if (!IsVisibleInTree()) return;
    switch (ev) {
      case InputEventScreenTouch t when t.Pressed:
        if (GetGlobalRect().HasPoint(t.Position)) _touch[t.Index] = t.Position - GlobalPosition;
        _pinch |= _touch.Count >= 2; break;
      case InputEventScreenTouch t:
        _touch.Remove(t.Index); if (_touch.Count == 0) _pinch = false; break;
      case InputEventScreenDrag d when _touch.ContainsKey(d.Index) && _touch.Count >= 2:
        var other = _touch.First(kv => kv.Key != d.Index).Value;
        var (was, now) = (_touch[d.Index], d.Position - GlobalPosition);
        _touch[d.Index] = now;
        if ((was - other).Length() > 1) Zoom((now - other).Length() / (was - other).Length(), (now + other) / 2);
        Pan((now - was) / 2);
        GetViewport().SetInputAsHandled(); break;
    }
  }

  /// <summary>Dev (--route-map-input): a viewport point halfway along route <paramref name="route"/>'s first road, and the map's state.</summary>
  internal Vector2 DevPoint(int route) { var p = _m!.Roads[_m.RouteRoads[route][0]]; var q = p[p.Length / 2]; return GetGlobalTransformWithCanvas() * S(q.E, q.N); }
  internal string DevState() => $"selected={_sel} hover={_hover} zoom={_view.PxPerM / _home.PxPerM:0.00}x centre=({_view.CenterE:0}, {_view.CenterN:0}) layer scale={_base.Scale.X:0.00} touches={_touch.Count} double tap={Platform.DoubleClickMs} ms";

  // ---------- drawing ----------
  public override void _Draw() => DrawRect(new Rect2(Vector2.Zero, Size), Land);

  static Vector2[] Scaled(Vector2[] m, double k) { var r = new Vector2[m.Length]; for (var i = 0; i < m.Length; i++) r[i] = m[i] * (float)k; return r; }

  void DrawBase(CanvasItem c) {
    if (_m is null) return;
    var sw = Stopwatch.StartNew();
    foreach (var (fill, col) in new[] { (_parks, ParkC), (_water, WaterC) }) // a lake in a park shows; its islands are holes (overview.py)
      if (fill.Idx.Length > 0) RenderingServer.CanvasItemAddTriangleArray(c.GetCanvasItem(), fill.Idx, Scaled(fill.Pts, _k0), [col]);
    foreach (var (pairs, w) in _ctxRoads) if (pairs.Length > 0) c.DrawMultiline(Scaled(pairs, _k0), CtxRoad, w, true);
    var clear = new Color(Land, 0);
    foreach (var q in _fade) c.DrawPolygon(Scaled(q, _k0), [Land, Land, clear, clear]);
    foreach (var r in _net) c.DrawPolyline(Scaled(r, _k0), NetRoad, 3, true);
    CacheDrawMs = sw.Elapsed.TotalMilliseconds;
  }

  // Screen space, every view: each name where it is wholly on the map and clear of the selected route, its flag and U-turns, and
  // the names placed before it (most important first).
  void DrawLabels(CanvasItem c) {
    if (_m is null || !ContextLabels) return;
    var font = GetThemeDefaultFont();
    _labelSizes ??= [.. _labelList.Select(l => font.GetStringSize(l.Text, HorizontalAlignment.Left, -1, l.Size) + new Vector2(6, 2))];
    var want = _labelList.Select((l, i) => {
      var sz = _labelSizes[i];
      var p = S(l.E, l.N) + l.Side * (Math.Abs(l.Side.X) * sz.X / 2 + Math.Abs(l.Side.Y) * sz.Y / 2 + 4); // a road's name: beside it
      return ((double)p.X, (double)p.Y, (double)sz.X, (double)sz.Y);
    }).ToArray();
    var blocked = new List<ScreenBox>(); var lines = new List<(double, double)[]>();
    if (_sel >= 0) {
      var (_, uturns, start) = _marks[_sel];
      if (!_m.Routes[_sel].Plan.Loop) {
        var finish = _m.Routes[_sel].Sample(_m.Routes[_sel].LengthM);
        start = (finish.E, finish.N);
      }
      var b = S(start.E, start.N); blocked.Add(new ScreenBox(b.X - 7, b.Y - 33, b.X + 24, b.Y + 7)); // the flag on its pole
      foreach (var (e, n) in uturns) { var u = S(e, n); blocked.Add(new ScreenBox(u.X - 13, u.Y - 13, u.X + 13, u.Y + 13)); }
      lines.AddRange(_m.RouteRoads[_sel].Select(id => _m.Roads[id].Select(p => _view.ToScreen(p.E, p.N)).ToArray()));
    }
    var at = LabelLayout.Place(want, Size.X, Size.Y, blocked, lines, 6);
    for (var i = 0; i < at.Length; i++) {
      if (at[i] is not { } q) continue;
      var (text, _, _, size, col, _) = _labelList[i];
      var p = new Vector2((float)(q.X - want[i].Item3 / 2 + 3), (float)q.Y + size * 0.35f);
      c.DrawStringOutline(font, p, text, HorizontalAlignment.Left, -1, size, 4, Navy);
      c.DrawString(font, p, text, HorizontalAlignment.Left, -1, size, col);
    }
  }

  protected Vector2 S(double e, double n) { var (x, y) = _view.ToScreen(e, n); return new Vector2((float)x, (float)y); }
  Vector2[] Line(string road) => [.. _m!.Roads[road].Select(p => S(p.E, p.N))];

  void DrawRoutes(CanvasItem c) {
    if (_m is not { } m) return;
    if (_draft is { } draft) {
      var nodes = m.Routes[0].Graph.Nodes;
      var next = draft.Choices;
      var cyan = new Color("58d8ef");
      foreach (var (e, _) in next) c.DrawPolyline(Line(e.Id), cyan, 5, true);
      foreach (var id in draft.Steps.Select(s => s.Edge).Distinct()) c.DrawPolyline(Line(id), Ui.Orange, 6, true);
      foreach (var n in nodes.Values) {
        var p = S(n.E, n.N);
        if (!new Rect2(Vector2.Zero, Size).HasPoint(p)) continue;
        var active = n.Id == draft.Start || n.Id == draft.End;
        var possible = next.Any(x => (x.Dir == 1 ? x.Edge.To : x.Edge.From) == n.Id);
        var r = active ? 9 : possible ? 6 : ZoomLevel > 4 ? 4 : 2.5f;
        c.DrawCircle(p, r + 2, Navy);
        c.DrawCircle(p, r, active ? n.Id == draft.Start ? new Color("3ce195") : Ui.Orange : possible ? cyan : Colors.White);
      }
      return;
    }
    var sel = _sel >= 0 ? m.RouteRoads[_sel] : [];
    var hov = _hover >= 0 && _hover != _sel ? m.RouteRoads[_hover] : [];
    foreach (var id in (ContextLabels ? m.RouteRoads.SelectMany(r => r).Distinct() : m.Roads.Keys).Except(sel).Except(hov)) c.DrawPolyline(Line(id), RouteInk, RouteWidth, true);
    foreach (var id in hov.Except(sel)) c.DrawPolyline(Line(id), Colors.White, 6, true);
    if (_sel < 0) return;
    var lines = sel.Select(Line).ToArray();
    foreach (var l in lines) c.DrawPolyline(l, Outline, 11, true); // all the outline first: it never cuts across the orange at a join
    foreach (var l in lines) c.DrawPolyline(l, _hover == _sel ? new Color("ffa357") : Ui.Orange, 7, true);

    var (chev, uturns, start) = _marks[_sel];
    foreach (var (e, n, h, both) in chev) {
      var d = new Vector2((float)Math.Sin(h), (float)-Math.Cos(h)); var left = new Vector2(d.Y, -d.X);
      var p = S(e, n) + (both ? left * 12 : Vector2.Zero); // a road ridden both ways: each way's marks beside the line on its own (left) side
      Vector2[] v = [p - d * 4.5f + left * 6, p + d * 4.5f, p - d * 4.5f - left * 6];
      c.DrawPolyline(v, Navy, 5, true); c.DrawPolyline(v, Colors.White, 2.5f, true); // white on a dark edge: clear on the orange and off it
    }
    var font = GetThemeDefaultFont();
    foreach (var (e, n) in uturns) {
      var p = S(e, n);
      c.DrawCircle(p, 11, Colors.White); c.DrawArc(p, 11, 0, Mathf.Tau, 32, Ui.Orange, 2.5f, true);
      var sz = font.GetStringSize("U", HorizontalAlignment.Left, -1, 14);
      c.DrawString(font, p + new Vector2(-sz.X / 2, 5), "U", HorizontalAlignment.Left, -1, 14, Navy);
    }
    // Start/finish: a chequered flag on a pole.
    if (!m.Routes[_sel].Plan.Loop) {
      var p = S(start.E, start.N);
      c.DrawCircle(p, 9, Navy); c.DrawCircle(p, 7, new Color("3ce195"));
      var finish = m.Routes[_sel].Sample(m.Routes[_sel].LengthM);
      start = (finish.E, finish.N);
    }
    var b = S(start.E, start.N); var top = b + new Vector2(0, -30);
    c.DrawLine(b, top, Navy, 4); c.DrawLine(b, top, Colors.White, 2);
    for (var i = 0; i < 4; i++) for (var j = 0; j < 3; j++)
      c.DrawRect(new Rect2(top + new Vector2(1 + i * 5, j * 5), new Vector2(5, 5)), (i + j) % 2 == 0 ? Colors.White : Navy);
    c.DrawRect(new Rect2(top + new Vector2(1, 0), new Vector2(20, 15)), Navy, false, 1.5f);
    c.DrawCircle(b, 6, Navy); c.DrawCircle(b, 4, Colors.White);
  }
}
