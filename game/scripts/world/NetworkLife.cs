using Godot;
using OpenBike.Core.World;
using V2 = System.Numerics.Vector2;

namespace OpenBike.World;

/// <summary>Network mode's world life, fed by the streamed chunks (ChunkStreamer.BuildLife/Added/Dropped). On each chunk's build worker:
/// its footpaths, cut clear of every network road by that road's own width, its pavements off the ground drawn as lawn and its mapped
/// paths off the water (FootpathNet.Cut, PavedGround, DryGround),
/// its parking bays and its arch passages.
/// On the main thread: its heights (HeightAt, for walkers and the crowd). When the chunks change, the walkers get a new net joined on a
/// worker (they keep their places on it) and the traffic gets the bays and arches of the chunks now loaded. A chunk whose life files are
/// damaged loads without that part (ChunkLife.Parse never throws), never without its ground.</summary>
public partial class NetworkLife : Node {
  readonly Dictionary<(int, int), Heightmap> _heights = [];
  readonly Dictionary<string, ChunkLife> _chunks = [];
  readonly double _chunkM;
  readonly Origin _o;
  readonly RoadGraph _g;
  readonly string[] _carEdges;
  readonly MarkingsData _markings;
  readonly FootpathNet.Roads _roads;
  readonly Func<string, double, double, int, bool>? _kerbOk; // where the markings let a car park (KerbParking; null without markings.json)
  readonly Func<string, double, bool> _busRoad; // where a bus runs: OSM bus lanes and main roads (KerbParking.BusRoad), else the town streets
  (V2 At, float WithinM)[] _stops = [];
  Walkers? _walkers; Traffic? _traffic;
  Task<FootpathNet>? _joining;
  bool _netDirty, _trafficDirty;

  /// <summary>Hook it to the streamer before LoadAround, so the start's chunks come in through it too.</summary>
  public NetworkLife(ChunkStreamer streamer, ChunkIndex ix, WorldData world, RoadGraph graph) {
    Name = "NetworkLife"; _chunkM = ix.ChunkM; _o = world.Origin; _g = graph;
    _carEdges = [.. world.Graph!.Edges.Where(e => e.Cars && e.RoundaboutDir == 0).Select(e => e.Id)];
    _markings = streamer.Kit.Markings;
    _kerbOk = KerbParking.For(streamer.Kit.Markings, graph.Edges.Values);
    _busRoad = KerbParking.BusRoad(streamer.Kit.Markings) ?? ((edge, _) => LondonFrontages.IsRoad(edge));
    var cuts = WalkerClearance.Cuts(graph.Edges.Values, streamer.Kit.WideMall); // The Mall by its drawn width: no walker in its carriageway
    if (ix.Area == "london_p1" && PalaceDressing.Available) cuts = cuts.Append(PalaceSite.MemorialWalkClearing);
    cuts = cuts.Concat(TrafalgarSite.WalkClearings(streamer.Kit.Heritage)); // and off Trafalgar Square's walls, plinths, lamps, basins and podium
    cuts = cuts.Concat(streamer.Kit.Regents.WalkClearings()); // and out of Park Crescent's colonnades
    cuts = cuts.Concat(HeritageDressing.Stairs(streamer.Kit).Select(s => (s.Flight(), false, 1.9f)));
    cuts = cuts.Concat(streamer.Kit.RoadStructures.Walls.Select(w => (w.Line, false, 2.6f)));
    var roads = _roads = new FootpathNet.Roads(cuts, _o.E, _o.N);
    var dir = $"res://world_data/{ix.Area}/chunks/";
    // Walkers on the invented pavements keep to the ground drawn paved, as the terrain shader draws it (Trafalgar's precinct paved over its
    // lawn cells): beside a park road one would walk on the lawn. A mapped path is real, so its walkers walk it on the grass where its
    // ribbon is not drawn yet (London phase 2), and only water cuts it.
    Func<double, double, bool>? paved = streamer.Kit.Heritage.Contains("trafalgar-square") ? NearbySite.TrafalgarPrecinct : null;
    streamer.BuildLife = (c, json, chunk, hm, lc, paths) => {
      var grid = chunk.Terrain;
      var clear = WalkerClearance.SideRoads(chunk.Roads);
      var hard = FootpathNet.PavedGround(lc, grid, paved);
      var dry = FootpathNet.DryGround(lc, grid);
      bool Walkable(double e, double n) => !clear.Near(e, n, 0) && hm.Walkable(e, n);
      return Read(dir + c.Id + "/", json, paths, roads, _o,
        (e, n) => hard(e, n) && Walkable(e, n), (e, n) => dry(e, n) && Walkable(e, n));
    };
    streamer.Added += (c, hm, life) => {
      _heights[Key(c.E0, c.N0)] = hm;
      if (life is not ChunkLife l) return;
      if (l.Errors.Length > 0) GD.PushWarning($"[life] chunk {c.Id} loaded without part of its world life: {string.Join("; ", l.Errors)}");
      _chunks[c.Id] = l; _netDirty = true; _trafficDirty |= l.Bays.Length + l.Arches.Length > 0;
    };
    streamer.Dropped += c => {
      _heights.Remove(Key(c.E0, c.N0));
      if (_chunks.Remove(c.Id, out var l)) { _netDirty = true; _trafficDirty |= l.Bays.Length + l.Arches.Length > 0; }
    };
  }

