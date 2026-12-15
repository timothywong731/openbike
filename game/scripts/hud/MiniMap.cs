using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>North-up ride map. Translate the cached street drawing as the rider moves.
/// Only the small set of visible names needs laying out against the HUD again.</summary>
public partial class MiniMap : Control {
  const float SpanM = 2600;
  static readonly Color Ink = new("0b1626");
  readonly Node2D _paper = new(), _overlay = new();
  RouteMapModel? _model;
  MapOverview _context = MapOverview.Empty;
  MapView _view;
  bool _follow, _roam;
  Vector2 _dot, _start;
  MapLabel[] _names = [];
  Vector2[][] _orange = [];
  IReadOnlyList<(double E, double N, double HeadingRad, bool BothWays)> _arrows = [];
  // The paper holds a window round where it was drawn, not the whole map: Godot's canvas renders every command of a drawn item each
  // frame, clipped or not, and all of London's context and network came to ~890 draw calls and ~9 ms of render CPU a frame. Following
  // the rider, it is drawn again once the rider is RedrawM (either axis) from there; the window reaches past the view by that much.
  const double RedrawM = 1200;
  MapBounds _window; (double E, double N) _drawnAt; MapOverview _near = MapOverview.Empty;
  Dictionary<string, MapBounds> _roadBox = [];

  // Additional neighbourhood centres between the overview's parks and named landmarks.
  static readonly MapLabel[] Districts = [
    new("Kensington", 525420, 179860, "place"), new("Hammersmith", 523253, 178634, "place"),
    new("Barnes", 521818, 176370, "place"), new("Kew", 519050, 177360, "place"),
    new("Gunnersbury", 519690, 178070, "place"), new("Richmond", 517880, 174900, "place"),
    new("Chiswick", 520960, 178450, "place"), new("Victoria", 529036, 179181, "place"),
    new("Westminster", 530008, 179567, "place"), new("Bank", 532732, 181148, "place"),
    new("Holborn", 530600, 181530, "place"), new("St Paul’s", 532055, 181142, "landmark"),
    new("Tower Bridge", 533670, 180265, "landmark"), new("Canary Wharf", 537550, 180304, "place"),
    new("London Eye", 530604, 179943, "landmark"), new("Chelsea", 527257, 178108, "place"),
    new("Waterloo", 531100, 179900, "place"), new("Putney", 524050, 175250, "place"),
    new("Limehouse", 536000, 181070, "place"), new("Battersea", 527102, 176490, "place"),
  ];

  public MiniMap() {
    ClipContents = true;
    MouseFilter = MouseFilterEnum.Ignore;
    _paper.Draw += DrawStreets;
    _overlay.Draw += DrawOverlay;
    AddChild(_paper);
    AddChild(_overlay); // the HUD adds the gradient chip above both layers
  }

  public void Init(RouteTrack track, bool follow, MapOverview context) {
    _model = new RouteMapModel([track], 12);
    _roadBox = _model.Roads.ToDictionary(r => r.Key, r => MapBounds.Of(r.Value));
    _context = context;
    _follow = follow;
    var s = track.Sample(0);
    _start = new Vector2((float)s.E, (float)s.N);
    _arrows = RouteMapModel.Chevrons(track, 540);
    var streets = track.Graph.Edges.Values.Where(e => e.LengthM >= 300 && e.RoadName.Length != 0)
      .OrderByDescending(e => e.LengthM).Select(e => {
        var p = e.Points[e.Points.Count / 2];
        return new MapLabel(e.RoadName, p.E, p.N, "street");
      });
    _names = Names(context, streets);
    Rebuild(s.E, s.N);
  }

  static MapLabel[] Names(MapOverview context, IEnumerable<MapLabel> streets) => [.. context.Labels.Select(l => l.Text switch {
      "The Regent's Park" => l with { Text = "Regent’s Park" },
      "Royal Botanic Gardens, Kew" => l with { Text = "Kew Gardens" },
      _ => l
    }).Concat(Districts).Concat(streets).DistinctBy(l => l.Text, StringComparer.OrdinalIgnoreCase)];

  /// <summary>Roam (no route): the network context around the rider, no route line or start flag.</summary>
  public void InitRoam(MapOverview context, double e, double n) {
    (_context, _follow, _roam) = (context, true, true);
    _names = Names(context, []);
    Rebuild(e, n);
  }

  public override void _Notification(int what) {
    if (what == NotificationResized && (_model is not null || _roam)) {
      var p = _view.ToMap(_dot.X, _dot.Y);
      Rebuild(p.E, p.N);
    }
  }

