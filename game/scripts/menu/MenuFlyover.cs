using System.Diagnostics;
using System.Globalization;
using Godot;
using OpenBike.Core.Menu;
using OpenBike.Core.World;
using OpenBike.World;

namespace OpenBike;

/// <summary>The live drone flight round London's landmarks behind the menu screens (FlyoverShots, FlyoverDirector). The world renders into
/// a SubViewport with its own World3D; every Ui.Background() (the menu's still) shows it through a View, faded over the still by the
/// director's alpha, so the still shows at once on launch, while a shot's ground streams in and between shots, and stacked menu screens
/// stay opaque. Made off the main thread (the landmark GLBs warmed, the kit, the roads, the streamer with its far ground and landmarks, the
/// sky), then added a piece a frame; the chunks stream round the camera (ChunkStreamer, its budgets), the next shot's start meanwhile.
/// One child of Main: the moment a RideScene enters Main, before the ride's _Ready builds its world, the whole flyover is freed; it is made
/// again once a menu background shows with no ride running. Off with Audio &amp; world's Menu flyover (freed a node a frame), in the
/// single-loop world, and in dev harness runs unless --flyover says otherwise.
/// Dev: --flyover off|random|&lt;shot id&gt; (one shot, looped), --flyover-seed n, --flyover-at s (that shot held at s seconds),
/// --flyover-shot &lt;png&gt; (once the shot is in: the window and, as &lt;png&gt;-raw.png, the flyover alone; then quits),
/// --flyover-perf s (frame times over s seconds of menu from launch: while it builds and while it flies; then quits),
/// --flyover-seq &lt;dir&gt; (every shot, or --flyover's one, held in turn at --flyover-seq-at's seconds, default 1,12.5,24, or every s
/// seconds with /s: the flyover alone saved as &lt;dir&gt;/&lt;shot&gt;-&lt;t&gt;.png; then quits),
/// --flyover-view e,n,groundH,lookUpM,bearingDeg,rangeM,heightM[,fovDeg] (one still shot, id "view", of any place: evidence captures; with
/// --flyover-shot and --flyover-at).</summary>
public partial class MenuFlyover : Node {
  /// <summary>The flyover's render size against the window's: full on Medium and up; half on Low (the mobile renderer, for slower PCs),
  /// where under the darkened menu the softer picture doesn't show and the GPU draws a quarter of the pixels.</summary>
  static float RenderScale => GraphicsPreset.For(App.I.Settings.WorldDetail).Renderer == GraphicsPreset.Mobile ? 0.5f : 1f;
  const double FreeBudgetMs = 1.5, WaitS = 1.5;
  static readonly string[] WarmDirs = ["res://assets/models/landmarks/", "res://assets/models/statues/"];
  static readonly List<View> Views = [];

  readonly string[] _args = OS.GetCmdlineUserArgs();
  bool _devOff, _broken; string? _fixed, _shotPng; double? _holdAt; int _seed; double _perfS;
  int _rides, _frames, _builds, _dirSeed;
  FlyoverShot[] _shots = FlyoverShots.London;
  FlyoverDirector Director() => new(_shots, _dirSeed, _fixed, _holdAt);
  Task<Parts?>? _making; double _makeStartMs, _wantedS; static volatile bool _abandon;
  SubViewport? _vp; Camera3D? _cam; ChunkStreamer? _streamer; FlyoverDirector? _dir; Origin _o = null!;
  readonly Queue<(string Name, Action Run)> _steps = new();
  Node? _dying; string _builtFor = "";

  /// <summary>What a worker makes, out of the tree; the main thread adds it a piece a frame.</summary>
  sealed record Parts(List<Resource> Warm, WorldKit Kit, Node3D World, ChunkStreamer Streamer, List<Node> Scenes, SkyLife Sky, double Ms) {
    /// <summary>Frees the pieces not added yet (the rest go with the viewport); the kit too if the streamer never went in (its _ExitTree
    /// disposes it).</summary>
    public void FreeLoose() {
      var kitHeld = Streamer.IsInsideTree();
      foreach (var n in Scenes.Append(Sky).Append(Streamer).Append(World)) if (IsInstanceValid(n) && n.GetParent() is null) n.Free();
      if (!kitHeld) Kit.Dispose();
    }
  }
  Parts? _parts;

