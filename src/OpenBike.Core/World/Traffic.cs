using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>A line cars drive along, in their direction of travel, in the local frame (WorldFrame.ToLocal: x east, y up, z south).
/// Closed (a ring) or open; cars treat both as a ring, so a car leaving an open line's end comes back in at its start (ponytail: a pop
/// at the ends, fine for the distant roads; M5b's network joins edges instead).</summary>
public sealed class Lane {
  /// <summary>Ends this close are a ring: the pipeline writes a loop without repeating its first point.</summary>
  public const float CloseM = 5;

  readonly Vector3[] _p;
  readonly float[] _cum; // distance at each point (closed: one more, back at the first point)

  public bool Closed { get; }
  public float LengthM => _cum[^1];

  Lane(Vector3[] p, bool closed) {
    _p = p; Closed = closed;
    _cum = new float[p.Length + (closed ? 1 : 0)];
    for (var i = 1; i < _cum.Length; i++) _cum[i] = _cum[i - 1] + Flat(p[i % p.Length] - p[i - 1]).Length();
  }

  /// <summary>A lane from [e, n, z] points (BNG; points that are short or not finite are skipped), shifted leftM to the left of travel
  /// and reversed if asked. Null with fewer than 2 distinct points: LifeData can hold such lines (a NaN-filtered or one-point path).</summary>
  public static Lane? From(double[][]? points, double originE, double originN, float leftM = 0, bool reverse = false) {
    var p = new List<Vector3>();
    foreach (var q in points ?? [])
      if (q is { Length: >= 2 } && double.IsFinite(q[0]) && double.IsFinite(q[1]) && (q.Length < 3 || double.IsFinite(q[2]))
          && WorldFrame.ToLocal(q[0], q[1], q.Length > 2 ? q[2] : 0, originE, originN) is var v && (p.Count == 0 || Flat(v - p[^1]).LengthSquared() > 1e-4f))
        p.Add(v);
    if (p.Count < 2) return null;
    if (reverse) p.Reverse();
    var closed = p.Count > 2 && Flat(p[0] - p[^1]).Length() <= CloseM;
    if (leftM != 0) {
      var src = p.ToArray();
      for (var i = 0; i < src.Length; i++) { // left of the chord through the neighbours: (dz, -dx)
        int a = i > 0 ? i - 1 : closed ? src.Length - 1 : 0, b = i < src.Length - 1 ? i + 1 : closed ? 0 : i;
        var t = Vector2.Normalize(Flat(src[b] - src[a]));
        p[i] = src[i] + new Vector3(t.Y, 0, -t.X) * leftM;
      }
    }
    return new Lane([.. p], closed);
  }

  public float Wrap(float d) { d %= LengthM; return d < 0 ? d + LengthM : d; }
  /// <summary>d - from wrapped into [-L/2, L/2): how far ahead (+) or behind (-) along the lane.</summary>
  public float Signed(float d, float from) { var x = Wrap(d - from); return x >= LengthM / 2 ? x - LengthM : x; }
  public Vector3 At(float d) { var (i, t) = Seg(d); return Vector3.Lerp(_p[i], _p[(i + 1) % _p.Length], t); }
  /// <summary>Unit direction of travel, flat (x, z).</summary>
  public Vector2 Forward(float d) { var (i, _) = Seg(d); return Vector2.Normalize(Flat(_p[(i + 1) % _p.Length] - _p[i])); }

  /// <summary>The d of the lane point nearest p (local x, z). ponytail: a scan of every point, about 2 µs for the 4.4 km loop.</summary>
  public float Project(Vector2 p) {
    var (best, at) = (float.MaxValue, 0);
    for (var i = 0; i < _p.Length; i++) { var d = Vector2.DistanceSquared(Flat(_p[i]), p); if (d < best) (best, at) = (d, i); }
    return _cum[at];
  }

  (int I, float T) Seg(float d) {
    d = Wrap(d);
    var i = Array.BinarySearch(_cum, d);
    if (i < 0) i = ~i - 1;
    i = Math.Clamp(i, 0, _cum.Length - 2);
    var seg = _cum[i + 1] - _cum[i];
    return (i, seg > 0 ? (d - _cum[i]) / seg : 0);
  }

