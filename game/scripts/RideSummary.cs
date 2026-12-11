using System.Globalization;
using Godot;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Rides;
using OpenBike.Core.Session;
using OpenBike.Core.Sync;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>The ride report, shown after a ride: one sheet over the blurred last frame of the ride, titled "Ride report". Under the title
/// the ride (the workout name, "Free ride" or the race line, and how it ended) and the route, then a strip of headline numbers (average
/// power, distance, time, kcal, TSS) and three tabs:
/// General: NP, kJ, max power, average HR and cadence; the per-interval table for workouts (target, average, stars) or the lap table for
/// free rides and races (time, ghost or PB, delta, rank badge; racing the bots, the standings first); the ride's screenshots (ShotStrip,
/// in the "Shots" box); [Open folder] (the FIT path as its
/// tooltip); and, for a saved ride, the uploads column: the editable title, one status row per service (or why the ride isn't uploaded)
/// and [Upload to Strava manually].
/// Timeline: power, cadence and heart rate over the ride (TimelineChart). Power curve: this ride's best power for 1 s to 1 h against the
/// all-time best of the saved rides (PowerCurveChart, loaded off the main thread) and the 5 s / 1 min / 5 min / 20 min table.
/// The numbers beyond the ride's stats come from its saved FIT (one record a second). The ride's uploads wait for this screen (UploadHold):
/// [Back to menu], the big button under the sheet, gives them the edited title and starts them.</summary>
public partial class RideSummary : CanvasLayer {
  static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
  public event Action? BackToMenu;
  /// <summary>A row's [Connections]: open the Connections panel (above the summary).</summary>
  public event Action? OpenConnections;
  FinishedRide? _ride; RideScene.RideStats? _stats; Image? _frame;
  /// <summary>The upload queue's ride id: the FIT file's stem.</summary>
  public string RideId { get; private set; } = "";
  /// <summary>General, Timeline, Power curve.</summary>
  public TabState Tabs { get; } = new("General", "Timeline", "Power curve");
  LineEdit? _title; VBoxContainer? _uploads; string _shown = "";
  volatile bool _dirty; double _sinceRefresh, _sinceHold;
  RideSeries? _series; PowerCurve? _curve; Task<PowerCurve>? _bestTask; PowerCurveChart? _curveChart; readonly List<Label> _bestCells = new();

  /// <param name="lastFrame">The ride's last frame, shown blurred behind the sheet; null: the sky background.</param>
  public void Setup(FinishedRide ride, RideScene.RideStats? stats, Image? lastFrame = null) {
    _ride = ride; _stats = stats; _frame = lastFrame; RideId = System.IO.Path.GetFileNameWithoutExtension(ride.FitPath);
  }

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
    root.AddChild(Backdrop());
    var saved = _ride is { Samples: > 0 };
    if (saved) {
      try { using var fs = System.IO.File.OpenRead(_ride!.FitPath); _series = RideSeries.FromFit(fs); _curve = PowerCurve.Of(_series.PowerW); }
      catch (Exception e) { GD.PushWarning($"Ride report: couldn't read {_ride!.FitPath}: {e.Message}"); } // the report shows "--"
      var (dir, sim) = (App.I.RidesDir, _ride!.Simulated);
      if (_curve is not null) _bestTask = Task.Run(() => PowerCurve.Load(dir, sim));
    }
    var vp = GetViewport().GetVisibleRect().Size;
    var pageH = Math.Clamp(vp.Y - 392, 300, 560); // the tab pages: the 1280x720 canvas (any 16:9 window, stretch canvas_items) leaves 328 px, a 16:10 one 408

    var body = new VBoxContainer(); body.AddThemeConstantOverride("separation", 10);
    if (_stats is { } s) {
      var head = new HBoxContainer(); head.AddThemeConstantOverride("separation", 16);
      var name = Ui.Label(s.Race is { } race ? RaceLine(race, s.Standings) : s.WorkoutName ?? "Free ride", "Num"); // an imported workout's long name must not widen the sheet
      name.SizeFlagsHorizontal = Control.SizeFlags.ExpandFill; name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
      head.AddChild(name);
      if (s.Workout is { } ws) { // a ramp test ends by design, so a result counts as completing it
        var done = ws.ElapsedS >= ws.TotalS - 0.5 || ws.Ramp is { FtpW: > 0 };
        head.AddChild(Ui.Label(done ? "Workout completed" : $"Workout ended at {IntervalList.Clock(ws.ElapsedS)} / {IntervalList.Clock(ws.TotalS)}", "Num", done ? Ui.Ok : Ui.Warn));
      }
      if (s.Race?.Result is { NewPb: true }) head.AddChild(Ui.Label("New personal best!", "Num", Ui.Ok));
      if (s.RouteName != "") head.AddChild(Ui.Label(s.RouteName, "Unit"));
      body.AddChild(head);
      body.AddChild(StatStrip(s));
    }
    var tabs = new CenterContainer(); tabs.AddChild(Ui.TabButtons(Tabs, pill: false, minW: 190)); body.AddChild(tabs);
    var pages = new Control { CustomMinimumSize = new Vector2(0, pageH) };
    Control[] pageViews = [General(saved), Timeline(), PowerCurvePage()];
    foreach (var pv in pageViews) { pv.SetAnchorsPreset(Control.LayoutPreset.FullRect); pages.AddChild(pv); }
    void Show(string _) { for (var i = 0; i < pageViews.Length; i++) pageViews[i].Visible = i == Tabs.Index; }
    Show(""); Tabs.Changed += Show;
    body.AddChild(pages);

