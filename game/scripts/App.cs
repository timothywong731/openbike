using Godot;
using OpenBike.Core.Camera;
using OpenBike.Core.Devices;
using OpenBike.Core.Diagnostics;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Rides;
using OpenBike.Core.Session;
using OpenBike.Core.Sync;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;
using OpenBike.World;

namespace OpenBike;

/// <summary>Autoload. Owns settings and the device connectors for the whole app lifetime (spec 6.1): one ReconnectLoop per connector,
/// connecting directly by saved address (never needs a scan hit). Rides reuse these; only app quit disposes them.
/// Also owns sync (M4): the upload queue, the DPAPI secret store, one HttpClient, the shared service clients and the SyncService loop.</summary>
public partial class App : Node {
  public const double NotFoundAfterS = 10;
  public static App I { get; private set; } = null!;

  /// <summary>One device slot: connector + its reconnect loop + how long it has been down.</summary>
  public sealed class Slot {
    internal IAsyncDisposable Device = null!; internal ReconnectLoop Loop = null!; internal Action Unsubscribe = null!; internal Func<LinkState> GetState = null!;
    public double DownS; public ulong Address; public string Name = ""; internal LinkState? Logged; internal bool NotFoundLogged;
    public LinkState State => GetState();
    public bool NotFound => DownS >= NotFoundAfterS;
  }

  internal static string? Arg(string[] a, string k) { var i = Array.IndexOf(a, k); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }

  public AppSettings Settings { get; private set; } = new();
  public string SettingsPath { get; private set; } = "";
  public string RidesDir { get; private set; } = "";
  public string WorkoutsDir { get; private set; } = "";
  /// <summary>The ramp test, then built-in and imported workouts (see LoadWorkouts).</summary>
  public IReadOnlyList<WorkoutEntry> Workouts { get; private set; } = [];
  public IDeviceScanner Scanner { get; } = Platform.CreateScanner();
  public IBikeConnector? Bike { get; private set; }
  public IHeartRateConnector? Hr { get; private set; }
  public Slot? BikeSlot { get; private set; }
  public Slot? HrSlot { get; private set; }
  /// <summary>Launch messages (recovered rides, skipped files); the start screen shows them as toasts.</summary>
  public List<(string Text, bool Error)> Startup { get; } = new();
  /// <summary>Toasts raised later, from any thread (the start screen shows them each frame).</summary>
  public System.Collections.Concurrent.ConcurrentQueue<(string Text, bool Error)> Notices { get; } = new();
  SimulatedBike? _sim; SimulatedHeartRate? _simHr;
  bool _disposed, _simPersisted;

  // Closing the window quits quietly too (QuitQuietly): the tree no longer quits on its own at the close request.
  public override void _EnterTree() { I = this; GetTree().AutoAcceptQuit = false; }