  internal static Vector2 Flat(Vector3 v) => new(v.X, v.Z);
}

/// <summary>Cars on one Lane, each at its own speed (MinKmh-MaxKmh, the park's 20 mph limit), never closer than MinGapM to the car ahead.
/// A car closing on the one ahead aims to sit FollowM behind it: its target speed is the leader's plus CloseRate per metre of gap over
/// FollowM, and it eases toward that target (never braking harder than BrakeMps2), so it slows smoothly to the leader's pace. No
/// overtaking. Pure: a seeded Random, time advanced by Tick; nothing is allocated after construction.</summary>
public sealed class LaneTraffic {
  public const float MinKmh = 25, MaxKmh = 32, MinGapM = 35, FollowM = 40, CloseRate = 0.4f, AccelMps2 = 1, BrakeMps2 = 2;

  readonly Random _rng;
  readonly float[] _d, _v, _want, _gap;
  readonly int[] _lead;
  int _next = -1;

  public Lane Lane { get; }
  public int Count => _d.Length;
  public float D(int i) => _d[i];
  public float SpeedMps(int i) => _v[i];
  public Vector3 Position(int i) => Lane.At(_d[i]);
  public Vector2 Forward(int i) => Lane.Forward(_d[i]);
  /// <summary>Distance to the car ahead (round the ring); the lane's length for a car alone.</summary>
  public float Gap(int i) { Leaders(); return _gap[i]; }

  /// <summary>Count is capped so the cars fit round the lane FollowM apart. They start spread over the whole lane.</summary>
  public LaneTraffic(Lane lane, int count, Random rng) {
    Lane = lane; _rng = rng;
    var n = Math.Clamp(count, 0, (int)(lane.LengthM / FollowM));
    _d = new float[n]; _v = new float[n]; _want = new float[n]; _gap = new float[n]; _lead = new int[n];
    for (var i = 0; i < n; i++) _want[i] = _v[i] = (MinKmh + (float)rng.NextDouble() * (MaxKmh - MinKmh)) / 3.6f;
    Spread(0, lane.LengthM);
  }

  /// <summary>Puts car i at d with its own speed (km/h, in range) and drives it at that speed from now.</summary>
  public void Place(int i, float d, float wantKmh) { _d[i] = Lane.Wrap(d); _want[i] = _v[i] = Math.Clamp(wantKmh, MinKmh, MaxKmh) / 3.6f; }

  /// <summary>Spreads the cars over [from, from + span) along the lane, at least FollowM apart, with some jitter.</summary>
  public void Spread(float from, float span) {
    if (Count == 0) return;
    var step = Math.Max(span / Count, FollowM);
    for (var i = 0; i < Count; i++) _d[i] = Lane.Wrap(from + i * step + (float)_rng.NextDouble() * (step - FollowM));
  }

  public void Tick(float dt) {
    if (Count == 0 || !(dt > 0)) return;
    Leaders();
    for (var i = 0; i < Count; i++) {
      var target = _lead[i] < 0 ? _want[i] : Math.Clamp(_v[_lead[i]] + CloseRate * (_gap[i] - FollowM), 0, _want[i]);
      _v[i] += Math.Clamp(target - _v[i], -BrakeMps2 * dt, AccelMps2 * dt);
    }
    for (var i = 0; i < Count; i++) _d[i] = Lane.Wrap(_d[i] + _v[i] * dt);
    // Safety net only: the follow law keeps gaps near FollowM, so this never fires in practice (the tests check speeds never jump).
    for (var i = 0; i < Count; i++)
      if (_lead[i] >= 0 && Lane.Wrap(_d[_lead[i]] - _d[i]) < MinGapM) { _d[i] = Lane.Wrap(_d[_lead[i]] - MinGapM); _v[i] = Math.Min(_v[i], _v[_lead[i]]); }
  }