  public override void _Ready() {
    Name = "MenuFlyover";
    var mode = App.Arg(_args, "--flyover");
    _devOff = mode is null ? _args.Any(RendererSwitch.IsHarness) : mode == "off"; // a capture or scripted run keeps the still unless asked
    _fixed = mode is null or "off" or "random" ? null : mode;
    if (App.Arg(_args, "--flyover-view") is { } view) {
      var v = view.Split(',').Select(x => double.Parse(x, CultureInfo.InvariantCulture)).ToArray();
      _shots = [new("view", "Evidence view", v[0], v[1], v[2], v[3], v[4], v[4], v[5], v[5], v[6], v[6], FovDeg: v.Length > 7 ? v[7] : 45)];
      (_fixed, _devOff) = ("view", false);
    }
    _seed = App.Arg(_args, "--flyover-seed") is { } s ? int.Parse(s, CultureInfo.InvariantCulture) : mode is null ? System.Environment.TickCount : 1;
    if (App.Arg(_args, "--flyover-at") is { } at) _holdAt = double.Parse(at, CultureInfo.InvariantCulture);
    _shotPng = App.Arg(_args, "--flyover-shot");
    if (App.Arg(_args, "--flyover-perf") is { } p) _perfS = double.Parse(p, CultureInfo.InvariantCulture);
    if (App.Arg(_args, "--flyover-seq") is { } dir) _seq = SeqPlan(dir, App.Arg(_args, "--flyover-seq-at") ?? "1,12.5,24");
    if (App.Arg(_args, "--flyover-cycle") is { } c) { // it rides and saves: only into scratch folders, as the e2e runs
      var err = App.DevRidesDirError(_args, "--flyover-cycle") ?? (App.Arg(_args, "--settings-path") is null ? "--flyover-cycle saves settings: pass a scratch --settings-path" : null);
      if (err is not null) { GD.PushError(err); App.QuitQuietly(GetTree(), 1); }
      else { _cycle = true; _ = Cycle(int.Parse(c, CultureInfo.InvariantCulture)); }
    }
    var main = GetParent();
    main.ChildEnteredTree += n => { if (n is RideScene) { _rides++; Release(now: true); StopMaking(); } }; // before the ride's _Ready builds its world
    main.ChildExitingTree += n => { if (n is RideScene) _rides--; };
    RenderingServer.FramePostDraw += FirstFrame;
  }

  void FirstFrame() { RenderingServer.FramePostDraw -= FirstFrame; GD.Print($"[flyover] first menu frame at {Time.GetTicksMsec()} ms"); }

  public override void _ExitTree() { // quitting: a worker still making waits (at most a few seconds, just after launch), then all goes
    Release(now: true); StopMaking();
  }

  /// <summary>Stops a worker making one at its next model and waits for it (the server's queue run meanwhile: its reads need it), so
  /// nothing it loads is shared with a ride's loading on the main thread (two threads instancing one cached GLB race in Godot's C# glue).</summary>
  void StopMaking() {
    if (_making is not { } t) return;
    _abandon = true;
    var sw = Stopwatch.StartNew();
    while (!t.IsCompleted && sw.Elapsed.TotalSeconds < 10) RenderingServer.ForceSync();
    if (!t.IsCompleted) { GD.PushWarning("[flyover] the worker still making it after 10 s is left to end on its own"); return; } // Made frees it whenever it ends
    if (t.IsCompletedSuccessfully) t.Result?.FreeLoose();
    _making = null;
    GD.Print($"[flyover] stopped making in {sw.Elapsed.TotalMilliseconds:0} ms");
  }

  string Key => $"{App.I.Settings.WorldDetail}/{App.I.Settings.TimeOfDay}/{App.I.Settings.Weather}";
  bool Enabled => !_devOff && !_broken && App.I.Settings.MenuFlyover && App.I.World.Chunks is not null;
  bool Wanted => Enabled && _rides == 0 && Views.Exists(v => v.IsVisibleInTree());

  public override void _Process(double delta) {
    if (++_frames < 3) return; // the menu's first frames first
    Perf(delta);
    var made = false;
    if (_making is { IsCompleted: true } done) { Made(done); made = true; } // nothing else that frame: its new viewport's first render
    else if (_making is not null && !_abandon && delta < 1.05 / 60) Pump(); // only into a frame with time to spare
    if (_dying is not null) FreeSome();
    if (_vp is not null && (!Wanted || Key != _builtFor)) Release(now: false); // hidden now, freed a node a frame
    _wantedS = Wanted ? _wantedS + delta : 0;
    if (_vp is null && _making is null && _dying is null && _wantedS > WaitS) Make(); // not for a menu passed through on the way to a ride
    var alpha = 0.0;
    if (_vp is not null && !made) alpha = Fly(delta);
    foreach (var v in Views) { v.Texture = alpha > 0 ? _vp!.GetTexture() : null; v.SelfModulate = new Color(1, 1, 1, (float)alpha); }
  }

