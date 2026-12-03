using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Whole-lap altitude profile, filled, with a marker at the lap fraction.</summary>
public partial class ElevationStrip : Control {
  static readonly Color Orange = new("ff8a2a");
  Vector2[] _pts = [];   // x = lap fraction 0..1, y = 0..1 (1 = highest)
  float _frac;

  public void Init(RouteTrack t) {
    var p = t.Profile(Math.Max(5, t.LengthM / 300));
    double lo = p.Min(x => x.H), hi = p.Max(x => x.H), span = Math.Max(hi - lo, 10); // flat laps stay flat
    _pts = p.Select(x => new Vector2((float)(x.DistanceM / t.LengthM), (float)((x.H - lo) / span))).ToArray();
    QueueRedraw();
  }

  public void SetFraction(double f) { _frac = (float)f; QueueRedraw(); }

  Vector2 P(Vector2 v) => new(v.X * Size.X, Size.Y - 8 - v.Y * (Size.Y - 18));

  public override void _Draw() {
    if (_pts.Length < 2) return;
    var line = _pts.Select(P).ToList();
    line.Add(new Vector2(Size.X, line[^1].Y)); // run the last point to the right edge
    var poly = new List<Vector2>(line) { new(Size.X, Size.Y), new(0, Size.Y) };
    DrawColoredPolygon(poly.ToArray(), new Color(1, 0.541f, 0.165f, 0.35f));
    DrawPolyline(line.ToArray(), Orange, 2.5f, true);
    var i = Math.Clamp((int)(_frac * (_pts.Length - 1)), 0, _pts.Length - 1);
    var m = P(new Vector2(_frac, _pts[i].Y));
    DrawLine(new Vector2(m.X, 0), new Vector2(m.X, Size.Y), Colors.White, 2);
    DrawCircle(m, 6, Colors.White);
  }
}