  /// <summary>Keeps the cars round `at` (the rider's d on this lane; cars drive toward it from lower d). One car a call is checked: if it
  /// is over behindM past `at`, or further than maxAheadM + FollowM before it, it moves to a free place minAheadM-maxAheadM before `at`
  /// (out of sight), at its own speed. Returns the car moved, or -1.</summary>
  public int Recycle(float at, float behindM, float minAheadM, float maxAheadM) {
    if (Count == 0) return -1;
    var i = _next = (_next + 1) % Count;
    var rel = Lane.Signed(_d[i], at);
    if (rel <= behindM && rel >= -(maxAheadM + FollowM)) return -1;
    var d = Lane.Wrap(at - minAheadM - (float)_rng.NextDouble() * (maxAheadM - minAheadM));
    for (var k = 0; k < Count; k++) if (k != i && Math.Abs(Lane.Signed(_d[k], d)) < FollowM) return -1; // not free: try again later
    _d[i] = d; _v[i] = _want[i];
    return i;
  }

  // Each car's leader (the nearest car ahead round the ring) and gap. ponytail: O(n^2), with n <= 8 per lane.
  void Leaders() {
    for (var i = 0; i < Count; i++) {
      var (best, lead) = (Lane.LengthM, -1);
      for (var k = 0; k < Count; k++) {
        if (k == i) continue;
        var g = Lane.Wrap(_d[k] - _d[i]);
        if (g > 0 && g < best) (best, lead) = (g, k);
      }
      (_gap[i], _lead[i]) = (best, lead);
    }
  }
}

/// <summary>Traffic laid out from lanes.json beside a loop (the rideable route, local x, z in ride order): cars on the oncoming lane,
/// parked cars at the left kerb and cars both ways on the distant roads. Cars never enter the rider's side of the road: the oncoming
/// lane is refused unless a whole car fits right of the centreline, and parked cars sit ParkM left of it, clear of the riding line.
/// Empty when lanes.json is missing (an older pipeline run) or the counts are 0, so the game just skips traffic.</summary>
public sealed class TrafficPlan {
  /// <summary>The kit's cars scaled to 1.8 m wide.</summary>
  public const float CarHalfM = 0.9f;
  /// <summary>The rider's line, left of the centreline (RideScene places the rider there), their half-width at the bars and shoulders,
  /// and the gap a parked car leaves them.</summary>
  public const float RiderLeftM = 1.5f, RiderHalfM = 0.3f, PassM = 0.3f;
  /// <summary>Where the ghosts ride, left of the centreline (ruling R9): on the rider's right, towards the centreline, so they never pass
  /// through the parked cars at the kerb; PREV a rider's width further right, so two level ghosts don't overlap. Both stay clear of the
  /// oncoming cars (the data's lane at -2.5 m puts a car's inside edge at -1.6 m).</summary>
  public const float GhostLeftM = 0.4f, PrevGhostLeftM = -0.4f;
  /// <summary>Where a parked car's centre sits left of the centreline: its inside edge clears the rider by PassM. That is 0.4 m further out
  /// than the bays' 2.6 m line, so on the 7 m road the outside wheels sit about 0.2 m over the kerb line (tight to the kerb).</summary>
  public const float ParkM = RiderLeftM + RiderHalfM + PassM + CarHalfM;
  /// <summary>Room for one parked car along a bay.</summary>
  public const float SlotM = 6;
  /// <summary>Distant lanes: 1.5 m left of a road's line each way; roads shorter than MinRoadM (cars pop at an open road's ends: at 500 m
  /// a car does so about once a minute, and only Marylebone Road's two carriageways qualify in Regent's Park) or that come within ClearM
  /// of the loop are not used.</summary>
  public const float DistantLeftM = 1.5f, MinRoadM = 500, ClearM = 10;
  const int CheckEvery = 5; // lane points checked against the loop: they are 2 m apart
  /// <summary>JoinPieces: piece ends this close touch; a gap up to JoinGapM (the pipeline drops a piece under 20 m) may be bridged; two pieces
  /// join only where they run on within JoinDeg of each other's way (and of the gap's), measured over their last TangentM.</summary>
  public const double TouchM = 0.05, JoinGapM = 20, JoinDeg = 30, TangentM = 10;

  public LaneTraffic? Oncoming { get; }
  /// <summary>Position (local, y = road height) and unit direction (x, z) the car faces: the ride direction, as UK cars park.</summary>
  public IReadOnlyList<(Vector3 Pos, Vector2 Fwd)> Parked { get; }
  public IReadOnlyList<LaneTraffic> Distant { get; }
  public bool IsEmpty => Oncoming is null && Parked.Count == 0 && Distant.Count == 0;

