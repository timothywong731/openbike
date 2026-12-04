using System.Numerics;
using System.Text.Json.Nodes;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>World life on a road network (M5b): walkers clear of every road by its own width, streamed with their chunks; traffic
/// resolved against the rider's direction; the gantry at the chosen route's start.</summary>
public class NetworkLifeTests {
  // ---- walkers ----------------------------------------------------------------------------------------------------------------------

  // Local frame: Vector2(x, z) = (e, -n), origin 0, 0. Three roads: a 7 m road along e at n = 0, a 9 m road along n at e = 600 and a
  // 4 m cycle track along e at n = 300.
  static readonly (double[][] Points, float HalfM)[] Roads = [
    (Line(0, 0, 500, 0), 3.5f), (Line(600, -200, 600, 400), 4.5f), (Line(0, 300, 500, 300), 2f),
  ];
  static double[][] Line(double e0, double n0, double e1, double n1) {
    var k = (int)Math.Ceiling(Math.Sqrt((e1 - e0) * (e1 - e0) + (n1 - n0) * (n1 - n0)) / 2);
    return Enumerable.Range(0, k + 1).Select(i => new[] { e0 + (e1 - e0) * i / k, n0 + (n1 - n0) * i / k, 30 }).ToArray();
  }
  static Footpath P(string id, double[][] pts) => new(id, "osm", false, pts);
  static FootpathNet.Roads Clearances() => new(Roads.Select(r => (r.Points, false, r.HalfM + FootpathNet.PadM)), 0, 0);
  static float From(Vector2 p, double[][] road) { // metres from a road's centreline (local p)
    var best = float.MaxValue;
    for (var i = 0; i + 1 < road.Length; i++) {
      Vector2 a = new((float)road[i][0], (float)-road[i][1]), ab = new Vector2((float)road[i + 1][0], (float)-road[i + 1][1]) - a;
      var t = Math.Clamp(Vector2.Dot(p - a, ab) / ab.LengthSquared(), 0, 1);
      best = Math.Min(best, Vector2.Distance(p, a + ab * t));
    }
    return best;
  }

  static readonly Footpath[] Paths = [
    P("pave-7-n", Line(0, 5.5, 500, 5.5)), P("pave-7-s", Line(0, -5.5, 500, -5.5)),         // the 7 m road's pavements: kept
    P("pave-9-w", Line(594.5, -200, 594.5, 400)), P("pave-9-e", Line(605.5, -200, 605.5, 400)), // the 9 m road's at 5.5 m: on its kerb, gone
    P("pave-9-out", Line(593, -200, 593, 400)),                                              // 2.5 m outside that kerb: kept
    P("pave-4", Line(0, 305.5, 500, 305.5)),                                                 // the track's: kept
    P("across", Line(300, -100, 300, 400)), P("across-9", Line(450, 100, 750, 100)),         // across the roads: cut where they cross
    P("park", Line(100, 5.5, 100, 200)), P("park-9", Line(593, 50, 450, 50)),
  ];

  [Fact] public void Footpaths_ClearEachRoadByItsOwnWidth() {
    Assert.Equal(FootpathNet.ClearM, 3.5f + FootpathNet.PadM, 4); // the M1 loop's 7 m road keeps the clearance it always had
    var net = FootpathNet.Join(FootpathNet.Cut(Paths, Clearances(), 0, 0));
    foreach (var (road, half) in Roads) // every kept point beyond the road's half-width + PadM
      Assert.All(net.Paths.SelectMany(p => p.Points), p => Assert.True(From(p, road) >= half + FootpathNet.PadM - 1e-3f, $"{p} is {From(p, road)} m from a {2 * half} m road"));
    bool Kept(double e) => net.Paths.Any(p => p.Points.Any(q => Math.Abs(q.X - e) < 0.01f && q.Y < -250));
    Assert.False(Kept(594.5) || Kept(605.5));          // the 9 m road's 5.5 m pavements: within 4.5 + 1.4
    Assert.True(Kept(593));
    Assert.Contains(net.Paths, p => p.Points.All(q => Math.Abs(q.Y + 5.5f) < 0.01f) && p.LengthM > 400);   // the 7 m road's
    Assert.Contains(net.Paths, p => p.Points.All(q => Math.Abs(q.Y + 305.5f) < 0.01f) && p.LengthM > 400); // the track's
    // the crossings are cut both sides of each road
    Assert.DoesNotContain(net.Paths, p => p.Points.Any(q => Math.Abs(q.X - 300) < 0.01f && Math.Abs(q.Y) < 4.9f));
    Assert.DoesNotContain(net.Paths, p => p.Points.Any(q => Math.Abs(q.Y + 100) < 0.01f && Math.Abs(q.X - 600) < 5.9f));

    // People walking it for 10 minutes, the camera riding to and fro along the roads: nobody within half-width + 0.5 m of a centreline.
    var people = new Pedestrians(net, 40, new Vector2(300, 0), new Random(5));
    Assert.Equal(40, people.Figures.Count);
    var closest = Roads.Select(_ => float.MaxValue).ToArray();
    for (var t = 0; t < 600 * 10; t++) {
      var cam = new Vector2(300 + 280 * MathF.Sin(t / 600f), -150 + 150 * MathF.Cos(t / 900f));
      people.Tick(0.1f, cam, Vector2.UnitX);
      foreach (var f in people.Figures)
        for (var r = 0; r < Roads.Length; r++) closest[r] = Math.Min(closest[r], From(f.Position, Roads[r].Points));
    }
    for (var r = 0; r < Roads.Length; r++) Assert.True(closest[r] >= Roads[r].HalfM + 0.5f, $"a walker came {closest[r]} m from a {2 * Roads[r].HalfM} m road");
  }

