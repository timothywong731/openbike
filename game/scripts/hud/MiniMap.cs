using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Top-down, north up, with a position dot. A single-loop world: the route fitted to the control. A road network
/// (InitNetwork): 2 km around the rider, the network's roads in grey and the route's in orange.</summary>
public partial class MiniMap : Control {
  const float NetSpanM = 2000;
  static readonly Color Orange = new("ff8a2a"), Grey = new(0.72f, 0.76f, 0.82f, 0.75f);
  Vector2[] _pts = [], _screen = [];  // metres (y = -N); projected, rebuilt on Init/Resized only
  Vector2 _min, _max, _me, _dot; float _k; Vector2 _off;
  (Vector2[] M, Vector2[] S, bool Route)[] _net = []; // network: each road in metres (every ~10 m, y = -N) and its projection

  public MiniMap() { MouseFilter = MouseFilterEnum.Ignore; }

  public void Init(RouteTrack t) {
    var l = new List<Vector2>();
    for (double d = 0; d < t.LengthM; d += 15) { var s = t.Sample(d); l.Add(new Vector2((float)s.E, (float)-s.N)); }
    l.Add(l[0]);
    _pts = l.ToArray();
    _min = new Vector2(_pts.Min(p => p.X), _pts.Min(p => p.Y)); _max = new Vector2(_pts.Max(p => p.X), _pts.Max(p => p.Y));
    Rebuild();
  }

  /// <summary>Network view: the graph's roads around the rider, the route's drawn on top.</summary>
  public void InitNetwork(RoadGraph g, RoutePlan route) {
    var on = route.Segments.Select(s => s.Edge).ToHashSet();
    _net = [.. g.Edges.Values.OrderBy(e => on.Contains(e.Id)).Select(e => {
      var m = e.Points.Where((p, i) => i == 0 || i == e.Points.Count - 1 || (int)(p.RoadOffsetM / 10) != (int)(e.Points[i - 1].RoadOffsetM / 10))
        .Select(p => new Vector2((float)p.E, (float)-p.N)).ToArray();
      return (m, new Vector2[m.Length], on.Contains(e.Id));
    })];
    ClipContents = true; _pts = []; _screen = [];
    Rebuild();
  }

  public override void _Notification(int what) { if (what == NotificationResized) Rebuild(); }

  void Rebuild() {
    if (_net.Length > 0) { _k = Size.X / NetSpanM; _dot = Size / 2; Project(); QueueRedraw(); return; }
    if (_pts.Length < 2) return;
    const float pad = 12;
    var span = _max - _min; var avail = Size - new Vector2(pad * 2, pad * 2);
    _k = Math.Min(avail.X / Math.Max(span.X, 1), avail.Y / Math.Max(span.Y, 1)); _off = (Size - span * _k) / 2;
    _screen = new Vector2[_pts.Length];
    for (var i = 0; i < _pts.Length; i++) _screen[i] = P(_pts[i]);
    _dot = P(_me); QueueRedraw();
  }

  Vector2 P(Vector2 v) => (v - _min) * _k + _off;

  // Network: the rider at the centre.
  void Project() { foreach (var (m, s, _) in _net) for (var i = 0; i < m.Length; i++) s[i] = (m[i] - _me) * _k + Size / 2; }

  public void SetPosition(double e, double n) {
    var me = new Vector2((float)e, (float)-n);
    if (_net.Length > 0) {
      if ((me - _me).Length() * _k < 1) return; // redraw only when the map moved a pixel
      _me = me; Project(); QueueRedraw(); return;
    }
    _me = me;
    var d = P(_me);
    if ((d - _dot).LengthSquared() < 1) return; // redraw only when the dot moved a pixel
    _dot = d; QueueRedraw();
  }

  public override void _Draw() {
    foreach (var (_, s, route) in _net) if (s.Length > 1) DrawPolyline(s, route ? Orange : Grey, route ? 3.5f : 2f, true);
    if (_net.Length == 0 && _screen.Length < 2) return;
    if (_screen.Length > 1) DrawPolyline(_screen, Orange, 3.5f, true);
    DrawCircle(_dot, 8, Orange); DrawCircle(_dot, 5, Colors.White);
  }
}
