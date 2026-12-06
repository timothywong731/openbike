using Godot;
using OpenBike.Core.Display;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Over the workout graph (a child filling it): the power actually ridden, a second at a time on the workout's clock, as a white
/// line on the plan's blocks, and the heart rate as a thin red line. Paused time adds nothing and a skipped block leaves a gap
/// (PowerHistory). Redrawn once a second.</summary>
public partial class WorkoutTrace : Control {
  static readonly Color Actual = new(1, 1, 1, 0.95f);
  readonly double _durS; readonly int _ftpW; readonly float _top;
  readonly PowerHistory _h;
  int _drawn = -1;

  public WorkoutTrace(Workout w, int ftpW) {
    _durS = Math.Max(1, w.DurationS); _ftpW = Math.Max(1, ftpW); _h = new PowerHistory((int)Math.Ceiling(_durS) + 600);
    MouseFilter = MouseFilterEnum.Ignore; SetAnchorsPreset(LayoutPreset.FullRect);
    // WorkoutGraph's vertical scale (1.2 x FTP, or 8 % over the highest target), so the line sits on the plan's blocks
    double F(double v, TargetUnit u) => u == TargetUnit.Watts ? v / _ftpW : v;
    var erg = w.Segments.Where(s => s.Kind == SegmentKind.Erg).Select(s => Math.Max(F(s.StartTarget, s.Unit), F(s.EndTarget, s.Unit)));
    _top = (float)Math.Max(1.2, erg.DefaultIfEmpty(0).Max() * 1.08);
  }

  public void Push(double workoutS, int powerW, int? hr) { _h.Add(workoutS, powerW, hr); if (_h.Version != _drawn) QueueRedraw(); }

  public override void _Draw() {
    _drawn = _h.Version;
    var n = _h.Count; if (n == 0) return;
    float X(int i) => (float)((_h[i].T + 0.5) / _durS) * Size.X;
    var run = new List<Vector2>();
    void Flush() { if (run.Count > 1) DrawPolyline(run.ToArray(), Actual, 2, true); run.Clear(); }
    for (var i = 0; i < n; i++) {
      if (i > 0 && _h[i].T - _h[i - 1].T > 1) Flush();
      run.Add(new Vector2(X(i), Size.Y - Math.Clamp(_h[i].PowerW / (float)_ftpW / _top, 0, 1) * Size.Y));
    }
    Flush();
    PowerGraph.HrPolyline(this, _h, X, int.MaxValue, _h[n - 1].T);
  }
}