  [Fact] public void Footpaths_StreamWithTheirChunks() {
    // Two chunks' pieces make the first net; the walkers walk it. Then the first chunk drops and a third comes: the walkers on the
    // chunk that stays keep exactly their places and ways; those on the dropped chunk's paths move to paths that are still there.
    var roads = Clearances();
    var a = FootpathNet.Cut([P("a", Line(0, 50, 200, 50))], roads, 0, 0);
    var b = FootpathNet.Cut([P("b", Line(250, 50, 500, 50)), P("b2", Line(250, 60, 500, 60))], roads, 0, 0);
    var c = FootpathNet.Cut([P("c", Line(0, 150, 200, 150))], roads, 0, 0);
    var people = new Pedestrians(FootpathNet.Join([.. a, .. b]), 24, new Vector2(250, -50), new Random(2));
    for (var t = 0; t < 300; t++) people.Tick(0.1f, new Vector2(250, -50), Vector2.UnitX);
    var before = people.Walkers.Select(w => (w.Position, w.Forward, w.Paused)).ToArray();
    Assert.Contains(before, w => w.Position.X < 210);   // some on the first chunk's path
    Assert.Contains(before, w => w.Position.X > 240);

    var next = FootpathNet.Join([.. b, .. c]);
    Assert.Equal(next.Paths[0].Points, b[0].Points);     // a chunk's pieces are shared, not copied
    people.Rebind(next, new Vector2(250, -50), Vector2.UnitX);
    for (var i = 0; i < before.Length; i++) {
      var w = people.Walkers[i];
      if (before[i].Position.X > 240) {
        Assert.Equal(before[i].Position.X, w.Position.X, 3); Assert.Equal(before[i].Position.Y, w.Position.Y, 3);
        Assert.Equal(before[i].Forward.X, w.Forward.X, 3); Assert.Equal(before[i].Paused, w.Paused);
      } else Assert.True(w.Position.X > 240 || w.Position.Y < -140, $"{w.Position} is still on the dropped chunk's path");
    }
    for (var t = 0; t < 300; t++) people.Tick(0.1f, new Vector2(250, -50), Vector2.UnitX); // and they walk on along the new net
    Assert.Null(next.Locate(new Vector2(100, -50), 0.5f));
    Assert.Equal(47.0, next.Locate(new Vector2(297, -50.2f), 0.5f)!.Value.D, 3);
  }

  // ---- traffic ----------------------------------------------------------------------------------------------------------------------

  // NetworkCursorTests' network: the square A-B-C-D-J1-J2-A (4000 m, ridden anticlockwise, so it turns left at every corner), a U-turn
  // node at D, the North Spur from C to the dead end G, the junctions J1 and J2 100 m apart. Cars everywhere but the West Spur and the
  // East Lane (cycle tracks); C-D, Up Rd and Back Rd are 9 m wide. Here Back Rd leaves X2 (the top of Up Rd) 150 degrees right, a hairpin, to its dead end Z2.
  internal const string Routes = """
    [{"id":"square","name":"Square","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cd","dir":1},
      {"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}],"lengthM":4000,"loop":true}]
    """;
  static readonly string[] CarFree = ["j1w", "j2e"];

