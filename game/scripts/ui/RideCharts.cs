using Godot;
using OpenBike.Core.Rides;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Shared drawing for the ride report's charts: grid, axis labels and value tags in the theme's font.</summary>
public abstract partial class ReportChart : Control {
  protected static readonly Color Grid = new(1, 1, 1, 0.1f), Axis = new(1, 1, 1, 0.6f);
  protected const float L = 48, R = 48, T = 24, B = 26; // plot margins: axis labels left/right, tags above, time below
  protected Rect2 Plot => new(L, T, Math.Max(1, Size.X - L - R), Math.Max(1, Size.Y - T - B));

  protected ReportChart() { CustomMinimumSize = new Vector2(300, 200); SizeFlagsHorizontal = SizeFlags.ExpandFill; SizeFlagsVertical = SizeFlags.ExpandFill; }

  protected void Text(Vector2 at, string s, Color c, int size = 14, HorizontalAlignment al = HorizontalAlignment.Left) {
    var f = GetThemeDefaultFont(); var w = f.GetStringSize(s, al, -1, size).X;
    var x = al == HorizontalAlignment.Center ? at.X - w / 2 : al == HorizontalAlignment.Right ? at.X - w : at.X;
    DrawString(f, new Vector2(x, at.Y), s, HorizontalAlignment.Left, -1, size, c);
  }

  /// <summary>A rounded tag centred on <paramref name="at"/> (its middle): a caption over a value, as the reference report's cursor tags.</summary>
  protected void Tag(Vector2 at, string cap, string value, Color bg, Color fg) {
    var f = GetThemeDefaultFont(); var w = Math.Max(f.GetStringSize(cap, fontSize: 12).X, f.GetStringSize(value, fontSize: 20).X) + 20;
    var r = new Rect2(at.X - w / 2, at.Y - 24, w, 48);
    r.Position = new Vector2(Math.Clamp(r.Position.X, 0, Math.Max(0, Size.X - w)), Math.Clamp(r.Position.Y, 0, Math.Max(0, Size.Y - 48)));
    DrawStyleBox(Ui.Flat(bg, 8), r);
    Text(new Vector2(r.GetCenter().X, r.Position.Y + 17), cap, fg, 12, HorizontalAlignment.Center);
    Text(new Vector2(r.GetCenter().X, r.Position.Y + 40), value, fg, 20, HorizontalAlignment.Center);
  }

  /// <summary>A round axis maximum: 100, 150, 200, 300, 400, 500, 600, 800, 1000… at or above <paramref name="v"/>.</summary>
  protected static double NiceCeil(double v) {
    var p = Math.Pow(10, Math.Floor(Math.Log10(Math.Max(v, 1))));
    foreach (var m in new[] { 1, 1.5, 2, 3, 4, 5, 6, 8, 10 }) if (m * p >= v) return m * p;
    return 10 * p;
  }

  /// <summary>"0:05", "1:00", "20:00", "1:00:00"; under a minute on a log axis, plain seconds ("5").</summary>
  public static string Clock(int s, bool bareSeconds = false) =>
    bareSeconds && s < 60 ? s.ToString(System.Globalization.CultureInfo.InvariantCulture) : s >= 3600 ? $"{s / 3600}:{s / 60 % 60:00}:{s % 60:00}" : $"{s / 60}:{s % 60:00}";
}

/// <summary>The Timeline tab: the ride's power as zone-coloured bars (bucketed to fit the width), cadence and heart rate as lines on a
/// shared 0–200 axis, and a tag on the peak second.</summary>
public partial class TimelineChart : ReportChart {
  RideSeries? _s; int _ftpW = 200;

  public void Set(RideSeries s, int ftpW) { _s = s; _ftpW = Math.Max(1, ftpW); QueueRedraw(); }

  public override void _Notification(int what) { if (what == NotificationResized) QueueRedraw(); }

