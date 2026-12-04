using System.Text.Json;
using Godot;
using OpenBike.Core.World;
using V2 = System.Numerics.Vector2;

namespace OpenBike.World;

/// <summary>Network mode's world life, fed by the streamed chunks (ChunkStreamer.BuildLife/Added/Dropped). On each chunk's build worker:
/// its footpaths, cut clear of every network road by that road's own width (FootpathNet.Cut), its parking bays and its arch passages.
/// On the main thread: its heights (HeightAt, for walkers and the crowd). When the chunks change, the walkers get a new net joined on a
/// worker (they keep their places on it) and the traffic gets the bays and arches of the chunks now loaded.</summary>
public partial class NetworkLife : Node {
  sealed record ChunkLife(List<(V2[] Points, bool Closed)> Paths, ParkingBay[] Bays, (double E, double N, double R)[] Arches);

  readonly Dictionary<(int, int), Heightmap> _heights = [];
  readonly Dictionary<string, ChunkLife> _chunks = [];
  readonly double _chunkM;
  readonly Origin _o;
  readonly RoadGraph _g;
  readonly string[] _carEdges;
  readonly FootpathNet.Roads _roads;
  (V2 At, float WithinM)[] _stops = [];
  Walkers? _walkers; Traffic? _traffic;
  Task<FootpathNet>? _joining;
  bool _netDirty, _trafficDirty;

  /// <summary>Hook it to the streamer before LoadAround, so the start's chunks come in through it too.</summary>
  public NetworkLife(ChunkStreamer streamer, ChunkIndex ix, WorldData world, RoadGraph graph) {
    Name = "NetworkLife"; _chunkM = ix.ChunkM; _o = world.Origin; _g = graph;
    _carEdges = [.. world.Graph!.Edges.Where(e => e.Cars).Select(e => e.Id)];
    var roads = _roads = new FootpathNet.Roads(graph.Edges.Values.Select(e => (e.Points.Select(p => new[] { p.E, p.N }).ToArray(), false, (float)(e.WidthM / 2) + FootpathNet.PadM)), _o.E, _o.N);
    var dir = $"res://world_data/{ix.Area}/chunks/";
    streamer.BuildLife = (c, json) => Read(dir + c.Id + "/", json, roads, _o);
    streamer.Added += (c, hm, life) => {
      _heights[Key(c.E0, c.N0)] = hm;
      if (life is ChunkLife l) { _chunks[c.Id] = l; _netDirty = true; _trafficDirty |= l.Bays.Length + l.Arches.Length > 0; }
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
  public Walkers? MakeWalkers(int count, Vector3 near, IEnumerable<Lake> lakes) {
    V2 Flat(double e, double n) { var v = WorldFrame.ToLocal(e, n, 0, _o.E, _o.N); return new(v.X, v.Z); }
    _stops = [.. lakes.Select(l => (Flat(l.E, l.N), (float)Math.Sqrt(l.AreaM2 / Math.PI) + 40))];
    _netDirty = false;
    return _walkers = Walkers.Network(FootpathNet.Join(_chunks.Values.SelectMany(c => c.Paths), _stops), HeightAt, _o, count, near);
  }

  /// <summary>The traffic round the rider (RiderTraffic), with the bays and arches of the chunks loaded now.</summary>
  public Traffic? MakeTraffic(WorldDetailLevel detail) {
    var rt = new RiderTraffic(_g, _carEdges, detail.Oncoming, detail.Parked, new Random());
    _trafficDirty = true; Feed(rt);
    GD.Print($"[traffic] network: {rt.Count} moving, up to {detail.Parked} parked, on {_carEdges.Length} car roads of {_g.Edges.Count}");
    return _traffic = rt.Count == 0 && detail.Parked == 0 ? null : Traffic.Network(rt, _o);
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

  // Worker: the chunk's footpaths (cut), bays and arch passages. A missing or damaged file gives none (LifeData).
  static ChunkLife Read(string dir, string worldJson, FootpathNet.Roads roads, Origin o) {
    string? Opt(string f) => Godot.FileAccess.FileExists(dir + f) ? Godot.FileAccess.GetFileAsString(dir + f) : null;
    var life = LifeData.Parse(Opt("footpaths.json"), Opt("lanes.json"), null);
    return new(FootpathNet.Cut(life.Footpaths, roads, o.E, o.N), life.Lanes.Bays, Arches(worldJson));
  }

  // Each arch an edge runs through (world.json "arches"): a circle over its passage, the footprint's depth along the road plus 3 m.
  static (double E, double N, double R)[] Arches(string json) {
    if (!json.Contains("\"arches\"", StringComparison.Ordinal) || json.Contains("\"arches\":[]", StringComparison.Ordinal)) return []; // 39 of 41 chunks: no parse
    using var doc = JsonDocument.Parse(json);
    if (!doc.RootElement.TryGetProperty("arches", out var arches) || arches.ValueKind != JsonValueKind.Array) return [];
    return [.. arches.EnumerateArray().Select(a => {
      double e = a.GetProperty("e").GetDouble(), n = a.GetProperty("n").GetDouble(), h = a.GetProperty("heading_rad").GetDouble();
      var along = a.GetProperty("footprint").EnumerateArray().Select(p => (p[0].GetDouble() - e) * Math.Sin(h) + (p[1].GetDouble() - n) * Math.Cos(h)).ToArray();
      double lo = along.Min(), hi = along.Max();
      return (e + Math.Sin(h) * (lo + hi) / 2, n + Math.Cos(h) * (lo + hi) / 2, (hi - lo) / 2 + 3);
    })];
  }
}