  static (RoadGraph G, RiderTraffic T, NetworkCursor C) Traffic(int oncoming = 8, int parked = 12, int seed = 1) {
    var json = JsonNode.Parse(NetworkCursorTests.Graph())!;
    foreach (var e in json["edges"]!.AsArray()) {
      e!["cars"] = !CarFree.Contains((string)e["id"]!);
      if ((string)e["id"]! is "cd" or "x2b" or "w2n") e["widthM"] = 9.0;
      if ((string)e["id"]! == "x2b") { e["points"]![1]!["e"] = -100.0; e["points"]![1]!["n"] = 653.6; }
    }
    var z2 = json["nodes"]!.AsArray().Single(n => (string)n!["id"]! == "Z2")!;
    (z2["e"], z2["n"]) = (-100.0, 653.6); // 400 m, clear of the other roads
    var w = WorldData.Parse(WorldFixture.Json()).WithNetwork(json.ToJsonString(), Routes);
    var g = RoadGraph.Load(w);
    var t = new RiderTraffic(g, w.Graph!.Edges.Where(e => e.Cars).Select(e => e.Id), oncoming, parked, new Random(seed));
    // Bays on the left kerb of From to To: A-B's north kerb, C-D's south kerb (in two pieces, as a chunk seam cuts them), the West
    // Spur's (car-free: ignored).
    t.SetBays([new("left", "osm", [[100, 2.6, 0], [400, 2.6, 0]], "ab"), new("left", "fallback", [[800, 997.4, 0], [520, 997.4, 0]], "cd"),
               new("left", "fallback", [[522, 997.4, 0], [200, 997.4, 0]], "cd"), new("left", "osm", [[-50, 602.6, 0], [-250, 602.6, 0]], "j1w")]);
    return (g, t, new NetworkCursor(g, g.Route("square"), false));
  }

  // p's place along e ridden in dir (0..L) and its offset, + left of that direction; Inside: it lies beside the edge, not past its ends.
  internal static (double S, double Lat, bool Inside) Project(GraphEdge e, int dir, double pe, double pn) {
    var (best, s, lat) = (double.MaxValue, 0.0, 0.0);
    for (var i = 0; i + 1 < e.Points.Count; i++) {
      TrackSample a = e.Points[i], b = e.Points[i + 1];
      double dx = b.E - a.E, dn = b.N - a.N, len = Math.Sqrt(dx * dx + dn * dn);
      var t = Math.Clamp(((pe - a.E) * dx + (pn - a.N) * dn) / (len * len), 0, 1);
      double m = Math.Sqrt(Math.Pow(a.E + dx * t - pe, 2) + Math.Pow(a.N + dn * t - pn, 2));
      if (m < best) (best, s, lat) = (m, a.RoadOffsetM + t * len, ((pe - a.E) * -dn + (pn - a.N) * dx) / len);
    }
    if (dir == -1) (s, lat) = (e.LengthM - s, -lat);
    return (s, lat, s > 0.01 && s < e.LengthM - 0.01);
  }

  // Project, onto the stretch from..to (metres along e ridden in dir) only: Inside when p lies beside that stretch.
  internal static (double S, double Lat, bool Inside) Project(GraphEdge e, int dir, double pe, double pn, double from, double to) {
    double lo = dir == 1 ? from : e.LengthM - to, hi = dir == 1 ? to : e.LengthM - from;
    int a = 0, b = e.Points.Count - 2;
    while (a < b) { var m = (a + b + 1) / 2; if (e.Points[m].RoadOffsetM <= lo) a = m; else b = m - 1; }
    var (best, s, lat) = (double.MaxValue, 0.0, 0.0);
    for (var i = a; i + 1 < e.Points.Count && e.Points[i].RoadOffsetM <= hi; i++) {
      TrackSample p = e.Points[i], q = e.Points[i + 1];
      double dx = q.E - p.E, dn = q.N - p.N, len = Math.Sqrt(dx * dx + dn * dn);
      if (len == 0) continue;
      var t = Math.Clamp(((pe - p.E) * dx + (pn - p.N) * dn) / (len * len), 0, 1);
      double m = double.Hypot(p.E + dx * t - pe, p.N + dn * t - pn);
      if (m < best) (best, s, lat) = (m, p.RoadOffsetM + t * len, ((pe - p.E) * -dn + (pn - p.N) * dx) / len);
    }
    if (dir == -1) (s, lat) = (e.LengthM - s, -lat);
    return (s, lat, s > from + 0.01 && s < to - 0.01);
  }

  // A car's body: its corners (2 m either way along it, 0.9 m either side) and centre.
  internal static IEnumerable<(double E, double N)> Body(RiderTraffic.Spot c) {
    double fe = Math.Sin(c.HeadingRad), fn = Math.Cos(c.HeadingRad);
    yield return (c.E, c.N);
    foreach (var a in new[] { -2.0, 2.0 }) foreach (var s in new[] { -TrafficPlan.CarHalfM, TrafficPlan.CarHalfM }) yield return (c.E + fe * a + fn * s, c.N + fn * a - fe * s);
  }

