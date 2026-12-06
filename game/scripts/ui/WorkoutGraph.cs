using Godot;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Zone-coloured block chart of a workout: width = duration, height = target / FTP, ramps as trapezoids,
/// free-ride blocks as a low hatched grey band. Progress >= 0 dims the ridden part and draws a playhead.</summary>
public partial class WorkoutGraph : Control {
  static readonly Color FreeFill = new(0.55f, 0.59f, 0.63f, 0.3f), FreeHatch = new(0.55f, 0.59f, 0.63f, 0.85f), Dim = new(0.02f, 0.05f, 0.1f, 0.55f);
  Workout? _w; int _ftpW = 200;
  readonly List<(Vector2[] Pts, Color[] Cols)> _bars = new(); // screen space, rebuilt on SetWorkout/Resized only
  readonly List<Rect2> _free = new(); Vector2[] _hatch = [];
  double _progress = -1; float _drawnX = -10;
  double _top = 1.2; // the graph's top as a fraction of FTP

  /// <summary>The y (own coordinates) of a target at <paramref name="ftpFraction"/> of FTP: the FTP guide line is YAt(1).</summary>
  public float YAt(double ftpFraction) => Size.Y - (float)(ftpFraction / _top) * Size.Y;

  public WorkoutGraph() { MouseFilter = MouseFilterEnum.Ignore; }

  public void SetWorkout(Workout w, int ftpW) { _w = w; _ftpW = Math.Max(1, ftpW); Rebuild(); }

  /// <summary>0..1 of the workout ridden, or -1 for no playhead.</summary>
  public double Progress {
    get => _progress;
    set { _progress = value; if (Math.Abs(X(value) - _drawnX) >= 1) QueueRedraw(); } // redraw only when the playhead moved a pixel
  }

  float X(double p) => p < 0 ? -10 : (float)Math.Clamp(p, 0, 1) * Size.X;

  public override void _Notification(int what) { if (what == NotificationResized) Rebuild(); }

  void Rebuild() {
    _bars.Clear(); _free.Clear(); _hatch = []; QueueRedraw();
    if (_w is not { DurationS: > 0 } w || Size.X < 2 || Size.Y < 2) return;
    double F(double v, TargetUnit u) => u == TargetUnit.Watts ? v / _ftpW : v;
    var erg = w.Segments.Where(s => s.Kind == SegmentKind.Erg).Select(s => Math.Max(F(s.StartTarget, s.Unit), F(s.EndTarget, s.Unit)));
    var top = _top = Math.Max(1.2, erg.DefaultIfEmpty(0).Max() * 1.08); // headroom above the highest target
    var H = Size.Y;
    float Y(double f) => Math.Min(H - 2, H - (float)(f / top) * H); // at least 2 px tall
    var hatch = new List<Vector2>();
    double t = 0;
    foreach (var s in w.Segments) {
      var x0 = (float)(t / w.DurationS * Size.X); t += s.DurationS;
      var x1 = (float)(t / w.DurationS * Size.X);
      if (x1 - x0 > 6) x1 -= 1; // a 1 px gap between blocks when there is room
      if (x1 - x0 < 0.5f) continue;
      if (s.Kind == SegmentKind.Free) {
        var r = new Rect2(x0, H * 0.75f, x1 - x0, H * 0.25f);
        _free.Add(r); Hatch(r, hatch);
        continue;
      }
      double a = F(s.StartTarget, s.Unit), b = F(s.EndTarget, s.Unit);
      Color ca = Ui.ZoneColor(PowerZones.Of(a)), cb = Ui.ZoneColor(PowerZones.Of(b));
      _bars.Add(([new(x0, H), new(x0, Y(a)), new(x1, Y(b)), new(x1, H)], [ca, ca, cb, cb]));
    }
    _hatch = hatch.ToArray();
  }

  /// <summary>45-degree lines clipped to the rectangle, as pairs for DrawMultiline.</summary>
  static void Hatch(Rect2 r, List<Vector2> o, float step = 6) {
    var h = r.Size.Y;
    for (var x = r.Position.X - h; x < r.End.X; x += step) {
      float x0 = x, y0 = r.End.Y, x1 = x + h, y1 = r.Position.Y;
      if (x0 < r.Position.X) { y0 -= r.Position.X - x0; x0 = r.Position.X; }
      if (x1 > r.End.X) { y1 += x1 - r.End.X; x1 = r.End.X; }
      if (x1 > x0) { o.Add(new(x0, y0)); o.Add(new(x1, y1)); }
    }
  }

  public override void _Draw() {
    foreach (var r in _free) DrawRect(r, FreeFill);
    if (_hatch.Length > 0) DrawMultiline(_hatch, FreeHatch, 1.5f);
    foreach (var (pts, cols) in _bars) DrawPolygon(pts, cols);
    _drawnX = X(_progress);
    if (_progress < 0) return;
    DrawRect(new Rect2(0, 0, _drawnX, Size.Y), Dim);
    DrawLine(new Vector2(_drawnX, 0), new Vector2(_drawnX, Size.Y), Colors.White, 2);
  }
}