  // ---------- making ----------
  void Make() {
    _builtFor = Key; _makeStartMs = Time.GetTicksMsec(); _abandon = false;
    _dirSeed = _seed + _builds++; // back from a ride, a new order
    var first = Director().Shot; // the sky starts round it
    _making = Task.Run(() => Parts0(first));
  }

  /// <summary>The first launch after an install reads every kit model's surfaces back from the RenderingServer (later ones read them from
  /// disk, AssetLibrary.OnDisk); from a worker each read waits for the main thread to run the server's queue, once a frame. Running it a few
  /// more times a frame, within a budget, halves that.</summary>
  static void Pump() {
    var sw = Stopwatch.StartNew();
    while (sw.Elapsed.TotalMilliseconds < PumpMs) RenderingServer.ForceSync();
    _frameNote += $"pump {sw.Elapsed.TotalMilliseconds:0.0} ms; ";
  }
  static string _frameNote = "";
  const double PumpMs = 3;

  // Worker: nothing here is in the tree. The landmark GLBs are loaded first so the hand-placed scenes' _Ready (main thread) instantiates
  // them from the cache instead of reading them.
  static Parts? Parts0(FlyoverShot first) {
    var sw = Stopwatch.StartNew();
    WorldKit? kit = null; var made = new List<Node>();
    AssetLibrary.Abandon = () => _abandon;
    try { return Parts1(first, sw, k => kit = k, made); }
    catch (Exception e) { // a ride started, or it failed: what was made goes now (made on this thread, never in the tree)
      foreach (var n in made) if (IsInstanceValid(n)) n.Free();
      kit?.Dispose();
      if (e is OperationCanceledException) return null;
      throw; // Made: the menu keeps its still
    }
    finally { AssetLibrary.Abandon = null; }
  }

  static Parts Parts1(FlyoverShot first, Stopwatch sw, Action<WorldKit> keep, List<Node> made) {
    static void Check() { if (_abandon) throw new OperationCanceledException(); }
    var warm = new List<Resource>();
    foreach (var dir in WarmDirs)
      foreach (var f in ResourceLoader.ListDirectory(dir).Where(f => f.EndsWith(".glb", StringComparison.Ordinal))) { Check(); warm.Add(GD.Load<PackedScene>(dir + f)); }
    warm.Add(GD.Load<Godot.Environment>(RideLook.Style)); RideLook.Lut(); // the light's own loads, off the main thread too
    var rw = App.I.World; var g = rw.Routes[0].Graph; var o = rw.World.Origin;
    var kit = new WorldKit(rw.Area); keep(kit);
    Check(); StreetKit.Warm(kit);
    Check(); var world = new Node3D { Name = "World" }; made.Add(world);
    WorldLoader.NetworkRoads(world, g, o, kit);
    world.AddChild(WorldLoader.Beyond(g.Nodes.Values.Min(n => n.H) - 30));
    Check(); var streamer = new ChunkStreamer(rw.Chunks!, g, kit) { CountHoles = false, MaxBuilding = 1 }; made.Add(streamer);
    var scenes = streamer.GetChildren().Where(c => c is not MeshInstance3D && c.Name != "Landmarks").ToList(); // the hand-placed scenes
    foreach (var c in scenes) { Check(); MakeAll(c); } // their content made here (under the streamer, which they read the kit from), not in _Ready
    foreach (var c in scenes) { streamer.RemoveChild(c); made.Add(c); } // each goes in on a frame of its own
    Check();
    var home = WorldFrame.ToLocal(first.E, first.N, first.GroundH, o.E, o.N);
    var sky = new SkyLife(WorldLoader.ReadLife(rw.Area), rw.World, new Vector3(home.X, home.Y, home.Z), WorldDetailLevel.For(App.I.Settings.WorldDetail));
    return new Parts(warm, kit, world, streamer, scenes, sky, sw.Elapsed.TotalMilliseconds);
  }