  TrafficPlan(LaneTraffic? oncoming, IReadOnlyList<(Vector3, Vector2)> parked, IReadOnlyList<LaneTraffic> distant) =>
    (Oncoming, Parked, Distant) = (oncoming, parked, distant);

  /// <param name="route">The loop's centreline, local (x, z), in ride order; empty or under 3 points: no traffic.</param>
  public static TrafficPlan Build(LifeData life, IReadOnlyList<Vector2> route, double originE, double originN, int oncoming, int parked, int distant, Random rng) {
    if (route.Count < 3) return new(null, [], []);
    LaneTraffic? on = null;
    if (oncoming > 0 && Lane.From(life.Lanes.Oncoming?.Points, originE, originN) is { } lane && RightOfCentre(lane, route))
      on = new LaneTraffic(lane, oncoming, rng) is { Count: > 0 } t ? t : null;
    return new(on, parked > 0 ? Park(life.Lanes.Bays, route, originE, originN, parked, rng) : [], distant > 0 ? Roads(life.Lanes.AmbientRoads, route, originE, originN, distant, rng) : []);
  }

  // The rider-lane guard: every car on the lane is wholly right of the centreline (sampled every CheckEvery points).
  static bool RightOfCentre(Lane lane, IReadOnlyList<Vector2> route) {
    for (var d = 0f; d < lane.LengthM; d += CheckEvery * 2) if (Nearest(route, Lane.Flat(lane.At(d))).Lateral > -CarHalfM) return false;
    return true;
  }

  static List<(Vector3, Vector2)> Park(IEnumerable<ParkingBay> bays, IReadOnlyList<Vector2> route, double oe, double on, int count, Random rng) {
    var slots = new List<(Vector3, Vector2)>();
    foreach (var b in bays) {
      if (b.Side != "left" || Lane.From(b.Points, oe, on) is not { } bay) continue; // left kerb only (ruling R8)
      for (var s = SlotM / 2; s <= bay.LengthM - SlotM / 2; s += SlotM) {
        var p = bay.At(s);
        var (c, left, lat) = Nearest(route, Lane.Flat(p));
        if (lat <= 0) continue; // a "left" bay that lies right of the centreline would sit on the oncoming lane
        var at = c + left * ParkM;
        var pos = new Vector3(at.X, p.Y, at.Y);
        if (!slots.Exists(q => Vector3.DistanceSquared(q.Item1, pos) < (SlotM - 0.5f) * (SlotM - 0.5f))) // bays can overlap
          slots.Add((pos, new Vector2(-left.Y, left.X)));
      }
    }
    return [.. slots.OrderBy(_ => rng.Next()).Take(count)];
  }

  static List<LaneTraffic> Roads(IEnumerable<AmbientRoad> roads, IReadOnlyList<Vector2> route, double oe, double on, int count, Random rng) =>
    Cars(roads.Select(r => r.Points).Where(p => Lane.From(p, oe, on) is { LengthM: >= MinRoadM } line && !Near(line, route)), oe, on, count, rng);

  static bool Near(Lane line, IReadOnlyList<Vector2> route) {
    for (var d = 0f; d < line.LengthM; d += CheckEvery * 2) if (Math.Abs(Nearest(route, Lane.Flat(line.At(d))).Lateral) < ClearM) return true;
    return false;
  }

