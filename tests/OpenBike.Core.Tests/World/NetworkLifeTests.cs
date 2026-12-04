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
  const string Routes = """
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
  static (double S, double Lat, bool Inside) Project(GraphEdge e, int dir, double pe, double pn) {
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

  // A car's body: its corners (2 m either way along it, 0.9 m either side) and centre.
  static IEnumerable<(double E, double N)> Body(RiderTraffic.Spot c) {
    double fe = Math.Sin(c.HeadingRad), fn = Math.Cos(c.HeadingRad);
    yield return (c.E, c.N);
    foreach (var a in new[] { -2.0, 2.0 }) foreach (var s in new[] { -TrafficPlan.CarHalfM, TrafficPlan.CarHalfM }) yield return (c.E + fe * a + fn * s, c.N + fn * a - fe * s);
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
    // rider's half of their road, or of the roads they will ride in the next 250 m; parked cars stand at the rider's left kerb, wholly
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

      var ahead = c.EdgesAhead(250); // up to a U-turn: beyond it is this road's other half, the rider's only once they have turned
      var turn = Enumerable.Range(1, ahead.Count - 1).FirstOrDefault(k => ahead[k].Edge == ahead[k - 1].Edge && ahead[k].Dir == -ahead[k - 1].Dir);
      var strips = (turn > 0 ? ahead.Take(turn) : ahead).ToList();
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
          foreach (var (edge, dir) in strips) {
            var (s, lat, inside) = Project(edge, dir, e, n);
            Assert.False(inside && lat > 0 && lat <= edge.WidthM / 2,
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

  // ---- gantry -----------------------------------------------------------------------------------------------------------------------

  [Fact] public void Gantry_StandsAtTheChosenRoutesStart() {
    // The M1 loop: its start (the start offset applied: York Gate on Regent's Park). A network route: its first edge's start, facing it.
    var m1 = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
    Assert.Equal((0, 100, 0, Math.PI / 2), (GantryBoard.Line(m1).E, GantryBoard.Line(m1).N, GantryBoard.Line(m1).Z, GantryBoard.Line(m1).HeadingRad));
    var sq = GantryBoard.Line(RouteTrack.Build(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), Routes), "square"));
    Assert.Equal((0, 0, 0), (sq.E, sq.N, sq.Z));
    Assert.Equal(Math.PI / 2, sq.HeadingRad, 9);
    // An out-and-back route (from the U-turn node D to the dead end G and back): the line is at its start, D, facing C, not at G.
    var oab = WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), """
      [{"id":"spur","name":"Spur","segments":[{"edge":"cd","dir":-1},{"edge":"cg","dir":1},{"edge":"cg","dir":-1},{"edge":"cd","dir":1}],"lengthM":3000,"loop":true}]
      """);
    var spur = GantryBoard.Line(RouteTrack.Build(oab, "spur"));
    Assert.Equal((0, 1000, 0), (spur.E, spur.N, spur.Z));
    Assert.Equal(Math.PI / 2, spur.HeadingRad, 9);  // east, toward C
  }
}