  // The stretches of road whose left half is the rider's over the next 250 m (and the 10 m behind them): along their road and the
  // cursor's way on, up to a road the way already has the other way round (a U-turn or a loop back): beyond that it is the other half,
  // the rider's only once they have turned. Each is (edge, direction, from, to), in metres along the edge in that direction.
  internal static List<(GraphEdge Edge, int Dir, double From, double To)> Strips(NetworkCursor c) {
    var l = new List<(GraphEdge Edge, int Dir, double From, double To)>();
    var s = c.Position.RoadOffsetM; var left = 250.0;
    foreach (var (e, d) in c.EdgesAhead(250)) {
      if (left <= 0 || l.Exists(x => x.Edge == e && x.Dir == -d)) break;
      var from = l.Count == 0 ? Math.Max(0, s - 10) : 0; var start = l.Count == 0 ? s : 0;
      l.Add((e, d, from, Math.Min(e.LengthM, start + left)));
      left -= e.LengthM - start;
    }
    return l;
  }

  // The first moving car whose body is on the rider's half of the road over the next 250 m (Strips), or null.
  internal static string? Intrusion(RiderTraffic t, NetworkCursor c, double riderD) {
    var strips = Strips(c);
    for (var i = 0; i < t.Count; i++) {
      if (!t.Shown(i)) continue;
      foreach (var (e, n) in Body(t.Car(i)))
        foreach (var (edge, dir, from, to) in strips)
          if (Project(edge, dir, e, n, from, to) is { Inside: true, Lat: > 0 } p && p.Lat <= edge.WidthM / 2)
            return $"a car {t.D(i) - riderD:0} m ahead is {p.Lat:0.00} m into the rider's half of {edge.Id} ({dir}), {p.S:0} m along; rider on {c.EdgeId} ({c.Dir})";
    }
    return null;
  }

  [Fact] public void Lane_FlipsWithTheRidersDirection() {
    // On C-D (9 m) riding west, the moving cars drive on the north half (the rider's right) and the parked cars stand at the south kerb
    // (their left), 3.4 m out (tight to the wider road's kerb). After the U-turn at D, riding east, both have changed sides.
    var (_, t, c) = Traffic(seed: 3);
    double r = 0;
    void Ride(double m) { for (var x = 0.0; x < m; x += 1) { c.Advance(1); r += 1; t.Tick(1 / 9.0, c, r); } }
    Ride(2300);
    Assert.Equal(("cd", 1), (c.EdgeId, c.Dir));
    var west = Enumerable.Range(0, t.Count).Where(t.Shown).Select(t.Car).Where(s => s.E is > 50 and < 950).ToList();
    Assert.NotEmpty(west);
    Assert.All(west, s => { Assert.Equal(1002.5, s.N, 1); Assert.Equal(Math.PI / 2, Math.Abs(Math.IEEERemainder(s.HeadingRad, 2 * Math.PI)), 2); }); // facing east
    Assert.NotEmpty(t.Parked);
    Assert.All(t.Parked, p => Assert.Equal(1000 - 3.4, p.At.N, 2));
    Ride(500); c.Choose(TurnChoice.UTurn); Ride(400);
    Assert.Equal(("cd", -1), (c.EdgeId, c.Dir));
    var east = Enumerable.Range(0, t.Count).Where(t.Shown).Select(t.Car).Where(s => s.E is > 50 and < 950).ToList();
    Assert.NotEmpty(east);
    Assert.All(east, s => Assert.Equal(997.5, s.N, 1));
    Assert.NotEmpty(t.Parked);
    Assert.All(t.Parked, p => Assert.Equal(1000 + 3.4, p.At.N, 2));
  }

