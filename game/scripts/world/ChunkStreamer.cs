using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Streams a network area's 500 m chunks around the rider: those within 1.2 km load, those beyond 1.6 km unload, and between
/// the two a chunk stays as it is (ChunkIndex.Plan). A chunk is read and its meshes built on a worker thread; its nodes are then added on
/// the main thread a few per frame, within a 3 ms budget, nearest chunk first, so a load never hitches the ride. The ride starts only
/// once LoadAround has built every chunk in range of the start, and at riding speed the 1.2 km lead is minutes, so the ground under
/// the rider is always there. The network's own roads are drawn whole (WorldLoader.NetworkRoads), never waiting for a chunk.</summary>
public partial class ChunkStreamer : Node3D {
  const double BudgetMs = 3;
  const int MaxBuilding = 2; // chunks read and built at once on worker threads

  readonly ChunkIndex _ix; readonly string _dir; readonly WorldKit _kit; readonly GraphEdge[] _edges;
  readonly Dictionary<string, Node3D?> _present = new();             // loaded or on its way (null until its first step has run)
  readonly Dictionary<string, Task<Steps>> _building = new();
  readonly List<(string Id, Steps Steps, int Next)> _adding = new();   // built: their nodes go in, a few per frame
  readonly HashSet<string> _failed = new();
  readonly Stopwatch _sw = new();
  double _e, _n;

  /// <summary>Chunks added and dropped so far, and the longest single main-thread step (ms): the --perf log prints them.</summary>
  public int Loads { get; private set; }
  public int Unloads { get; private set; }
  public double MaxStepMs { get; private set; }
  /// <summary>This frame's main-thread work (ms) and drops: the --perf log prints them with each slow frame.</summary>
  public double FrameMs { get; private set; }
  public double MaxFrameMs { get; private set; }
  public int FrameDrops { get; private set; }
  /// <summary>Frames the rider spent on a chunk whose nodes weren't all in yet (a hole could show): should stay 0.</summary>
  public int Holes { get; private set; }

  public ChunkStreamer(ChunkIndex ix, RoadGraph graph, WorldKit kit) {
    Name = "Chunks"; _ix = ix; _kit = kit; _edges = [.. graph.Edges.Values];
    _dir = $"res://world_data/{ix.Area}/chunks/";
  }

  /// <summary>Builds every chunk within 1.2 km of (e, n) now, blocking (the ride start, behind "Loading…").</summary>
  public void LoadAround(double e, double n) {
    var sw = Stopwatch.StartNew();
    (_e, _n) = (e, n);
    var plan = _ix.Plan(_present.Keys.ToHashSet(), e, n);
    var tasks = plan.Load.Select(c => (c.Id, Task: Task.Run(() => Build(c)))).ToList();
    foreach (var (id, t) in tasks)
      try { Add(id, t.Result, now: true); } catch (Exception ex) { Fail(id, (ex as AggregateException)?.InnerException ?? ex); }
    GD.Print($"[chunks] {tasks.Count} chunks around the start in {sw.ElapsedMilliseconds} ms");
  }

