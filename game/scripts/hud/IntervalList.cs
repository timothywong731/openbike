using Godot;
using OpenBike.Core.Display;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Top left in a workout: the workout's name, "Finish in" with the time left and a progress bar, then up to 14 intervals (a window
/// with 3 done rows above the current one): a tick on the done ones (their average and stars), the current one larger on the accent, the
/// rest with their zone colour, length and target ("Free" for free ride). Footer: intensity and the stars won so far.
/// Rows are rebuilt only when the interval, the result count or the intensity changes; the header ticks once a second.</summary>
public partial class IntervalList : PanelContainer {
  const int MaxRows = 14, DoneAbove = 3;
  static readonly Color CurBg = Ui.Orange with { A = 0.95f }, FreeC = new(0.55f, 0.59f, 0.63f), Done = new(1, 1, 1, 0.6f);
  readonly Workout _w; readonly int _ftpW;
  readonly VBoxContainer _rows = new();
  readonly Label _finish = Hud.H(Hud.Lbl("", "", minW: 60, al: HorizontalAlignment.Right), 24), _intensity = Hud.H(Hud.Lbl("", ""), 14),
    _stars = Hud.H(Hud.Lbl("", "", Ui.Warn, al: HorizontalAlignment.Right), 14);
  readonly ProgressStrip _progress = new() { CustomMinimumSize = new Vector2(0, 6) };
  (int Seg, int Done, int Pct) _key = (-1, -1, -1); int _lLeft = -1;

  sealed partial class ProgressStrip : Control {
    public float F;
    public override void _Draw() { DrawRect(new Rect2(Vector2.Zero, Size), new Color(1, 1, 1, 0.18f)); DrawRect(new Rect2(0, 0, Size.X * F, Size.Y), Ui.Orange); }
  }

  /// <summary>A tick drawn as geometry (the font has no tick).</summary>
  sealed partial class Tick : Control {
    public Tick() { CustomMinimumSize = new Vector2(12, 12); SizeFlagsVertical = SizeFlags.ShrinkCenter; MouseFilter = MouseFilterEnum.Ignore; }
    public override void _Draw() { var s = Size; DrawPolyline([new(s.X * 0.1f, s.Y * 0.55f), new(s.X * 0.4f, s.Y * 0.85f), new(s.X * 0.95f, s.Y * 0.15f)], Ui.Ok, 2.5f, true); }
  }

  public IntervalList(Workout w, int ftpW) {
    _w = w; _ftpW = Math.Max(1, ftpW);
    ThemeTypeVariation = "HudPanel"; CustomMinimumSize = new Vector2(236, 0); AddThemeStyleboxOverride("panel", Hud.Card(12, 10));
    var name = Hud.H(Hud.Lbl(w.Name, ""), 17); name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis; name.CustomMinimumSize = new Vector2(100, 0);
    var fin = Hud.Row(6); var fc = Hud.H(Hud.Lbl("FINISH IN", "", new Color(1, 1, 1, 0.7f)), 12); fc.SizeFlagsHorizontal = SizeFlags.ExpandFill; fc.SizeFlagsVertical = SizeFlags.ShrinkCenter; fin.AddChild(fc); fin.AddChild(_finish);
    _stars.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    var foot = Hud.Row(6); foot.AddChild(_intensity); foot.AddChild(_stars);
    var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 4);
    _rows.AddThemeConstantOverride("separation", 1);
    foreach (var c in new Control[] { name, fin, _progress, _rows, foot }) v.AddChild(c);
    AddChild(v);
  }

  public void Update(WorkoutState ws) {
    var left = (int)Math.Ceiling(Math.Max(0, ws.TotalS - ws.ElapsedS) - 1e-6);
    if (left != _lLeft) {
      _lLeft = left; _finish.Text = HudText.Countdown(left);
      _progress.F = ws.TotalS > 0 ? (float)Math.Clamp(ws.ElapsedS / ws.TotalS, 0, 1) : 0; _progress.QueueRedraw();
    }
    var key = (ws.SegmentIndex, ws.Results.Count, ws.IntensityPct);
    if (key == _key) return;
    _key = key;
    foreach (var c in _rows.GetChildren()) { _rows.RemoveChild(c); c.QueueFree(); }
    var done = new Dictionary<int, SegmentResult>();
    foreach (var r in ws.Results) if (r.RiddenS > 0) done[r.Index] = r; // RiddenS 0: never started (after End)
    var cur = ws.Complete ? _w.Segments.Count : ws.SegmentIndex;
    var (start, count) = ListWindow.Around(_w.Segments.Count, cur, MaxRows, DoneAbove);
    for (var i = start; i < start + count; i++) _rows.AddChild(Row(i, done.GetValueOrDefault(i), i == cur && !ws.Complete, ws.IntensityPct));
    _intensity.Text = $"Intensity {ws.IntensityPct}%";
    var (got, max) = HudText.Stars(ws.Results, _w);
    _stars.Text = max > 0 ? $"★ {got}/{max}" : "";
  }

  Control Row(int i, SegmentResult? r, bool current, int pct) {
    var s = _w.Segments[i];
    var h = Hud.Row(8); h.MouseFilter = MouseFilterEnum.Ignore;
    h.AddChild(r is not null ? new Tick() : new ColorRect { Color = Zone(s), CustomMinimumSize = new Vector2(6, current ? 26 : 18), SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore });
    var len = Hud.H(Hud.Lbl(Clock(s.DurationS), "", minW: current ? 54 : 44, al: HorizontalAlignment.Right), current ? 21 : 15);
    var w = Hud.H(Hud.Lbl(r is null ? Target(s, pct) : r.AvgPowerW is { } a ? $"{a} W avg" : "", ""), current ? 21 : 15); w.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    h.AddChild(len); h.AddChild(w);
    if (r is { } res && s.Kind == SegmentKind.Erg) h.AddChild(Hud.H(Hud.Lbl(Stars(res.Stars), "", res.Stars > 0 ? Ui.Warn : null), 15));
    var p = new PanelContainer { Modulate = r is null ? Colors.White : Done, MouseFilter = MouseFilterEnum.Ignore };
    p.AddThemeStyleboxOverride("panel", Hud.Rounded(current ? CurBg : Colors.Transparent, 8, 6, current ? 3 : 0));
    p.AddChild(h);
    return p;
  }

  /// <summary>An interval's 0-2 stars as one glyph: full, half or empty star (also used by the ride summary).</summary>
  internal static string Stars(int n) => n switch { 2 => "★", 1 => "½", _ => "☆" };
  internal static string Clock(double s) { var n = (int)Math.Round(s); return $"{n / 60}:{n % 60:00}"; }

  double Frac(double v, TargetUnit u) => u == TargetUnit.Watts ? v / _ftpW : v;
  Color Zone(WorkoutSegment s) => s.Kind == SegmentKind.Free ? FreeC : Ui.ZoneColor(PowerZones.Of(Frac((s.StartTarget + s.EndTarget) / 2, s.Unit)));

  // Same rule as WorkoutPlayer: FTP fractions scale with intensity, absolute watts do not.
  string Target(WorkoutSegment s, int pct) {
    if (s.Kind == SegmentKind.Free) return "Free";
    int W(double v) => (int)Math.Round(s.Unit == TargetUnit.Watts ? v : v * _ftpW * pct / 100.0, MidpointRounding.AwayFromZero);
    int a = W(s.StartTarget), b = W(s.EndTarget);
    return a == b ? $"{a} W" : $"{a}–{b} W";
  }
}
