using Godot;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Left column: the last 2 completed intervals with their stars, the current interval (highlighted) and the next 5.
/// Each row: zone colour chip, duration, target watts ("Free" for free ride); completed rows show their average instead.
/// Rows are rebuilt only when the interval, the result count or the intensity changes.</summary>
public partial class IntervalList : PanelContainer {
  static readonly Color CurBg = new(1, 0.541f, 0.165f, 0.25f), FreeC = new(0.55f, 0.59f, 0.63f);
  readonly Workout _w; readonly int _ftpW;
  readonly VBoxContainer _rows = new();
  (int Seg, int Done, int Pct) _key = (-1, -1, -1);

  public IntervalList(Workout w, int ftpW) {
    _w = w; _ftpW = Math.Max(1, ftpW);
    ThemeTypeVariation = "HudPanel"; CustomMinimumSize = new Vector2(236, 0);
    var name = Hud.Lbl(w.Name, "Small"); name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
    var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 6);
    _rows.AddThemeConstantOverride("separation", 2);
    v.AddChild(name); v.AddChild(_rows); AddChild(v);
  }

  public void Update(WorkoutState ws) {
    var key = (ws.SegmentIndex, ws.Results.Count, ws.IntensityPct);
    if (key == _key) return;
    _key = key;
    foreach (var c in _rows.GetChildren()) { _rows.RemoveChild(c); c.QueueFree(); }
    foreach (var r in ws.Results.Where(r => r.RiddenS > 0).TakeLast(2)) _rows.AddChild(Row(r.Index, r, false, ws.IntensityPct)); // RiddenS 0: never started (after End)
    if (ws.Complete) return;
    for (var i = ws.SegmentIndex; i < Math.Min(_w.Segments.Count, ws.SegmentIndex + 6); i++) _rows.AddChild(Row(i, null, i == ws.SegmentIndex, ws.IntensityPct));
  }

  Control Row(int i, SegmentResult? r, bool current, int pct) {
    var s = _w.Segments[i];
    var h = Hud.Row(8);
    h.AddChild(new ColorRect { Color = Zone(s), CustomMinimumSize = new Vector2(6, 22), SizeFlagsVertical = SizeFlags.ShrinkCenter });
    h.AddChild(Hud.Lbl(Clock(s.DurationS), minW: 48, al: HorizontalAlignment.Right));
    var w = Hud.Lbl(r is null ? Target(s, pct) : r.AvgPowerW is { } a ? $"{a} W avg" : ""); w.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    h.AddChild(w);
    if (r is { } res && s.Kind == SegmentKind.Erg) h.AddChild(Hud.Lbl(Stars(res.Stars), color: res.Stars > 0 ? Ui.Warn : null));
    var p = new PanelContainer { Modulate = new Color(1, 1, 1, r is null ? 1 : 0.75f) };
    p.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = current ? CurBg : Colors.Transparent, CornerRadiusTopLeft = 6, CornerRadiusTopRight = 6, CornerRadiusBottomLeft = 6, CornerRadiusBottomRight = 6, ContentMarginLeft = 6, ContentMarginRight = 8, ContentMarginTop = 2, ContentMarginBottom = 2 });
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
