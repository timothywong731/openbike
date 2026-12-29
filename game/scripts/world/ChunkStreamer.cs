using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Streams a network area's 500 m chunks around the rider: those within 1.2 km load, those beyond 1.6 km unload, and between
/// the two a chunk stays as it is (ChunkIndex.Plan). A chunk is read and its meshes built on a worker thread; its nodes are then added on
/// the main thread a few per frame, within a 3 ms budget, nearest chunk first. Unloading is spread the same way: at most one chunk is
/// dropped a frame, hidden at once and freed a node at a time within 1.5 ms a frame. The ride starts only once LoadAround has built
/// every chunk in range of the start, and at riding speed the 1.2 km lead is minutes, so the ground under the rider is always there.
/// The network's own roads are drawn whole (WorldLoader.NetworkRoads), never waiting for a chunk; so are the area's landmarks, each shown
/// while it is in view (Landmarks.InView), whether or not a chunk covers it, and the far ground (WorldLoader.Far) under and past them.</summary>
public partial class ChunkStreamer : Node3D {
  const double BudgetMs = 3, FreeBudgetMs = 1.5, RetryS = 5;
  const int MaxTries = 3; // builds of one chunk before giving up on it
  /// <summary>Chunks read and built at once on worker threads (the menu flyover takes 1: its meshes reach the GPU on the main thread).</summary>
  public int MaxBuilding { get; init; } = 2;

  readonly ChunkIndex _ix; readonly string _dir; readonly WorldKit _kit; readonly GraphEdge[] _edges;
  readonly LineIndex _roads = new();
  readonly System.Collections.Concurrent.ConcurrentDictionary<string, (Heightmap Hm, byte[] Cover)> _ground = new();
  readonly bool _banners = WorldDetailLevel.For(App.I.Settings.WorldDetail).Banners; // lamp-post banners, as the single loop's
  readonly Dictionary<string, Node3D?> _present = new();             // loaded or on its way (null until its first step has run)
  readonly Dictionary<string, Task<Steps>> _building = new();
  readonly List<Task> _inFlight = new();                              // every build started, dropped ones too, until it ends (_ExitTree waits)
  volatile bool _closing;                                             // _ExitTree: a build still running stops at its next stage
  readonly List<(string Id, Steps Steps, int Next)> _adding = new();   // built: their nodes go in, a few per frame
  readonly Dictionary<string, (int Tries, double RetryAtS)> _failed = new();
  readonly Queue<Node3D> _dying = new();                              // dropped: hidden, freed a node at a time
  readonly Stopwatch _sw = new();
  readonly List<(Landmark Mark, Node3D Node)> _landmarks;
  double _e, _n;

  /// <summary>Chunks added and dropped so far, and the longest single main-thread step (ms): the --perf log prints them.</summary>
  public int Loads { get; private set; }
  public int Unloads { get; private set; }
  public double MaxStepMs { get; private set; }
  public double MaxFrameMs { get; private set; }
  public double MaxFreeMs { get; private set; }
  /// <summary>Chunk builds that failed (each is left out and retried): the lane check fails on any.</summary>
  public int Failures { get; private set; }
  /// <summary>Frames the rider spent on a chunk whose nodes weren't all in yet (a hole could show): should stay 0.</summary>
  public int Holes { get; private set; }
  /// <summary>This frame's main-thread work (ms) and what it was, for the --perf log's slow frames.</summary>
  public double FrameMs { get; private set; }
  public string FrameLog { get; private set; } = "";
  /// <summary>Loads and drops, with the wall clock: kept, not printed (a print mid-ride can block on the console pipe for milliseconds).</summary>
  public List<string> Events { get; } = new();
  /// <summary>Optional per-chunk work on the build worker, given the chunk, its world.json text, its terrain grid and landcover, and its
  /// footpaths (parsed once here, for the railing gaps too), so it must be thread-safe: world life cuts the footpaths and reads the bays
  /// here; its result comes with Added.</summary>
  public Func<ChunkInfo, string, WorldData, Heightmap, byte[], Footpath[], object?>? BuildLife;
  /// <summary>Main thread: a chunk's nodes start going in, with its heights and BuildLife's result; Dropped: a chunk that was Added has gone.</summary>
  public event Action<ChunkInfo, Heightmap, object?>? Added;
  public event Action<ChunkInfo>? Dropped;
  readonly System.Collections.Concurrent.ConcurrentDictionary<string, (Heightmap Hm, object? Life)> _life = new(); // built, not yet added
  // Each chunk's landmark footprints (SceneryBuilder.Models), read once: a chunk's railings keep off its neighbours' too, as a model's
  // outline is centred in one chunk (Hanover Terrace's west end stands over the seam)
  readonly System.Collections.Concurrent.ConcurrentDictionary<string, (double[][] Footprint, double FaceM)[]> _models = new();
  void Event(string e) { if (Events.Count < 1000) Events.Add($"{DateTime.Now:HH:mm:ss.fff} {e}"); }
  /// <summary>The chunks' report lines ([levels], [railways], ...), posted by their last main-thread step and printed off it: Godot's print
  /// waits for the write, 10 ms a line and up to 700 ms on a busy disk, which was the 1.4 "slow Levels_*_far add".</summary>
  internal static readonly OpenBike.Core.Diagnostics.LogQueue Log = new(GD.Print);

