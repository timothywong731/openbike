using System.Globalization;
using Godot;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Rides;
using OpenBike.Core.Sync;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Shown after a ride: the workout name (or "Free ride", or the race line) and how it ended, distance, time, average power and HR, TSS,
/// a scrollable per-interval table for workouts (target, average, stars) or lap table for free rides and races (time, ghost or PB, delta, rank badge;
/// racing the bots, the standings first),
/// the FIT path, Open folder, Back to menu. Beside it, for a saved ride, the uploads card: the editable title, one status row per service
/// (or why the ride isn't uploaded) and [Upload to Strava manually]. The ride's uploads wait for this screen (UploadHold): Back to menu
/// gives them the edited title and starts them.</summary>
public partial class RideSummary : CanvasLayer {
  static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
  public event Action? BackToMenu;
  /// <summary>A row's [Connections]: open the Connections panel (above the summary).</summary>
  public event Action? OpenConnections;
  FinishedRide? _ride; RideScene.RideStats? _stats;
  /// <summary>The upload queue's ride id: the FIT file's stem.</summary>
  public string RideId { get; private set; } = "";
  LineEdit? _title; VBoxContainer? _uploads; string _shown = "";
  volatile bool _dirty; double _sinceRefresh, _sinceHold;

  public void Setup(FinishedRide ride, RideScene.RideStats? stats) { _ride = ride; _stats = stats; RideId = System.IO.Path.GetFileNameWithoutExtension(ride.FitPath); }

  /// <summary>The upload title before any edit: "OpenBike – [workout on |Ghost race · n laps on ]route".</summary>
  public static string DefaultTitle(RideScene.RideStats s) => RideTitle.For(s.RouteName, s.WorkoutName, s.Race?.Laps, s.Standings is not null);