  [Fact] public void Traffic_NeverOnTheRidersHalf_BothWays_UTurns_Junctions() {
    // Twenty minutes at 9 m/s at 10 Hz: a lap anticlockwise, then a U-turn at D, the North Spur to its dead end and back (a forced
    // U-turn), down Park Rd and along A-B the wrong way round (sharp right turns, cars on the inside), up to J2, west to W2 and up Up Rd,
    // then Back Rd at X2 (a 150 degree right turn) to its dead end and back (a 150 degree hairpin left, where the two carriageways overlap
    // at the mouth). Picks come 150 m before their junction, when cars may already be beyond it. Every tick, no moving car's body is on the
    // rider's half of the road over the next 250 m (theirs and the roads they will ride); parked cars stand at the rider's left kerb, wholly
    // beyond the riding line; cars keep to car roads; every car that appears does so out of sight ahead; and none jumps: a car on a
    // stretch the rider no longer rides is hidden, never moved onto the new way.
    var (g, t, c) = Traffic();
    var script = new Queue<(string Node, TurnChoice Pick, double WithinM)>([
      ("B", TurnChoice.Left, 150), ("C", TurnChoice.Left, 150), ("D", TurnChoice.UTurn, 150), ("C", TurnChoice.Left, 150), ("C", TurnChoice.Straight, 150),
      ("B", TurnChoice.Right, 150), ("J2", TurnChoice.Left, 150), ("W2", TurnChoice.Right, 150), ("X2", TurnChoice.Right, 150),
      ("X2", TurnChoice.Left, 200)]); // as soon as it shows: cars come round the hairpin toward the rider for longer
    const double Dt = 0.1, V = 9; const int Ticks = 20 * 60 * 10;
    double r = 0, pickedAt = double.MinValue;
    int shownTicks = 0, uTurns = 0, appeared = 0, worstParked = 0;
    var dirs = new HashSet<(string, int)>();
    var was = new bool[t.Count]; var seq = new List<string>(); var prev = new RiderTraffic.Spot[t.Count]; var prevD = new double[t.Count];
    (string, int) last = ("ab", 1);
    for (var tick = 0; tick < Ticks; tick++) {
      c.Advance(V * Dt); r += V * Dt;
      if (script.TryPeek(out var next) && c.Prompt is { } p && p.NodeId == next.Node && p.DistanceM < next.WithinM && r > pickedAt + 210) { // once a visit
        c.Choose(next.Pick); script.Dequeue(); pickedAt = r;
      }
      t.Tick(Dt, c, r);
      var now = (c.EdgeId, c.Dir); dirs.Add(now); if (now != last) seq.Add($"{now} @{r:0}");
      if (now.EdgeId == last.Item1 && now.Dir == -last.Item2) uTurns++;
      last = now;

      var strips = Strips(c);
      for (var i = 0; i < t.Count; i++) {
        if (!t.Shown(i)) { was[i] = false; continue; }
        shownTicks++;
        var car = t.Car(i);
        if (!was[i] && tick > 0 || was[i] && Math.Abs(t.D(i) - prevD[i]) > 5) { // came in (or went and came straight back in elsewhere)
          appeared++; Assert.True(t.D(i) - r >= RiderTraffic.SpawnMinM, $"a car appeared {t.D(i) - r:0} m ahead");
        } else if (was[i]) { // the same car a tick on: a tick's driving (more round the outside of a corner), not moved to a new way
          var moved = Math.Sqrt(Math.Pow(car.E - prev[i].E, 2) + Math.Pow(car.N - prev[i].N, 2));
          Assert.True(moved < 3, $"tick {tick}: a car jumped {moved:0.0} m");
        }
        (was[i], prev[i], prevD[i]) = (true, car, t.D(i));
        var seg = t.Way.Single(s => t.D(i) >= s.D0 && t.D(i) <= s.End);
        Assert.DoesNotContain(seg.Edge.Id, CarFree);
        foreach (var (e, n) in Body(car))
          foreach (var (edge, dir, from, to) in strips) {
            var (s, lat, inside) = Project(edge, dir, e, n);
            Assert.False(inside && lat > 0 && lat <= edge.WidthM / 2 && s >= from && s <= to,
              $"tick {tick}: a car at {t.D(i) - r:0} m is {lat:0.00} m into the rider's half of {edge.Id} ({dir}), {s:0} m along; rider on {c.EdgeId} ({c.Dir})");
          }
      }
      foreach (var pc in t.Parked) { // beside the rider's way, on their left: the inside edge beyond the riding line and its clearance
        var at = t.Way.Select(s => Project(s.Edge, s.Dir, pc.At.E, pc.At.N)).Where(x => x.Inside).MinBy(x => Math.Abs(x.Lat));
        Assert.InRange(at.Lat - TrafficPlan.CarHalfM, TrafficPlan.RiderLeftM + TrafficPlan.RiderHalfM + TrafficPlan.PassM - 1e-6, 4.5);
        worstParked = Math.Max(worstParked, t.Parked.Count);
      }
      foreach (var (a, b) in t.Parked.SelectMany((x, i) => t.Parked.Skip(i + 1).Select(y => (x, y))))
        Assert.True(Math.Sqrt(Math.Pow(a.At.E - b.At.E, 2) + Math.Pow(a.At.N - b.At.N, 2)) > TrafficPlan.SlotM - 0.5, "two parked cars overlap");
    }
    Assert.True(script.Count == 0, string.Join(" ", seq) + " | left " + string.Join(",", script));
    Assert.True(uTurns >= 2, $"{uTurns} U-turns");
    foreach (var e in new[] { "ab", "bc", "cd", "x2b" }) { Assert.Contains((e, 1), dirs); Assert.Contains((e, -1), dirs); } // both ways
    Assert.Contains(("w2n", -1), dirs);
    Assert.True(shownTicks > Ticks * 2, $"cars shown {(double)shownTicks / Ticks:0.0} on average");
    Assert.True(appeared > 20, $"{appeared} cars appeared");
    Assert.InRange(worstParked, 1, 12);
  }

