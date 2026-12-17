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
/// camera's view. The way is worked out again only when the rider's edge, direction or pick changes or its end comes within AheadM, and
/// steady riding allocates nothing. With markings (KerbParking) parked cars keep to the kerbs the markings allow, and the first few cars
/// are buses that come only where the road is a bus road all the way to the rider. Pure: a seeded Random, time advanced by Tick; BNG
/// metres in and out.</summary>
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
  /// <summary>A bus's half width (tools/assets/vehicles.py: 2.55 m wide, mirrors folded in) and half length (11.2 m). It drives BusLaneM
  /// right of the centreline, so its inner side is where a car's is; it is hidden BusPassedM after passing the rider (its front where
  /// a car's is then).</summary>
  public const double BusHalfM = 1.3, BusHalfLengthM = 5.6, BusLaneM = LaneM + BusHalfM - TrafficPlan.CarHalfM, BusPassedM = PassedM + BusHalfLengthM - 2.25;
  const double ChordM = 3, StepM = 2, JumpM = 50, MatchM = 0.5, ReParkM = 20, HeadingWindowM = 20;

  /// <summary>One edge of the rider's way, in their direction, starting at ride distance D0.</summary>
  public readonly record struct Seg(GraphEdge Edge, int Dir, double D0) { public double End => D0 + Edge.LengthM; }
  /// <summary>A car's place (BNG, H the road's height), bearing and pitch in its direction of travel (positive uphill).</summary>
  public readonly record struct Spot(double E, double N, double H, double HeadingRad, double PitchRad = 0);
  /// <summary>A parked car: its spot, a number fixed for its slot (the game picks its model by it) and its slot (edge and index along it,
  /// from the edge's From): the same slot whichever way the rider rides the edge, standing at whichever kerb is then their left.</summary>
  public readonly record struct ParkedCar(Spot At, int Seed, string Edge, int Slot);

  readonly RoadGraph _g;
  readonly HashSet<string> _cars;
  readonly int _parkedMax, _seed, _buses;
  readonly Func<string, double, double, int, bool>? _kerbOk;
  readonly Func<string, double, bool>? _busRoad;
  readonly MarkingsData? _markings;
  readonly Random _rng;
  readonly double[] _d, _v, _want;
  readonly bool[] _shown;
  readonly int[] _lead;
  readonly Dictionary<string, double[]> _slots = [];
  readonly List<ParkedCar> _parked = [];
  readonly List<(double Dist, ParkedCar Car)> _found = [];
  readonly List<(GraphEdge Edge, int Dir)> _ahead = [];
  readonly List<double> _sharp = [];
  (double E, double N, double R)[] _carFree = [];
  List<Seg> _way = [], _spare = [];
  string? _wayEdge; int _wayDir; (TurnChoice, string)? _wayPick; bool _wayCut;
  double _r = double.NaN, _parkR = double.NaN, _runFrom = double.NaN, _runEnd = double.NaN, _busFrom = double.NaN, _busEnd = double.NaN;
  int _next;

  public int Count => _d.Length;
  public IReadOnlyList<Seg> Way => _way;
  public bool Shown(int i) => _shown[i];
  public double D(int i) => _d[i];
  public double SpeedMps(int i) => _v[i];
  /// <summary>Car i is a bus (the first <c>buses</c> of the constructor).</summary>
  public bool Bus(int i) => i < _buses;
  /// <summary>Recomputed when the way changes or the rider has gone ReParkM; Version counts the recomputes.</summary>
  public IReadOnlyList<ParkedCar> Parked => _parked;
  public int ParkedVersion { get; private set; }

  /// <param name="carEdges">The edges with motor traffic (graph.json cars).</param>
  /// <param name="oncoming">Moving cars (WorldDetailLevel.Oncoming).</param>
  /// <param name="parked">At most this many parked cars at once (WorldDetailLevel.Parked); it sets the share of slots taken too.</param>
  /// <param name="kerbOk">Where a car may park (KerbParking.For: edge, from, to, side); null: at every bay slot.</param>
  /// <param name="busRoad">Where a bus may run (KerbParking.BusRoad: edge, metres along it); null: nowhere.</param>
  /// <param name="buses">How many of the moving cars, the first ones, are buses (VehicleFleet.Buses).</param>
  /// <param name="markings">Cycle lanes and separators the oncoming vehicles must keep clear of.</param>
  public RiderTraffic(RoadGraph graph, IEnumerable<string> carEdges, int oncoming, int parked, Random rng,
      Func<string, double, double, int, bool>? kerbOk = null, Func<string, double, bool>? busRoad = null, int buses = 0, MarkingsData? markings = null) {
    _markings = markings;
    _g = graph; _cars = [.. carEdges]; _parkedMax = Math.Max(0, parked); _rng = rng; _seed = rng.Next();
    (_kerbOk, _busRoad, _buses) = (kerbOk, busRoad, Math.Max(0, buses));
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
  public void SetCarFree(IEnumerable<(double E, double N, double R)> zones) { _carFree = [.. zones]; _parkR = _runFrom = _runEnd = _busFrom = _busEnd = double.NaN; }

  /// <summary>Moves the cars on by dt with the rider at <paramref name="riderD"/> (their DistanceM) on <paramref name="cursor"/>.</summary>
  public void Tick(double dt, NetworkCursor cursor, double riderD) {
    var changed = WayStale(cursor, riderD) && Rebuild(cursor, riderD);
    var jumped = !(Math.Abs(riderD - _r) < JumpM);
    _r = riderD;
    if (jumped) { Array.Fill(_shown, false); Spread(); }
    else Follow(dt);
    for (var i = 0; i < Count; i++)
      if (_shown[i] && (_d[i] < riderD - (Bus(i) ? BusPassedM : PassedM) || !(Bus(i) ? BusAt(_d[i]) : CarAt(_d[i])))) _shown[i] = false;
    Spawn();
    if (changed || !(Math.Abs(riderD - _parkR) < ReParkM)) Park();
  }

  /// <summary>Car i's spot: on the lane right of the way (a bus BusLaneM out), facing the rider.</summary>
  public Spot Car(int i) {
    var d = _d[i];
    var (a, b) = (Point(d - ChordM), Point(d + ChordM));
    var (c, h, lane) = (Point(d), Math.Atan2(b.E - a.E, b.N - a.N), Bus(i) ? BusLaneM : LaneM);
    if (_markings is not null) lane = CycleClearance(d, Bus(i), lane);
    return new(c.E + Math.Cos(h) * lane, c.N - Math.Sin(h) * lane, c.H, h + Math.PI, Pitch(b, a));
  }

  // The way ahead depends on the rider's edge, direction and pick (the route state changes only at a node, with the edge); it runs out
  // when its end comes within AheadM, unless it ends where it turns back.
  bool WayStale(NetworkCursor cursor, double riderD) =>
    _way.Count == 0 || cursor.EdgeId != _wayEdge || cursor.Dir != _wayDir || cursor.Chosen != _wayPick || !_wayCut && _way[^1].End - riderD < AheadM;

  // The way: the edge before the rider's (when they rode on into this one, not when they turned back), theirs, and the cursor's way on
  // until AheadM, stopping before an edge the way already has the other way round (a U-turn, or a loop back along a road it took): there
  // the lane would be on the rider's half of that road. Built into the spare list; when it differs from the current way the two swap and
  // a car on a stretch the rider will no longer ride goes now. True when it changed.
  bool Rebuild(NetworkCursor cursor, double riderD) {
    cursor.EdgesAhead(AheadM, _ahead);
    var cur = new Seg(_ahead[0].Edge, _ahead[0].Dir, riderD - cursor.Position.RoadOffsetM);
    var w = _spare; w.Clear();
    var k = -1;
    for (var i = 0; i < _way.Count && k < 0; i++) if (Same(_way[i], cur)) k = i;
    if (k > 0) w.Add(_way[k - 1]);
    w.Add(cur);
    _wayCut = false;
    for (var i = 1; i < _ahead.Count && !_wayCut; i++) {
      var (e, d) = _ahead[i];
      for (var j = 0; j < w.Count && !_wayCut; j++) _wayCut = ReferenceEquals(w[j].Edge, e) && w[j].Dir == -d;
      if (!_wayCut) w.Add(new(e, d, w[^1].End));
    }
    (_wayEdge, _wayDir, _wayPick) = (cur.Edge.Id, cur.Dir, cursor.Chosen);
    var changed = w.Count != _way.Count;
    for (var i = 0; i < w.Count && !changed; i++) changed = !Same(w[i], _way[i]);
    if (!changed) return false; // the same way: keep its ride distances as they were
    for (var i = 0; i < Count; i++) {
      if (!_shown[i]) continue;
      var s = Find(_way, _d[i]);
      var kept = false;
      for (var j = 0; s >= 0 && j < w.Count && !kept; j++) kept = Same(w[j], _way[s]);
      if (!kept) _shown[i] = false;
    }
    (_way, _spare) = (w, _way);
    _sharp.Clear();
    for (var i = 0; i + 1 < _way.Count; i++) // the junctions it turns more than SharpRad at (their headings, as the cursor reads them)
      if (Math.Abs(Math.IEEERemainder(Bearing(_way[i + 1].Edge, _way[i + 1].Dir, false) - Bearing(_way[i].Edge, _way[i].Dir, true), 2 * Math.PI)) > SharpRad)
        _sharp.Add(_way[i].End);
    _runFrom = _runEnd = _busFrom = _busEnd = double.NaN;
    return true;
  }

  static bool Same(Seg a, Seg b) => ReferenceEquals(a.Edge, b.Edge) && a.Dir == b.Dir && Math.Abs(a.D0 - b.D0) < MatchM;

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

  static double Pitch(TrackSample from, TrackSample to) =>
    Math.Atan2(to.H - from.H, double.Hypot(to.E - from.E, to.N - from.N));

  // Ease in before the divider reaches the front bumper, and out after the tail clears the last stone.
  double CycleClearance(double d, bool bus, double lane) {
    double half = bus ? BusHalfM : TrafficPlan.CarHalfM, end = bus ? BusHalfLengthM : 2.5;
    const double blend = 16;
    foreach (var seg in _way) {
      if (seg.End < d - blend - end || seg.D0 > d + blend + end ||
          !_markings!.Edges.TryGetValue(seg.Edge.Id, out var runs)) continue;
      var s = seg.Dir == 1 ? d - seg.D0 : seg.End - d;
      for (int k = 0; k < runs.Length; k++) {
        double a = k == 0 ? 0 : runs[k].From, z = k + 1 == runs.Length ? seg.Edge.LengthM : runs[k + 1].From;
        double gap = Math.Max(0, Math.Max(a - s, s - z) - end);
        if (gap >= blend) continue;
        var tags = _markings.Way(runs[k].Way);
        bool rev = runs[k].Rev == 1;
        var space = RoadMarkings.CycleSpace(tags, seg.Dir, rev, seg.Edge.WidthM);
        // An oncoming vehicle travels opposite to the rider. Never spawn it against a mapped one-way flow.
        if (tags.Oneway * (rev ? -1 : 1) * seg.Dir > 0) return 0;
        double limit = seg.Edge.WidthM / 2 - space - half - .12;
        var u = gap / blend;
        lane = Math.Min(lane, limit + ((bus ? BusLaneM : LaneM) - limit) * u * u * (3 - 2 * u));
      }
    }
    return lane;
  }

  bool CarAt(double d) {
    var i = Find(_way, d);
    if (i < 0 || !_cars.Contains(_way[i].Edge.Id)) return false;
    foreach (var x in _sharp) if (Math.Abs(x - d) < CornerM) return false;
    if (_markings is not null && CycleClearance(d, false, LaneM) < TrafficPlan.CarHalfM + .75) return false;
    if (_carFree.Length == 0) return true;
    var p = Point(d);
    return !InCarFree(p.E, p.N);
  }

  bool InCarFree(double e, double n) {
    foreach (var z in _carFree) if ((e - z.E) * (e - z.E) + (n - z.N) * (n - z.N) < z.R * z.R) return true;
    return false;
  }

  // Car road all the way from the rider to d and a car's length past it: within the run of car road the rider is on, worked out again
  // only when they leave it or the way changes.
  bool CarRun(double d) {
    if (!(_r >= _runFrom && _r < _runEnd)) {
      _runFrom = _runEnd = _r;
      if (CarAt(_r)) { var x = _r; while (x < _way[^1].End && CarAt(x + StepM)) x += StepM; _runEnd = x; }
    }
    return d + 2 <= _runEnd;
  }

  // As CarRun, for a bus: bus road (and car road) all the way from the rider to d and half a bus past it.
  bool BusRun(double d) {
    if (_busRoad is null) return false;
    if (!(_r >= _busFrom && _r < _busEnd)) {
      _busFrom = _busEnd = _r;
      if (BusAt(_r)) { var x = _r; while (x < _way[^1].End && BusAt(x + StepM)) x += StepM; _busEnd = x; }
    }
    return d + BusHalfLengthM <= _busEnd;
  }

  bool BusAt(double d) {
    if (!CarAt(d) || _markings is not null && CycleClearance(d, true, BusLaneM) < BusHalfM + .75) return false;
    var s = _way[Find(_way, d)];
    var along = Math.Clamp(d - s.D0, 0, s.Edge.LengthM);
    return _busRoad!(s.Edge.Id, s.Dir == 1 ? along : s.Edge.LengthM - along);
  }

  bool Road(int i, double d) => Bus(i) ? BusRun(d) : CarRun(d);

  bool Free(double d) { for (var k = 0; k < Count; k++) if (_shown[k] && Math.Abs(_d[k] - d) < LaneTraffic.FollowM) return false; return true; }

  // A new start (the ride's first frame): the cars spread along the car road ahead, FollowM apart at least.
  void Spread() {
    if (Count == 0) return;
    var step = Math.Max((SpawnMaxM - 30) / Count, LaneTraffic.FollowM);
    for (var i = 0; i < Count; i++) {
      var d = _r + 30 + i * step + _rng.NextDouble() * (step - LaneTraffic.FollowM);
      if (Road(i, d)) { _shown[i] = true; _d[i] = d; _v[i] = _want[i]; }
    }
  }

  // One hidden car a tick may come in, out of sight ahead, if that place is free.
  void Spawn() {
    if (Count == 0) return;
    var i = _next = (_next + 1) % Count;
    if (_shown[i]) return;
    var d = _r + SpawnMinM + _rng.NextDouble() * (SpawnMaxM - SpawnMinM);
    if (Free(d) && Road(i, d)) { _shown[i] = true; _d[i] = d; _v[i] = _want[i]; }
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
  // facing their way, where the markings let a car stand (the slot's whole length at that kerb); the nearest _parkedMax.
  void Park() {
    _parkR = _r; ParkedVersion++;
    _found.Clear();
    foreach (var seg in _way) {
      if (!_slots.TryGetValue(seg.Edge.Id, out var slots)) continue;
      var e = seg.Edge;
      var off = Math.Max(TrafficPlan.ParkM, e.WidthM / 2 - TrafficPlan.CarHalfM - KerbGapM);
      foreach (var s in slots) {
        var along = seg.Dir == 1 ? s : e.LengthM - s;
        var d = seg.D0 + along;
        var k = (int)(s / TrafficPlan.SlotM);
        if (d < _r - ParkBehindM || d > _r + ParkAheadM || Taken(e.Id, k) is not { } seed) continue;
        if (_kerbOk?.Invoke(e.Id, s - TrafficPlan.SlotM / 2, s + TrafficPlan.SlotM / 2, seg.Dir == 1 ? -1 : 1) == false) continue;
        var c = NetworkCursor.Sample(e, seg.Dir, along);
        TrackSample a = NetworkCursor.Sample(e, seg.Dir, Math.Max(0, along - ChordM)), b = NetworkCursor.Sample(e, seg.Dir, Math.Min(e.LengthM, along + ChordM));
        var h = Math.Atan2(b.E - a.E, b.N - a.N);
        var at = new Spot(c.E - Math.Cos(h) * off, c.N + Math.Sin(h) * off, c.H, h, Pitch(a, b));
        if (!InCarFree(at.E, at.N)) _found.Add((Math.Abs(d - _r), new(at, seed, e.Id, k)));
      }
    }
    _found.Sort(static (x, y) => x.Dist.CompareTo(y.Dist));
    _parked.Clear();
    for (var i = 0; i < _found.Count && i < _parkedMax; i++) _parked.Add(_found[i].Car);
  }

  // Whether slot k of an edge is taken (one in SlotsPerCar x 12 / parked), and its model's number: a hash with the ride's seed, so a slot
  // is the same each time the rider comes by and nothing is stored.
  int? Taken(string edge, int k) =>
    Hash(edge, k, _seed) % 10000 < _parkedMax * 10000 / (SlotsPerCar * 12) ? (int)(Hash(edge, k, ~_seed) >> 1) : null;

  static uint Hash(string s, int k, int seed) { // FNV-1a over the edge id, the slot and the seed
    var h = 2166136261u ^ (uint)seed;
    foreach (var c in s) h = (h ^ c) * 16777619u;
    h = (h ^ (uint)k) * 16777619u;
    return h ^ (h >> 15);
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
