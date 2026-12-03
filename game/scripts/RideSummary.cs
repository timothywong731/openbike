using System.Globalization;
using Godot;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Rides;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Shown after a ride: the workout name (or "Free ride", or the race line) and how it ended, distance, time, average power and HR, TSS,
/// a scrollable per-interval table for workouts (target, average, stars) or lap table for free rides and races (time, ghost or PB, delta, rank badge),
/// the FIT path, Open folder, Back to menu.</summary>
public partial class RideSummary : CanvasLayer {
  static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
  public event Action? BackToMenu;
  FinishedRide? _ride; RideScene.RideStats? _stats;

  public void Setup(FinishedRide ride, RideScene.RideStats? stats) { _ride = ride; _stats = stats; }

  public override void _Ready() {
    Layer = 20;
    AudioDirector.I?.SetMusicContext(MusicContext.Summary);
    var root = new Control { Theme = Ui.Theme };
    root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    root.AddChild(Ui.Background());
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(640, 0) };
    col.AddThemeConstantOverride("separation", 14);
    var saved = _ride is { Samples: > 0 };
    col.AddChild(Ui.Label(saved ? "Ride saved" : "Ride ended", "Mid"));
    if (_stats is { } s) {
      var head = new HBoxContainer(); head.AddThemeConstantOverride("separation", 16);
      var name = Ui.Label(s.Race is { } race ? RaceLine(race) : s.WorkoutName ?? "Free ride", "Num"); // an imported workout's long name must not widen the card off screen
      name.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill; name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
      head.AddChild(name);
      if (s.Workout is { } ws) { // a ramp test ends by design, so a result counts as completing it
        var done = ws.ElapsedS >= ws.TotalS - 0.5 || ws.Ramp is { FtpW: > 0 };
        head.AddChild(Ui.Label(done ? "Workout completed" : $"Workout ended at {IntervalList.Clock(ws.ElapsedS)} / {IntervalList.Clock(ws.TotalS)}", "Num", done ? Ui.Ok : Ui.Warn));
      }
      if (s.Race?.Result is { NewPb: true }) head.AddChild(Ui.Label("New personal best!", "Num", Ui.Ok));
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
      if (s.Laps is { Count: > 0 } laps) col.AddChild(Laps(laps, s.Race is not null));
    }
    col.AddChild(Ui.Label(saved ? _ride!.FitPath : "Too short to save (no samples recorded).", "Unit", wrap: true));
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
    if (saved) row.AddChild(Ui.Button("Open folder", () => OS.ShellOpen(System.IO.Path.GetDirectoryName(_ride!.FitPath)!), minW: 180));
    row.AddChild(Ui.Button("Back to menu", () => BackToMenu?.Invoke(), primary: true, minW: 220));
    col.AddChild(row);
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    center.AddChild(Ui.Card(col)); root.AddChild(center); AddChild(root);
  }

  /// <summary>"Race: 2 laps · 12:41.2 · won by 8.4 s" (lost by; just the time without an opponent), or "Race: 2 laps · not finished".</summary>
  static string RaceLine(RaceState r) {
    var line = "Race: " + RacePicker.Laps(r.Laps);
    if (r.Result is not { } res) return line + " · not finished";
    line += " · " + RacePicker.LapTime(res.TimeS);
    return res.GhostTimeS is not { } g ? line : line + (Hud.Won(res) ? " · won by " : " · lost by ") + Hud.Mag(g - res.TimeS);
  }

  const HorizontalAlignment R = HorizontalAlignment.Right, C = HorizontalAlignment.Center;

  // #, target, average, stars per ridden interval.
  static Control Intervals(IReadOnlyList<SegmentResult> results) => Table(
    [("#", 40, R), ("TARGET", 110, R), ("AVERAGE", 110, R), ("STARS", 80, C)],
    results.Where(r => r.RiddenS > 0).Select(r => new Control[] { // RiddenS 0: never started (closed by End)
      Ui.Label((r.Index + 1).ToString(Inv), "Num"), Ui.Label(r.TargetW is { } tw ? $"{tw} W" : "Free", "Num"), Ui.Label(r.AvgPowerW is { } a ? $"{a} W" : "--", "Num"),
      Ui.Label(r.TargetW is null ? "" : IntervalList.Stars(r.Stars), "Num", r.Stars > 0 ? Ui.Warn : null) }));

  /// <summary>Lap, time, the ghost's lap (a race) or the PB it was up against (free ride), the delta (green −, red +) and the rank badge.</summary>
  internal static Control Laps(IReadOnlyList<RideScene.LapRow> laps, bool race) => Table(
    [("LAP", 48, R), ("TIME", 110, R), (race ? "GHOST" : "PB", 110, R), ("Δ", 110, R), ("RANK", 80, C)],
    laps.Select(l => {
      var d = l.TimeS - l.VsS is { } x ? Hud.Signed(x) : "--";
      return new Control[] { Ui.Label(l.Lap.ToString(Inv), "Num"), Ui.Label(RacePicker.LapTime(l.TimeS), "Num"), Ui.Label(l.VsS is { } v ? RacePicker.LapTime(v) : "--", "Num"),
        Ui.Label(d, "Num", d[0] == '−' ? Ui.Ok : d[0] == '+' ? Hud.Behind : null), Badge(l.Rank) };
    }));

  static readonly Color[] Medals = [Ui.Warn, new("c9d1dc"), new("d9915a")]; // gold, silver, bronze
  /// <summary>"PB", "2nd" or "3rd" on a gold, silver or bronze pill; empty for any other rank (0 = the very first lap).</summary>
  static Control Badge(int rank) {
    var c = new CenterContainer();
    if (rank is < 1 or > 3) return c;
    var l = Ui.Label(rank == 1 ? "PB" : rank == 2 ? "2nd" : "3rd", "Small", Ui.Navy);
    l.AddThemeStyleboxOverride("normal", new StyleBoxFlat { BgColor = Medals[rank - 1], CornerRadiusTopLeft = 8, CornerRadiusTopRight = 8, CornerRadiusBottomLeft = 8,
      CornerRadiusBottomRight = 8, ContentMarginLeft = 10, ContentMarginRight = 10, ContentMarginTop = 1, ContentMarginBottom = 1 });
    c.AddChild(l);
    return c;
  }

  // A Cap header row over rows of cells (column width; a label also takes the column's alignment); the rows scroll past 6.
  static Control Table((string Head, int W, HorizontalAlignment Al)[] cols, IEnumerable<Control[]> rows) {
    HBoxContainer Row(Control[] cells) {
      var h = new HBoxContainer(); h.AddThemeConstantOverride("separation", 16);
      for (var i = 0; i < cells.Length; i++) {
        cells[i].CustomMinimumSize = new Vector2(cols[i].W, 0);
        if (cells[i] is Label l) l.HorizontalAlignment = cols[i].Al;
        h.AddChild(cells[i]);
      }
      return h;
    }
    var v = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ShrinkBegin }; v.AddThemeConstantOverride("separation", 4); // scrollbar beside the table
    v.AddChild(Row(cols.Select(c => (Control)Ui.Label(c.Head, "Cap")).ToArray()));
    var body = new VBoxContainer(); body.AddThemeConstantOverride("separation", 2);
    foreach (var r in rows) body.AddChild(Row(r));
    var sc = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, CustomMinimumSize = new Vector2(0, Math.Min(body.GetChildCount(), 6) * 34) }; // ~32 px row + 2 px gap
    sc.AddChild(body); v.AddChild(sc);
    return v;
  }
}
