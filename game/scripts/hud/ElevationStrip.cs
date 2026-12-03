using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Whole-lap altitude profile, filled, with a marker at the lap fraction.</summary>
public partial class ElevationStrip : Control {
  static readonly Color Orange = new("ff8a2a"), Fill = new(1, 0.541f, 0.165f, 0.35f);
  Vector2[] _pts = [];   // x = lap fraction 0..1, y = 0..1 (1 = highest)
  Vector2[] _line = [], _poly = []; // screen space, rebuilt on Init/Resized only
  float _frac, _drawnX = -10;

  public ElevationStrip() { MouseFilter = MouseFilterEnum.Ignore; }

  public void Init(RouteTrack t) {
    var p = t.Profile(Math.Max(5, t.LengthM / 300));
    double lo = p.Min(x => x.H), hi = p.Max(x => x.H), span = Math.Max(hi - lo, 10); // flat laps stay flat
    _pts = p.Select(x => new Vector2((float)(x.DistanceM / t.LengthM), (float)((x.H - lo) / span))).ToArray();
    Rebuild();
  }

  public override void _Notification(int what) { if (what == NotificationResized) Rebuild(); }

  void Rebuild() {
    if (_pts.Length < 2) return;
    _line = new Vector2[_pts.Length + 1];
    for (var i = 0; i < _pts.Length; i++) _line[i] = P(_pts[i]);
    _line[^1] = new Vector2(Size.X, _line[^2].Y); // run the last point to the right edge
    _poly = new Vector2[_line.Length + 2];
    _line.CopyTo(_poly, 0); _poly[^2] = new Vector2(Size.X, Size.Y); _poly[^1] = new Vector2(0, Size.Y);
    _drawnX = -10; QueueRedraw();
  }

  public void SetFraction(double f) {
    _frac = (float)f;
    if (Math.Abs(_frac * Size.X - _drawnX) >= 1) QueueRedraw(); // redraw only when the marker moved a pixel
  }

  Vector2 P(Vector2 v) => new(v.X * Size.X, Size.Y - 8 - v.Y * (Size.Y - 18));

  public override void _Draw() {
    if (_line.Length < 2) return;
    DrawColoredPolygon(_poly, Fill);
    DrawPolyline(_line, Orange, 2.5f, true);
    var x = _frac * Size.X; _drawnX = x;
    var k = _frac * (_pts.Length - 1); var i = Math.Clamp((int)k, 0, _pts.Length - 2);
    var y = Mathf.Lerp(_line[i].Y, _line[i + 1].Y, Math.Clamp(k - i, 0, 1)); // interpolate between samples
    DrawLine(new Vector2(x, 0), new Vector2(x, Size.Y), Colors.White, 2);
    DrawCircle(new Vector2(x, y), 6, Colors.White);
  }
}