  /// <summary>The kit its chunks are built with (the hand-placed dressing scenes place their trees from it).</summary>
  internal WorldKit Kit => _kit;

  public ChunkStreamer(ChunkIndex ix, RoadGraph graph, WorldKit kit) {
    Name = "Chunks"; _ix = ix; _kit = kit; _edges = [.. graph.Edges.Values];
    foreach (var e in _edges) _roads.Add([.. e.Points.Select(p => new[] { p.E, p.N })], e.WidthM / 2 + 2);
    foreach (var wall in kit.RoadStructures.Walls) _roads.Add(wall.Line, 3);
    foreach (var d in kit.RoadStructures.Decks) _roads.Add(d.Line, d.Half + 8);
    _dir = $"res://world_data/{ix.Area}/chunks/";
    Heightmap? far = null;
    if (ix.Far is not null)
      try { far = WorldLoader.Far(this, ix); } catch (ArgumentException ex) { GD.PushError($"Far ground failed to load: {ex.Message}"); } // the ride goes on without it
    var lm = new Node3D { Name = "Landmarks" }; AddChild(lm);
    _landmarks = SceneryBuilder.AreaLandmarks(lm, ix, kit, far);
    // Hand-placed dressing, one scene per route (game/world/<area>/*.tscn, local frame): the pipeline never writes there.
    foreach (var f in ResourceLoader.ListDirectory($"res://world/{ix.Area}/").Where(f => f.EndsWith(".tscn")))
      AddChild(GD.Load<PackedScene>($"res://world/{ix.Area}/{f}").Instantiate());
  }

  void ShowLandmarks() { foreach (var (l, node) in _landmarks) node.Visible = Landmarks.InView(l, _e, _n); }

  static double Now => Time.GetTicksMsec() / 1000.0;

  /// <summary>Builds every chunk within 1.2 km of (e, n) now, blocking (the ride start, behind "Loading…").</summary>
  public void LoadAround(double e, double n) {
    var sw = Stopwatch.StartNew();
    (_e, _n) = (e, n); ShowLandmarks();
    var plan = _ix.Plan(_present.Keys.ToHashSet(), e, n);
    var tasks = plan.Load.Select(c => (c.Id, Task: Task.Run(() => Build(c)))).ToList();
    foreach (var (id, t) in tasks)
      try { Add(id, t.Result, now: true); } catch (Exception ex) { Fail(id, (ex as AggregateException)?.InnerException ?? ex); }
    GD.Print($"[chunks] {tasks.Count} chunks around the start in {sw.ElapsedMilliseconds} ms");
  }