  public override void _Draw() {
    if (_s is not { PowerW.Length: > 1 } s) return;
    var p = Plot; var n = s.PowerW.Length;
    var cols = Math.Max(1, Math.Min(n, (int)(p.Size.X / 4)));
    var k = (int)Math.Ceiling(n / (double)cols); cols = (int)Math.Ceiling(n / (double)k);
    double[] pw = new double[cols], cad = new double[cols]; var hr = new double?[cols];
    for (var c = 0; c < cols; c++) {
      int a = c * k, e = Math.Min(n, a + k);
      double ps = 0, cs = 0, hs = 0; var hn = 0;
      for (var i = a; i < e; i++) { ps += s.PowerW[i]; cs += s.CadenceRpm[i]; if (s.HeartRate[i] is { } h) { hs += h; hn++; } }
      pw[c] = ps / (e - a); cad[c] = cs / (e - a); hr[c] = hn > 0 ? hs / hn : null;
    }
    var peak = Array.IndexOf(s.PowerW, s.PowerW.Max());
    var top = NiceCeil(Math.Max(s.PowerW[peak] * 1.1, 100));
    float Y(double w, double max) => p.End.Y - (float)(Math.Min(w, max) / max) * p.Size.Y;
    var step = top / 4;
    for (var g = 0; g <= 4; g++) {
      var y = Y(g * step, top);
      DrawLine(new Vector2(p.Position.X, y), new Vector2(p.End.X, y), Grid, 1);
      Text(new Vector2(p.Position.X - 8, y + 5), $"{g * step:0}", Axis, 13, HorizontalAlignment.Right);
      Text(new Vector2(p.End.X + 8, y + 5), $"{g * 50}", Axis, 13); // cadence and HR, 0–200
    }
    Text(new Vector2(p.Position.X - 8, p.Position.Y - 8), "W", Axis, 13, HorizontalAlignment.Right);
    Text(new Vector2(p.End.X + 8, p.Position.Y - 8), "rpm·bpm", Axis, 13);
    var bw = p.Size.X / cols;
    for (var c = 0; c < cols; c++) {
      var x = p.Position.X + c * bw; var y = Y(pw[c], top);
      DrawRect(new Rect2(x, y, Math.Max(1, bw - (bw > 3 ? 1 : 0)), p.End.Y - y), Ui.ZoneColor(PowerZones.Of(pw[c] / _ftpW)));
    }
    Vector2 At(int c, double v) => new(p.Position.X + (c + 0.5f) * bw, Y(v, 200));
    DrawPolyline(Enumerable.Range(0, cols).Select(c => At(c, cad[c])).ToArray(), Ui.Cadence, 2, true);
    var run = new List<Vector2>(); // the HR line breaks where the sensor had nothing
    void Flush() { if (run.Count > 1) DrawPolyline(run.ToArray(), Ui.Heart, 2, true); run.Clear(); }
    for (var c = 0; c < cols; c++) if (hr[c] is { } h) run.Add(At(c, h)); else Flush();
    Flush();
    var px = p.Position.X + (peak / k + 0.5f) * bw;
    DrawLine(new Vector2(px, Y(pw[peak / k], top)), new Vector2(px, p.Position.Y), Colors.White, 1);
    var tag = $"Max {s.PowerW[peak]} W"; var tw = GetThemeDefaultFont().GetStringSize(tag, fontSize: 14).X / 2; // kept clear of the axis units
    Text(new Vector2(Math.Clamp(px, p.Position.X + tw + 8, p.End.X - tw - 8), p.Position.Y - 6), tag, Colors.White, 14, HorizontalAlignment.Center);
    foreach (var (f, al) in new[] { (0.0, HorizontalAlignment.Left), (0.5, HorizontalAlignment.Center), (1.0, HorizontalAlignment.Right) })
      Text(new Vector2(p.Position.X + (float)f * p.Size.X, p.End.Y + 20), Clock((int)Math.Round(f * n)), Axis, 13, al);
  }
}

/// <summary>The Power curve tab: the best average power for 1 s to 1 h on a log time axis, this ride (orange) against the all-time best
/// (grey), with a cursor that follows the pointer or a finger and tags the two values there.</summary>
public partial class PowerCurveChart : ReportChart {
  static readonly int[] Ticks = [1, 5, 15, 30, 60, 300, 600, 1200, 3600];
  PowerCurve? _ride, _best; int _cursor = 9; // index into PowerCurve.Durations: 1 min

