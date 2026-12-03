using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Route top-down (north up), fitted to the control, with a position dot.</summary>
public partial class MiniMap : Control {
  Vector2[] _pts = [];  // metres, y = -N
  Vector2 _min, _max, _me;

  public void Init(RouteTrack t) {
    var l = new List<Vector2>();
    for (double d = 0; d < t.LengthM; d += 15) { var s = t.Sample(d); l.Add(new Vector2((float)s.E, (float)-s.N)); }
    l.Add(l[0]);
    _pts = l.ToArray();
    _min = new Vector2(_pts.Min(p => p.X), _pts.Min(p => p.Y)); _max = new Vector2(_pts.Max(p => p.X), _pts.Max(p => p.Y));
    QueueRedraw();
  }

  public void SetPosition(double e, double n) { _me = new Vector2((float)e, (float)-n); QueueRedraw(); }

  Vector2 P(Vector2 v) {
    const float pad = 12;
    var span = _max - _min; var avail = Size - new Vector2(pad * 2, pad * 2);
    var k = Math.Min(avail.X / Math.Max(span.X, 1), avail.Y / Math.Max(span.Y, 1));
    return (v - _min) * k + (Size - span * k) / 2;
  }

  public override void _Draw() {
    if (_pts.Length < 2) return;
    DrawPolyline(_pts.Select(P).ToArray(), new Color("ff8a2a"), 3.5f, true);
    var m = P(_me);
    DrawCircle(m, 8, new Color("ff8a2a")); DrawCircle(m, 5, Colors.White);
  }
}
