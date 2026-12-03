using Godot;
using OpenBike.Core.Ghosts;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>Whole-lap altitude profile, filled, with a marker at the lap fraction and a smaller one per ghost. Off the route on a
/// network (ShowAhead), the next 2 km along the way the rider will go (NetworkCursor.AheadProfile), the rider at its left edge.</summary>
public partial class ElevationStrip : Control {
  static readonly Color Orange = new("ff8a2a"), Fill = new(1, 0.541f, 0.165f, 0.35f), Outline = new(0.047f, 0.086f, 0.149f, 0.9f);
  Vector2[] _pts = [], _lapPts = [];   // x = lap fraction 0..1 (ahead: 0..1 over the 2 km), y = 0..1 (1 = highest)
  Vector2[] _line = [], _poly = []; // screen space, rebuilt on Init/Resized only
  float _frac, _drawnX = -10; double _lapM = 1;
  readonly List<(float F, Color C)> _ghosts = new(), _ghostsDrawn = new();

  public ElevationStrip() { MouseFilter = MouseFilterEnum.Ignore; }

  /// <summary>Showing the way ahead off the route (not the lap).</summary>
  public bool Ahead { get; private set; }

  public void Init(RouteTrack t) {
    _lapM = t.LengthM; var p = t.Profile(Math.Max(5, t.LengthM / 300));
    _pts = _lapPts = Normalise(p.Select(x => (x.DistanceM / t.LengthM, x.H)).ToList());
    Rebuild();
  }

  static Vector2[] Normalise(List<(double X, double H)> p) {
    double lo = p.Min(x => x.H), hi = p.Max(x => x.H), span = Math.Max(hi - lo, 10); // flat stays flat
    return p.Select(x => new Vector2((float)x.X, (float)((x.H - lo) / span))).ToArray();
  }

  /// <summary>Off the route: this profile ahead (samples evenly spaced from the rider), with no ghosts.</summary>
  public void ShowAhead(IReadOnlyList<TrackSample> ahead) {
    if (ahead.Count < 2) return;
    _pts = Normalise(ahead.Select((s, i) => ((double)i / (ahead.Count - 1), s.H)).ToList());
    Ahead = true; _frac = 0; _ghosts.Clear(); Rebuild();
  }

  /// <summary>Back on the route: the lap profile again.</summary>
  public void ShowLap() { _pts = _lapPts; Ahead = false; Rebuild(); }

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
    if (Ahead) return; // the rider stays at the left edge
    _frac = (float)f;
    if (Math.Abs(_frac * Size.X - _drawnX) >= 1) QueueRedraw(); // redraw only when the marker moved a pixel
  }

  /// <summary>A marker per ghost at its lap fraction, in its colour (redrawn only when one moved a pixel).</summary>
  public void SetGhosts(IReadOnlyList<GhostView> gs) {
    if (Ahead) return;
    var dirty = gs.Count != _ghostsDrawn.Count;
    _ghosts.Clear();
    for (var i = 0; i < gs.Count; i++) {
      var g = ((float)(gs[i].DistanceM % _lapM / _lapM), GhostRider.TintFor(gs[i].Label)); _ghosts.Add(g);
      dirty |= !dirty && (_ghostsDrawn[i].C != g.Item2 || Math.Abs((g.Item1 - _ghostsDrawn[i].F) * Size.X) >= 1);
    }
    if (dirty) QueueRedraw();
  }

  Vector2 P(Vector2 v) => new(v.X * Size.X, Size.Y - 8 - v.Y * (Size.Y - 18));
  float Y(float frac) { // the profile line's height at a lap fraction, between samples
    var k = frac * (_pts.Length - 1); var i = Math.Clamp((int)k, 0, _pts.Length - 2);
    return Mathf.Lerp(_line[i].Y, _line[i + 1].Y, Math.Clamp(k - i, 0, 1));
  }

  public override void _Draw() {
    if (_line.Length < 2) return;
    DrawColoredPolygon(_poly, Fill);
    DrawPolyline(_line, Orange, 2.5f, true);
    if (Ahead) DrawString(GetThemeDefaultFont(), new Vector2(Size.X - 110, 16), "NEXT 2 KM", HorizontalAlignment.Right, 100, 13, Colors.White);
    _ghostsDrawn.Clear(); _ghostsDrawn.AddRange(_ghosts);
    foreach (var (f, c) in _ghosts) { var p = new Vector2(f * Size.X, Y(f)); DrawCircle(p, 6.5f, Outline); DrawCircle(p, 5, c); } // under "you"
    var x = _frac * Size.X; _drawnX = x;
    DrawLine(new Vector2(x, 0), new Vector2(x, Size.Y), Colors.White, 2);
    DrawCircle(new Vector2(x, Y(_frac)), 6, Colors.White);
  }
}