  /// <summary>Network mode's distant cars (ruling R16): the area's ambient roads (JoinPieces) with every stretch within ClearM of a network
  /// road's carriageway cut out (its half-width + ClearM from its centreline: Marylebone Road and Park Road meet Baker Street), so no car
  /// ever touches a road the rider can ride; each stretch left of MinRoadM or more is driven both ways, as on the M1 loop.</summary>
  public static List<LaneTraffic> NetworkDistant(IEnumerable<AmbientRoad> roads, RoadGraph graph, double originE, double originN, int count, Random rng) {
    if (count <= 0) return [];
    var edges = graph.Edges.Values.Select(e => (e.Points, Clear: e.WidthM / 2 + ClearM,
      Box: (E0: e.Points.Min(p => p.E), N0: e.Points.Min(p => p.N), E1: e.Points.Max(p => p.E), N1: e.Points.Max(p => p.N)))).ToArray();
    bool OnNetwork(double[] q) {
      foreach (var (pts, clear, b) in edges) {
        if (q[0] < b.E0 - clear || q[0] > b.E1 + clear || q[1] < b.N0 - clear || q[1] > b.N1 + clear) continue;
        for (var i = 1; i < pts.Count; i++) if (SegmentM(q[0], q[1], pts[i - 1].E, pts[i - 1].N, pts[i].E, pts[i].N) < clear) return true;
      }
      return false;
    }
    var stretches = new List<double[][]>();
    foreach (var r in roads) {
      var run = new List<double[]>();
      foreach (var q in r.Points.Append<double[]?>(null)) // null: the road's end closes the last stretch
        if (q is { Length: >= 2 } && !OnNetwork(q)) run.Add(q);
        else if (run.Count > 0) { if (Lane.From([.. run], originE, originN) is { LengthM: >= MinRoadM }) stretches.Add([.. run]); run.Clear(); }
    }
    return Cars(stretches, originE, originN, count, rng);
  }

  static double SegmentM(double e, double n, double ae, double an, double be, double bn) {
    double de = be - ae, dn = bn - an, l2 = de * de + dn * dn;
    var t = l2 > 0 ? Math.Clamp(((e - ae) * de + (n - an) * dn) / l2, 0, 1) : 0;
    return double.Hypot(e - ae - t * de, n - an - t * dn);
  }

  /// <summary>A network area's ambient roads, whole again as the pipeline's line merge made them for the M1 loop: its chunks cut them at
  /// their edges (chunkM), and the pipeline drops a piece under 20 m, so where a road clips a chunk's corner a gap is left. Pieces of one road
  /// (same name) join end to end where exactly two piece ends touch (within TouchM), or across a gap up to JoinGapM between two free ends that
  /// both lie on chunk edges; either way only where the two run on within JoinDeg of each other (and of the gap). So a junction of three, or
  /// a fork left when a short piece was dropped, stays apart, and a dual carriageway's other side, 10-20 m across, never joins as a U-turn.
  /// Pieces may run either way round.</summary>
  public static AmbientRoad[] JoinPieces(IEnumerable<AmbientRoad> pieces, double chunkM) {
    var open = pieces.Select(p => (p.Name, Pts: p.Points.Where(q => q is { Length: >= 2 } && double.IsFinite(q[0]) && double.IsFinite(q[1])).ToList()))
      .Where(p => p.Pts.Count >= 2).ToList();
    var ends = open.SelectMany(p => new[] { (p.Name, P: p.Pts[0]), (p.Name, P: p.Pts[^1]) }).ToArray();
    int Degree(string name, double[] at) => ends.Count(x => x.Name == name && Dist(x.P, at) < TouchM);
    bool OnEdge(double[] p) => Math.Abs(Math.IEEERemainder(p[0], chunkM)) < TouchM || Math.Abs(Math.IEEERemainder(p[1], chunkM)) < TouchM;
    var joined = new List<AmbientRoad>();
    while (open.Count > 0) {
      var (name, pts) = open[^1]; open.RemoveAt(open.Count - 1);
      for (var side = 0; side < 2; side++) { // its end, then (reversed) its start
        for (var (k, rev) = Follower(open, name, pts, Degree, OnEdge); k >= 0; (k, rev) = Follower(open, name, pts, Degree, OnEdge)) {
          var q = open[k].Pts; open.RemoveAt(k);
          if (rev) q.Reverse();
          pts.AddRange(Dist(q[0], pts[^1]) < TouchM ? q.Skip(1) : q);
        }
        pts.Reverse();
      }
      joined.Add(new(name, [.. pts]));
    }
    return [.. joined];
  }