  void Rebuild(double e, double n) {
    if (_model is null && !_roam) return;
    _view = new MapView(e, n, 1, Size.X, Size.Y);
    _dot = Size/2;
    if (Size.X < 32 || Size.Y < 32) return;
    _view = _follow ? _view with { PxPerM = Size.X/SpanM } : MapView.Fit(_model!.RouteBounds(0), Size.X, Size.Y, 14);
    // Leave a little more room north of the rider for the flag and gradient chip.
    if (_follow) _view = Follow(e, n);
    _dot = Project(e, n);
    var pad = (_follow ? RedrawM : 0) + 16 / _view.PxPerM; // a following map's whole travel before the next redraw; a line's width
    var (e0, n1) = _view.ToMap(0, 0); var (e1, n0) = _view.ToMap(Size.X, Size.Y);
    _window = new MapBounds(e0 - pad, n0 - pad, e1 + pad, n1 + pad);
    _near = _context.Within(_window); _drawnAt = (e, n);
    _paper.Position = Vector2.Zero;
    _paper.QueueRedraw();
    _overlay.QueueRedraw();
  }

  MapView Follow(double e, double n) => _view with { CenterE = e, CenterN = n + Size.Y*.09/_view.PxPerM };

  Vector2 Project(double e, double n) {
    var (x,y) = _view.ToScreen(e, n);
    return new Vector2((float)x, (float)y);
  }

  public void SetPosition(double e, double n) {
    if ((_model is null && !_roam) || Size.X < 32 || Size.Y < 32) return;
    var p = Project(e, n);
    if (_dot.DistanceSquaredTo(p) < 1) return;
    if (_follow) {
      if (Math.Abs(e - _drawnAt.E) > RedrawM || Math.Abs(n - _drawnAt.N) > RedrawM) { Rebuild(e, n); return; }
      _view = Follow(e, n);
      _paper.Position += _dot - p;
    } else _dot = p;
    _overlay.QueueRedraw();
  }

  // Roam: the path ridden so far (a point every TrailStepM) and the committed road ahead to the next junction.
  const double TrailStepM = 8;
  readonly List<(double E, double N)> _trail = [];
  IReadOnlyList<TrackSample> _ahead = [];

  public void SetAhead(IReadOnlyList<TrackSample> ahead) {
    if (!_roam) return;
    _ahead = ahead;
    if (ahead.Count > 0) {
      var (e, n) = (ahead[0].E, ahead[0].N);
      if (_trail.Count == 0 || Math.Abs(e - _trail[^1].E) + Math.Abs(n - _trail[^1].N) > TrailStepM) _trail.Add((e, n));
    }
    _overlay.QueueRedraw();
  }

  void DrawRoamPaths() {
    var frame = new Rect2(Vector2.Zero, Size).Grow(40);
    // ponytail: projects the whole trail each redraw; O(points), ~4k on a 30 km ride. Window it if long rides show up in profiles.
    var trail = _trail.Select(p => Project(p.E, p.N)).ToList();
    trail.Add(_dot);
    if (trail.Count >= 2 && trail.Any(frame.HasPoint)) {
      _overlay.DrawPolyline([.. trail], Ink, 4.6f, true);
      _overlay.DrawPolyline([.. trail], new Color("8fc3ff"), 2.6f, true);
    }
    if (_ahead.Count >= 2) {
      Vector2[] ahead = [.. _ahead.Select(p => Project(p.E, p.N))];
      _overlay.DrawPolyline(ahead, RouteMap.Outline, 5.7f, true);
      _overlay.DrawPolyline(ahead, Ui.Orange, 3.8f, true);
    }
  }

  public override void _Draw() => DrawRect(new Rect2(Vector2.Zero, Size), RouteMap.Land);

  void DrawStreets() {
    if ((_model is null && !_roam) || Size.X < 32 || Size.Y < 32) return;
    // Keep the drawing relative to a fixed origin until the next resize.
    _paper.Position = Vector2.Zero;
    foreach (var (rings, color) in new[] { (_near.Parks, RouteMap.ParkC), (_near.Water, RouteMap.WaterC) }) {
      var (points, indices) = RouteMap.Tris(rings, Project);
      if (indices.Length > 0)
        RenderingServer.CanvasItemAddTriangleArray(_paper.GetCanvasItem(), indices, points, [color]);
    }
    var roads = new List<Vector2>();
    foreach (var road in _near.Roads) {
      var prev = Project(road.Pts[0][0], road.Pts[0][1]);
      for (var j = 1; j < road.Pts.Length; j++) {
        var next = Project(road.Pts[j][0], road.Pts[j][1]);
        roads.Add(prev); roads.Add(next); prev = next;
      }
    }
    if (roads.Count > 0) _paper.DrawMultiline([.. roads], RouteMap.CtxRoad, 1.1f, true);
    if (_model is null) return;
    Vector2[] Line(string id) => [.. _model.Roads[id].Select(q => Project(q.E, q.N))];
    bool Near(string id) => _roadBox[id].Overlaps(_window);
    foreach (var id in _model.Roads.Keys.Except(_model.RouteRoads[0]).Where(Near))
      _paper.DrawPolyline(Line(id), new Color("c1d0e3"), 2.1f, true);
    _orange = [.. _model.RouteRoads[0].Select(Line)]; // all of it: the names keep clear of the route (DrawOverlay)
    var shown = _orange.Where((_, i) => Near(_model.RouteRoads[0][i])).ToList();
    foreach (var line in shown) _paper.DrawPolyline(line, RouteMap.Outline, 5.7f, true);
    foreach (var line in shown) _paper.DrawPolyline(line, Ui.Orange, 3.8f, true);
    foreach (var (e, n, h, both) in _arrows) {
      if (both) continue; // no single direction on a shared out-and-back
      var d = new Vector2((float)Math.Sin(h), (float)-Math.Cos(h));
      var l = new Vector2(d.Y, -d.X);
      var p = Project(e, n);
      Vector2[] arrow = [p - d*2.7f + l*3.4f, p + d*2.2f, p - d*2.7f - l*3.4f];
      _paper.DrawPolyline(arrow, Ink, 3.2f, true);
      _paper.DrawPolyline(arrow, Colors.White, 1.6f, true);
    }
  }