  [Fact] public void Traffic_KeepsToCarRoads_AndSkipsCarFreeAndArches() {
    // No car edges: no cars. An arch over A-B: no car drives or parks in its passage.
    var (_, t, c) = Traffic();
    t.SetCarFree([(500, 0, 30)]);
    double r = 0;
    for (var x = 0; x < 3000; x++) {
      c.Advance(1); r += 1; t.Tick(1 / 9.0, c, r);
      for (var i = 0; i < t.Count; i++) if (t.Shown(i)) Assert.False(Math.Abs(t.Car(i).E - 500) < 30 && Math.Abs(t.Car(i).N) < 10, "a car in the arch");
      Assert.DoesNotContain(t.Parked, p => Math.Abs(p.At.E - 500) < 29 && Math.Abs(p.At.N) < 10);
    }
    var g = RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), Routes)); // no "cars": none
    var none = new RiderTraffic(g, [], 8, 12, new Random(1));
    var cur = new NetworkCursor(g, g.Route("square"), false);
    for (var x = 0; x < 1000; x++) { cur.Advance(1); none.Tick(0.1, cur, x + 1); }
    Assert.DoesNotContain(Enumerable.Range(0, none.Count), none.Shown);
    Assert.Empty(none.Parked);
  }

  [Fact] public void Traffic_SteadyRiding_AllocatesNothing() {
    // Riding on along A-B with nothing about the way changing (no new edge, pick or turn): 1000 ticks allocate nothing, the moving cars
    // and the parked cars (re-placed every 20 m) included. A real allocation shows in every ride; the runtime, busy with the tests running
    // beside this one, can put a few KB on this thread once (seen at the run's start, under the London tests' load), so a ride that shows
    // any is ridden again, afresh, up to twice.
    long bytes = 0;
    for (var ride = 0; ride < 3 && (ride == 0 || bytes != 0); ride++) {
      var (_, t, c) = Traffic();
      double r = 0;
      void Step(double m) { c.Advance(m); r += m; t.Tick(0.1, c, r); for (var i = 0; i < t.Count; i++) if (t.Shown(i)) _ = t.Car(i); }
      for (var i = 0; i < 60; i++) Step(0.9);   // to 54 m: the way is A-B (B is 946 m on), cars are out, parked cars stand at A-B's bay
      Assert.True(t.Parked.Count > 0 && Enumerable.Range(0, t.Count).Any(t.Shown));
      var before = GC.GetAllocatedBytesForCurrentThread();
      for (var i = 0; i < 1000; i++) Step(0.33); // to 384 m: the way's end (B) stays over AheadM ahead, so nothing about the way changes
      bytes = GC.GetAllocatedBytesForCurrentThread() - before;
      Assert.Equal(("ab", 1), (c.EdgeId, c.Dir));
    }
    Assert.Equal(0, bytes);
  }

  [Fact] public void Traffic_WayStopsWhereItComesBackAlongARoad() {
    // X runs east from the dead end P to Q, where a smooth 306 m teardrop loop leaves 30 degrees left and comes back onto X 30 degrees
    // left again, now westbound: no sharp turn anywhere, so car road runs from X eastbound round the loop onto X westbound, whose lane is
    // the rider's half of X. The way stops before an edge it already has the other way round, so no car is ever there.
    // Out from Q on bearing 60 to the tangent point (360, 34.64), clockwise round (380, 0) at 40 m from 120 to -120 degrees, then in from
    // (360, -34.64) on bearing 300 back to Q: points under 2 m apart, so no kink in the edge.
    var loop = new List<(double E, double N)>();
    for (var k = 0; k < 35; k++) loop.Add((300 + 60.0 * k / 35, 34.641 * k / 35));
    for (var k = 0; k < 84; k++) { var a = (120 - 240.0 * k / 84) * Math.PI / 180; loop.Add((380 + 40 * Math.Cos(a), 40 * Math.Sin(a))); }
    for (var k = 0; k < 35; k++) loop.Add((360 - 60.0 * k / 35, -34.641 + 34.641 * k / 35));
    string Pt((double E, double N) p) => FormattableString.Invariant($"{{\"e\":{p.E},\"n\":{p.N},\"h\":0,\"lat\":51.5,\"lon\":-0.15}}");
    var graph = $$"""
      {"nodes":[{"id":"P","e":0,"n":0,"h":0,"lat":51.5,"lon":-0.15},{"id":"Q","e":300,"n":0,"h":0,"lat":51.5,"lon":-0.15}],
       "edges":[{"id":"x","roadName":"X Rd","from":"P","to":"Q","widthM":7.0,"cars":true,"points":[{{Pt((0, 0))}},{{Pt((300, 0))}}]},
                {"id":"l","roadName":"Loop Rd","from":"Q","to":"Q","widthM":7.0,"cars":true,"points":[{{string.Join(",", loop.Append((300, 0)).Select(Pt))}}]}]}
      """;
    var w = WorldData.Parse(WorldFixture.Json()).WithNetwork(graph, """[{"id":"r","name":"R","segments":[{"edge":"x","dir":1},{"edge":"l","dir":1},{"edge":"x","dir":-1}]}]""");
    var g = RoadGraph.Load(w);
    var t = new RiderTraffic(g, ["x", "l"], 8, 0, new Random(4));
    var c = new NetworkCursor(g, g.Route("r"), false);
    double r = 0; var shown = 0;
    for (var i = 0; i < 4000; i++) {
      c.Advance(0.9); r += 0.9; t.Tick(0.1, c, r);
      Assert.True(Intrusion(t, c, r) is null, $"tick {i}: {Intrusion(t, c, r)}");
      Assert.False(t.Way.Any(a => t.Way.Any(b => a.Edge == b.Edge && a.Dir == -b.Dir)), "the way has a road both ways");
      shown += Enumerable.Range(0, t.Count).Count(t.Shown);
    }
    Assert.True(shown > 1000, $"{shown} car-ticks");
  }

  // ---- world life of a chunk --------------------------------------------------------------------------------------------------------

  [Fact] public void ChunkLife_DamagedFiles_GiveNoneOfThatPart_NeverThrow() {
    var roads = Clearances();
    static Footpath[] Paths(string? json) => LifeData.Parse(json, null, null).Footpaths; // as the streamer parses footpaths.json
    var none = ChunkLife.Parse(Paths(null), null, null, roads, 0, 0);
    Assert.Equal((0, 0, 0, 0), (none.Paths.Count, none.Bays.Length, none.Arches.Length, none.Errors.Length));
    var bad = ChunkLife.Parse(Paths("{not json"), "{\"bays\": 7", "{\"arches\":[{\"e\":1", roads, 0, 0);   // damaged, all three
    Assert.Equal((0, 0, 0), (bad.Paths.Count, bad.Bays.Length, bad.Arches.Length));
    Assert.Contains(bad.Errors, e => e.StartsWith("arches"));
    // Good parts are kept beside damaged ones: a path, one good bay of three, one good arch of two.
    var footpaths = """{"paths":[{"id":"p","kind":"osm","closed":false,"points":[[0,50,30],[200,50,30]]}]}""";
    var lanes = """
      {"oncoming":null,"ambient_roads":[],"bays":[{"side":"left","source":"osm","edge":"x","points":[[0,2.6,0],[100,2.6,0]]},
        {"side":"left","source":"osm","edge":"x","points":[[0,2.6,0],null]},{"side":"left","source":"osm","edge":"x","points":[[0,2.6],[5]]}]}
      """;
    var world = """{"arches":[{"e":100,"n":0,"heading_rad":1.5707963,"footprint":[[90,-20],[110,-20],[110,20],[90,20]]},{"e":5,"n":5}]}""";
    var some = ChunkLife.Parse(Paths(footpaths), lanes, world, roads, 0, 0);
    Assert.Single(some.Paths);
    Assert.Single(some.Bays);
    var (ae, an, ar) = Assert.Single(some.Arches);
    Assert.Equal((100, 0, 13), (Math.Round(ae, 3), Math.Round(an, 3), Math.Round(ar, 3))); // half its 20 m depth along the road + 3 m
    Assert.Single(some.Errors, e => e.StartsWith("an arch"));
  }

  // ---- gantry -----------------------------------------------------------------------------------------------------------------------

  // Every pillar of the arch keeps every road's carriageway + the pillar's half-width; returns the smallest margin over that.
  internal static double PillarMargin(GantryPlacement.Arch a, RoadGraph g) {
    var m = double.MaxValue;
    foreach (var side in new[] { 1, -1 }) {
      var (pe, pn) = a.At(0, a.HalfSpanM * side);
      foreach (var e in g.Edges.Values)
        for (var i = 0; i + 1 < e.Points.Count; i++) {
          TrackSample p = e.Points[i], q = e.Points[i + 1];
          double dx = q.E - p.E, dn = q.N - p.N, l2 = dx * dx + dn * dn;
          var t = l2 > 0 ? Math.Clamp(((pe - p.E) * dx + (pn - p.N) * dn) / l2, 0, 1) : 0;
          m = Math.Min(m, double.Hypot(p.E + dx * t - pe, p.N + dn * t - pn) - (e.WidthM / 2 + GantryPlacement.PillarHalfM));
        }
    }
    return m;
  }

  [Fact] public void Gantry_ClearOfEveryRoad_AtAJunctionStart_AndAnOutAndBack() {
    // The square route starts at A, coming in down J2-A (south) and leaving along A-B (east), 7 m roads. 3 m back up J2-A the east pillar
    // (4.5 m out) would stand 3 m from A-B's centreline, on its carriageway: the arch steps back to 4 m, where both pillars are clear.
    var w = WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), Routes);
    var sq = RouteTrack.Build(w, "square");
    var a = GantryPlacement.For(sq)!.Value;
    Assert.Equal((0, 4, Math.Round(Math.PI, 6), 4.5, 7), (Math.Round(a.E, 6), Math.Round(a.N, 6), Math.Round(Math.Abs(a.HeadingRad), 6), a.HalfSpanM, a.RoadWidthM));
    Assert.Equal(4, a.BackM);
    Assert.True(PillarMargin(a, sq.Graph) >= 0);
    // An out-and-back route from the U-turn node D up the North Spur and back: it comes in on C-D (ridden west), so the arch stands over
    // C-D east of D, facing the finish, clear of D-J1 that leaves D south. The crowd's two sides (along the arch's line) stay either side
    // of C-D: they never cross over, as they did along the track, which turns back at the line.
    var oab = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), """
      [{"id":"spur","name":"Spur","segments":[{"edge":"cd","dir":-1},{"edge":"cg","dir":1},{"edge":"cg","dir":-1},{"edge":"cd","dir":1}]}]
      """), "spur");
    var b = GantryPlacement.For(oab)!.Value;
    Assert.Equal(1000, b.N, 6);
    Assert.InRange(b.E, 3.9, 60);
    Assert.Equal(-Math.PI / 2, b.HeadingRad, 6);  // west, toward the line at D
    Assert.True(PillarMargin(b, oab.Graph) >= 0);
    foreach (var side in new[] { 1, -1 })
      for (var along = -7.0; along <= 7; along += 1) {
        var (pe, pn) = b.At(along, side * (b.RoadWidthM / 2 + 3.6));
        Assert.Equal(side, Math.Sign(Project(oab.Graph.Edges["cd"], 1, pe, pn).Lat)); // left of the arch's way is left of C-D ridden west
      }
  }

  [Fact] public void Gantry_StandsAtTheChosenRoutesStart() {
    // The line GantryPlacement steps back from is the track's distance 0. The M1 loop: its start (the start offset applied: York Gate on
    // Regent's Park). A network route: its first edge's start, facing it.
    var m1 = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r").Sample(0);
    Assert.Equal((0, 100, 0, Math.PI / 2), (m1.E, m1.N, m1.H, m1.HeadingRad));
    var sq = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), Routes), "square").Sample(0);
    Assert.Equal((0, 0, 0), (sq.E, sq.N, sq.H));
    Assert.Equal(Math.PI / 2, sq.HeadingRad, 9);
    // An out-and-back route (from the U-turn node D to the dead end G and back): the line is at its start, D, facing C, not at G.
    var oab = WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), """
      [{"id":"spur","name":"Spur","segments":[{"edge":"cd","dir":-1},{"edge":"cg","dir":1},{"edge":"cg","dir":-1},{"edge":"cd","dir":1}],"lengthM":3000,"loop":true}]
      """);
    var spur = RouteTrack.Build(oab, "spur").Sample(0);
    Assert.Equal((0, 1000, 0), (spur.E, spur.N, spur.H));
    Assert.Equal(Math.PI / 2, spur.HeadingRad, 9);  // east, toward C
  }
}