  public PowerCurveChart() { MouseFilter = MouseFilterEnum.Stop; }

  public void Set(PowerCurve ride, PowerCurve? best) { _ride = ride; _best = best; QueueRedraw(); }

  /// <summary>The cursor's duration (s), snapped to the curve's points.</summary>
  public int CursorS { get => PowerCurve.Durations[_cursor]; set { _cursor = Math.Max(0, Array.IndexOf(PowerCurve.Durations, value)); QueueRedraw(); } }

  public override void _Notification(int what) { if (what == NotificationResized) QueueRedraw(); }

  float X(double s) => Plot.Position.X + (float)(Math.Log(s) / Math.Log(3600)) * Plot.Size.X;

  public override void _GuiInput(InputEvent e) {
    float? x = e switch {
      InputEventMouseMotion m => m.Position.X, InputEventScreenDrag sd => sd.Position.X, InputEventScreenTouch { Pressed: true } st => st.Position.X,
      InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left } mb => mb.Position.X, _ => null };
    if (x is not { } px) return;
    var near = Enumerable.Range(0, PowerCurve.Durations.Length).MinBy(i => Math.Abs(X(PowerCurve.Durations[i]) - px));
    if (near != _cursor) { _cursor = near; QueueRedraw(); }
    AcceptEvent();
  }

  public override void _Draw() {
    if (_ride is null) return;
    var p = Plot; var d = PowerCurve.Durations;
    var max = _ride.Watts.Concat(_best?.Watts ?? []).Max(w => w ?? 0);
    var top = NiceCeil(Math.Max(max * 1.1, 100));
    float Y(double w) => p.End.Y - (float)(w / top) * p.Size.Y;
    for (var g = 0; g <= 4; g++) {
      var y = Y(g * top / 4);
      DrawLine(new Vector2(p.Position.X, y), new Vector2(p.End.X, y), Grid, 1);
      Text(new Vector2(p.Position.X - 8, y + 5), $"{g * top / 4:0}", Axis, 13, HorizontalAlignment.Right);
    }
    Text(new Vector2(p.Position.X - 8, p.Position.Y - 8), "W", Axis, 13, HorizontalAlignment.Right);
    foreach (var t in Ticks) {
      DrawLine(new Vector2(X(t), p.Position.Y), new Vector2(X(t), p.End.Y), Grid, 1);
      Text(new Vector2(X(t), p.End.Y + 20), Clock(t, bareSeconds: true), Axis, 13, t == 1 ? HorizontalAlignment.Left : t == 3600 ? HorizontalAlignment.Right : HorizontalAlignment.Center);
    }
    void Curve(PowerCurve c, Color col) {
      var pts = new List<Vector2>();
      for (var i = 0; i < d.Length && c.Watts[i] is { } w; i++) pts.Add(new Vector2(X(d[i]), Y(w)));
      if (pts.Count > 1) DrawPolyline(pts.ToArray(), col, 3, true);
      else if (pts.Count == 1) DrawCircle(pts[0], 3, col);
    }
    if (_best is not null) Curve(_best, Ui.Idle);
    Curve(_ride, Ui.Orange);
    var cx = X(d[_cursor]);
    DrawLine(new Vector2(cx, p.Position.Y), new Vector2(cx, p.End.Y), Colors.White, 2);
    Text(new Vector2(cx, p.Position.Y - 6), Clock(d[_cursor]), Colors.White, 15, HorizontalAlignment.Center);
    string W(double? w) => w is { } v ? $"{v:0} W" : "--";
    var bw = _best?.Watts[_cursor]; var rw = _ride.Watts[_cursor];
    var by = bw is { } b ? Y(b) : p.Position.Y + 40; var ry = rw is { } r ? Y(r) : p.End.Y - 30;
    if (Math.Abs(by - ry) < 52) { if (by <= ry) by = ry - 52; else ry = by - 52; } // never overlap: the higher value's tag goes on top
    if (_best is not null) Tag(new Vector2(cx, by), "best", W(bw), new Color("5b6575"), Colors.White);
    Tag(new Vector2(cx, ry), "this ride", W(rw), Ui.Orange, Colors.White);
  }
}