  (int, int) Key(double e, double n) => ((int)Math.Floor(e / _chunkM), (int)Math.Floor(n / _chunkM));

  /// <summary>The ground height from the loaded chunk under (e, n); 0 off the loaded chunks (only far, hidden walkers ask there).</summary>
  public double HeightAt(double e, double n) => _heights.TryGetValue(Key(e, n), out var hm) ? hm.HeightAt(e, n) : 0;

  /// <summary>Whether a person may stand at BNG (e, n): clear of every network road as a walker keeps (its half-width + PadM).</summary>
  public bool Standable(double e, double n) { var v = WorldFrame.ToLocal(e, n, 0, _o.E, _o.N); return _roads.Clear(new V2(v.X, v.Z)); }

  /// <summary>The walkers, on the paths of the chunks loaded now (round the route's start, at the ride's start). They pause at the
  /// lakes' nearest path points (the area's poi.json), as on the M1 loop; the network has no bench list.</summary>
  const double BusyStepM = 60, BusyR = 40;
  public Walkers? MakeWalkers(int count, Vector3 near, IEnumerable<Lake> lakes) {
    V2 Flat(double e, double n) { var v = WorldFrame.ToLocal(e, n, 0, _o.E, _o.N); return new(v.X, v.Z); }
    // and wait at the crossings (1.5): each end of every mapped crossing is a stop, as a bench is
    var kerbs = _markings.Crossings.Where(c => c.Points.Length >= 2).SelectMany(c => new[] { c.Points[0], c.Points[^1] }).Select(p => (Flat(p[0], p[1]), 3f));
    _stops = [.. lakes.Select(l => (Flat(l.E, l.N), (float)Math.Sqrt(l.AreaM2 / Math.PI) + 40)), .. kerbs];
    _netDirty = false;
    // the high streets draw people as the landmarks do (1.5): a spot every BusyStepM along each, its pavements in reach
    var busy = _g.Edges.Values.Where(e => RoadDressings.For(e.RoadName) == RoadDressing.Street)
      .SelectMany(e => RoadsideCrowds.Stations(e.Points, BusyStepM)).Select(s => (Flat(s.E, s.N), (float)BusyR)).ToList();
    return _walkers = Walkers.Network(FootpathNet.Join(_chunks.Values.SelectMany(c => c.Paths), _stops), HeightAt, _o, count, near, busy);
  }

  /// <summary>The traffic round the rider (RiderTraffic), with the bays and arches of the chunks loaded now, and the distant cars on the
  /// area's ambient roads (WorldLoader.NetworkAmbientRoads), clear of every network road (TrafficPlan.NetworkDistant).</summary>
  public Traffic? MakeTraffic(WorldDetailLevel detail, IEnumerable<AmbientRoad> ambientRoads) {
    var rng = new Random();
    var buses = VehicleFleet.Buses(detail.Oncoming);   // on top of the cars: their slots stay empty off the bus roads
    var rt = new RiderTraffic(_g, _carEdges, detail.Oncoming + buses, detail.Parked, rng, _kerbOk, _busRoad, buses, _markings);
    var distant = TrafficPlan.NetworkDistant(ambientRoads, _g, _o.E, _o.N, detail.Distant, rng);
    _trafficDirty = true; Feed(rt);
    GD.Print($"[traffic] network: {rt.Count} moving, up to {detail.Parked} parked, on {_carEdges.Length} car roads of {_g.Edges.Count}; "
      + $"{distant.Sum(l => l.Count)} distant on {distant.Count} lanes ({distant.Sum(l => l.Lane.LengthM) / 2:0} m of road)");
    return _traffic = rt.Count == 0 && detail.Parked == 0 && distant.Count == 0 ? null : Traffic.Network(rt, _o, distant, rng);
  }

  void Feed(RiderTraffic rt) {
    if (!_trafficDirty) return;
    _trafficDirty = false;
    rt.SetBays(_chunks.Values.SelectMany(c => c.Bays));
    rt.SetCarFree(_chunks.Values.SelectMany(c => c.Arches));
  }

  public override void _Process(double delta) {
    if (_traffic?.Rider is { } rt) Feed(rt);
    if (_joining is { IsCompleted: true } j) {
      _joining = null;
      if (j.IsCompletedSuccessfully) _walkers?.Rebind(j.Result);
      else GD.PushError($"[walkers] joining the streamed footpaths failed: {j.Exception}");
    }
    if (_netDirty && _joining is null && _walkers is not null) { // one join at a time; chunks that change meanwhile get the next one
      _netDirty = false;
      var pieces = _chunks.Values.SelectMany(c => c.Paths).ToList();
      _joining = Task.Run(() => FootpathNet.Join(pieces, _stops));
    }
  }

  // Worker: the chunk's footpaths (cut), bays and arch passages (ChunkLife.Parse). Whatever fails, the chunk still loads.
  static ChunkLife Read(string dir, string worldJson, Footpath[] paths, FootpathNet.Roads roads, Origin o, Func<double, double, bool> ground,
      Func<double, double, bool> dry) {
    try {
      var lanes = dir + "lanes.json";
      return ChunkLife.Parse(paths, Godot.FileAccess.FileExists(lanes) ? Godot.FileAccess.GetFileAsString(lanes) : null, worldJson, roads, o.E, o.N, ground, dry);
    } catch (Exception e) { return ChunkLife.Empty with { Errors = [$"reading {dir}: {e.Message}"] }; }
  }
}