    var bar = new PanelContainer();
    bar.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = Ui.TitleBar, CornerRadiusTopLeft = 12, CornerRadiusTopRight = 12, ContentMarginTop = 4, ContentMarginBottom = 6 });
    var title = Ui.Label("Ride report", "Mid"); title.HorizontalAlignment = HorizontalAlignment.Center; bar.AddChild(title);
    var margin = new MarginContainer();
    foreach (var (side, px) in new[] { ("left", 24), ("right", 24), ("top", 12), ("bottom", 16) }) margin.AddThemeConstantOverride("margin_" + side, px);
    margin.AddChild(body);
    var sheetCol = new VBoxContainer(); sheetCol.AddThemeConstantOverride("separation", 0); sheetCol.AddChild(bar); sheetCol.AddChild(margin);
    var sheet = new PanelContainer { CustomMinimumSize = new Vector2(Math.Min(vp.X - 48, Math.Max(1180, vp.X * 0.76f)), 0) };
    sheet.AddThemeStyleboxOverride("panel", Ui.Flat(Ui.Sheet, 12)); sheet.AddChild(sheetCol);

    var col = new VBoxContainer(); col.AddThemeConstantOverride("separation", 14);
    col.AddChild(sheet);
    var ok = new CenterContainer(); ok.AddChild(Ui.Hero("Back to menu", Close, minW: 360, minH: 60)); col.AddChild(ok);
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    center.AddChild(col); root.AddChild(center); AddChild(root);
    App.I.Sync.Changed += OnSyncChanged;
  }

  /// <summary>The ride's last frame, shrunk 16x (each halving averages 2x2 pixels) and stretched back with linear filtering: a soft blur
  /// behind the sheet. Without one (the dev harness), the menus' sky.</summary>
  Control Backdrop() {
    if (_frame is not { } img || img.IsEmpty()) return Ui.Background();
    for (var i = 0; i < 4 && img.GetWidth() >= 32; i++) img.ShrinkX2();
    var bg = new Control { MouseFilter = Control.MouseFilterEnum.Stop }; bg.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    var r = new TextureRect { Texture = ImageTexture.CreateFromImage(img), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
      StretchMode = TextureRect.StretchModeEnum.Scale, TextureFilter = CanvasItem.TextureFilterEnum.Linear, MouseFilter = Control.MouseFilterEnum.Ignore };
    r.SetAnchorsPreset(Control.LayoutPreset.FullRect); bg.AddChild(r);
    var dim = new ColorRect { Color = new Color(0.02f, 0.05f, 0.1f, 0.3f), MouseFilter = Control.MouseFilterEnum.Ignore }; dim.SetAnchorsPreset(Control.LayoutPreset.FullRect); bg.AddChild(dim);
    return bg;
  }

  // The headline numbers in one row: a big value with a small unit after it.
  Control StatStrip(RideScene.RideStats s) {
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 8);
    var t = s.Elapsed;
    var kj = _series is { } se ? RideMetrics.Kilojoules(se.PowerW) : (double?)null;
    (string V, string U)[] items = [
      (s.AvgPowerW.ToString("0", Inv), "W avg"), ((s.DistanceM / 1000).ToString("0.00", Inv), "km"),
      (t.TotalHours >= 1 ? $"{(int)t.TotalHours}:{t.Minutes:00}:{t.Seconds:00}" : $"{t.Minutes}:{t.Seconds:00}", "time"),
      (kj is { } k ? RideMetrics.Kcal(k).ToString("0", Inv) : "--", "kcal"), (s.Tss is { } tss ? tss.ToString(Inv) : "--", "TSS")];
    foreach (var (v, u) in items) {
      var h = new HBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, Alignment = BoxContainer.AlignmentMode.Center }; h.AddThemeConstantOverride("separation", 6);
      var big = Ui.Label(v); big.AddThemeFontSizeOverride("font_size", 46); h.AddChild(big);
      var unit = Ui.Label(u, "Num", new Color(1, 1, 1, 0.7f)); unit.SizeFlagsVertical = Control.SizeFlags.ShrinkEnd; unit.AddThemeConstantOverride("line_spacing", 0);
      var pad = new MarginContainer(); pad.AddThemeConstantOverride("margin_bottom", 8); pad.SizeFlagsVertical = Control.SizeFlags.ShrinkEnd; pad.AddChild(unit); h.AddChild(pad);
      row.AddChild(h);
    }
    return row;
  }

  Control General(bool saved) {
    var page = new HBoxContainer(); page.AddThemeConstantOverride("separation", 20);
    var left = new VBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill }; left.AddThemeConstantOverride("separation", 12);
    var grid = new GridContainer { Columns = 5 }; grid.AddThemeConstantOverride("h_separation", 32);
    void Stat(string cap, string val) { var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 0); v.AddChild(Ui.Label(cap, "Cap")); v.AddChild(Ui.Label(val, "Mid")); grid.AddChild(v); }
    var p = _series?.PowerW;
    var cad = _series?.CadenceRpm.Where(c => c > 0).ToArray();
    Stat("NP  W", p is not null && RideMetrics.NormalizedPower(p) is { } np ? np.ToString("0", Inv) : "--");
    Stat("ENERGY  kJ", p is not null ? RideMetrics.Kilojoules(p).ToString("0", Inv) : "--");
    Stat("MAX  W", p is { Length: > 0 } ? p.Max().ToString(Inv) : "--");
    Stat("AVG HR  bpm", _stats?.AvgHr is { } h ? h.ToString("0", Inv) : "--");
    Stat("CADENCE  rpm", cad is { Length: > 0 } ? cad.Average().ToString("0", Inv) : "--");
    left.AddChild(grid);
    if (_stats is { } s) {
      if (s.Workout is { } w && w.Results.Any(r => r.RiddenS > 0)) left.AddChild(Intervals(w.Results));
      if (s.Standings is { } field) left.AddChild(Standings(field));
      if (s.Laps is { Count: > 0 } laps && (s.Standings is null || laps.Count > 1)) left.AddChild(Laps(laps, s.Race is not null, s.Standings is null ? 5 : 3));
    }
    if (!saved) left.AddChild(Ui.Label("Too short to save (no samples recorded).", "Num", new Color(1, 1, 1, 0.7f)));
    else { var shots = new VBoxContainer { Name = "Shots" }; shots.AddChild(new ShotStrip(_ride!.FitPath)); left.AddChild(shots); } // the ride's screenshots
    var scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, SizeFlagsHorizontal = Control.SizeFlags.ExpandFill };
    left.SizeFlagsVertical = Control.SizeFlags.ExpandFill; scroll.AddChild(left); page.AddChild(scroll);
    if (saved && _stats is { } st2) {
      var up = new PanelContainer { CustomMinimumSize = new Vector2(420, 0) }; up.AddThemeStyleboxOverride("panel", Ui.Flat(new Color(1, 1, 1, 0.05f), 10, 16, 12));
      var col = UploadCard(st2); // the saved file under the uploads: [Open folder] (the full path as its tooltip)
      var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
      var open = Ui.Button("Open folder", () => OS.ShellOpen(System.IO.Path.GetDirectoryName(_ride!.FitPath)!), minW: 160); open.TooltipText = _ride!.FitPath; row.AddChild(open);
      var st = Ui.Label("Saved · " + System.IO.Path.GetFileName(_ride!.FitPath), "Unit"); st.VerticalAlignment = VerticalAlignment.Center; st.SizeFlagsVertical = Control.SizeFlags.Fill; row.AddChild(st);
      col.AddChild(row);
      up.AddChild(col); page.AddChild(up);
    }
    return page;
  }

  Control NoData() {
    var c = new CenterContainer();
    c.AddChild(Ui.Label(_ride is { Samples: > 0 } ? "The ride's data couldn't be read." : "Too short to save: no ride data.", "Num", new Color(1, 1, 1, 0.7f)));
    return c;
  }

  Control Timeline() {
    if (_series is not { PowerW.Length: > 1 } s) return NoData();
    var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 6);
    var chart = new TimelineChart(); chart.Set(s, App.I.Settings.Profile.FtpW); v.AddChild(chart);
    var foot = new HBoxContainer(); foot.AddThemeConstantOverride("separation", 16);
    var zv = new VBoxContainer(); zv.AddThemeConstantOverride("separation", 0); zv.AddChild(Ui.Label("TIME IN ZONE", "Cap"));
    var zs = new ZoneStrip { CustomMinimumSize = new Vector2(560, 42) }; zs.Set(ZoneStrip.RideSeconds(s.PowerW, App.I.Settings.Profile.FtpW)); zv.AddChild(zs); foot.AddChild(zv);
    var legend = new HBoxContainer { SizeFlagsHorizontal = Control.SizeFlags.ExpandFill, Alignment = BoxContainer.AlignmentMode.End }; legend.AddThemeConstantOverride("separation", 10);
    foreach (var (text, color, bar) in new[] { ("Power (zone colours)", Ui.ZoneColor(3), true), ("Cadence", Ui.Cadence, false), ("Heart rate", Ui.Heart, false) }) {
      legend.AddChild(new ColorRect { Color = color, CustomMinimumSize = new Vector2(bar ? 14 : 22, bar ? 14 : 3), SizeFlagsVertical = Control.SizeFlags.ShrinkCenter });
      legend.AddChild(Ui.Label(text, "Small")); legend.AddChild(new Control { CustomMinimumSize = new Vector2(14, 0) });
    }
    foot.AddChild(legend); v.AddChild(foot);
    return v;
  }

  Control PowerCurvePage() {
    if (_curve is null) return NoData();
    var page = new HBoxContainer(); page.AddThemeConstantOverride("separation", 20);
    _curveChart = new PowerCurveChart(); _curveChart.Set(_curve, null); page.AddChild(_curveChart);
    var side = new VBoxContainer { CustomMinimumSize = new Vector2(300, 0), Alignment = BoxContainer.AlignmentMode.Center }; side.AddThemeConstantOverride("separation", 8);
    var grid = new GridContainer { Columns = 3 }; grid.AddThemeConstantOverride("h_separation", 22); grid.AddThemeConstantOverride("v_separation", 8);
    foreach (var h in new[] { "BEST FOR", "THIS RIDE", "ALL TIME" }) grid.AddChild(Ui.Label(h, "Cap"));
    _bestCells.Clear();
    foreach (var d in PowerCurve.Headline) {
      grid.AddChild(Ui.Label(d < 60 ? $"{d} s" : $"{d / 60} min", "Num"));
      grid.AddChild(Ui.Label(_curve.At(d) is { } w ? $"{w:0} W" : "--", "Num", Ui.Orange));
      var b = Ui.Label("…", "Num", new Color("c9d1dc")); _bestCells.Add(b); grid.AddChild(b);
    }
    side.AddChild(grid);
    side.AddChild(Ui.Label("All time: your best over every saved ride" + (_ride!.Simulated ? " on the simulated bike." : "."), "Unit", wrap: true));
    side.AddChild(Ui.Label("Drag across the chart to read any duration.", "Unit", wrap: true));
    page.AddChild(side);
    return page;
  }

  /// <summary>Dev harness: the Power curve tab's chart (null without ride data).</summary>
  internal PowerCurveChart? CurveChart => _curveChart;

  /// <summary>The all-time best arrived (off the main thread): fill the chart and the table.</summary>
  void ShowBest(PowerCurve? best) {
    _curveChart?.Set(_curve!, best);
    for (var i = 0; i < _bestCells.Count; i++) _bestCells[i].Text = best?.At(PowerCurve.Headline[i]) is { } w ? $"{w:0} W" : "--";
  }

  public override void _ExitTree() => App.I.Sync.Changed -= OnSyncChanged;
  void OnSyncChanged() => _dirty = true; // background thread: no Godot calls here

  public override void _Process(double delta) { // on a change, and each second ("Uploading…" turns to "Queued…" by the clock)
    if (_bestTask is { IsCompleted: true } bt) { _bestTask = null; ShowBest(bt.IsCompletedSuccessfully ? bt.Result : null); }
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
    var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 10);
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

  // Strava's upload page, and the folder with the FIT and the ride's screenshots selected: no service's API takes photos from an app
  // (ShotStrip says so), so they go up by hand with the ride.
  void UploadManually() {
    OS.ShellOpen("https://www.strava.com/upload/select");
    Platform.RevealFiles([_ride!.FitPath, .. RideShotFiles.Of(RideShotFiles.StemOf(_ride.FitPath))]);
  }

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
      if (btn is not null) h.AddChild(Ui.Button(btn, act!, minW: 110, sfx: btn == "Connections" ? "" : null)); // that card plays ui_open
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