  /// <summary>Why the ride isn't uploaded (UploadRules), else null. The dev --allow-sim-uploads lets a simulated ride through.</summary>
  static string? NoUploadReason(RideScene.RideStats s) => s.Simulated && !App.I.AllowSimUploads ? "Simulated ride — not uploaded"
    : !UploadRules.ShouldUpload(s.Elapsed.TotalSeconds, s.DistanceM, false) ? "Too short to upload" : null;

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
      var name = Ui.Label(s.Race is { } race ? RaceLine(race, s.Standings) : s.WorkoutName ?? "Free ride", "Num"); // an imported workout's long name must not widen the card off screen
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
      if (s.Standings is { } field) col.AddChild(Standings(field));
      if (s.Laps is { Count: > 0 } laps && (s.Standings is null || laps.Count > 1)) col.AddChild(Laps(laps, s.Race is not null, s.Standings is null ? 6 : 3));
    }
    col.AddChild(Ui.Label(saved ? _ride!.FitPath : "Too short to save (no samples recorded).", "Unit", wrap: true));
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
    if (saved) row.AddChild(Ui.Button("Open folder", () => OS.ShellOpen(System.IO.Path.GetDirectoryName(_ride!.FitPath)!), minW: 180));
    row.AddChild(Ui.Button("Back to menu", Close, primary: true, minW: 220));
    col.AddChild(row);
    var cards = new HBoxContainer(); cards.AddThemeConstantOverride("separation", 16); // side by side: the 720 px screen has no room below
    cards.AddChild(Ui.Card(col));
    if (saved && _stats is { } st) cards.AddChild(Ui.Card(UploadCard(st)));
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    center.AddChild(cards); root.AddChild(center); AddChild(root);
    App.I.Sync.Changed += OnSyncChanged;
  }

  public override void _ExitTree() => App.I.Sync.Changed -= OnSyncChanged;
  void OnSyncChanged() => _dirty = true; // background thread: no Godot calls here

  public override void _Process(double delta) { // on a change, and each second ("Uploading…" turns to "Queued…" by the clock)
    if ((_sinceHold += delta) >= 60) { _sinceHold = 0; App.I.RenewUploadHold(RideId); } // the title can still change: keep the hold
    if (!_dirty && (_sinceRefresh += delta) < 1) return;
    _dirty = false; _sinceRefresh = 0; RefreshUploads();
  }

  /// <summary>How long a saved ride's uploads wait for the summary to close (title first, then upload); renewed each minute while it is
  /// open. A safety net: after a crash or force-quit with the summary open they still go, once this runs out.</summary>
  public static readonly TimeSpan UploadHold = TimeSpan.FromMinutes(10);

  void Close() { ReleaseUploads(); BackToMenu?.Invoke(); }

  /// <summary>Leaving the summary (or quitting from it): the title as it stands goes to the waiting uploads, which start now.</summary>
  public void ReleaseUploads() { if (_title is not null) App.I.ReleaseUploads(RideId, Title()); }

  string Title() => _title!.Text.Trim() is { Length: > 0 } t ? t : DefaultTitle(_stats!);

  Control UploadCard(RideScene.RideStats s) {
    var v = new VBoxContainer { CustomMinimumSize = new Vector2(400, 0) }; v.AddThemeConstantOverride("separation", 10);
    v.AddChild(Ui.Label("UPLOADS", "Cap"));
    var tl = Ui.Label("Title"); tl.VerticalAlignment = VerticalAlignment.Center;
    _title = new LineEdit { Text = DefaultTitle(s), SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, Ui.MinTap) };
    var th = new HBoxContainer(); th.AddThemeConstantOverride("separation", 12); th.AddChild(tl); th.AddChild(_title); v.AddChild(th);
    _uploads = new VBoxContainer(); _uploads.AddThemeConstantOverride("separation", 6); v.AddChild(_uploads);
    v.AddChild(new Control { SizeFlagsVertical = Control.SizeFlags.ExpandFill });
    v.AddChild(Ui.Button("Upload to Strava manually", UploadManually)); // always: works with no API app, or when the API fails
    RefreshUploads();
    return v;
  }

  void UploadManually() { OS.ShellOpen("https://www.strava.com/upload/select"); Platform.RevealFile(_ride!.FitPath); }

  void UploadNow() {
    var s = _stats!;
    App.I.RideSaved(RideId, _ride!.FitPath, Title(), s.Elapsed.TotalSeconds, s.DistanceM, s.Simulated, force: true);
    RefreshUploads();
  }

  /// <summary>One row per service from the queue, rebuilt only when a row's text changes (a rebuild under a finger would drop the tap).</summary>
  void RefreshUploads() {
    if (_uploads is null || _stats is not { } s) return;
    var rows = new List<(string Text, Color Color, string? Btn, Action? Act)>();
    var entries = App.I.Uploads.Entries.Where(e => e.RideId == RideId).ToList();
    var targets = new[] { SyncTarget.Strava, SyncTarget.Intervals };
    if (NoUploadReason(s) is { } why) rows.Add((why, Colors.White, null, null));
    else if (entries.Count == 0 && !App.I.Settings.AutoUpload && targets.Any(App.I.Connected))
      rows.Add(("Auto-upload is off — upload from Connections", Colors.White, "Upload now", UploadNow));
    else foreach (var t in targets) {
      var (text, color, btn, act) = Status(t, entries.FirstOrDefault(e => e.Target == t));
      rows.Add(($"{(t == SyncTarget.Strava ? "Strava" : "intervals.icu")}: {text}", color, btn, act));
    }
    var key = string.Join("\n", rows.Select(r => r.Text + r.Btn));
    if (key == _shown) return;
    _shown = key;
    foreach (var c in _uploads.GetChildren()) { _uploads.RemoveChild(c); c.QueueFree(); }
    foreach (var (text, color, btn, act) in rows) {
      var l = Ui.Label(text, color: color, wrap: true); l.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill; l.VerticalAlignment = VerticalAlignment.Center;
      var h = new HBoxContainer { CustomMinimumSize = new Vector2(0, Ui.MinTap) }; h.AddThemeConstantOverride("separation", 12); h.AddChild(l);
      if (btn is not null) h.AddChild(Ui.Button(btn, act!, minW: 110));
      _uploads.AddChild(h);
    }
  }

  (string Text, Color Color, string? Btn, Action? Act) Status(SyncTarget t, UploadEntry? e) {
    var on = App.I.Connected(t);
    switch (e?.State) {
      case null: return on ? ("Not uploaded", Colors.White, "Upload now", UploadNow) : ("Not connected", Colors.White, null, null);
      case UploadState.Done:
        var url = e.RemoteId is not { } id ? null : t == SyncTarget.Strava ? $"https://www.strava.com/activities/{id}" : $"https://intervals.icu/activities/{id}";
        return ("Uploaded ✓", Ui.Ok, url is null ? null : "View", url is null ? null : () => OS.ShellOpen(url));
      case UploadState.Failed: return ($"Failed: {e.LastError}", Ui.Bad, "Retry", () => Retry(e));
      case UploadState.NeedsAuth:
        return (t == SyncTarget.Strava ? "Reconnect Strava" : "Check your intervals.icu API key", Ui.Warn, "Connections", () => OpenConnections?.Invoke());
      default: // Pending: sync skips a service that isn't connected (it waits); held until this screen closes; a retry waits out its backoff ([Retry]: now)
        return !on ? ("Not connected", Colors.White, null, null)
          : e.NextAttemptUtc <= DateTime.UtcNow ? ("Uploading…", Colors.White, null, null)
          : e.Attempts == 0 ? ("Uploads when you leave this screen", Colors.White, null, null) // never tried and not due: the UploadHold
          : ("Queued — will upload when online", Colors.White, "Retry", () => Retry(e));
    }
  }

  void Retry(UploadEntry e) { App.I.RetryUpload(e.RideId, e.Target); RefreshUploads(); }

  /// <summary>"Race: 2 laps · 12:41.2 · won by 8.4 s" (lost by; just the time without an opponent), or "Race: 2 laps · not finished";
  /// racing the bots, "Race the bots: 1 lap · 6:12.4 · 3rd of 8".</summary>
  static string RaceLine(RaceState r, IReadOnlyList<RaceEntry>? standings) {
    var line = (standings is null ? "Race: " : "Race the bots: ") + RacePicker.Laps(r.Laps);
    if (r.Result is not { } res) return line + " · not finished";
    line += " · " + RacePicker.LapTime(res.TimeS);
    if (standings is not null) return line + $" · {RiderList.Ordinal(RiderList.Place(standings))} of {standings.Count}";
    return res.GhostTimeS is not { } g ? line : line + (Hud.Won(res) ? " · won by " : " · lost by ") + Hud.Mag(g - res.TimeS);
  }

  /// <summary>Racing the bots: place, rider, finish time on the race clock ("racing" until they cross the line) and the gap to the winner.</summary>
  internal static Control Standings(IReadOnlyList<RaceEntry> st) => Table(
    [("#", 40, R), ("RIDER", 220, HorizontalAlignment.Left), ("TIME", 110, R), ("GAP", 100, R)],
    st.Select((e, i) => new Control[] {
      Ui.Label((i + 1).ToString(Inv), "Num"), Ui.Label(e.IsHuman ? "You" : e.Name, "Num", e.IsHuman ? Ui.Orange : null),
      Ui.Label(e.FinishS is { } f ? RacePicker.LapTime(f) : "racing", "Num", e.FinishS is null ? Ui.Idle : null),
      Ui.Label(i > 0 && e.FinishS is { } t && st[0].FinishS is { } w ? Hud.Signed(t - w) : "", "Num") }));

  const HorizontalAlignment R = HorizontalAlignment.Right, C = HorizontalAlignment.Center;

  // #, target, average, stars per ridden interval.
  static Control Intervals(IReadOnlyList<SegmentResult> results) => Table(
    [("#", 40, R), ("TARGET", 110, R), ("AVERAGE", 110, R), ("STARS", 80, C)],
    results.Where(r => r.RiddenS > 0).Select(r => new Control[] { // RiddenS 0: never started (closed by End)
      Ui.Label((r.Index + 1).ToString(Inv), "Num"), Ui.Label(r.TargetW is { } tw ? $"{tw} W" : "Free", "Num"), Ui.Label(r.AvgPowerW is { } a ? $"{a} W" : "--", "Num"),
      Ui.Label(r.TargetW is null ? "" : IntervalList.Stars(r.Stars), "Num", r.Stars > 0 ? Ui.Warn : null) }));

  /// <summary>Lap, time, the ghost's lap (a race) or the PB it was up against (free ride), the delta (green −, red +) and the rank badge.</summary>
  internal static Control Laps(IReadOnlyList<RideScene.LapRow> laps, bool race, int maxRows = 6) => Table(
    [("LAP", 48, R), ("TIME", 110, R), (race ? "GHOST" : "PB", 110, R), ("Δ", 110, R), ("RANK", 80, C)],
    laps.Select(l => {
      var d = l.TimeS - l.VsS is { } x ? Hud.Signed(x) : "--";
      return new Control[] { Ui.Label(l.Lap.ToString(Inv), "Num"), Ui.Label(RacePicker.LapTime(l.TimeS), "Num"), Ui.Label(l.VsS is { } v ? RacePicker.LapTime(v) : "--", "Num"),
        Ui.Label(d, "Num", d[0] == '−' ? Ui.Ok : d[0] == '+' ? Hud.Behind : null), Badge(l.Rank) };
    }), maxRows);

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

  // A Cap header row over rows of cells (column width; a label also takes the column's alignment); the rows scroll past maxRows.
  static Control Table((string Head, int W, HorizontalAlignment Al)[] cols, IEnumerable<Control[]> rows, int maxRows = 6) {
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
    var sc = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, CustomMinimumSize = new Vector2(0, Math.Min(body.GetChildCount(), maxRows) * 34) }; // ~32 px row + 2 px gap
    sc.AddChild(body); v.AddChild(sc);
    return v;
  }
}