  /// <summary>Call every frame with the rider's position: plans loads and unloads, and adds built chunks' nodes within the budget.</summary>
  public void Update(double e, double n) {
    (_e, _n) = (e, n); FrameMs = 0; FrameDrops = 0;
    var (load, unload) = _ix.Plan(_present.Keys.Concat(_failed).ToHashSet(), e, n);
    foreach (var id in unload) Drop(id);
    foreach (var c in load) {
      if (_building.Count >= MaxBuilding) break;
      _present[c.Id] = null; _building[c.Id] = Task.Run(() => Build(c));
    }
    foreach (var (id, t) in _building.Where(b => b.Value.IsCompleted).ToList()) {
      _building.Remove(id);
      try { Add(id, t.Result); GD.Print($"[chunks] +{id} built in {t.Result.BuildMs:0} ms on a worker ({t.Result.Count} nodes to add), {Dist(id):0} m away"); }
      catch (Exception ex) { Fail(id, (ex as AggregateException)?.InnerException ?? ex); }
    }
    if (_adding.Count == 0) { CheckUnderRider(); return; }
    _sw.Restart();
    do { // the nearest chunk first, so the ground ahead is never behind one far away
      var k = 0;
      for (var i = 1; i < _adding.Count; i++) if (Dist(_adding[i].Id) < Dist(_adding[k].Id)) k = i;
      var (id, steps, next) = _adding[k];
      var t0 = _sw.Elapsed.TotalMilliseconds;
      steps[next](_present[id]!);
      var ms = _sw.Elapsed.TotalMilliseconds - t0; MaxStepMs = Math.Max(MaxStepMs, ms);
      if (ms > 8) GD.Print($"[chunks] slow step {id} #{next}/{steps.Count}: {ms:0.0} ms {(_present[id]!.GetChildCount() > 0 ? _present[id]!.GetChild(-1).Name : "")}");
      if (next + 1 < steps.Count) _adding[k] = (id, steps, next + 1); else _adding.RemoveAt(k);
    } while (_adding.Count > 0 && _sw.Elapsed.TotalMilliseconds < BudgetMs);
    FrameMs = _sw.Elapsed.TotalMilliseconds; MaxFrameMs = Math.Max(MaxFrameMs, FrameMs);
    CheckUnderRider();
  }

  void CheckUnderRider() {
    foreach (var c in _ix.Chunks)
      if (c.DistanceM(_e, _n) == 0 && (!_present.TryGetValue(c.Id, out var r) || r is null || _adding.Exists(a => a.Id == c.Id))) {
        if (Holes++ == 0) GD.PushWarning($"[chunks] the rider is on chunk {c.Id} before it is built");
      }
  }

  double Dist(string id) => _ix.Chunks.First(c => c.Id == id).DistanceM(_e, _n);

  // Main thread: the chunk's root goes in (empty), then its steps: all now, or a few per frame from Update.
  void Add(string id, Steps steps, bool now = false) {
    var root = new Node3D { Name = id };
    AddChild(root); _present[id] = root; Loads++;
    if (now) steps.RunAll(root); else _adding.Add((id, steps, 0));
  }

  void Drop(string id) {
    if (_present.Remove(id, out var root)) { root?.QueueFree(); Unloads++; FrameDrops++; GD.Print($"[chunks] -{id} dropped, {Dist(id):0} m away"); }
    _adding.RemoveAll(a => a.Id == id);
    _building.Remove(id); // a build still running is dropped when it ends (nothing holds its task)
  }

  void Fail(string id, Exception ex) { // a broken chunk is left out (the ride goes on); never retried this ride
    GD.PushError($"Chunk {id} failed to load: {ex}");
    if (_present.Remove(id, out var root)) root?.QueueFree();
    _adding.RemoveAll(a => a.Id == id); _failed.Add(id);
  }

  // Worker thread: reads the chunk and builds its meshes and transforms; only the node-adding steps are left for the main thread.
  Steps Build(ChunkInfo c) {
    var sw = Stopwatch.StartNew();
    var d = _dir + c.Id + "/";
    var w = WorldData.Parse(Godot.FileAccess.GetFileAsString(d + "world.json"));
    var hm = Heightmap.FromBytes(Godot.FileAccess.GetFileAsBytes(d + w.Terrain.File), w.Terrain);
    var lc = Godot.FileAccess.GetFileAsBytes(d + w.Landcover.File);
    if (lc.Length != w.Terrain.Cols * w.Terrain.Rows) throw new ArgumentException($"landcover is {lc.Length} bytes, not {w.Terrain.Cols}x{w.Terrain.Rows}");
    var barriers = ChunkIndex.Barriers(Godot.FileAccess.FileExists(d + "barriers.json") ? Godot.FileAccess.GetFileAsString(d + "barriers.json") : null);
    var steps = new Steps();
    WorldLoader.Ground(steps, w, hm, lc, _kit);
    SceneryBuilder.Chunk(steps, w, hm, lc, barriers, _edges, c, _kit);
    steps.BuildMs = sw.Elapsed.TotalMilliseconds;
    return steps;
  }
}
