namespace OpenBike.Core.World;

/// <summary>A network area's traffic, resolved against the way the rider is riding (any edge can be ridden either way, and the rider can
/// U-turn). Moving cars drive the lane on the rider's right (LaneM right of the centreline) toward them, along the roads the rider will
/// ride: the cursor's way ahead, across junctions. Parked cars stand at the rider's left kerb, clear of the riding line (as TrafficPlan).
/// A place is a ride distance: the rider's DistanceM when they reach that spot, which holds still while the way ahead stays the same.
/// When the way changes (a pick at a junction, a U-turn), every car on a stretch that is no longer on it is hidden at once, so no car is
/// ever on the rider's half of the road; hidden cars respawn later out of sight. Cars keep to car edges and out of arch passages. A
/// moving car spawns SpawnMinM-SpawnMaxM ahead on the run of car road the rider is on, which ends at a car-free stretch or at a junction
/// turning more than SharpRad either way (round a sharp right turn a car would cut the corner; round a hairpin left one, such as Clarence
/// Gate's 130 degrees, the two carriageways overlap at the mouth), and is hidden PassedM after passing the rider, out of the chase
/// camera's view.
/// Pure: a seeded Random, time advanced by Tick; BNG metres in and out.</summary>
public sealed class RiderTraffic {
  /// <summary>The oncoming lane right of the centreline (lanes.json edge_oncoming offset_m).</summary>
  public const double LaneM = 2.5;
  public const double SpawnMinM = 280, SpawnMaxM = 520, AheadM = 600, PassedM = 4;
  /// <summary>Turns sharper than this, either way, end the car road (see the class summary).</summary>
  public const double SharpRad = Math.PI / 4;
  /// <summary>No parking this near a node (junction mouths stay clear); no moving car this near a sharp turn.</summary>
  public const double NodeClearM = 15, CornerM = 8;
  /// <summary>Parked cars stand on the way within these distances of the rider; KerbGapM from the kerb on wider roads.</summary>
  public const double ParkBehindM = 20, ParkAheadM = 400, KerbGapM = 0.2;
  /// <summary>One in SlotsPerCar of the kerb's parking slots is taken on High (12 cars), fewer with fewer cars: about the M1 loop's share.</summary>
  public const double SlotsPerCar = 7;
  const double ChordM = 3, StepM = 2, JumpM = 50, MatchM = 0.5, ReParkM = 20, HeadingWindowM = 20;

  /// <summary>One edge of the rider's way, in their direction, starting at ride distance D0.</summary>
  public readonly record struct Seg(GraphEdge Edge, int Dir, double D0) { public double End => D0 + Edge.LengthM; }
  /// <summary>A car's place (BNG, H the road's height) and the way it faces (bearing, as TrackSample.HeadingRad).</summary>
  public readonly record struct Spot(double E, double N, double H, double HeadingRad);
  /// <summary>A parked car: its spot and a number fixed for its slot (the game picks its model by it).</summary>
  public readonly record struct ParkedCar(Spot At, int Seed);

  readonly RoadGraph _g;
  readonly HashSet<string> _cars;
  readonly int _parkedMax;
  readonly Random _rng;
  readonly double[] _d, _v, _want;
  readonly bool[] _shown;
  readonly int[] _lead;
  readonly Dictionary<string, double[]> _slots = [];
  readonly Dictionary<(string, int), int> _taken = []; // slot -> its seed, or -1: a free slot (decided once, the first time it is seen)
  readonly List<ParkedCar> _parked = [];
  (double E, double N, double R)[] _carFree = [];
  List<Seg> _way = [];
  List<double> _sharp = [];
  double _r = double.NaN, _parkR = double.NaN;
  int _next;

  public int Count => _d.Length;
  public IReadOnlyList<Seg> Way => _way;
  public bool Shown(int i) => _shown[i];
  public double D(int i) => _d[i];
  public double SpeedMps(int i) => _v[i];
  /// <summary>Recomputed when the way changes or the rider has gone ReParkM; Version counts the recomputes.</summary>
  public IReadOnlyList<ParkedCar> Parked => _parked;
  public int ParkedVersion { get; private set; }