  // The open piece that carries on from pts' end, and whether it runs the other way round; K = -1 when none does.
  static (int K, bool Rev) Follower(List<(string Name, List<double[]> Pts)> open, string name, List<double[]> pts, Func<string, double[], int> degree,
      Func<double[], bool> onEdge) {
    var end = pts[^1]; var (best, at) = (JoinGapM, (-1, false));
    var (deg, cos) = (degree(name, end), Math.Cos(JoinDeg * Math.PI / 180));
    var gapFrom = deg == 1 && onEdge(end);
    var (te, tn) = Way(pts, atEnd: true);
    for (var k = 0; k < open.Count; k++) {
      if (open[k].Name != name) continue;
      foreach (var rev in new[] { false, true }) {
        var q = open[k].Pts; var b0 = rev ? q[^1] : q[0];
        var d = Dist(end, b0);
        if (d >= best || (d < TouchM ? deg != 2 : !gapFrom || degree(name, b0) != 1 || !onEdge(b0))) continue;
        var (be, bn) = Way(q, atEnd: rev); if (rev) (be, bn) = (-be, -bn); // the way it runs on from b0
        var (ge, gn) = d < TouchM ? (te, tn) : ((b0[0] - end[0]) / d, (b0[1] - end[1]) / d);
        if (te * ge + tn * gn > cos && ge * be + gn * bn > cos) (best, at) = (d, (k, rev));
      }
    }
    return at;
  }

  // The unit way a polyline runs at its end (out of it) or its start (into it), over its last TangentM.
  static (double E, double N) Way(List<double[]> p, bool atEnd) {
    var (a, i) = atEnd ? (p[^1], p.Count - 2) : (p[0], 1);
    while (i > 0 && i < p.Count - 1 && Dist(p[i], a) < TangentM) i += atEnd ? -1 : 1;
    var b = p[i]; var l = Math.Max(Dist(a, b), 1e-9);
    return atEnd ? ((a[0] - b[0]) / l, (a[1] - b[1]) / l) : ((b[0] - a[0]) / l, (b[1] - a[1]) / l);
  }

  static double Dist(double[] a, double[] b) => double.Hypot(a[0] - b[0], a[1] - b[1]);

  // Each road both ways, 1.5 m left of its line; the cars shared out by length.
  static List<LaneTraffic> Cars(IEnumerable<double[][]> roads, double oe, double on, int count, Random rng) {
    var lanes = new List<Lane>();
    foreach (var p in roads) {
      lanes.Add(Lane.From(p, oe, on, DistantLeftM)!);
      lanes.Add(Lane.From(p, oe, on, DistantLeftM, reverse: true)!);
    }
    var (total, along, given, cars) = (lanes.Sum(l => l.LengthM), 0f, 0, new List<LaneTraffic>());
    foreach (var l in lanes) { // by length, rounding the running total so the counts add up to `count`
      along += l.LengthM;
      var n = (int)Math.Round(count * along / total) - given; given += n;
      if (new LaneTraffic(l, n, rng) is { Count: > 0 } t) cars.Add(t);
    }
    return cars;
  }

  /// <summary>The point of a closed loop (local x, z) nearest p, the loop's unit left there, and p's signed distance from it (+ left of
  /// the ride direction). ponytail: a scan of every segment; it runs a few hundred times while traffic is built, never per frame.</summary>
  public static (Vector2 At, Vector2 Left, float Lateral) Nearest(IReadOnlyList<Vector2> route, Vector2 p) {
    var (best, at, left, lat) = (float.MaxValue, Vector2.Zero, Vector2.Zero, 0f);
    for (var i = 0; i < route.Count; i++) {
      Vector2 a = route[i], ab = route[(i + 1) % route.Count] - a;
      var len2 = ab.LengthSquared();
      if (len2 < 1e-8f) continue;
      var c = a + ab * Math.Clamp(Vector2.Dot(p - a, ab) / len2, 0, 1);
      var d2 = Vector2.DistanceSquared(p, c);
      if (d2 >= best) continue;
      var u = ab / MathF.Sqrt(len2);
      (best, at, left) = (d2, c, new Vector2(u.Y, -u.X)); // left of (dx, dz) is (dz, -dx): x east, z south
      lat = (Vector2.Dot(p - a, left) >= 0 ? 1 : -1) * MathF.Sqrt(d2);
    }
    return (at, left, lat);
  }
}