  void DrawOverlay() {
    if ((_model is null && !_roam) || Size.X < 32 || Size.Y < 32) return;
    if (_roam) DrawRoamPaths(); // under the names and the rider's dot
    var start = Project(_start.X, _start.Y);
    var top = start + new Vector2(0, -19);
    var font = GetThemeDefaultFont();
    var labels = new List<(string[] Words, int Pixels, Color Color)>();
    var want = new List<(double X, double Y, double W, double H)>();
    var frame = new Rect2(Vector2.Zero, Size);
    foreach (var name in _names) {
      var p = Project(name.E, name.N);
      if (!frame.HasPoint(p)) continue;
      var px = name.Kind is "street" or "park" ? 11 : 12;
      var color = name.Kind switch { "park" => new Color("c6f6bd"), "street" => new Color("bfccde"), _ => Colors.White };
      // A longer park name fits inside its boundary on two lines, even on the small HUD.
      int split = name.Text.LastIndexOf(' ');
      string[] words = name.Kind == "park" && name.Text.Length >= 12 && split > 0
        ? [name.Text[..split], name.Text[(split+1)..]] : [name.Text];
      var size = new Vector2(words.Max(word => font.GetStringSize(word, HorizontalAlignment.Left, -1, px).X),
        px * words.Length + 2);
      if (size.X+8 > Size.X || size.Y+2 > Size.Y) continue;
      // Pull a nearby name inside the frame, without pinning distant names to an edge.
      var half = size/2 + new Vector2(4, 1);
      var inside = p.Clamp(half, Size-half);
      if (inside.DistanceTo(p) > 30) continue;
      p = inside;
      labels.Add((words, px, color));
      want.Add((p.X, p.Y, size.X+7, size.Y+2));
    }
    ScreenBox[] blocked = [new(Size.X-97, 0, Size.X, 40), new(_dot.X-9, _dot.Y-9, _dot.X+9, _dot.Y+9),
      new(start.X-3, top.Y-2, start.X+15, start.Y+3)];
    var lines = new List<(double, double)[]>();
    var clip = frame.Grow(6);
    var offset = _paper.Position;
    foreach (var line in _orange) {
      if (!line.Any(p => clip.HasPoint(p + offset))) continue;
      lines.Add([.. line.Select(p => ((double)(p.X+offset.X), (double)(p.Y+offset.Y)))]);
    }
    var placed = LabelLayout.Place(want, Size.X, Size.Y, blocked, lines, 3, compact: true);
    for (int i = 0, drawn = 0; i < placed.Length && drawn < 4; i++) {
      if (placed[i] is not { } q) continue;
      var (words, px, color) = labels[i];
      for (int row = 0; row < words.Length; row++) {
        float width = font.GetStringSize(words[row], HorizontalAlignment.Left, -1, px).X;
        var p = new Vector2((float)q.X-width/2, (float)q.Y+px*(row+.85f-words.Length*.5f)).Round();
        _overlay.DrawStringOutline(font, p, words[row], HorizontalAlignment.Left, -1, px, 3, Ink);
        _overlay.DrawString(font, p, words[row], HorizontalAlignment.Left, -1, px, color);
      }
      drawn++;
    }
    if (!_roam) {
      _overlay.DrawLine(start, top, Ink, 3);
      _overlay.DrawLine(start, top, Colors.White);
      for (var x=0; x<4; x++) for (var y=0; y<3; y++)
        _overlay.DrawRect(new Rect2(top + new Vector2(1+x*3, y*3), new Vector2(3,3)), (x+y)%2 == 0 ? Ink : Colors.White);
      _overlay.DrawCircle(start, 3, Colors.White);
    }
    _overlay.DrawCircle(_dot, 8, Ink);
    _overlay.DrawCircle(_dot, 6.8f, Ui.Orange);
    _overlay.DrawCircle(_dot, 4.6f, Colors.White);
  }
}
