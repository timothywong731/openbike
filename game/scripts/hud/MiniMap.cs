using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Route top-down (north up), fitted to the control, with a position dot.</summary>
public partial class MiniMap : Control {
  Vector2[] _pts = [], _screen = [];  // metres (y = -N); projected, rebuilt on Init/Resized only
  Vector2 _min, _max, _me, _dot; float _k; Vector2 _off;

  public MiniMap() { MouseFilter = MouseFilterEnum.Ignore; }

  public void Init(RouteTrack t) {
    var l = new List<Vector2>();
    for (double d = 0; d < t.LengthM; d += 15) { var s = t.Sample(d); l.Add(new Vector2((float)s.E, (float)-s.N)); }
    l.Add(l[0]);
    _pts = l.ToArray();
    _min = new Vector2(_pts.Min(p => p.X), _pts.Min(p => p.Y)); _max = new Vector2(_pts.Max(p => p.X), _pts.Max(p => p.Y));
    Rebuild();
  }

  public override void _Notification(int what) { if (what == NotificationResized) Rebuild(); }

  void Rebuild() {
    if (_pts.Length < 2) return;
    const float pad = 12;
    var span = _max - _min; var avail = Size - new Vector2(pad * 2, pad * 2);
    _k = Math.Min(avail.X / Math.Max(span.X, 1), avail.Y / Math.Max(span.Y, 1)); _off = (Size - span * _k) / 2;
    _screen = new Vector2[_pts.Length];
    for (var i = 0; i < _pts.Length; i++) _screen[i] = P(_pts[i]);
    _dot = P(_me); QueueRedraw();
  }

  Vector2 P(Vector2 v) => (v - _min) * _k + _off;

  public void SetPosition(double e, double n) {
    _me = new Vector2((float)e, (float)-n);
    var d = P(_me);
    if ((d - _dot).LengthSquared() < 1) return; // redraw only when the dot moved a pixel
    _dot = d; QueueRedraw();
  }

  public override void _Draw() {
    if (_screen.Length < 2) return;
    DrawPolyline(_screen, new Color("ff8a2a"), 3.5f, true);
    DrawCircle(_dot, 8, new Color("ff8a2a")); DrawCircle(_dot, 5, Colors.White);
  }
}