  /// <summary>Call every frame with the rider's position: plans loads and unloads, adds built chunks' nodes and frees dropped ones,
  /// each within its budget. <paramref name="also"/>: a second place to stream (the menu flyover's next shot), nearest to either first.</summary>
  public void Update(double e, double n, (double E, double N)? also = null) {
    (_e, _n) = (e, n);
    _sw.Restart(); ShowLandmarks();
    // Failed chunks wait out their retry delay (or for good after MaxTries); one that falls out of range is forgotten, so riding back
    // to it later tries afresh.
    foreach (var id in _failed.Keys.Where(id => Chunk(id).DistanceM(e, n) > ChunkIndex.UnloadM).ToList()) _failed.Remove(id);
    var blocked = _failed.Where(f => f.Value.Tries >= MaxTries || Now < f.Value.RetryAtS).Select(f => f.Key);
    var (load, unload) = _ix.Plan(_present.Keys.Concat(blocked).ToHashSet(), also is { } a ? [(e, n), a] : [(e, n)]);
    string? dropped = null; var td = _sw.Elapsed.TotalMilliseconds;
    if (unload.Count > 0) Drop(dropped = unload[0]); // one a frame: the rest go in the next frames
    var dropMs = _sw.Elapsed.TotalMilliseconds - td;
    foreach (var c in load) {
      if (_building.Count >= MaxBuilding) break;
      _present[c.Id] = null; _inFlight.Add(_building[c.Id] = Task.Run(() => Build(c)));
    }
    _inFlight.RemoveAll(t => t.IsCompleted);
    foreach (var (id, t) in _building.Where(b => b.Value.IsCompleted).ToList()) {
      _building.Remove(id);
      try { Add(id, t.Result); Event($"+{id} built in {t.Result.BuildMs:0} ms on a worker ({t.Result.Count} nodes to add), {Chunk(id).DistanceM(e, n):0} m away"); }
      catch (Exception ex) { Fail(id, (ex as AggregateException)?.InnerException ?? ex); }
    }
    int steps = 0; string slow = ""; double slowMs = 0;
    while (_adding.Count > 0 && (steps == 0 || _sw.Elapsed.TotalMilliseconds < BudgetMs)) { // the nearest chunk first: the ground ahead never waits
      var k = 0;
      for (var i = 1; i < _adding.Count; i++) if (Chunk(_adding[i].Id).DistanceM(e, n) < Chunk(_adding[k].Id).DistanceM(e, n)) k = i;
      var (id, list, next) = _adding[k];
      var root = _present[id]!; var t0 = _sw.Elapsed.TotalMilliseconds; var had = root.GetChildCount();
      try { list[next](root); }
      catch (Exception ex) { Fail(id, ex); continue; } // a broken step: the chunk is left out, not the ride frozen
      var ms = _sw.Elapsed.TotalMilliseconds - t0; steps++; MaxStepMs = Math.Max(MaxStepMs, ms);
      // named by the node it added; a step that added none (a material, a log line) is named as after the last one, not as it
      var what = root.GetChildCount() > had ? root.GetChild(-1).Name.ToString() : had > 0 ? $"no node, after {root.GetChild(-1).Name}" : "no node";
      if (ms > slowMs) { slowMs = ms; slow = $"{id}/{what}"; }
      if (ms > 5) Event($"slow step {id}/{what} {ms:0.0} ms");
      if (next + 1 < list.Count) _adding[k] = (id, list, next + 1); else _adding.RemoveAt(k);
    }
    var t1 = _sw.Elapsed.TotalMilliseconds; int freed = 0; string slowFree = ""; double slowFreeMs = 0;
    while (_dying.Count > 0 && (freed == 0 || _sw.Elapsed.TotalMilliseconds - t1 < FreeBudgetMs)) {
      var root = _dying.Peek(); var tf = _sw.Elapsed.TotalMilliseconds; string name;
      if (root.GetChildCount() == 0) { _dying.Dequeue(); name = root.Name; root.Free(); } // immediate frees, so they are timed here, not at the frame's end
      else { var c = root.GetChild(0); name = $"{root.Name}/{c.Name}"; root.RemoveChild(c); c.Free(); }
      freed++; var fms = _sw.Elapsed.TotalMilliseconds - tf; MaxFreeMs = Math.Max(MaxFreeMs, fms);
      if (fms > slowFreeMs) (slowFreeMs, slowFree) = (fms, name);
    }
    FrameMs = _sw.Elapsed.TotalMilliseconds; MaxFrameMs = Math.Max(MaxFrameMs, FrameMs);
    FrameLog = steps + freed == 0 && dropped is null ? "" :
      $"chunks {FrameMs:0.0} ms: {steps} added{(steps > 0 ? $" (slowest {slow} {slowMs:0.0} ms)" : "")}, {freed} freed ({_sw.Elapsed.TotalMilliseconds - t1:0.0} ms{(freed > 0 ? $", slowest {slowFree} {slowFreeMs:0.0} ms" : "")}){(dropped is null ? "" : $", dropped {dropped} ({dropMs:0.0} ms)")}";
    if (CountHoles) CheckUnderRider();
  }