  /// <param name="carEdges">The edges with motor traffic (graph.json cars).</param>
  /// <param name="oncoming">Moving cars (WorldDetailLevel.Oncoming).</param>
  /// <param name="parked">At most this many parked cars at once (WorldDetailLevel.Parked); it sets the share of slots taken too.</param>
  public RiderTraffic(RoadGraph graph, IEnumerable<string> carEdges, int oncoming, int parked, Random rng) {
    _g = graph; _cars = [.. carEdges]; _parkedMax = Math.Max(0, parked); _rng = rng;
    var n = Math.Max(0, oncoming);
    _d = new double[n]; _v = new double[n]; _want = new double[n]; _shown = new bool[n]; _lead = new int[n];
    for (var i = 0; i < n; i++) _want[i] = _v[i] = (LaneTraffic.MinKmh + rng.NextDouble() * (LaneTraffic.MaxKmh - LaneTraffic.MinKmh)) / 3.6;
  }

  /// <summary>The parking bays of the chunks loaded now (lanes.json, each on the left kerb of its edge's From to To): every whole SlotM
  /// along an edge that a bay covers is a slot, wherever the rider rides it from.</summary>
  public void SetBays(IEnumerable<ParkingBay> bays) {
    _slots.Clear();
    foreach (var g in bays.Where(b => b.Edge is { } e && _cars.Contains(e) && _g.Edges.ContainsKey(e) && b.Points.Length >= 2).GroupBy(b => b.Edge!)) {
      var e = _g.Edges[g.Key];
      var spans = g.Select(b => { double a = Along(e, b.Points[0]), z = Along(e, b.Points[^1]); return (Math.Min(a, z), Math.Max(a, z)); }).OrderBy(x => x.Item1).ToList();
      var slots = new List<double>();
      for (var i = 0; i < spans.Count; i++) {
        var (a, z) = spans[i];
        while (i + 1 < spans.Count && spans[i + 1].Item1 <= z + 1) z = Math.Max(z, spans[++i].Item2); // pieces of one bay at chunk seams
        for (var k = (int)Math.Ceiling(a / TrafficPlan.SlotM); (k + 1) * TrafficPlan.SlotM <= z; k++) {
          var s = (k + 0.5) * TrafficPlan.SlotM;
          if (s >= NodeClearM && s <= e.LengthM - NodeClearM) slots.Add(s);
        }
      }
      if (slots.Count > 0) _slots[g.Key] = [.. slots];
    }
    _parkR = double.NaN;
  }

  /// <summary>Arch passages (centre and radius, BNG): no car drives through or parks in one.</summary>
  public void SetCarFree(IEnumerable<(double E, double N, double R)> zones) { _carFree = [.. zones]; _parkR = double.NaN; }

  /// <summary>Moves the cars on by dt with the rider at <paramref name="riderD"/> (their DistanceM) on <paramref name="cursor"/>.</summary>
  public void Tick(double dt, NetworkCursor cursor, double riderD) {
    var way = WayAhead(cursor, riderD);
    var changed = way.Count != _way.Count;
    for (var i = 0; i < way.Count && !changed; i++) changed = !Same(way[i], _way[i]);
    if (changed) {
      for (var i = 0; i < Count; i++) // re-resolve: a car on a stretch the rider will no longer ride goes now
        if (_shown[i] && (Find(_way, _d[i]) is var k && (k < 0 || !way.Exists(s => Same(s, _way[k]))))) _shown[i] = false;
      (_way, _sharp) = (way, Sharp(way));
    }
    var jumped = !(Math.Abs(riderD - _r) < JumpM);
    _r = riderD;
    if (jumped) { Array.Fill(_shown, false); Spread(); }
    else Follow(dt);
    for (var i = 0; i < Count; i++)
      if (_shown[i] && (_d[i] < riderD - PassedM || !CarAt(_d[i]))) _shown[i] = false;
    Spawn();
    if (changed || !(Math.Abs(riderD - _parkR) < ReParkM)) Park();
  }

  /// <summary>Car i's spot: on the lane right of the way, facing the rider.</summary>
  public Spot Car(int i) {
    var (c, h) = (Point(_d[i]), Heading(_d[i]));
    return new(c.E + Math.Cos(h) * LaneM, c.N - Math.Sin(h) * LaneM, c.H, h + Math.PI);
  }