  static void MakeAll(Node n) { // children first, as _Ready runs
    foreach (var c in n.GetChildren()) MakeAll(c);
    switch (n) { case HeritageDressing h: h.Make(); break; case StatueDressing s: s.Make(); break; case RegentsDressing r: r.Make(); break; case PalaceDressing p: p.Make(); break; }
  }

  void Made(Task<Parts?> t) {
    _making = null;
    if (t.IsFaulted) { _broken = true; GD.PushError($"Menu flyover failed to build, the menu keeps its still: {t.Exception?.InnerException}"); return; }
    if (t.Result is not { } parts) { GD.Print("[flyover] abandoned while it was made"); return; }
    if (_abandon || !Wanted || Key != _builtFor) { parts.FreeLoose(); return; } // a ride started (or the setting changed) meanwhile
    GD.Print($"[flyover] made in {parts.Ms:0} ms on a worker ({Time.GetTicksMsec() - _makeStartMs:0} ms after it started)");
    var rw = App.I.World; _o = rw.World.Origin; _frameNote += "made; ";
    _dir = Director();
    _vp = new SubViewport { Name = "Flyover", OwnWorld3D = true, Size = RenderSize(), RenderTargetUpdateMode = SubViewport.UpdateMode.Always };
    AddChild(_vp); _parts = parts;
    // a piece a frame: the light and camera, the roads, the streamer (far ground, landmarks), each hand-placed scene, the sky
    _steps.Enqueue(("look", () => {
      var look = new Node3D { Name = "Look" }; _vp.AddChild(look);
      var (env, _) = RideLook.Build(look, App.I.Settings);
      Haze(env.Environment);
      look.AddChild(new NightLights()); // the night's lit windows and floodlights (nothing by day)
      _vp.AddChild(_cam = new Camera3D { Name = "Drone", Near = 1f, Far = 4000f, Current = true });
      Aim(_dir.Pose);
    }));
    _steps.Enqueue(("roads", () => _vp.AddChild(parts.World)));
    _steps.Enqueue(("streamer", () => parts.World.AddChild(_streamer = parts.Streamer)));
    foreach (var s in parts.Scenes) _steps.Enqueue((s.Name, () => parts.Streamer.AddChild(s)));
    _steps.Enqueue(("sky", () => _vp.AddChild(parts.Sky)));
    _steps.Enqueue(("warm", () => { parts.Warm.Clear(); _parts = null; })); // all in: the scenes hold the models they use
  }

  // The menu's haze: denser and nearer than a ride's (a rider sees down streets; a drone sees over the roofs to where the chunks end).
  static void Haze(Godot.Environment env) {
    env.FogDepthBegin = Math.Min(env.FogDepthBegin, 150); env.FogDepthEnd = Math.Min(env.FogDepthEnd, 1100); // a fog's own nearer haze stays
    env.FogDensity = Math.Max(env.FogDensity, 0.9f);
  }

  Vector2I RenderSize() => (Vector2I)((Vector2)GetWindow().Size * RenderScale).Max(new Vector2(64, 64));

  // ---------- flying ----------
  double Fly(double delta) {
    if (_steps.Count > 0) {
      var (name, run) = _steps.Dequeue(); var sw = Stopwatch.StartNew(); run(); _frameNote += $"step {name} {sw.Elapsed.TotalMilliseconds:0.0} ms; ";
      if (sw.Elapsed.TotalMilliseconds > 8) GD.Print($"[flyover] step {name} took {sw.Elapsed.TotalMilliseconds:0.0} ms");
      return 0;
    }
    var size = RenderSize(); if (_vp!.Size != size) _vp.Size = size;
    var paused = DisplayServer.WindowGetMode() == DisplayServer.WindowMode.Minimized || !GetWindow().HasFocus() && _shotPng is null && _perfS <= 0 && _seq is null && !_cycle;
    _vp.RenderTargetUpdateMode = paused ? SubViewport.UpdateMode.Disabled : SubViewport.UpdateMode.Always;
    if (paused) return _dir!.Alpha;
    var d = _dir!; var p = d.Pose;
    var next = d.Playing && d.Next != d.Shot ? d.Next.At(0) : (FlyoverPose?)null;
    _streamer!.Update(p.E, p.N, next is { } q ? (q.E, q.N) : null);
    if (_streamer.FrameLog != "") _frameNote += _streamer.FrameLog + "; ";
    var wasPlaying = d.Playing;
    d.Tick(delta, _streamer.ReadyAround(p.E, p.N));
    if (d.Playing && !wasPlaying) GD.Print($"[flyover] {d.Shot.Id} in at {Time.GetTicksMsec()} ms ({_streamer.Loads} chunks loaded, {_streamer.Unloads} dropped)");
    Aim(d.Pose);
    Shot();
    Seq();
    return d.Alpha;
  }