  /// <summary>One file per run in %APPDATA%\OpenBike\logs (last 10 kept); --ble-log-console mirrors lines to GD.Print.</summary>
  static void InitDiagLog(bool console) {
    try {
      var dir = System.IO.Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.ApplicationData), "OpenBike", "logs");
      System.IO.Directory.CreateDirectory(dir);
      foreach (var old in System.IO.Directory.GetFiles(dir, "ble-*.log").OrderByDescending(f => f).Skip(9)) try { System.IO.File.Delete(old); } catch { }
      var path = System.IO.Path.Combine(dir, $"ble-{DateTime.Now:yyyyMMdd-HHmmss}.log");
      var w = new System.IO.StreamWriter(new System.IO.FileStream(path, System.IO.FileMode.Create, System.IO.FileAccess.Write, System.IO.FileShare.ReadWrite)) { AutoFlush = true };
      DiagLog.Sink = line => { w.WriteLine(line); if (console) GD.Print("[ble] " + line); }; // DiagLog serializes calls
      LogPath = path;
    } catch (Exception e) { GD.PushWarning($"Diagnostics log unavailable: {e.Message}"); }
  }
  public static string? LogPath { get; private set; }

  public override void _Ready() {
    var args = OS.GetCmdlineUserArgs();
    InitDiagLog(args.Contains("--ble-log-console"));
    // Chunks stream in on worker threads with large mesh arrays: no blocking full GC mid-ride (a 100 ms frame), background ones only.
    System.Runtime.GCSettings.LatencyMode = System.Runtime.GCLatencyMode.SustainedLowLatency;
    SettingsPath = Arg(args, "--settings-path") ?? System.IO.Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.ApplicationData), "OpenBike", "settings.json");
    RidesDir = Arg(args, "--rides-dir") ?? System.IO.Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.MyDocuments), "OpenBike", "Rides");
    WorkoutsDir = Arg(args, "--workouts-dir") ?? System.IO.Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.MyDocuments), "OpenBike", "Workouts");
    if (LoadWorkouts() is { Count: > 0 and var n }) Startup.Add(($"{n} workout{(n == 1 ? "" : "s")} couldn't be read", true));
    if (!Workouts.Any(e => e.BuiltIn && !e.Workout.IsRampTest)) { // e.g. workouts/* missing from the export include_filter
      GD.PushWarning("No built-in workouts found in res://workouts");
      Startup.Add(("Built-in workouts are missing from this build", true));
    }
    Settings = SettingsStore.Load(SettingsPath, out var reset);
    if (reset) Startup.Add(("Settings were reset (couldn't read settings.json)", true));
    if (Settings.WorldDetail is null) // first start: a preset for the GPU, in memory until a settings save; a saved choice is never overridden
      Settings = Settings with { WorldDetail = GraphicsPreset.DefaultSetting((GpuType)(int)RenderingServer.GetVideoAdapterType()) };
    if (RelaunchForRenderer()) return;
    _simPersisted = Settings.UseSimulatedBike;
    if (args.Contains("--sim")) Settings = Settings with { UseSimulatedBike = true }; // in memory only, never saved
    InitSync(args);
    World = WorldLoader.ReadRideWorld(args.Contains("--legacy-world"), out var worldError); // dev --legacy-world: the M1 loop even with the network
    if (worldError is not null) Startup.Add((worldError, true));
    if (World.Chunks is not null) {
      foreach (var route in Settings.CustomRoutes ?? []) {
        if (route?.Id is null || !route.Id.StartsWith("custom-", StringComparison.Ordinal) || string.IsNullOrWhiteSpace(route.Name)
            || World.Routes.Any(t => t.RouteId == route.Id)) continue;
        try { AddTrack(route.ForLondon181()); }
        catch (ArgumentException) { Startup.Add(($"Saved route {route.Name} no longer fits this map.", true)); }
      }
    }
    _routeArg = Arg(args, "--route");
    if (World.Chunks is not null) RoamLoad = LoadRoam(World.World, Godot.FileAccess.GetFileAsString("res://assets/manifest/destinations.json"));
    // Dev overrides (hex, not saved): --bike-addr / --hr-addr
    ulong? Addr(string key, ulong? saved) {
      if (Arg(args, key) is not { } v) return saved;
      if (ulong.TryParse(v, System.Globalization.NumberStyles.HexNumber, null, out var x)) return x;
      Startup.Add(($"Ignoring bad {key} value '{v}'", true)); return saved;
    }
    var bikeAddr = Addr("--bike-addr", Settings.BikeAddress);
    var hrAddr = Addr("--hr-addr", Settings.HrAddress);
    DiagLog.Write($"App launch args=[{string.Join(' ', args)}] sim={Settings.UseSimulatedBike} bike={(bikeAddr is { } x1 ? x1.ToString("X12") : "none")} '{Settings.BikeName}' hr={(hrAddr is { } x2 ? x2.ToString("X12") : "none")} '{Settings.HrName}' hrLinkPreset='{Settings.HrLinkPreset}' renderer={RenderingServer.GetCurrentRenderingMethod()} graphics={Settings.WorldDetail} log={LogPath}");

    try {
      string? route = null; // the world parse (for the upload title) only when a ride was recovered
      foreach (var r in RideRecorder.RecoverPartials(RidesDir, (path, e) => Startup.Add(($"Could not recover {System.IO.Path.GetFileName(path)}: {e.Message}", true)))) {
        var stem = System.IO.Path.GetFileNameWithoutExtension(r.FitPath);
        Startup.Add(($"Recovered ride {RideDate(stem)} → saved", false));
        // ruling R6: queued like a normal ride (not when short or simulated; idempotent), with no hold: there is no summary to wait for
        RideSaved(stem, r.FitPath, RideTitle.For(route ??= Route().Name, null, null), r.DurationS, r.DistanceM, r.Simulated);
      }
    } catch (Exception e) { Startup.Add(($"Ride recovery failed: {e.Message}", true)); }

    if (bikeAddr is { } ba) AttachBike(ba);
    if (hrAddr is { } ha) AttachHr(ha);
  }

  /// <summary>True while this process hands over to a relaunch with the Graphics preset's renderer (Main then builds nothing).</summary>
  public bool Relaunching { get; private set; }

  /// <summary>Graphics Low runs the Mobile renderer, the rest Forward+ (GraphicsPreset). Godot picks it at start-up, so when the saved preset
  /// wants the other one this relaunches the game once with Godot's --rendering-method flag (RendererSwitch) and quits, before any device,
  /// ride file or upload is touched. It passes the process's whole command line: Godot drops the engine flags it consumed (--path,
  /// --resolution, ...) from OS.GetCmdlineArgs. A dev run that passes --rendering-method itself is never relaunched, nor is a harness run
  /// (RendererSwitch.IsHarness, e.g. --e2e, --perf, --auto-lap: its exit code and output are its own), nor the relaunched child.</summary>
  bool RelaunchForRenderer() {
    var running = RenderingServer.GetCurrentRenderingMethod();
    var wanted = GraphicsPreset.For(Settings.WorldDetail).Renderer;
    var cmd = System.Environment.GetCommandLineArgs()[1..];
    for (var i = 0; i + 1 < cmd.Length && cmd[i] != "--"; i++) // Godot has moved into the project folder: a relative --path would miss
      if (cmd[i] == "--path") cmd[i + 1] = ProjectSettings.GlobalizePath("res://");
    if (RendererSwitch.RelaunchArgs(running, wanted, cmd, OS.GetEnvironment(RendererSwitch.RelaunchedEnv) == "1") is not { } args) return false;
    OS.SetEnvironment(RendererSwitch.RelaunchedEnv, "1"); // CreateProcess inherits it: the child never relaunches
    var pid = OS.CreateProcess(OS.GetExecutablePath(), args);
    DiagLog.Write($"renderer {running}, Graphics {Settings.WorldDetail} wants {wanted}: relaunch [{string.Join(' ', args)}] -> pid {pid}");
    if (pid <= 0) return false; // could not start it: carry on as running
    Relaunching = true; GetTree().Quit();
    return true;
  }

  /// <summary>Local "yyyy-MM-dd HH:mm" of a ride from its file stem (UTC "yyyyMMdd-HHmmss", also the upload queue's ride id), else the stem.</summary>
  public static string RideDate(string stem) => DateTime.TryParseExact(stem, "yyyyMMdd-HHmmss", System.Globalization.CultureInfo.InvariantCulture,
    System.Globalization.DateTimeStyles.AssumeUniversal | System.Globalization.DateTimeStyles.AdjustToUniversal, out var d)
    ? d.ToLocalTime().ToString("yyyy-MM-dd HH:mm", System.Globalization.CultureInfo.InvariantCulture) : stem;

  // ---------- sync (M4): connect once, then rides upload in the background ----------
  public const string StravaIdKey = "strava.clientId", StravaSecretKey = "strava.clientSecret", IntervalsKey = "intervals.key";
  const string StravaTokensKey = "strava.tokens"; // written by StravaClient itself; dropped here when the API app changes
  public UploadQueue Uploads { get; private set; } = null!;
  public SyncService Sync { get; private set; } = null!;
  ISecretStore _secrets = new MemorySecretStore();
  readonly System.Net.Http.HttpClient _http = new() { Timeout = TimeSpan.FromSeconds(100) };
  /// <summary>Dev --sync-base: a loopback stub both clients talk to instead of Strava and intervals.icu.</summary>
  public Uri? SyncBase { get; private set; }
  /// <summary>Dev --allow-sim-uploads (only with --sync-base): simulated rides upload like real ones, for the sync e2e.</summary>
  public bool AllowSimUploads { get; private set; }
  public Uri? StravaOAuthBase => SyncBase is { } b ? new Uri(b, "oauth/") : null;
  /// <summary>The one Strava client (it caches tokens, so Connect and sync must share it); null until the API app's ID and secret are saved.</summary>
  public StravaClient? Strava { get; private set; }
  /// <summary>Null until an intervals.icu key is saved.</summary>
  public IntervalsClient? Intervals { get; private set; }

  /// <summary>Secrets and the queue live beside settings.json (%APPDATA%\OpenBike, or a dev --settings-path folder). Never in settings.json.</summary>
  void InitSync(string[] args) {
    var dir = System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(SettingsPath))!;
    if (Arg(args, "--sync-base") is { } sb) { if (DevSyncBase(args, sb, out var err) is { } u) SyncBase = u; else Startup.Add((err!, true)); }
    if (args.Contains("--allow-sim-uploads")) { // dev: only ever against a stub
      if (SyncBase is not null) AllowSimUploads = true; else Startup.Add(("Ignoring --allow-sim-uploads: it needs --sync-base", true));
    }
    // Not opening (locked file, DPAPI or its assembly missing): memory only this session, and the file is read again next launch.
    // A failed write: memory keeps the value, and the next write tries the file again. One toast either way.
    string? warn = null;
    _secrets = new FallbackSecretStore(() => Platform.CreateSecretStore(System.IO.Path.Combine(dir, "secrets.bin"), out warn), e => {
      GD.PushError($"Secret store unavailable: {e}");
      Notices.Enqueue(("Couldn't use secure storage — connections may not be remembered after you quit", true));
    });
    if (warn is not null) Startup.Add((warn, true));
    var qPath = System.IO.Path.Combine(dir, "uploads.json");
    try { Uploads = UploadQueue.Load(qPath, TimeProvider.System); }
    catch (Exception e) { // e.g. locked by antivirus: never save an empty queue over it
      // ponytail: this session's uploads live in a temp file; retry the load at launch if this ever shows up
      Startup.Add(($"Upload list couldn't be read ({e.Message}); this session's uploads won't be kept", true));
      Uploads = UploadQueue.Load(System.IO.Path.Combine(System.IO.Path.GetTempPath(), $"openbike-uploads-{Guid.NewGuid():N}.json"), TimeProvider.System);
    }
    if (Uploads.LoadWarning is { } qw) Startup.Add((qw, true));
    RebuildStrava();
    if (_secrets.Get(IntervalsKey) is { Length: > 0 } key) Intervals = new IntervalsClient(_http, key, SyncBase);
    Sync = new SyncService(Uploads, Uploader, TimeProvider.System);
    Sync.Start(TimeSpan.FromMinutes(5));
    System.Net.NetworkInformation.NetworkChange.NetworkAvailabilityChanged += OnNetworkChanged;
    DiagLog.Write($"Sync: queue {Uploads.Entries.Count} entries, strava={(Strava?.Tokens is null ? "no" : "yes")}/{Settings.StravaEnabled}, intervals={(Intervals is null ? "no" : "yes")}/{Settings.IntervalsEnabled}, base={SyncBase?.ToString() ?? "live"}");
  }

  /// <summary>Back online (raised on a pool thread; Kick is thread-safe): a sync pass now rather than at the next 5-min poll.</summary>
  void OnNetworkChanged(object? sender, System.Net.NetworkInformation.NetworkAvailabilityEventArgs e) { if (e.IsAvailable) Sync.Kick(); }

  /// <summary>SyncService's factory, called on its background thread: the client only when the service is configured and enabled;
  /// null leaves the entry Pending.</summary>
  IUploader? Uploader(SyncTarget t) => t switch {
    SyncTarget.Strava when Settings.StravaEnabled && Strava is { Tokens: not null } c => c,
    SyncTarget.Intervals when Settings.IntervalsEnabled => Intervals,
    _ => null,
  };

  void RebuildStrava() => Strava = _secrets.Get(StravaIdKey) is { Length: > 0 } id && _secrets.Get(StravaSecretKey) is { Length: > 0 } secret
    ? new StravaClient(_http, id, secret, _secrets, TimeProvider.System, SyncBase is { } b ? new Uri(b, "api/v3/") : null, StravaOAuthBase) : null;

  public string? Secret(string key) => _secrets.Get(key);

  /// <summary>Saves the Strava API app's Client ID and Secret and returns the shared client. Only a changed app makes a new client,
  /// and it drops the old app's tokens. Throws when the secrets file can't be written.</summary>
  public StravaClient SetStravaApp(string id, string secret) {
    if (Strava is null || id != _secrets.Get(StravaIdKey) || secret != _secrets.Get(StravaSecretKey)) {
      _secrets.Set(StravaTokensKey, null); _secrets.Set(StravaIdKey, id); _secrets.Set(StravaSecretKey, secret);
      RebuildStrava();
    }
    return Strava!;
  }

  /// <summary>Saves (or with null removes) the intervals.icu key and rebuilds its client. Throws when the secrets file can't be written.</summary>
  public IntervalsClient? SetIntervalsKey(string? key) {
    _secrets.Set(IntervalsKey, key);
    return Intervals = key is null ? null : new IntervalsClient(_http, key, SyncBase);
  }

  /// <summary>On after a successful Connect or key test: that service's Needs-reconnect uploads go back to Pending and sync runs now.
  /// Off after Disconnect or Remove.</summary>
  public void SetSyncEnabled(SyncTarget t, bool on) {
    Settings = t == SyncTarget.Strava ? Settings with { StravaEnabled = on } : Settings with { IntervalsEnabled = on }; Save();
    if (on) { Uploads.RequeueNeedsAuth(t); SaveQueue(); Sync.Kick(); }
  }
  public void SetAutoUpload(bool on) { Settings = Settings with { AutoUpload = on }; Save(); }
  public void RetryUpload(string rideId, SyncTarget t) { Uploads.Requeue(rideId, t); SaveQueue(); Sync.Kick(); }
  /// <summary>The summary closed: its title goes to the ride's uploads not done yet (Pending, Failed, Needs reconnect), and the Pending
  /// ones are due now (the hold from RideSaved ends). Failed and Needs-reconnect entries keep their state.</summary>
  public void ReleaseUploads(string rideId, string title) {
    if (!Uploads.Entries.Any(e => e.RideId == rideId && e.State != UploadState.Done)) return;
    Uploads.SetTitle(rideId, title); Uploads.Hold(rideId, DateTime.UtcNow); SaveQueue(); Sync.Kick();
  }
  /// <summary>Each minute while the summary is open: its held uploads stay held, so UploadHold only runs out after a crash.</summary>
  public void RenewUploadHold(string rideId) { if (Uploads.RenewHold(rideId, DateTime.UtcNow + RideSummary.UploadHold)) SaveQueue(); }
  void SaveQueue() { try { Uploads.Save(); } catch (Exception e) { GD.PushWarning($"Saving the upload list failed: {e.Message}"); } }
  /// <summary>Connected and switched on: sync uploads to it (otherwise its entries wait as Pending).</summary>
  public bool Connected(SyncTarget t) => Uploader(t) is not null;

  /// <summary>The ride-save path: queues the ride for every enabled service when "Upload rides automatically" is on (or
  /// <paramref name="force"/>: the summary's [Upload now]), and kicks sync. SyncService skips short and simulated rides. Never throws.</summary>
  /// <param name="hold">Not due before now + hold (the summary releases it on close: title first, then upload); null: at once.</param>
  public void RideSaved(string rideId, string fitPath, string title, double durationS, double distanceM, bool simulated, bool force = false, TimeSpan? hold = null) {
    var s = Settings;
    if (!s.AutoUpload && !force) return;
    var on = new List<SyncTarget>();
    if (s.StravaEnabled) on.Add(SyncTarget.Strava);
    if (s.IntervalsEnabled) on.Add(SyncTarget.Intervals);
    try { Sync.RideSaved(rideId, fitPath, title, durationS, distanceM, simulated && !AllowSimUploads, on, hold); }
    catch (Exception e) { GD.PushError($"Queueing the ride for upload failed: {e}"); }
  }

  /// <summary>(Re)loads the library: built-ins from res://workouts, imported files from WorkoutsDir (id "custom/&lt;file stem&gt;"),
  /// plus the ramp test. Returns what couldn't be read; each is also logged.</summary>
  public IReadOnlyList<string> LoadWorkouts() {
    var src = new List<WorkoutSource>(); var errors = new List<string>();
    foreach (var f in DirAccess.GetFilesAt("res://workouts").Where(f => f.EndsWith(".zwo", StringComparison.OrdinalIgnoreCase)))
      src.Add(new(System.IO.Path.GetFileNameWithoutExtension(f), Godot.FileAccess.GetFileAsString("res://workouts/" + f), true));
    try {
      if (System.IO.Directory.Exists(WorkoutsDir))
        foreach (var f in System.IO.Directory.GetFiles(WorkoutsDir, "*.zwo").Order())
          try { src.Add(new("custom/" + System.IO.Path.GetFileNameWithoutExtension(f), System.IO.File.ReadAllText(f), false)); }
          catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException) { errors.Add($"{System.IO.Path.GetFileName(f)}: {e.Message}"); }
    } catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException) { errors.Add($"{WorkoutsDir}: {e.Message}"); }
    var (entries, bad) = WorkoutLibrary.Load(src);
    errors.AddRange(bad);
    Workouts = [new WorkoutEntry("ramp-test", RampTest.Create(), true), .. entries];
    foreach (var e in errors) GD.PushWarning("Workout not loaded: " + e);
    return errors;
  }

  public override void _Process(double delta) {
    foreach (var (s, n) in new[] { (BikeSlot, "bike"), (HrSlot, "hr") }) if (s is not null) {
      var st = s.State; s.DownS = st == LinkState.Connected ? 0 : s.DownS + delta;
      if (s.Logged != st) { DiagLog.Write($"Slot[{n} {s.Address:X12}] state {s.Logged?.ToString() ?? "(initial)"} -> {st}"); s.Logged = st; }
      if (s.NotFound && !s.NotFoundLogged) { s.NotFoundLogged = true; DiagLog.Write($"Slot[{n} {s.Address:X12}] not found for {NotFoundAfterS}s (down {s.DownS:F1}s)"); }
      else if (!s.NotFound) s.NotFoundLogged = false;
    }
  }

  static Slot MakeSlot(string name, IAsyncDisposable dev, Func<CancellationToken, Task> connect, Func<LinkState> state, Action<Action<LinkState>> sub, Action<Action<LinkState>> unsub) {
    var s = new Slot { Device = dev, GetState = state, Loop = new ReconnectLoop(connect, TimeProvider.System, name) };
    sub(s.Loop.OnStateChanged); s.Unsubscribe = () => unsub(s.Loop.OnStateChanged);
    s.Loop.OnStateChanged(state()); // kick: the first attempt runs after 1 s, by address
    return s;
  }

  static void Release(Slot? s) {
    if (s is null) return;
    s.Unsubscribe(); s.Loop.Dispose();
    _ = Task.Run(async () => { try { await s.Device.DisposeAsync().ConfigureAwait(false); } catch (Exception e) { GD.PushWarning($"Device dispose failed: {e.Message}"); } });
  }

  void AttachBike(ulong addr) {
    var c = Platform.CreateBike(addr); Bike = c;
    BikeSlot = MakeSlot("bike " + addr.ToString("X12"), c, c.ConnectAsync, () => c.State, a => c.StateChanged += a, a => c.StateChanged -= a); BikeSlot.Address = addr;
  }
  void AttachHr(ulong addr) {
    var c = Platform.CreateHeartRate(addr, LinkPresets.Parse(Settings.HrLinkPreset, LinkPresets.HrDefault)); Hr = c;
    HrSlot = MakeSlot("hr " + addr.ToString("X12"), c, c.ConnectAsync, () => c.State, a => c.StateChanged += a, a => c.StateChanged -= a); HrSlot.Address = addr;
  }

  /// <summary>Explicit user pick: saves it and swaps the connector (the old one is disposed).</summary>
  public void SetBike(ulong addr, string name) {
    Release(BikeSlot); Bike = null; BikeSlot = null;
    Settings = Settings with { BikeAddress = addr, BikeName = name }; Save();
    AttachBike(addr);
  }
  public void SetHr(ulong addr, string name) {
    Release(HrSlot); Hr = null; HrSlot = null;
    Settings = Settings with { HrAddress = addr, HrName = name }; Save();
    AttachHr(addr);
  }
  public void SetProfile(Profile p) { Settings = Settings with { Profile = p }; Save(); }
  public void SetSimulated(bool on) { Settings = Settings with { UseSimulatedBike = on }; _simPersisted = on; Save(); }
  public void SetGhostReplay(GhostReplay r) { Settings = Settings with { GhostReplay = r.ToString() }; Save(); }
  /// <summary>Audio & world: saved, and the audio applies at once; the graphics and time of day when the next ride builds its world; the draft
  /// feel at once (a ride reads it every frame).</summary>
  public void SetAudioWorld(AppSettings s) {
    Settings = Settings with { MusicOn = s.MusicOn, MusicVolume = s.MusicVolume, EffectsVolume = s.EffectsVolume, AmbienceVolume = s.AmbienceVolume, WorldDetail = s.WorldDetail,
      TimeOfDay = s.TimeOfDay, Weather = s.Weather, DraftFeelPct = s.DraftFeelPct };
    Save(); AudioDirector.I?.ApplySettings(Settings);
  }
  /// <summary>The ride camera (Audio & world, or the ride's C key): saved; a ride reads it every frame.</summary>
  public void SetCameraView(CameraView v) { Settings = Settings with { CameraView = v.ToString() }; Save(); }
  public void SetMenuFlyover(bool on) { Settings = Settings with { MenuFlyover = on }; Save(); } // MenuFlyover follows it at once
  /// <summary>"Ride with" (BotPicker): "Off" | "Group" | "Company", and the pace group's level.</summary>
  public void SetRideWith(string botMode, double groupLevelWkg) { Settings = Settings with { BotMode = botMode, GroupLevelWkg = groupLevelWkg }; Save(); }

  void Save() { try { SettingsStore.Save(SettingsPath, Settings with { UseSimulatedBike = _simPersisted }); } catch (Exception e) { GD.PushError($"Saving settings failed: {e.Message}"); } }

  /// <summary>The world rides take place in, read at launch: the London network, or Regent's Park when it's missing or broken.</summary>
  public WorldLoader.RideWorld World { get; private set; } = null!;
  string? _routeArg; // dev --route <id>: this run only, never saved
  /// <summary>The route picked on the start screen (Regent's Park by default); safe off the main thread.</summary>
  public RouteTrack Route() { var w = World; return w.Routes[RouteList.Pick([.. w.Routes.Select(r => r.RouteId)], _routeArg ?? Settings.RouteId)]; }
  void AddTrack(NetworkRoute route) {
    var graph = World.Routes[0].Graph;
    var track = RouteTrack.Build(graph, graph.Plan(route));
    World = World with { Routes = [.. World.Routes, track] };
  }

  public void SaveRoute(NetworkRoute route) {
    AddTrack(route);
    Settings = Settings with { CustomRoutes = [.. Settings.CustomRoutes ?? [], route] };
    SetRoute(route.Id);
  }

  public void RemoveRoute(string id) {
    if (!id.StartsWith("custom-", StringComparison.Ordinal)) return;
    World = World with { Routes = [.. World.Routes.Where(t => t.RouteId != id)] };
    Settings = Settings with { CustomRoutes = [.. (Settings.CustomRoutes ?? []).Where(r => r?.Id != id)] };
    SetRoute(World.Routes[0].RouteId);
  }

  public void SetRoute(string id) { _routeArg = null; Settings = Settings with { RouteId = id }; Save(); }

  /// <summary>Roam: the network's own graph and the destinations ranked over it, built off the main thread at launch; null in the single-loop
  /// world. Faulted (and logged) when destinations.json can't be read: there are no roam rides then.</summary>
  public Task<(RoadGraph Graph, DestinationRanking Ranking)>? RoamLoad { get; private set; }
  /// <summary>Null until RoamLoad has finished, and without roam.</summary>
  public DestinationRanking? Ranking => RoamLoad is { IsCompletedSuccessfully: true } t ? t.Result.Ranking : null;
  /// <summary>A roam ride from destination <paramref name="fromId"/>, else (null or unreachable) the first reachable one by name; null until
  /// Ranking is ready, or when no destination is reachable.</summary>
  public RoamStart? Roam(string? fromId) {
    if (RoamLoad is not { IsCompletedSuccessfully: true } t) return null;
    var (g, r) = t.Result;
    return (r.Reachable.FirstOrDefault(d => d.Id == fromId) ?? r.Reachable.OrderBy(d => d.Name).FirstOrDefault()) is { } from ? new RoamStart(g, r, from) : null;
  }
  public void SetRoamFrom(string id) { Settings = Settings with { RoamFromId = id }; Save(); }

  // The ranking walks every destination over the whole graph: a moment's work, kept off the start screen's first frames.
  static Task<(RoadGraph, DestinationRanking)> LoadRoam(WorldData w, string json) => Task.Run(() => {
    try {
      var sw = System.Diagnostics.Stopwatch.StartNew();
      var g = RoadGraph.Load(w); var all = Destinations.Parse(json);
      var r = new DestinationRanking(g, all, m => GD.Print("[roam] " + m)); // a destination too far from every road is dropped, with its reason
      GD.Print($"[roam] {r.Reachable.Count} of {all.Count} destinations ranked in {sw.ElapsedMilliseconds} ms");
      return (g, r);
    } catch (Exception e) { GD.PushError($"Roam unavailable: {e}"); throw; }
  });

  /// <summary>Dev flags that save rides need an explicit --rides-dir under the temp folder, so they never write into the real Rides
  /// folder. Null when allowed, else the reason.</summary>
  public static string? DevRidesDirError(string[] args, string flag) => DevTempError(args, flag, "--rides-dir", "saves rides");

  /// <summary>Null when <paramref name="key"/> names a path under the temp folder, else why <paramref name="flag"/> refuses to run.</summary>
  static string? DevTempError(string[] args, string flag, string key, string why) {
    var tmp = System.IO.Path.TrimEndingDirectorySeparator(System.IO.Path.GetFullPath(System.IO.Path.GetTempPath())) + System.IO.Path.DirectorySeparatorChar;
    return Arg(args, key) is { } d && System.IO.Path.GetFullPath(d).StartsWith(tmp, StringComparison.OrdinalIgnoreCase)
      ? null : $"{flag} {why}: pass {key} under {tmp}";
  }

  /// <summary>Dev --sync-base: only an http(s) loopback URL, and only with a --settings-path under the temp folder (secrets and the queue
  /// live beside it), so a stub can never touch the real Strava tokens. Null with <paramref name="error"/> set when refused.</summary>
  public static Uri? DevSyncBase(string[] args, string value, out string? error) {
    error = !Uri.TryCreate(value.EndsWith('/') ? value : value + "/", UriKind.Absolute, out var u) || u.Scheme is not ("http" or "https") || !u.IsLoopback
      ? $"Ignoring --sync-base {value}: only a loopback URL (127.0.0.1 or localhost) is allowed"
      : DevTempError(args, "--sync-base", "--settings-path", "stores secrets");
    return error is null ? u : null;
  }

  /// <summary>Past efforts on the route, in the direction rides record (the start sample's), from rides of the same mode (real or simulated
  /// bike, ruling R8). Bad files are logged here; callers toast GhostErrorText.</summary>
  public static GhostIndex BuildGhostIndex(string ridesDir, RouteTrack t, bool simulated) {
    var sw = System.Diagnostics.Stopwatch.StartNew();
    var ix = GhostIndex.Build(ridesDir, t.RouteId, t.Sample(0).Dir, t.LengthM, simulated);
    GD.Print($"[ghosts] index built in {sw.ElapsedMilliseconds} ms: {ix.Efforts(1).Count} single-lap efforts, {ix.Errors.Count} unreadable");
    foreach (var e in ix.Errors) GD.PushWarning("Ride not used for ghosts: " + e);
    return ix;
  }
  /// <summary>Ruling R3: built when the race picker opens, at ride start and back at the menu (not at launch), off the main thread (world parse + every FIT).</summary>
  public Task<GhostIndex> GhostIndexAsync() { var (dir, sim) = (RidesDir, Settings.UseSimulatedBike); return Task.Run(() => BuildGhostIndex(dir, Route(), sim)); }
  public static string? GhostErrorText(IReadOnlyList<string> errors) =>
    errors.Count is > 0 and var n ? $"{n} ride{(n == 1 ? "" : "s")} couldn't be read for ghosts" : null;

  public bool CanRide => Settings.UseSimulatedBike || Bike is not null;

  /// <summary>Connectors for a ride: the simulated pair when the toggle is on (Up = +10 W, Shift+Down = -50 W; RideScene), else the saved devices.</summary>
  public (IBikeConnector Bike, IHeartRateConnector? Hr) RideDevices() {
    if (Settings.UseSimulatedBike) {
      if (_sim is null) {
        _sim = new SimulatedBike(TimeProvider.System) { Watts = 150 }; _simHr = new SimulatedHeartRate(_sim, TimeProvider.System);
        _sim.ConnectAsync(default).GetAwaiter().GetResult(); _simHr.ConnectAsync(default).GetAwaiter().GetResult();
      }
      return (_sim, _simHr);
    }
    return (Bike ?? throw new InvalidOperationException("No bike selected"), Hr);
  }

  /// <summary>Quits with the sound stopped first: every player stops (the music too, for good) and the tree quits a tenth of a second
  /// and two frames later. A stopped playback is let go by the audio server over its next mix and frame, which never come once the
  /// engine is shutting down: the playback and its stream outlive the engine (a perf run quitting mid-ride left up to 40 objects and 18
  /// streams, its bike and ambience loops and the music, "leaked at exit"; the menu's music alone is the "1 resources still in use at
  /// exit" every run that quit straight away ended with). Every quit goes through here: harness runs, and the window's close (_Notification).
  /// Wall clock, not a scene timer: the frame that saved a screenshot has a long delta, and a 0.1 s timer then fired on the next frame
  /// with the music still held (about half the menu captures leaked).</summary>
  public static void QuitQuietly(SceneTree tree, int code = 0) {
    GuardForQuit(); // first: a harness quit's two frames and the shutdown after them pump window messages (0.16 B2.11)
    AudioDirector.I?.Silence();
    foreach (var n in tree.Root.FindChildren("*", nameof(AudioStreamPlayer), true, false)) ((AudioStreamPlayer)n).Stop();
    foreach (var n in tree.Root.FindChildren("*", nameof(AudioStreamPlayer3D), true, false)) ((AudioStreamPlayer3D)n).Stop();
    var until = Time.GetTicksMsec() + 100; var frames = 0;
    void Tick() { if (++frames < 2 || Time.GetTicksMsec() < until) return; tree.ProcessFrame -= Tick; tree.Quit(code); }
    tree.ProcessFrame += Tick;
  }

  public override void _Notification(int what) {
    if (what != NotificationWMCloseRequest) return;
    try { Shutdown(); } finally { QuitQuietly(GetTree()); } // Main and a ride get the close request after App (autoloads first): they run before the quit
  }
  public override void _ExitTree() => Shutdown();

  void Shutdown() {
    if (_disposed) return;
    _disposed = true;
    GuardForQuit(); // first: the waits below pump window messages too
    var all = new List<IAsyncDisposable?> { _sim, _simHr };
    foreach (var s in new[] { BikeSlot, HrSlot }) if (s is not null) { s.Unsubscribe(); s.Loop.Dispose(); all.Add(s.Device); }
    System.Net.NetworkInformation.NetworkChange.NetworkAvailabilityChanged -= OnNetworkChanged;
    Sync?.Dispose(); // cancels an upload in flight (it stays Pending) and waits up to 2 s for the loop
    _http.Dispose();
    DisposeAll(all);
  }

  static void GuardForQuit() {
    try { Platform.GuardWindowForQuit(); }
    catch (Exception e) { GD.PushWarning($"Quit guard failed: {e.Message}"); } // best effort: the quit and the disposals still run
  }

  /// <summary>Starts every disposal off the Godot sync context, then waits once (about 2 s overall); failures are logged.</summary>
  public static void DisposeAll(IEnumerable<IAsyncDisposable?> items) {
    var tasks = items.Where(d => d is not null).Select(d => Task.Run(async () => {
      try { await d!.DisposeAsync().ConfigureAwait(false); } catch (Exception e) { GD.PushWarning($"Dispose failed: {e.Message}"); }
    })).ToArray();
    try { if (!Task.WaitAll(tasks, 2000)) GD.PushWarning("Device dispose timed out after 2 s"); } catch (Exception e) { GD.PushWarning($"Dispose wait failed: {e.Message}"); }
  }
}