  /// <summary>False for a camera that waits for its ground itself (the menu flyover, ReadyAround): no hole warning.</summary>
  public bool CountHoles = true;

  /// <summary>Every chunk within ChunkIndex.LoadM of (e, n) is in, all its nodes added (a chunk that failed for now is let go).</summary>
  public bool ReadyAround(double e, double n) => _ix.Chunks.All(c => c.DistanceM(e, n) > ChunkIndex.LoadM || _failed.ContainsKey(c.Id)
    || _present.TryGetValue(c.Id, out var r) && r is not null && !_adding.Exists(a => a.Id == c.Id));

  void CheckUnderRider() {
    foreach (var c in _ix.Chunks)
      if (c.DistanceM(_e, _n) == 0 && (!_present.TryGetValue(c.Id, out var r) || r is null || _adding.Exists(a => a.Id == c.Id))) {
        if (Holes++ == 0) GD.PushWarning($"[chunks] the rider is on chunk {c.Id} before it is built");
      }
  }

  ChunkInfo Chunk(string id) => _ix.Chunks.First(c => c.Id == id);

  // Main thread: the chunk's root goes in (empty), then its steps: all now, or a few per frame from Update.
  void Add(string id, Steps steps, bool now = false) {
    var root = new Node3D { Name = id };
    AddChild(root); _present[id] = root; Loads++;
    if (_life.TryRemove(id, out var life)) Added?.Invoke(Chunk(id), life.Hm, life.Life);
    if (now) steps.RunAll(root); else _adding.Add((id, steps, 0));
  }

  void Drop(string id) {
    if (_present.Remove(id, out var root) && root is not null) { root.Visible = false; _dying.Enqueue(root); Unloads++; Event($"-{id} dropped, {Chunk(id).DistanceM(_e, _n):0} m away"); Dropped?.Invoke(Chunk(id)); }
    _adding.RemoveAll(a => a.Id == id);
    _ground.TryRemove(id, out _);
    _building.Remove(id); // a build still running is dropped when it ends (nothing holds its task)
  }

  void Fail(string id, Exception ex) { // the chunk is left out (the ride goes on) and retried a little later, a few times at most
    var tries = (_failed.TryGetValue(id, out var f) ? f.Tries : 0) + 1; Failures++;
    _failed[id] = (tries, Now + RetryS);
    GD.PushError($"Chunk {id} failed to load (try {tries} of {MaxTries}): {ex}");
    if (_present.Remove(id, out var root) && root is not null) { root.Visible = false; _dying.Enqueue(root); Dropped?.Invoke(Chunk(id)); }
    _adding.RemoveAll(a => a.Id == id);
  }

  /// <summary>The ride is over (or the menu's flyover is let go): the builds still running end first, as they read the kit and make Godot
  /// objects on their worker (one left running into the engine's shutdown can crash or hang the exit); then the kit's meshes and materials
  /// go with the nodes, not at a later GC. A build needs no main thread but the server's queue, run meanwhile (as MenuFlyover.StopMaking).</summary>
  public override void _ExitTree() {
    _closing = true;
    var sw = Stopwatch.StartNew();
    while (_inFlight.Exists(t => !t.IsCompleted) && sw.ElapsedMilliseconds < 3000) RenderingServer.ForceSync();
    if (_inFlight.Exists(t => !t.IsCompleted)) GD.PushWarning($"[chunks] {_inFlight.Count(t => !t.IsCompleted)} chunk build(s) still running after 3 s; the kit goes anyway");
    else if (sw.ElapsedMilliseconds > 50) GD.Print($"[chunks] waited {sw.ElapsedMilliseconds} ms for the builds still running");
    Log.Flush(); // no line printed after the engine goes
    _kit.Dispose();
  }

