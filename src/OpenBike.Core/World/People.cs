using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>The footpaths walkers use, in the local frame (Vector2(x, z) = WorldFrame.ToLocal's x east, z south). Paths further than about
/// NearM from the roads are dropped, and every path is cut wherever it comes within a road's clearance of its centreline (Roads: its
/// half-width + PadM; the M1 loop's is ClearM), so a walker never steps into the road. Paths with fewer than 2 points are skipped. A path
/// end that meets another path within JoinM is joined to it; a stop (bench, viewpoint) is the nearest path point within its radius.
/// Build does it all at once (the M1 loop); a network area cuts each streamed chunk's paths on a worker (Cut) and joins the pieces of the
/// chunks it has into a new net when they change (Join).</summary>
public sealed class FootpathNet {
  /// <summary>Beyond a road's half-width a path keeps: 0.5 m, a pair's side step (Pedestrians.PairSideM) and 0.5 m for the points between
  /// the 1 m checks. So a walker is never within half-width + 0.5 m of a centreline.</summary>
  public const float PadM = 1.4f;
  /// <summary>The M1 loop's clearance: half its 7 m carriageway + PadM.</summary>
  public const float ClearM = 4.9f;
  public const float NearM = 300, JoinM = 1.5f, MinPieceM = 10;
  const float Cell = 25, RoadCell = 10, NearCell = 50, CheckM = 1, StepM = 2;

  /// <summary>One walkable path: open (walkers turn round or join another path at its ends) or a closed ring (they walk round).</summary>
  public sealed class Path {
    public Vector2[] Points { get; }
    public bool Closed { get; }
    internal readonly float[] Cum;   // distance at each point (closed: one more, back at the first point)
    internal float[] Stops = [];
    internal readonly List<(int Path, float D)>[] Joins = [[], []]; // other paths met at d = 0 and at the far end

    internal Path(Vector2[] points, bool closed) {
      Points = points; Closed = closed;
      Cum = new float[points.Length + (closed ? 1 : 0)];
      for (var i = 1; i < Cum.Length; i++) Cum[i] = Cum[i - 1] + Vector2.Distance(points[i - 1], points[i % points.Length]);
    }

    public float LengthM => Cum[^1];
    public float Wrap(float d) { d %= LengthM; return d < 0 ? d + LengthM : d; }
    public Vector2 At(float d) { var (i, t) = Seg(d); return Vector2.Lerp(Points[i], Points[(i + 1) % Points.Length], t); }
    /// <summary>Unit direction of increasing d.</summary>
    public Vector2 Tangent(float d) { var (i, _) = Seg(d); return Vector2.Normalize(Points[(i + 1) % Points.Length] - Points[i]); }

    (int I, float T) Seg(float d) {
      d = Closed ? Wrap(d) : Math.Clamp(d, 0, LengthM);
      var i = Array.BinarySearch(Cum, d);
      if (i < 0) i = ~i - 1;
      i = Math.Clamp(i, 0, Cum.Length - 2);
      return (i, (d - Cum[i]) / (Cum[i + 1] - Cum[i]));
    }

    /// <summary>The first stop walking from d (excluded) to `to` (included), in either direction.</summary>
    internal float? StopBetween(float d, float to) {
      if (to > d) { foreach (var s in Stops) if (s > d && s <= to) return s; }
      else for (var i = Stops.Length - 1; i >= 0; i--) if (Stops[i] < d && Stops[i] >= to) return Stops[i];
      return null;
    }
  }

  readonly List<Path> _paths = [];
  readonly Dictionary<(int, int), List<(int Path, int I)>> _grid = [];
  readonly List<(int Path, int I)> _near = [], _ahead = [], _any = []; // Around's and Pick's: reused, as Pick runs during the ride

  public IReadOnlyList<Path> Paths => _paths;
  public int Count => _paths.Count;

  /// <summary>The roads walkers keep clear of, each centreline with its own clearance, and the band round them (NearM) that paths are kept
  /// in. Immutable once built, so a network's streamed chunks can be cut against it on worker threads.</summary>
  public sealed class Roads {
    readonly Dictionary<(int, int), List<(Vector2 A, Vector2 B, float Clear)>> _segs = []; // each segment in every 10 m cell within its clearance
    readonly HashSet<(int, int)> _near = [];

    /// <param name="roads">Centrelines (BNG [e, n, ...]) with the clearance a path keeps from each: its half-width + PadM.</param>
    public Roads(IEnumerable<(double[][] Points, bool Closed, float ClearM)> roads, double originE, double originN) {
      var r = (int)(NearM / NearCell);
      foreach (var (points, closed, clear) in roads) {
        var road = points.Where(p => p is { Length: >= 2 }).Select(p => L(p, originE, originN)).ToArray();
        for (var i = 0; i < (closed ? road.Length : road.Length - 1) && road.Length >= 2; i++) {
          Vector2 a = road[i], b = road[(i + 1) % road.Length];
          var (lo, hi) = (CellOf(Vector2.Min(a, b) - new Vector2(clear), RoadCell), CellOf(Vector2.Max(a, b) + new Vector2(clear), RoadCell));
          for (var x = lo.Item1; x <= hi.Item1; x++)
            for (var z = lo.Item2; z <= hi.Item2; z++) Add(_segs, (x, z), (a, b, clear));
        }
        // ponytail: the near band is 50 m cells round the roads' points (2 m apart), so it reaches 300-370 m; fine for a spawn area
        foreach (var (cx, cz) in road.Select(p => CellOf(p, NearCell)).Distinct())
          for (var x = -r; x <= r; x++)
            for (var z = -r; z <= r; z++) _near.Add((cx + x, cz + z));
      }
    }

    /// <summary>Whether p (local x, z) keeps every road's clearance: a walker may stand there.</summary>
    public bool Clear(Vector2 p) => !_segs.TryGetValue(CellOf(p, RoadCell), out var l) || l.TrueForAll(s => DistToSeg(p, s.A, s.B) >= s.Clear);
    internal bool Near(Vector2 p) => _near.Contains(CellOf(p, NearCell));
  }

  /// <summary>The M1 loop's net, all at once: Cut against the one route (ClearM) and any other clearings, then Join.</summary>
  /// <param name="paths">LifeData.Footpaths (BNG e/n); empty when footpaths.json is missing.</param>
  /// <param name="route">The rideable road's centreline (BNG [e, n, ...]).</param>
  /// <param name="stops">Benches and viewpoints (local) with how far from them a path may pass to count.</param>
  /// <param name="cuts">More Roads entries to keep clear of, as a network area's (RegentsSet.WalkClearings: Park Crescent's colonnades).</param>
  public static FootpathNet Build(IEnumerable<Footpath> paths, double[][] route, bool routeClosed, double originE, double originN,
      IEnumerable<(Vector2 At, float WithinM)>? stops = null, IEnumerable<(double[][] Points, bool Closed, float ClearM)>? cuts = null) =>
    Join(Cut(paths, new Roads(cuts is null ? [(route, routeClosed, ClearM)] : cuts.Prepend((route, routeClosed, ClearM)), originE, originN), originE, originN), stops);

  /// <summary>The paths near the roads, cut wherever they come within a road's clearance or leave their ground (pieces under MinPieceM
  /// dropped) and densified: the pieces Join makes a net of. Reads <paramref name="roads"/> only, so it is safe on a worker.</summary>
  /// <param name="ground">Where (BNG e, n) a walker may walk an invented pavement (Kind "pavement", 2 m off both kerbs of every edge
  /// whatever the sidewalk tags: on a park verge it was a walker on the lawn), as PavedGround; null: anywhere.</param>
  /// <param name="dry">Where a walker may walk a mapped path (any other Kind), as DryGround: on the grass where the terrain draws lawn (a
  /// Royal Park's paths are real; their ribbons are London phase 2's), never across water (a footbridge is not modelled); null: anywhere.</param>
  public static List<(Vector2[] Points, bool Closed)> Cut(IEnumerable<Footpath> paths, Roads roads, double originE, double originN,
      Func<double, double, bool>? ground = null, Func<double, double, bool>? dry = null) {
    var o = new List<(Vector2[] Points, bool Closed)>();
    void Piece(List<Vector2> run) { if (run.Count >= 2 && Dense(run, false) is var p && Length(p, false) >= MinPieceM) o.Add((p, false)); }
    foreach (var f in paths) {
      if (f?.Points is not { Length: >= 2 } raw) continue;
      var pts = new List<Vector2>();
      foreach (var p in raw)
        if (p is { Length: >= 2 } && double.IsFinite(p[0]) && double.IsFinite(p[1]) && L(p, originE, originN) is var v && (pts.Count == 0 || Vector2.DistanceSquared(pts[^1], v) > 1e-4f)) pts.Add(v);
      if (f.Closed && pts.Count > 2 && Vector2.DistanceSquared(pts[0], pts[^1]) < 1e-4f) pts.RemoveAt(pts.Count - 1);
      if (pts.Count < 2 || !pts.Exists(roads.Near)) continue;
      var on = f.Kind == "pavement" ? ground : dry;
      var closed = f.Closed && pts.Count > 2;
      int n = pts.Count, nseg = closed ? n : n - 1;
      var ok = new bool[nseg];
      for (var s = 0; s < nseg; s++) { // every metre of each segment clear of the roads
        Vector2 a = pts[s], b = pts[(s + 1) % n];
        var k = Math.Max(1, (int)MathF.Ceiling(Vector2.Distance(a, b) / CheckM));
        ok[s] = true;
        for (var j = 0; j <= k && ok[s]; j++) {
          var q = Vector2.Lerp(a, b, (float)j / k);
          ok[s] = roads.Clear(q) && (on is null || on(originE + q.X, originN - q.Y));
        }
      }
      if (closed && Array.TrueForAll(ok, x => x)) { o.Add((Dense(pts, true), true)); continue; }
      var start = closed ? Array.IndexOf(ok, false) + 1 : 0; // a cut ring opens at its first cut
      var run = new List<Vector2>();
      for (var k = 0; k < nseg; k++) {
        var s = (start + k) % nseg;
        if (ok[s]) { if (run.Count == 0) run.Add(pts[s]); run.Add(pts[(s + 1) % n]); }
        else { Piece(run); run = []; }
      }
      Piece(run);
    }
    return o;
  }

  /// <summary>Where a walker may stand on a network chunk's ground: what the terrain shader draws as paving (WorldLoader.LandcoverWeights:
  /// urban and road cells, and the dry cells <paramref name="paved"/> says it paves, Trafalgar's precinct) is at least half of the bilinear
  /// mix it filters the landcover with. Grass, wood and water (grass under its plane) are lawn: the footways are not drawn (London phase 2
  /// draws them), so a walker on a pavement over lawn walks on the grass. Off the grid: true (the chunk there decides). Thread-safe.</summary>
  /// <param name="landcover">The chunk's landcover.u8 (Cols x Rows, row 0 at N0).</param>
  public static Func<double, double, bool> PavedGround(byte[] landcover, TerrainInfo g, Func<double, double, bool>? paved = null) =>
    Mix(landcover, g, (c, e, n) => c is RoadMarkings.Paving or RoadMarkings.Asphalt || c != RoadMarkings.Water && paved?.Invoke(e, n) == true, true);

  /// <summary>Where a mapped path may take a walker on a network chunk's ground: water is under half of the shader's bilinear mix. Off
  /// the grid: true. Thread-safe.</summary>
  public static Func<double, double, bool> DryGround(byte[] landcover, TerrainInfo g) => Mix(landcover, g, (c, _, _) => c == RoadMarkings.Water, false);

  // (e, n) -> is the bilinear mix of the cells for which cell(class, e, n) holds at least half (want true), or under half (want false)?
  static Func<double, double, bool> Mix(byte[] landcover, TerrainInfo g, Func<byte, double, double, bool> cell, bool want) {
    bool Is(int x, int y) => cell(landcover[y * g.Cols + x], g.E0 + x * g.CellM, g.N0 + y * g.CellM);
    return (e, n) => {
      double fx = (e - g.E0) / g.CellM, fy = (n - g.N0) / g.CellM;
      int x0 = (int)Math.Floor(fx), y0 = (int)Math.Floor(fy);
      if (x0 < 0 || y0 < 0 || x0 + 1 >= g.Cols || y0 + 1 >= g.Rows) return true;
      double tx = fx - x0, ty = fy - y0;
      var w = (Is(x0, y0) ? (1 - tx) * (1 - ty) : 0) + (Is(x0 + 1, y0) ? tx * (1 - ty) : 0)
        + (Is(x0, y0 + 1) ? (1 - tx) * ty : 0) + (Is(x0 + 1, y0 + 1) ? tx * ty : 0);
      return w >= 0.5 == want;
    };
  }

  /// <summary>A net of Cut's pieces: path ends within JoinM of another path are joined to it; each stop goes to the nearest path point
  /// within its radius. The pieces' point arrays are shared, not copied (nothing changes them).</summary>
  public static FootpathNet Join(IEnumerable<(Vector2[] Points, bool Closed)> pieces, IEnumerable<(Vector2 At, float WithinM)>? stops = null) {
    var net = new FootpathNet();
    foreach (var (points, closed) in pieces) net._paths.Add(new Path(points, closed));
    for (var p = 0; p < net._paths.Count; p++)
      for (var i = 0; i < net._paths[p].Points.Length; i++) Add(net._grid, CellOf(net._paths[p].Points[i], Cell), (p, i));
    for (var p = 0; p < net._paths.Count; p++) {
      var path = net._paths[p];
      if (path.Closed) continue;
      foreach (var end in new[] { 0, 1 }) {
        var at = end == 0 ? path.Points[0] : path.Points[^1];
        foreach (var g in net.Around(at, JoinM).Where(g => g.Path != p).GroupBy(g => g.Path)) {
          var (q, i) = g.MinBy(x => Vector2.DistanceSquared(net._paths[x.Path].Points[x.I], at));
          if (Vector2.Distance(net._paths[q].Points[i], at) <= JoinM) path.Joins[end].Add((q, net._paths[q].Cum[i]));
        }
      }
    }
    foreach (var (at, within) in stops ?? []) {
      var best = net.Around(at, within).Select(g => (g, D: Vector2.Distance(net._paths[g.Path].Points[g.I], at))).Where(x => x.D <= within).ToList();
      if (best.Count == 0) continue;
      var (q, i) = best.MinBy(x => x.D).g;
      net._paths[q].Stops = [.. net._paths[q].Stops.Append(net._paths[q].Cum[i]).Order()];
    }
    return net;
  }

  /// <summary>Where p lies on the net, if within withinM of a path: the nearest path point's segments, p projected onto the nearer one.
  /// A streamed net's walkers keep their places with it (their chunk's pieces are the same in the next net).</summary>
  public (int Path, float D)? Locate(Vector2 p, float withinM) {
    (int Path, float D)? best = null;
    var bestM = withinM;
    foreach (var (q, i) in Around(p, withinM + StepM)) { // a segment within withinM has an end within that
      var path = _paths[q]; var n = path.Points.Length;
      foreach (var j in (ReadOnlySpan<int>)[i - 1, i]) { // the segments either side of the point
        if (!path.Closed && (j < 0 || j > n - 2)) continue;
        var s = (j + n) % n;
        Vector2 a = path.Points[s], ab = path.Points[(s + 1) % n] - a;
        var t = ab.LengthSquared() > 0 ? Math.Clamp(Vector2.Dot(p - a, ab) / ab.LengthSquared(), 0, 1) : 0;
        var m = Vector2.Distance(p, a + ab * t);
        if (m <= bestM) (bestM, best) = (m, (q, path.Cum[s] + t * (path.Cum[s + 1] - path.Cum[s])));
      }
    }
    return best;
  }

  static Vector2 L(double[] p, double originE, double originN) { var v = WorldFrame.ToLocal(p[0], p[1], 0, originE, originN); return new(v.X, v.Z); }

  static float Length(Vector2[] p, bool closed) { // as Path.LengthM, to the bit
    var l = 0f;
    for (var i = 1; i < p.Length + (closed ? 1 : 0); i++) l += Vector2.Distance(p[i - 1], p[i % p.Length]);
    return l;
  }

  // Points at most StepM apart (the pipeline writes them 2 m apart already), so stops, joins and spawns can use points alone.
  static Vector2[] Dense(List<Vector2> pts, bool closed) {
    var o = new List<Vector2>();
    for (var i = 0; i < pts.Count; i++) {
      o.Add(pts[i]);
      if (i == pts.Count - 1 && !closed) break;
      var next = pts[(i + 1) % pts.Count];
      var k = (int)MathF.Ceiling(Vector2.Distance(pts[i], next) / StepM);
      for (var j = 1; j < k; j++) o.Add(Vector2.Lerp(pts[i], next, (float)j / k));
    }
    return [.. o];
  }

  /// <summary>A random path point between minM and maxM from c: one ahead of it (along fwd) if there is any. A point within one of
  /// <paramref name="spots"/> (landmarks: local centre, radius) is LandmarkWeight times as likely, or with <paramref name="inSpots"/>
  /// the only choice. Null when there is none.</summary>
  public (int Path, float D)? Pick(Random rng, Vector2 c, float minM, float maxM, Vector2 fwd, IReadOnlyList<(Vector2 At, float R)>? spots = null,
      bool inSpots = false) {
    _ahead.Clear(); _any.Clear();
    foreach (var g in Around(c, maxM)) {
      var p = _paths[g.Path].Points[g.I];
      var d = Vector2.Distance(p, c);
      if (d < minM || d > maxM || inSpots && (spots is null || !Pedestrians.In(spots, p))) continue;
      _any.Add(g);
      if (Vector2.Dot(p - c, fwd) > 0) _ahead.Add(g);
    }
    var from = _ahead.Count > 0 ? _ahead : _any;
    if (from.Count == 0) return null;
    var (q, i) = from[rng.Next(from.Count)];
    if (spots is { Count: > 0 }) { // weighted: each point 1, or LandmarkWeight within a landmark (no closures: Pick allocates nothing)
      var total = 0;
      foreach (var g in from) total += Pedestrians.In(spots, _paths[g.Path].Points[g.I]) ? Pedestrians.LandmarkWeight : 1;
      var pick = rng.Next(total);
      foreach (var g in from)
        if ((pick -= Pedestrians.In(spots, _paths[g.Path].Points[g.I]) ? Pedestrians.LandmarkWeight : 1) < 0) { (q, i) = g; break; }
    }
    return (q, _paths[q].Cum[i]);
  }

  /// <summary>The path points in the grid cells round c (within about r). The list is reused: use it before the next call.</summary>
  List<(int Path, int I)> Around(Vector2 c, float r) {
    _near.Clear();
    var (lo, hi) = (CellOf(c - new Vector2(r), Cell), CellOf(c + new Vector2(r), Cell));
    for (var x = lo.Item1; x <= hi.Item1; x++)
      for (var z = lo.Item2; z <= hi.Item2; z++)
        if (_grid.TryGetValue((x, z), out var l)) _near.AddRange(l);
    return _near;
  }

  static (int, int) CellOf(Vector2 p, float cell) => ((int)MathF.Floor(p.X / cell), (int)MathF.Floor(p.Y / cell));
  static void Add<K, V>(Dictionary<K, List<V>> d, K k, V v) where K : notnull { if (!d.TryGetValue(k, out var l)) d[k] = l = []; l.Add(v); }

  static float DistToSeg(Vector2 p, Vector2 a, Vector2 b) {
    var ab = b - a; var len2 = ab.LengthSquared();
    var t = len2 > 0 ? Math.Clamp(Vector2.Dot(p - a, ab) / len2, 0, 1) : 0;
    return Vector2.Distance(p, a + ab * t);
  }
}

/// <summary>One walker, or a pair side by side, on a FootpathNet. It walks at Speed; at a path end it turns round or (half the time, where
/// the end meets another path) walks on along that path; at a stop (bench, viewpoint) it sometimes pauses MinPauseS-MaxPauseS, then walks
/// on the same way.</summary>
public sealed class Walker(FootpathNet net, int path, float d, int dir, float speed, bool pair) {
  public const float MinPauseS = 5, MaxPauseS = 20;

  public int Path { get; private set; } = path;
  public float D { get; private set; } = d;
  /// <summary>+1 walking towards the path's far end, -1 back towards its start.</summary>
  public int Dir { get; private set; } = dir;
  public float Speed { get; } = speed;
  public bool Pair { get; } = pair;
  public float PauseS { get; private set; }
  public bool Paused => PauseS > 0;
  public Vector2 Position => net.Paths[Path].At(D);
  public Vector2 Forward => net.Paths[Path].Tangent(D) * Dir;
  /// <summary>Left of the path's own direction (not the walker's), so a pair keeps its sides when it turns round.</summary>
  public Vector2 Side { get { var t = net.Paths[Path].Tangent(D); return new(t.Y, -t.X); } }

  public void MoveTo(int path, float d, int dir) { Path = path; D = d; Dir = dir; PauseS = 0; }

  /// <summary>The same place on a new net (a pause carries on).</summary>
  internal void Rebind(FootpathNet n, int path, float d, int dir) { net = n; Path = path; D = d; Dir = dir; }

  public void Tick(float dt, Random rng, double pauseChance = 0.5) {
    if (PauseS > 0) {
      if ((PauseS -= dt) > 0) return;
      dt = -PauseS; PauseS = 0; // the rest of this tick is walking
    }
    var p = net.Paths[Path];
    var to = D + Dir * Speed * dt;
    if (p.StopBetween(D, to) is { } s && rng.NextDouble() < pauseChance) { D = s; PauseS = MinPauseS + (float)rng.NextDouble() * (MaxPauseS - MinPauseS); return; }
    if (p.Closed) { D = p.Wrap(to); return; }
    if (to >= 0 && to <= p.LengthM) { D = to; return; }
    var end = to > p.LengthM ? 1 : 0;
    var over = end == 1 ? to - p.LengthM : -to;
    if (p.Joins[end].Count > 0 && rng.Next(2) == 0) {
      var (q, dq) = p.Joins[end][rng.Next(p.Joins[end].Count)];
      var qp = net.Paths[q];
      Path = q;
      Dir = !qp.Closed && dq < 0.5f ? 1 : !qp.Closed && dq > qp.LengthM - 0.5f ? -1 : rng.Next(2) * 2 - 1; // away from the junction
      D = qp.Closed ? qp.Wrap(dq + Dir * over) : Math.Clamp(dq + Dir * over, 0, qp.LengthM);
    } else {
      Dir = -Dir;
      D = end == 1 ? Math.Max(0, p.LengthM - over) : Math.Min(p.LengthM, over);
    }
  }
}

/// <summary>People on the footpaths round the camera: a quarter walk in pairs, at 1.2-1.6 m/s, half each way. They start within SpawnM
/// of the camera; one that ends up over RecycleM away (behind the rider) is moved to a path point SpawnM-RecycleM ahead, just beyond the
/// distance at which walkers are drawn, so the rider keeps meeting people. Pure: a seeded Random, time advanced by Tick.</summary>
public sealed class Pedestrians {
  public const float MinSpeed = 1.2f, MaxSpeed = 1.6f, PairSideM = 0.4f, SpawnM = 180, RecycleM = 230;
  /// <summary>Landmarks draw crowds: a path point within one is this many times as likely a place to start or respawn, and a walker
  /// leaving one turns back MillChance of the time (it mills about).</summary>
  public const int LandmarkWeight = 12;
  public const double MillChance = 0.8;
  /// <summary>While a landmark is in the respawn ring ahead, a walker this far behind the camera (out of its sight) goes ahead too, so
  /// the crowd is there when the rider arrives, until the landmarks hold CrowdShare of everyone (the streets keep some).</summary>
  public const float BehindM = 30, CrowdShare = 0.55f;

  /// <summary>A landmark crowd (BNG centre, radius).</summary>
  public sealed record Landmark(string Name, double E, double N, double RadiusM);

  /// <summary>London's crowds (delivery plan G2), at AmbientSpots' plaza crowds (OSM): Buckingham Palace's railings and the Victoria
  /// Memorial, Trafalgar Square, Hyde Park Corner (Wellington Arch) and Marble Arch.</summary>
  public static readonly Landmark[] London = [
    new("buckingham-palace", 529095, 179705, 90), new("trafalgar-square", 530014, 180440, 70),
    new("hyde-park-corner", 528441, 179796, 70), new("marble-arch", 527856, 180963, 60),
  ];

  int InLandmarks() { var n = 0; foreach (var w in _w) if (In(_spots, w.Position)) n++; return n; }

  bool LandmarkAhead(Vector2 camera, Vector2 forward) { // a landmark crossing the respawn ring, ahead
    for (var k = 0; k < _spots.Count; k++) {
      var (at, r) = _spots[k]; var d = Vector2.Distance(at, camera);
      if (d + r > SpawnM && d - r < RecycleM - 10 && Vector2.Dot(at - camera, forward) > 0) return true;
    }
    return false;
  }

  public static bool In(IReadOnlyList<(Vector2 At, float R)> spots, Vector2 p) {
    if (spots.Count <= 8) { // the landmarks alone: a scan
      for (var k = 0; k < spots.Count; k++) if (Vector2.DistanceSquared(p, spots[k].At) < spots[k].R * spots[k].R) return true;
      return false;
    }
    // 1.5's high streets add hundreds of spots and In runs per walker per frame and per path point in a Pick: a grid, built once a list
    if (!Grids.TryGetValue(spots, out var grid)) Grids.AddOrUpdate(spots, grid = SpotGrid(spots));
    if (!grid.TryGetValue(Cell(p), out var near)) return false;
    foreach (var (at, r) in near) if (Vector2.DistanceSquared(p, at) < r * r) return true;
    return false;
  }

  const float SpotCellM = 100;
  static (int, int) Cell(Vector2 p) => ((int)MathF.Floor(p.X / SpotCellM), (int)MathF.Floor(p.Y / SpotCellM));
  static readonly System.Runtime.CompilerServices.ConditionalWeakTable<IReadOnlyList<(Vector2 At, float R)>, Dictionary<(int, int), List<(Vector2 At, float R)>>> Grids = new();
  static Dictionary<(int, int), List<(Vector2 At, float R)>> SpotGrid(IReadOnlyList<(Vector2 At, float R)> spots) {
    var grid = new Dictionary<(int, int), List<(Vector2 At, float R)>>();
    foreach (var s in spots) {
      var (lo, hi) = (Cell(s.At - new Vector2(s.R)), Cell(s.At + new Vector2(s.R)));
      for (var i = lo.Item1; i <= hi.Item1; i++) for (var j = lo.Item2; j <= hi.Item2; j++) {
        if (!grid.TryGetValue((i, j), out var l)) grid[(i, j)] = l = [];
        l.Add(s);
      }
    }
    return grid;
  }

  readonly IReadOnlyList<(Vector2 At, float R)> _spots;

  /// <summary>One person: where, which way they face (unit), walking or standing, and their Walker (a pair shares one).</summary>
  public readonly record struct Figure(Vector2 Position, Vector2 Facing, bool Walking, int Walker);

  FootpathNet _net;
  readonly Random _rng;
  readonly List<Walker> _w = [];
  readonly List<Figure> _f = [];
  int _next;

  public IReadOnlyList<Walker> Walkers => _w;
  public IReadOnlyList<Figure> Figures => _f;

  /// <param name="figures">How many people (a pair is two).</param>
  /// <param name="landmarks">Where crowds gather (local centre, radius; London's: Landmarks).</param>
  public Pedestrians(FootpathNet net, int figures, Vector2 camera, Random rng, IReadOnlyList<(Vector2 At, float R)>? landmarks = null) {
    _net = net; _rng = rng; _spots = landmarks ?? [];
    if (net.Count == 0) return;
    var pairs = figures / 4;
    for (var i = 0; i < figures - pairs; i++) {
      var (p, d) = net.Pick(rng, camera, 0, SpawnM, Vector2.Zero, _spots) ?? (rng.Next(net.Count), 0);
      _w.Add(new Walker(net, p, d, rng.Next(2) * 2 - 1, MinSpeed + (float)rng.NextDouble() * (MaxSpeed - MinSpeed), i < pairs));
    }
    Update();
  }

  /// <param name="forward">The camera's heading (local x, z): respawns go ahead of it.</param>
  public void Tick(float dt, Vector2 camera, Vector2 forward) {
    foreach (var w in _w) {
      var inside = _spots.Count > 0 && In(_spots, w.Position);
      w.Tick(dt, _rng);
      if (inside && !In(_spots, w.Position) && _rng.NextDouble() < MillChance) w.MoveTo(w.Path, w.D, -w.Dir); // milling about the landmark
    }
    if (_w.Count > 0) { // one walker a tick may move, so a far walker costs one Pick, not one a frame
      var w = _w[_next = (_next + 1) % _w.Count];
      var far = Vector2.DistanceSquared(w.Position, camera) > RecycleM * RecycleM;
      var crowd = !far && Vector2.Dot(w.Position - camera, forward) < -BehindM && LandmarkAhead(camera, forward) && InLandmarks() < CrowdShare * _w.Count;
      if ((far || crowd) && _net.Pick(_rng, camera, SpawnM, RecycleM - 10, forward, _spots, inSpots: crowd) is { } at)
        w.MoveTo(at.Path, at.D, _rng.Next(2) * 2 - 1);
    }
    Update();
  }

  /// <summary>Moves everyone onto <paramref name="net"/> (a network's streamed chunks changed). Each walker keeps its place and way on
  /// the same path there; one whose path has gone (its chunk dropped, far behind) moves ahead of the camera as a recycled walker does.
  /// A net with no paths is ignored.</summary>
  public void Rebind(FootpathNet net, Vector2 camera, Vector2 forward) {
    if (net.Count == 0) return;
    _net = net;
    foreach (var w in _w) {
      var (p, d) = net.Locate(w.Position, 0.1f) ?? net.Pick(_rng, camera, SpawnM, RecycleM - 10, forward, _spots) ?? (_rng.Next(net.Count), 0);
      w.Rebind(net, p, d, Vector2.Dot(net.Paths[p].Tangent(d), w.Forward) >= 0 ? 1 : -1);
    }
    Update();
  }

  void Update() {
    _f.Clear();
    for (var k = 0; k < _w.Count; k++) {
      var w = _w[k];
      if (!w.Pair) { _f.Add(new(w.Position, w.Forward, !w.Paused, k)); continue; }
      var side = w.Side;  // chatting pairs turn to face each other
      _f.Add(new(w.Position + side * PairSideM, w.Paused ? -side : w.Forward, !w.Paused, k));
      _f.Add(new(w.Position - side * PairSideM, w.Paused ? side : w.Forward, !w.Paused, k));
    }
  }
}

/// <summary>How hard the gantry crowd cheers: 1 at rest. Cheer() (the rider crossing the line, with crowd_cheer) lifts it to Peak over
/// RiseS, holds it, and eases it back to exactly 1 over the last FallS of CheerS.</summary>
public sealed class CrowdExcitement {
  public const double CheerS = 4, Peak = 2.5, RiseS = 0.3, FallS = 1;
  double _t = double.PositiveInfinity;

  public void Cheer() => _t = 0;

  public double Tick(double dt) {
    _t += dt;
    return _t >= CheerS ? 1 : 1 + (Peak - 1) * Math.Min(Smooth(_t / RiseS), Smooth((CheerS - _t) / FallS));
  }

  static double Smooth(double x) { x = Math.Clamp(x, 0, 1); return x * x * (3 - 2 * x); }
}