  // The way: the edge before the rider's (when they rode on into this one, not when they turned back), theirs, and the cursor's way on
  // until AheadM, stopping where it turns back (beyond a U-turn the lane would be on the rider's side of the same road).
  List<Seg> WayAhead(NetworkCursor cursor, double riderD) {
    var ahead = cursor.EdgesAhead(AheadM);
    var cur = new Seg(ahead[0].Edge, ahead[0].Dir, riderD - cursor.Position.RoadOffsetM);
    var w = new List<Seg>();
    var k = _way.FindIndex(s => Same(s, cur));
    if (k > 0) w.Add(_way[k - 1]);
    w.Add(cur);
    for (var i = 1; i < ahead.Count && !(ReferenceEquals(ahead[i].Edge, w[^1].Edge) && ahead[i].Dir == -w[^1].Dir); i++) w.Add(new(ahead[i].Edge, ahead[i].Dir, w[^1].End));
    return w;
  }

  static bool Same(Seg a, Seg b) => ReferenceEquals(a.Edge, b.Edge) && a.Dir == b.Dir && Math.Abs(a.D0 - b.D0) < MatchM;

  // Ride distances of the nodes where the way turns by more than SharpRad (the junction headings, as the cursor reads them).
  static List<double> Sharp(List<Seg> way) {
    var l = new List<double>();
    for (var i = 0; i + 1 < way.Count; i++) {
      double a = Bearing(way[i].Edge, way[i].Dir, true), b = Bearing(way[i + 1].Edge, way[i + 1].Dir, false);
      if (Math.Abs(Math.IEEERemainder(b - a, 2 * Math.PI)) > SharpRad) l.Add(way[i].End);
    }
    return l;
  }

  static double Bearing(GraphEdge e, int dir, bool arriving) {
    double w = Math.Min(HeadingWindowM, e.LengthM), s = arriving ? e.LengthM - w : 0;
    TrackSample a = NetworkCursor.Sample(e, dir, s), b = NetworkCursor.Sample(e, dir, s + w);
    return Math.Atan2(b.E - a.E, b.N - a.N);
  }

  static int Find(List<Seg> way, double d) {
    for (var i = 0; i < way.Count; i++) if (d >= way[i].D0 && (d < way[i].End || i == way.Count - 1 && d <= way[i].End)) return i;
    return -1;
  }

  TrackSample Point(double d) {
    var i = Find(_way, d);
    if (i < 0) i = d < _way[0].D0 ? 0 : _way.Count - 1;
    var s = _way[i];
    return NetworkCursor.Sample(s.Edge, s.Dir, Math.Clamp(d - s.D0, 0, s.Edge.LengthM));
  }

  double Heading(double d) { var (a, b) = (Point(d - ChordM), Point(d + ChordM)); return Math.Atan2(b.E - a.E, b.N - a.N); }

  bool CarAt(double d) {
    var i = Find(_way, d);
    if (i < 0 || !_cars.Contains(_way[i].Edge.Id) || _sharp.Exists(x => Math.Abs(x - d) < CornerM)) return false;
    if (_carFree.Length == 0) return true;
    var p = Point(d);
    return !Array.Exists(_carFree, z => (p.E - z.E) * (p.E - z.E) + (p.N - z.N) * (p.N - z.N) < z.R * z.R);
  }

  // Car road all the way from the rider to d (and a car's length past it).
  bool CarRun(double from, double to) {
    for (var x = from; x < to + 2 + StepM; x += StepM) if (!CarAt(Math.Min(x, to + 2))) return false;
    return true;
  }

  bool Free(double d) { for (var k = 0; k < Count; k++) if (_shown[k] && Math.Abs(_d[k] - d) < LaneTraffic.FollowM) return false; return true; }

  // A new start (the ride's first frame): the cars spread along the car road ahead, FollowM apart at least.
  void Spread() {
    if (Count == 0) return;
    var step = Math.Max((SpawnMaxM - 30) / Count, LaneTraffic.FollowM);
    for (var i = 0; i < Count; i++) {
      var d = _r + 30 + i * step + _rng.NextDouble() * (step - LaneTraffic.FollowM);
      if (CarRun(_r, d)) { _shown[i] = true; _d[i] = d; _v[i] = _want[i]; }
    }
  }

  // One hidden car a tick may come in, out of sight ahead, if that place is free.
  void Spawn() {
    if (Count == 0) return;
    var i = _next = (_next + 1) % Count;
    if (_shown[i]) return;
    var d = _r + SpawnMinM + _rng.NextDouble() * (SpawnMaxM - SpawnMinM);
    if (Free(d) && CarRun(_r, d)) { _shown[i] = true; _d[i] = d; _v[i] = _want[i]; }
  }

