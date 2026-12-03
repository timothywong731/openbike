using System.Globalization;
using Godot;
using OpenBike.Core.Rides;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Shown after a ride: the workout name (or "Free ride") and how it ended, distance, time, average power and HR, TSS,
/// a scrollable per-interval table for workouts (target, average, stars), the FIT path, Open folder, Back to menu.</summary>
public partial class RideSummary : CanvasLayer {
  static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
  public event Action? BackToMenu;
  FinishedRide? _ride; RideScene.RideStats? _stats;

  public void Setup(FinishedRide ride, RideScene.RideStats? stats) { _ride = ride; _stats = stats; }

  public override void _Ready() {
    Layer = 20;
    var root = new Control { Theme = Ui.Theme };
    root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    root.AddChild(Ui.Background());
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(640, 0) };
    col.AddThemeConstantOverride("separation", 14);
    var saved = _ride is { Samples: > 0 };
    col.AddChild(Ui.Label(saved ? "Ride saved" : "Ride ended", "Mid"));
    if (_stats is { } s) {
      var head = new HBoxContainer(); head.AddThemeConstantOverride("separation", 16);
      var name = Ui.Label(s.WorkoutName ?? "Free ride", "Num"); // an imported workout's long name must not widen the card off screen
      name.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill; name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
      head.AddChild(name);
      if (s.Workout is { } ws) { // a ramp test ends by design, so a result counts as completing it
        var done = ws.ElapsedS >= ws.TotalS - 0.5 || ws.Ramp is { FtpW: > 0 };
        head.AddChild(Ui.Label(done ? "Workout completed" : $"Workout ended at {IntervalList.Clock(ws.ElapsedS)} / {IntervalList.Clock(ws.TotalS)}", "Num", done ? Ui.Ok : Ui.Warn));
      }
      col.AddChild(head);
      var grid = new GridContainer { Columns = 5 };
      grid.AddThemeConstantOverride("h_separation", 36);
      void Stat(string cap, string val) { var v = new VBoxContainer(); v.AddChild(Ui.Label(cap, "Cap")); v.AddChild(Ui.Label(val, "Big")); grid.AddChild(v); }
      var t = s.Elapsed;
      Stat("DISTANCE km", (s.DistanceM / 1000).ToString("0.00", Inv));
      Stat("TIME", $"{(int)t.TotalHours}:{t.Minutes:00}:{t.Seconds:00}");
      Stat("AVG POWER W", s.AvgPowerW.ToString("0", Inv));
      Stat("AVG HR bpm", s.AvgHr is { } h ? h.ToString("0", Inv) : "--");
      Stat("TSS", s.Tss is { } tss ? tss.ToString(Inv) : "--");
      col.AddChild(grid);
      if (s.Workout is { } w && w.Results.Any(r => r.RiddenS > 0)) col.AddChild(Intervals(w.Results));
    }
    col.AddChild(Ui.Label(saved ? _ride!.FitPath : "Too short to save (no samples recorded).", "Unit", wrap: true));
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
    if (saved) row.AddChild(Ui.Button("Open folder", () => OS.ShellOpen(System.IO.Path.GetDirectoryName(_ride!.FitPath)!), minW: 180));
    row.AddChild(Ui.Button("Back to menu", () => BackToMenu?.Invoke(), primary: true, minW: 220));
    col.AddChild(row);
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    center.AddChild(Ui.Card(col)); root.AddChild(center); AddChild(root);
  }

  // #, target, average, stars per ridden interval; the rows scroll past 6.
  static Control Intervals(IReadOnlyList<SegmentResult> results) {
    static HBoxContainer Row(string variation, string n, string target, string avg, string stars, Color? starC = null) {
      var h = new HBoxContainer(); h.AddThemeConstantOverride("separation", 16);
      foreach (var (text, w) in new[] { (n, 40), (target, 110), (avg, 110) }) {
        var l = Ui.Label(text, variation); l.CustomMinimumSize = new Vector2(w, 0); l.HorizontalAlignment = HorizontalAlignment.Right; h.AddChild(l);
      }
      var st = Ui.Label(stars, variation, starC); st.CustomMinimumSize = new Vector2(80, 0); st.HorizontalAlignment = HorizontalAlignment.Center; h.AddChild(st);
      return h;
    }
    var v = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ShrinkBegin }; v.AddThemeConstantOverride("separation", 4); // scrollbar beside the table
    v.AddChild(Row("Cap", "#", "TARGET", "AVERAGE", "STARS"));
    var rows = new VBoxContainer(); rows.AddThemeConstantOverride("separation", 2);
    foreach (var r in results.Where(r => r.RiddenS > 0)) // RiddenS 0: never started (closed by End)
      rows.AddChild(Row("Num", (r.Index + 1).ToString(Inv), r.TargetW is { } tw ? $"{tw} W" : "Free", r.AvgPowerW is { } a ? $"{a} W" : "--",
        r.TargetW is null ? "" : IntervalList.Stars(r.Stars), r.Stars > 0 ? Ui.Warn : null));
    var sc = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, CustomMinimumSize = new Vector2(0, Math.Min(rows.GetChildCount(), 6) * 34) }; // ~32 px row + 2 px gap
    sc.AddChild(rows); v.AddChild(sc);
    return v;
  }
}
