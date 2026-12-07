using Godot;
using OpenBike.Core.Display;

namespace OpenBike;

/// <summary>Along the bottom: the last three minutes of power as a bar a second, each in its power zone's colour, with a faint line at
/// FTP and the heart rate as a thin red line over them (HR scaled 60-200 bpm). Newest on the right; redrawn once a second.</summary>
public partial class PowerGraph : Control {
  const int SpanS = 180; const float HrLo = 60, HrHi = 200;
  internal static readonly Color HrLine = new(1, 0.3f, 0.37f, 0.95f), HrEdge = new(0.02f, 0.05f, 0.1f, 0.8f), FtpLine = new(1, 1, 1, 0.35f);
  readonly PowerHistory _h = new(SpanS);
  int _drawn = -1;
  public int FtpW = 200;

  public PowerGraph() { MouseFilter = MouseFilterEnum.Ignore; }

  public void Push(double timeS, int powerW, int? hr) { _h.Add(timeS, powerW, hr); if (_h.Version != _drawn && IsVisibleInTree()) QueueRedraw(); }

  public override void _Draw() {
    _drawn = _h.Version;
    var n = _h.Count; if (n == 0) return;
    var newest = _h[n - 1].T; var bw = Size.X / SpanS; var max = 0;
    for (var i = 0; i < n; i++) max = Math.Max(max, _h[i].PowerW);
    var top = Math.Max(Math.Max(1, FtpW) * 2f, max * 1.1f); // FTP at half height until a harder effort raises the top
    for (var i = 0; i < n; i++) {
      var s = _h[i]; var age = newest - s.T; if (age >= SpanS) continue;
      var h = Math.Max(1, s.PowerW / top * Size.Y);
      DrawRect(new Rect2(Size.X - (age + 1) * bw, Size.Y - h, Math.Max(1, bw - 0.6f), h), Ui.ZoneColor(PowerBands.Zone(s.PowerW, FtpW)));
    }
    var fy = Size.Y - FtpW / top * Size.Y;
    DrawLine(new Vector2(0, fy), new Vector2(Size.X, fy), FtpLine, 1);
    HrPolyline(this, _h, i => Size.X - (newest - _h[i].T + 0.5f) * bw, SpanS, newest);
  }

  /// <summary>The HR line over a history, broken where seconds are missing; x for the i-th second from <paramref name="x"/>.</summary>
  internal static void HrPolyline(Control c, PowerHistory h, Func<int, float> x, int spanS, int newest) {
    var run = new List<Vector2>();
    void Flush() { // a dark edge under the red line: it stays readable over the red zone-6 bars
      if (run.Count > 1) { var pts = run.ToArray(); c.DrawPolyline(pts, HrEdge, 3.5f, true); c.DrawPolyline(pts, HrLine, 1.5f, true); }
      run.Clear();
    }
    for (var i = 0; i < h.Count; i++) {
      var s = h[i];
      if (s.Hr is not { } hr || newest - s.T >= spanS) { Flush(); continue; }
      if (i > 0 && s.T - h[i - 1].T > 1) Flush(); // a missing second breaks the line
      run.Add(new Vector2(x(i), c.Size.Y - Math.Clamp((hr - HrLo) / (HrHi - HrLo), 0, 1) * c.Size.Y));
    }
    Flush();
  }
}