  void Aim(FlyoverPose p) {
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, _o.E, _o.N); return new Vector3(v.X, v.Y, v.Z); }
    _cam!.LookAtFromPosition(L(p.E, p.N, p.H), L(p.LookE, p.LookN, p.LookH), Vector3.Up);
    _cam.Fov = (float)p.FovDeg;
  }

  // ---------- letting go ----------
  /// <summary>Gives the flyover up: <paramref name="now"/> frees it at once (a ride is about to build its world); otherwise it is hidden
  /// now and freed a node a frame (the menu stays smooth).</summary>
  void Release(bool now) {
    _abandon = _making is not null; // a worker making one stops at its next model
    foreach (var v in Views) { v.Texture = null; v.SelfModulate = new Color(1, 1, 1, 0); }
    _steps.Clear(); _streamer = null; _cam = null; _dir = null;
    _parts?.FreeLoose(); _parts = null;
    if (_vp is not null) { _vp.RenderTargetUpdateMode = SubViewport.UpdateMode.Disabled; _dying ??= _vp; _vp = null; } // one at a time: Make waits for it
    if (now && _dying is not null) { RemoveChild(_dying); _dying.Free(); _dying = null; }
  }

  void FreeSome() { // leaves first, so no free takes long; the streamer goes last of its own, and with it the kit (its _ExitTree)
    var sw = Stopwatch.StartNew();
    while (_dying is not null && sw.Elapsed.TotalMilliseconds < FreeBudgetMs) {
      var n = _dying; while (n.GetChildCount() > 0) n = n.GetChild(n.GetChildCount() - 1);
      if (n == _dying) _dying = null;
      n.GetParent().RemoveChild(n); n.Free();
    }
  }

  // ---------- dev ----------
  double _shotWait;
  void Shot() {
    if (_shotPng is null || _dir is not { Alpha: >= 1 }) return;
    if ((_shotWait += GetProcessDeltaTime()) < 1.5) return; // the TAA, fades and LOD settle
    var png = System.IO.Path.GetFullPath(_shotPng); _shotPng = null;
    System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(png)!);
    GetViewport().GetTexture().GetImage().SavePng(png);
    _vp!.GetTexture().GetImage().SavePng(png[..^4] + "-raw.png");
    GD.Print($"[flyover] shot {_dir.Shot.Id} at {_dir.T:0.0} s saved: {png}");
    App.QuitQuietly(GetTree());
  }

  Queue<(string Id, double T, string Png)>? _seq; double _seqWait; string? _seqFor;
  Queue<(string Id, double T, string Png)> SeqPlan(string dir, string at) {
    var q = new Queue<(string, double, string)>();
    foreach (var shot in _shots.Where(s => _fixed is null || s.Id == _fixed)) {
      var ts = at.StartsWith('/') ? Enumerable.Range(0, (int)(shot.DurationS / double.Parse(at[1..], CultureInfo.InvariantCulture)) + 1)
          .Select(i => i * double.Parse(at[1..], CultureInfo.InvariantCulture)) : at.Split(',').Select(t => double.Parse(t, CultureInfo.InvariantCulture));
      foreach (var t in ts) q.Enqueue((shot.Id, t, System.IO.Path.Combine(System.IO.Path.GetFullPath(dir), $"{shot.Id}-{t:00.0}.png")));
    }
    return q;
  }
  void Seq() {
    if (_seq is not { Count: > 0 } q) return;
    var (id, t, png) = q.Peek();
    if (_seqFor != png) { _dir = new FlyoverDirector(_shots, 1, id, t); _seqFor = png; _seqWait = 0; return; }
    if (!_dir!.Playing || (_seqWait += GetProcessDeltaTime()) < 0.8) return; // its ground in, the TAA and fades settled
    System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(png)!);
    _vp!.GetTexture().GetImage().SavePng(png); q.Dequeue();
    GD.Print($"[flyover] seq {id} at {t:0.0} s saved: {png}");
    if (q.Count == 0) App.QuitQuietly(GetTree());
  }

  // --flyover-cycle n (with --sim, a scratch --settings-path and --rides-dir): n times, once the flyover flies, the Ride button, a few
  // seconds' ride, End ride and the report's OK, with the tree's and the GPU's counts each time it flies (the flyover freed for the ride
  // and made again after it); then quits. A step that fails prints [flyover-cycle] FAIL and quits with 1.
  bool _cycle;
  async Task Cycle(int n) {
    var tree = GetTree();
    try { await CycleSteps(tree, n); }
    catch (Exception e) { GD.PrintErr($"[flyover-cycle] FAIL {e.GetType().Name}: {e.Message}"); App.QuitQuietly(tree, 1); return; }
    App.QuitQuietly(tree);
  }
  async Task CycleSteps(SceneTree tree, int n) {
    async Task Until(Func<bool> ok) { var t0 = Time.GetTicksMsec(); while (!ok() && Time.GetTicksMsec() - t0 < 120_000) await ToSignal(tree, SceneTree.SignalName.ProcessFrame); }
    async Task Wait(double s) => await ToSignal(tree.CreateTimer(s), SceneTreeTimer.SignalName.Timeout);
    void Press(Func<string, bool> text) => tree.Root.FindChildren("*", "Button", true, false).OfType<Button>().First(b => b.IsVisibleInTree() && text(b.Text))
      .EmitSignal(BaseButton.SignalName.Pressed);
    async Task Counts(string when) {
      Main.CollectForCounts(); // as the e2e counts
      for (var k = 0; k < 3; k++) await ToSignal(tree, SceneTree.SignalName.ProcessFrame);
      GD.Print($"[flyover-cycle] {when}: nodes {tree.GetNodeCount()}, objects {Performance.GetMonitor(Performance.Monitor.ObjectCount)}, orphans "
        + $"{Performance.GetMonitor(Performance.Monitor.ObjectOrphanNodeCount)}, video memory {RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.VideoMemUsed) / 1048576} MB, flyover {(_vp is null ? "freed" : "in")}");
    }
    for (var i = 0; ; i++) {
      await Until(() => _dir is { Playing: true, T: > 2 });
      await Counts(i == 0 ? "flying" : $"flying again after ride {i}");
      if (i == n) break;
      Press(t => t.StartsWith("Ride ", StringComparison.Ordinal));
      await Until(() => _rides > 0); await Wait(8);
      await Counts($"riding {i + 1}");
      Input.ParseInputEvent(new InputEventKey { Keycode = Godot.Key.Escape, Pressed = true }); await Wait(1);
      Press(t => t == "End ride"); await Wait(2);
      Press(t => t == "OK"); // the ride report's
    }
  }

  double _perfT; readonly List<double> _built = [], _flying = []; double _draws; ulong _last;
  TimeSpan _gcPause; int _gc2;
  readonly List<string> _slow = []; double _gpu, _gpuMax; int _gpuN;
  void Perf(double delta) {
    if (_perfS <= 0) { _frameNote = ""; return; } // a frame's notes, kept only for --flyover-perf's slow frames
    var now = Time.GetTicksUsec(); var dt = _last == 0 ? 0 : (now - _last) / 1e6; _last = now;
    if (dt == 0) return;
    _perfT += dt;
    var root = GetViewport().GetViewportRid(); RenderingServer.ViewportSetMeasureRenderTime(root, true);
    if (dt > 0.033 && _slow.Count < 400) _slow.Add($"[flyover-perf] slow frame {dt * 1000:0.0} ms at {Time.GetTicksMsec()} ms ({_dir?.Shot.Id} t {_dir?.T:0.0}): "
      + $"GC pause {(GC.GetTotalPauseDuration() - _gcPause).TotalMilliseconds:0.0} ms (gen2 {GC.CollectionCount(2) - _gc2}), frame setup {RenderingServer.GetFrameSetupTimeCpu():0.0} ms, "
      + $"window CPU {RenderingServer.ViewportGetMeasuredRenderTimeCpu(root):0.0} GPU {RenderingServer.ViewportGetMeasuredRenderTimeGpu(root):0.0} ms; that frame {_frameNote}");
    _frameNote = ""; _gcPause = GC.GetTotalPauseDuration(); _gc2 = GC.CollectionCount(2);
    if (_vp is not null) { RenderingServer.ViewportSetMeasureRenderTime(_vp.GetViewportRid(), true); var gpu = RenderingServer.ViewportGetMeasuredRenderTimeGpu(_vp.GetViewportRid()); if (_dir is { Playing: true }) { _gpu += gpu; _gpuN++; _gpuMax = Math.Max(_gpuMax, gpu); } }
    if (_dir is { Playing: true } || _flying.Count > 0) { _flying.Add(dt); _draws += RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalDrawCallsInFrame); }
    else _built.Add(dt);
    if (_perfT < _perfS) return;
    _perfS = 0;
    static string Stats(List<double> l) {
      if (l.Count == 0) return "no frames";
      var s = l.Order().ToList();
      return $"{l.Count} frames over {l.Sum():0.0} s: {l.Count / l.Sum():0.0} fps, median {1 / s[s.Count / 2]:0.0} fps, 1% low {1 / s[(int)(s.Count * 0.99)]:0.0} fps, max frame {s[^1] * 1000:0.0} ms, over 33 ms {l.Count(d => d > 1 / 30.0)}, over 50 ms {l.Count(d => d > 0.05)}";
    }
    GD.Print($"[flyover-perf] {RenderingServer.GetCurrentRenderingMethod()}, graphics {App.I.Settings.WorldDetail}, window {GetWindow().Size}, flyover {(_vp?.Size.ToString() ?? "off")}");
    foreach (var l in _slow) GD.Print(l);
    if (_streamer is not null) foreach (var e in _streamer.Events.Where(e => e.Contains("slow"))) GD.Print("[flyover-perf] chunks " + e);
    GD.Print($"[flyover-perf] building: {Stats(_built)}");
    GD.Print($"[flyover-perf] flyover GPU {(_gpuN > 0 ? _gpu / _gpuN : 0):0.0} ms/frame, longest {_gpuMax:0.0} ms");
    GD.Print($"[flyover-perf] flying: {Stats(_flying)}; {(_flying.Count > 0 ? _draws / _flying.Count : 0):0} draw calls/frame; chunks {_streamer?.Loads} loaded, {_streamer?.Unloads} dropped, longest chunk step {_streamer?.MaxStepMs:0.0} ms");
    App.QuitQuietly(GetTree());
  }

  /// <summary>Audio &amp; world's "Menu flyover" switch beside <paramref name="music"/> on one row (the card already fills 720p). Off: the
  /// menus keep their still; the flyover follows at once (Wanted).</summary>
  public static Control ToggleRow(Control music) {
    var fly = new CheckButton { Text = "Menu flyover", ButtonPressed = App.I.Settings.MenuFlyover, CustomMinimumSize = new Vector2(0, Ui.MinTap),
      FocusMode = music.FocusMode }; // as Music's
    fly.Toggled += on => { App.I.SetMenuFlyover(on); AudioDirector.I?.PlaySting("ui_toggle", Ui.UiDb); };
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 48);
    row.AddChild(music); row.AddChild(fly);
    return row;
  }

  /// <summary>The flyover inside one menu background (Ui.Background adds it): full rect, under the background's own children, darkened
  /// toward the edges so the menu's white text stays readable over moving footage. Its alpha is the flyover's; without one it draws nothing.</summary>
  public partial class View : TextureRect {
    static ShaderMaterial? _shade;
    public View() {
      Name = "Flyover"; MouseFilter = MouseFilterEnum.Ignore; ExpandMode = ExpandModeEnum.IgnoreSize; StretchMode = StretchModeEnum.KeepAspectCovered;
      TextureFilter = TextureFilterEnum.Linear; SelfModulate = new Color(1, 1, 1, 0);
      Material = _shade ??= new ShaderMaterial { Shader = new Shader { Code = """
        shader_type canvas_item;
        // The flyover under the menus: a little darker overall, more toward the edges and most along the top and bottom bars (the tabs,
        // the tagline and the footer buttons), so white text reads over moving footage.
        uniform float dim = 0.22;
        uniform float edge = 0.45;
        uniform float bars = 0.4;
        void fragment() {
          float v = smoothstep(0.25, 0.8, length((UV - 0.5) * vec2(1.0, 0.85)));
          float b = max(smoothstep(0.78, 0.98, UV.y), 0.6 * smoothstep(0.16, 0.0, UV.y));
          COLOR.rgb *= (1.0 - dim) * (1.0 - edge * v) * (1.0 - bars * b);
        }
        """ } };
      SetAnchorsPreset(LayoutPreset.FullRect);
    }
    public override void _EnterTree() => Views.Add(this);
    public override void _ExitTree() => Views.Remove(this);
  }
}