  // LaneTraffic's follow law, toward lower ride distance: aim FollowM behind the car ahead, never braking harder than BrakeMps2.
  void Follow(double dt) {
    if (!(dt > 0)) return;
    var lead = _lead;
    for (var i = 0; i < Count; i++) {
      lead[i] = -1;
      if (!_shown[i]) continue;
      for (var k = 0; k < Count; k++) if (k != i && _shown[k] && _d[k] < _d[i] && (lead[i] < 0 || _d[k] > _d[lead[i]])) lead[i] = k;
      var target = lead[i] < 0 ? _want[i] : Math.Clamp(_v[lead[i]] + LaneTraffic.CloseRate * (_d[i] - _d[lead[i]] - LaneTraffic.FollowM), 0, _want[i]);
      _v[i] += Math.Clamp(target - _v[i], -LaneTraffic.BrakeMps2 * dt, LaneTraffic.AccelMps2 * dt);
    }
    for (var i = 0; i < Count; i++) if (_shown[i]) _d[i] -= _v[i] * dt;
    for (var i = 0; i < Count; i++) // safety net only, as LaneTraffic's
      if (_shown[i] && lead[i] >= 0 && _d[i] - _d[lead[i]] < LaneTraffic.MinGapM) { _d[i] = _d[lead[i]] + LaneTraffic.MinGapM; _v[i] = Math.Min(_v[i], _v[lead[i]]); }
  }

  // The taken slots on the way's car edges near the rider, at their left kerb (TrafficPlan.ParkM out, or tight to a wider road's kerb),
  // facing their way; the nearest _parkedMax.
  void Park() {
    _parkR = _r; ParkedVersion++;
    var found = new List<(double Dist, ParkedCar Car)>();
    foreach (var seg in _way) {
      if (!_slots.TryGetValue(seg.Edge.Id, out var slots)) continue;
      var e = seg.Edge;
      var off = Math.Max(TrafficPlan.ParkM, e.WidthM / 2 - TrafficPlan.CarHalfM - KerbGapM);
      foreach (var s in slots) {
        var along = seg.Dir == 1 ? s : e.LengthM - s;
        var d = seg.D0 + along;
        if (d < _r - ParkBehindM || d > _r + ParkAheadM || Taken(e.Id, s) is not { } seed) continue;
        var c = NetworkCursor.Sample(e, seg.Dir, along);
        TrackSample a = NetworkCursor.Sample(e, seg.Dir, Math.Max(0, along - ChordM)), b = NetworkCursor.Sample(e, seg.Dir, Math.Min(e.LengthM, along + ChordM));
        var h = Math.Atan2(b.E - a.E, b.N - a.N);
        var at = new Spot(c.E - Math.Cos(h) * off, c.N + Math.Sin(h) * off, c.H, h);
        if (!Array.Exists(_carFree, z => (at.E - z.E) * (at.E - z.E) + (at.N - z.N) * (at.N - z.N) < z.R * z.R)) found.Add((Math.Abs(d - _r), new(at, seed)));
      }
    }
    _parked.Clear();
    _parked.AddRange(found.OrderBy(x => x.Dist).Take(_parkedMax).Select(x => x.Car));
  }

  int? Taken(string edge, double s) {
    var key = (edge, (int)(s / TrafficPlan.SlotM));
    if (!_taken.TryGetValue(key, out var seed)) _taken[key] = seed = _rng.NextDouble() * SlotsPerCar * 12 < _parkedMax ? _rng.Next(int.MaxValue) : -1;
    return seed < 0 ? null : seed;
  }

  // How far along e (from its From) the point nearest p lies.
  static double Along(GraphEdge e, double[] p) {
    var (best, at) = (double.MaxValue, 0.0);
    for (var i = 0; i + 1 < e.Points.Count; i++) {
      TrackSample a = e.Points[i], b = e.Points[i + 1];
      double dx = b.E - a.E, dn = b.N - a.N, len2 = dx * dx + dn * dn;
      var t = len2 > 0 ? Math.Clamp(((p[0] - a.E) * dx + (p[1] - a.N) * dn) / len2, 0, 1) : 0;
      double ex = a.E + dx * t - p[0], en = a.N + dn * t - p[1], m = ex * ex + en * en;
      if (m < best) (best, at) = (m, a.RoadOffsetM + t * (b.RoadOffsetM - a.RoadOffsetM));
    }
    return at;
  }
}