  // Worker thread: reads the chunk and builds its meshes and transforms; only the node-adding steps are left for the main thread.
  Steps Build(ChunkInfo c) {
    void Check() { if (_closing) throw new OperationCanceledException(); }
    Check();
    var sw = Stopwatch.StartNew();
    var d = _dir + c.Id + "/";
    var json = Godot.FileAccess.GetFileAsString(d + "world.json");
    var w = WorldData.Parse(json);
    // a flyover's way is the road deck LevelsDressing draws, and a heritage bridge no ride crosses draws its own ways (1.6.4
    // bridges-river: NearbySite): their ground ribbons, marks and kit go
    w = w with { Roads = [.. w.Roads.Where(r => r.Rideable || !_kit.Levels.RoadDeckWays.Contains(RoadMarks.WayId(r.Id))
      && !NearbySite.Replaces(w.Area, RoadMarks.WayId(r.Id), _kit.Heritage))] };
    // A factory can race another chunk build. Publish only finished grids, never wait on a neighbour's build.
    (Heightmap Hm, byte[] Cover) ReadGround(string id) {
      var dir = _dir + id + "/";
      var world = id == c.Id ? w : WorldData.Parse(Godot.FileAccess.GetFileAsString(dir + "world.json"));
      var info = world.Terrain;
      var map = Heightmap.FromBytes(Godot.FileAccess.GetFileAsBytes(dir + info.File), info);
      var cover = Godot.FileAccess.GetFileAsBytes(dir + world.Landcover.File);
      if (cover.Length != info.Cols * info.Rows) throw new ArgumentException($"landcover is {cover.Length} bytes, not {info.Cols}x{info.Rows}");
      if (world.Area == WorldLoader.NetworkArea) {
        byte[]? Cover(int x, int z) {
          var file = $"{_dir}{x}_{z}/{world.Landcover.File}";
          return Godot.FileAccess.FileExists(file) ? Godot.FileAccess.GetFileAsBytes(file) : null;
        }
        int x = (int)Math.Floor(info.E0 / _ix.ChunkM), z = (int)Math.Floor(info.N0 / _ix.ChunkM);
        map.LevelPavements(cover, _roads, Cover(x - 1, z), Cover(x, z - 1));
      }
      return (map, cover);
    }
    var (hm, lc) = _ground.GetOrAdd(c.Id, ReadGround);
    // A long building belongs to one chunk but its doors can stand on its neighbour's pavement.
    double FrontageHeight(double e, double n) {
      if (e >= c.E0 && e <= c.E1 && n >= c.N0 && n <= c.N1) return hm.HeightAt(e, n);
      var id = $"{(int)Math.Floor(e / _ix.ChunkM)}_{(int)Math.Floor(n / _ix.ChunkM)}";
      return _ix.Chunks.Any(other => other.Id == id) ? _ground.GetOrAdd(id, ReadGround).Hm.HeightAt(e, n) : hm.HeightAt(e, n);
    }
    var barriers = ChunkIndex.Barriers(Godot.FileAccess.FileExists(d + "barriers.json") ? Godot.FileAccess.GetFileAsString(d + "barriers.json") : null);
    var steps = new Steps();
    var paths = LifeData.Parse(Godot.FileAccess.FileExists(d + "footpaths.json") ? Godot.FileAccess.GetFileAsString(d + "footpaths.json") : null, null, null).Footpaths;
    paths = [.. paths.Where(f => !NearbySite.Replaces(w.Area, RoadMarks.WayId(f.Id[(f.Id.LastIndexOf('/') + 1)..]), _kit.Heritage))]; // nobody walks its river level
    Check(); WorldLoader.Ground(steps, w, hm, lc, _kit, paths);
    Check(); RoadMarks.Chunk(steps, w, hm, lc, _edges, c, _kit);
    _models.TryAdd(c.Id, SceneryBuilder.Models(w, _kit));
    var (cx, cz) = (int.Parse(c.Id.Split('_')[0]), int.Parse(c.Id.Split('_')[1]));
    var models = _ix.Chunks.Where(n => n.Id.Split('_') is [var x, var z] && Math.Abs(int.Parse(x) - cx) <= 1 && Math.Abs(int.Parse(z) - cz) <= 1)
      .SelectMany(n => _models.GetOrAdd(n.Id, id => SceneryBuilder.Models(WorldData.Parse(Godot.FileAccess.GetFileAsString(_dir + id + "/world.json")), _kit)));
    Check(); SceneryBuilder.Chunk(steps, w, hm, lc, barriers, _edges, c, _kit, _banners, paths, FrontageHeight, [.. models]);
    Check(); object? life = null;
    try { life = BuildLife?.Invoke(c, json, w, hm, lc, paths); }
    catch (Exception e) { GD.PushError($"Chunk {c.Id}: its world life failed; the chunk loads without it: {e}"); } // never the ground's fault
    _life[c.Id] = (hm, life); // ponytail: a build that ends after its chunk was dropped leaves this until the chunk's next load
    steps.BuildMs = sw.Elapsed.TotalMilliseconds;
    return steps;
  }
}
