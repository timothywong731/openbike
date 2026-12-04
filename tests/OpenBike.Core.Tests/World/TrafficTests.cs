using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class TrafficTests {
  // The loop: a 300 m circle round the origin, ridden clockwise (north-up) like the Outer Circle, so the rider's right is the inside.
  // Local frame: Vector2(x, z) = (e, -n), the origin at 0, 0.
  const double R = 300;
  static double[] P(double r, double th) => [r * Math.Sin(th), r * Math.Cos(th), 30]; // th: clockwise from north
  static double[][] Ring(double r) { var n = (int)(2 * Math.PI * r / 2); return Enumerable.Range(0, n).Select(i => P(r, 2 * Math.PI * i / n)).ToArray(); }
  static double[][] Arc(double r, double from, double to) { var n = (int)Math.Ceiling((to - from) * r / 2); return Enumerable.Range(0, n + 1).Select(i => P(r, from + (to - from) * i / n)).ToArray(); }
  static Vector2 L(double[] p) => new((float)p[0], (float)-p[1]);
  static readonly Vector2[] Route = Ring(R).Select(L).ToArray();
  static readonly OncomingLane Oncoming = new(-2.5, Ring(R - 2.5).Reverse().ToArray()); // the rider's right, cars riding against the loop

  static LifeData Life(OncomingLane? lane, ParkingBay[]? bays = null, AmbientRoad[]? roads = null) =>
    new([], new Lanes(lane, bays ?? [], roads ?? []), new Pois(null, [], []));
  static float Lateral(Vector3 p) => TrafficPlan.Nearest(Route, new Vector2(p.X, p.Z)).Lateral;

  [Fact] public void Traffic_KeepsGap_NeverInRiderLane() {
    // A fast car closing on a slow one brakes smoothly and settles FollowM behind it at the slow car's speed; the gap never drops below 35 m.
    var straight = Lane.From([[0, 0, 30], [2000, 0, 30]], 0, 0)!;
    var two = new LaneTraffic(straight, 2, new Random(1));
    two.Place(0, 100, 32); two.Place(1, 160, 25);
    float minGap = float.MaxValue, maxBrake = 0, v0 = two.SpeedMps(0);
    for (var t = 0; t < 60 * 60; t++) {
      two.Tick(1 / 60f);
      minGap = Math.Min(minGap, two.D(1) - two.D(0));
      maxBrake = Math.Max(maxBrake, (v0 - two.SpeedMps(0)) * 60); v0 = two.SpeedMps(0);
    }
    Assert.InRange(minGap, LaneTraffic.MinGapM, LaneTraffic.FollowM + 0.5f);
    Assert.Equal(LaneTraffic.FollowM, two.D(1) - two.D(0), 0.5);
    Assert.Equal(25 / 3.6, two.SpeedMps(0), 2);
    Assert.Equal(25 / 3.6, two.SpeedMps(1), 4); // the leader, alone ahead, drives at its own speed
    Assert.InRange(maxBrake, 0.1f, LaneTraffic.BrakeMps2 + 1e-3f);

    // Eight cars on the oncoming lane, kept round a rider who rides the loop at 10 m/s for 10 minutes, as the game does.
    var plan = TrafficPlan.Build(Life(Oncoming), Route, 0, 0, 8, 0, 0, new Random(7));
    var on = plan.Oncoming!;
    Assert.Equal(8, on.Count);
    var prev = new float[on.Count];
    for (var i = 0; i < on.Count; i++) prev[i] = on.SpeedMps(i);
    float closest = float.MaxValue, fastest = 0, slowest = float.MaxValue; var moved = 0;
    const float dt = 1 / 60f;
    for (var t = 0; t < 600 * 60; t++) {
      var rider = L(P(R, t * dt * 10 / R));
      var at = on.Lane.Project(rider);
      if (t == 0) on.Spread(at - 520, 620);
      var re = on.Recycle(at, 260, 280, 520);
      if (re >= 0) { moved++; prev[re] = on.SpeedMps(re); } // re-placed out of sight: not a speed change on the road
      on.Tick(dt);
      for (var i = 0; i < on.Count; i++) {
        var gap = on.Gap(i);
        closest = Math.Min(closest, gap);
        Assert.True(gap >= LaneTraffic.MinGapM - 1e-3f, $"car {i} {gap:0.00} m behind the next at t={t * dt:0.0} s");
        var v = on.SpeedMps(i);
        Assert.InRange(v, 0, LaneTraffic.MaxKmh / 3.6f + 1e-4f);
        Assert.InRange((v - prev[i]) / dt, -LaneTraffic.BrakeMps2 - 1e-3f, LaneTraffic.AccelMps2 + 1e-3f); // smooth: no jumps in speed
        prev[i] = v; fastest = Math.Max(fastest, v);
        slowest = Math.Min(slowest, v);
        var lat = Lateral(on.Position(i));
        Assert.True(lat + TrafficPlan.CarHalfM <= 0, $"car {i} at {lat:0.00} m: on the rider's side of the centreline");
        Assert.True(lat + TrafficPlan.CarHalfM <= TrafficPlan.RiderLeftM - TrafficPlan.RiderHalfM, $"car {i} at {lat:0.00} m: in the rider's line");
        Assert.True(lat + TrafficPlan.CarHalfM < TrafficPlan.PrevGhostLeftM - TrafficPlan.RiderHalfM, $"car {i} at {lat:0.00} m: through the PREV ghost");
      }
    }
    Assert.True(moved > 50, $"recycled {moved}");
    Assert.InRange(closest, LaneTraffic.MinGapM + 1, 45); // cars did close up, and the follow law alone held the gap (the 35 m floor never acted)
    Assert.InRange(slowest, (LaneTraffic.MinKmh - 2) / 3.6f, LaneTraffic.MaxKmh / 3.6f); // at most a touch under 25 km/h while easing back to a gap
    Assert.True(fastest > 30 / 3.6f);

    // A lane on the rider's side, or too near the centreline for a car's half-width, is refused: no oncoming cars at all.
    Assert.Null(TrafficPlan.Build(Life(new OncomingLane(2.5, Ring(R + 2.5).Reverse().ToArray())), Route, 0, 0, 8, 0, 0, new Random(1)).Oncoming);
    Assert.Null(TrafficPlan.Build(Life(new OncomingLane(-0.5, Ring(R - 0.5).Reverse().ToArray())), Route, 0, 0, 8, 0, 0, new Random(1)).Oncoming);
  }

  [Fact] public void ParkedAndDistant_ClearOfTheRider() {
    // Left kerb bay on a 120 m arc (+2.6 m: outside the clockwise loop), a right-hand bay, and a "left" bay that is really on the right.
    ParkingBay[] bays = [
      new("left", "osm", Arc(R + 2.6, 0.2, 0.6)), new("right", "osm", Arc(R - 2.6, 1.0, 1.3)), new("left", "osm", Arc(R - 2.6, 2.0, 2.3)),
      new("left", "osm", [P(R + 2.6, 3)]), // one point: skipped
    ];
    var plan = TrafficPlan.Build(Life(null, bays), Route, 0, 0, 0, 12, 0, new Random(3));
    Assert.Equal(12, plan.Parked.Count);
    foreach (var (pos, fwd) in plan.Parked) {
      var lat = Lateral(pos);
      Assert.Equal(TrafficPlan.ParkM, lat, 0.05);
      // the whole car is off the riding line, the rider's own half-width and a passing gap included
      Assert.True(lat - TrafficPlan.CarHalfM >= TrafficPlan.RiderLeftM + TrafficPlan.RiderHalfM + TrafficPlan.PassM - 0.05f, $"{lat}");
      var th = Math.Atan2(pos.X, -pos.Z);
      Assert.InRange(th, 0.19, 0.61); // only from the true left-kerb bay
      Assert.True(Vector2.Dot(fwd, new Vector2((float)Math.Cos(th), (float)Math.Sin(th))) > 0.99, "faces the ride direction");
      Assert.Equal(30, pos.Y, 3);
    }
    for (var i = 0; i < plan.Parked.Count; i++)
      for (var j = i + 1; j < plan.Parked.Count; j++) Assert.True(Vector3.Distance(plan.Parked[i].Pos, plan.Parked[j].Pos) >= TrafficPlan.SlotM - 0.1f);
    Assert.Equal(20, TrafficPlan.Build(Life(null, bays), Route, 0, 0, 0, 99, 0, new Random(3)).Parked.Count); // only 20 slots on 120 m

    // Distant roads: both ways on a road 200 m outside the loop; a road that crosses the loop is dropped.
    AmbientRoad[] roads = [
      new("Far Road", [[-1000, -500, 25], [0, -500, 25], [1000, -500, 25]]),
      new("Through Road", [[0, -400, 25], [0, 0, 25]]),
      new("Stub", [[2000, 0, 25], [2400, 0, 25]]), // under MinRoadM: cars would pop at its ends every few seconds
    ];
    var far = TrafficPlan.Build(Life(null, null, roads), Route, 0, 0, 0, 0, 20, new Random(5));
    Assert.Equal(2, far.Distant.Count);
    Assert.Equal(20, far.Distant.Sum(l => l.Count));
    AmbientRoad[] five = [.. Enumerable.Range(0, 5).Select(k => new AmbientRoad("R", [[-1000, -500 - 60 * k, 25], [1000, -500 - 60 * k, 25]]))];
    Assert.Equal(15, TrafficPlan.Build(Life(null, null, five), Route, 0, 0, 0, 0, 15, new Random(5)).Distant.Sum(l => l.Count)); // 1.5 a lane: no rounding up to 20
    Assert.Equal(-1, Vector2.Dot(far.Distant[0].Lane.Forward(500), far.Distant[1].Lane.Forward(500)), 3); // one lane each way
    for (var t = 0; t < 120 * 10; t++)
      foreach (var lane in far.Distant) {
        lane.Tick(0.1f);
        for (var i = 0; i < lane.Count; i++) {
          Assert.True(Math.Abs(Lateral(lane.Position(i))) > 150);
          Assert.True(lane.Gap(i) >= LaneTraffic.MinGapM - 1e-3f);
          Assert.Equal(lane.Lane.Forward(lane.D(i)).X > 0 ? 500 - 1.5 : 500 + 1.5, lane.Position(i).Z, 1); // 1.5 m left of travel: eastbound north of the line
        }
      }
  }

  [Fact] public void Ghosts_RideOnTheRidersRight_ClearOfCars() {
    const float half = TrafficPlan.RiderHalfM; // a ghost is the rider model
    Assert.True(TrafficPlan.GhostLeftM + half <= TrafficPlan.RiderLeftM - half - 0.3f, "PB ghost inside the rider");
    Assert.True(TrafficPlan.GhostLeftM - TrafficPlan.PrevGhostLeftM >= 2 * half + 0.1f, "PB and PREV ghosts overlap when level");
    Assert.True(TrafficPlan.GhostLeftM + half < TrafficPlan.ParkM - TrafficPlan.CarHalfM, "a ghost through parked cars");
    Assert.True(TrafficPlan.PrevGhostLeftM - half > Oncoming.OffsetM + TrafficPlan.CarHalfM, "a ghost through oncoming cars"); // the data's lane, -2.5 m
  }

  [Fact] public void MissingWorldData_Skips() {
    LifeData[] missing = [
      LifeData.Parse(null, null, null),                 // lanes.json absent (an older pipeline run)
      LifeData.Parse(null, "{not json", null),          // damaged
      LifeData.Parse(null, """{"oncoming":{"offset_m":-2.5,"points":[[1,2,3]]},"bays":[{"side":"left","source":"osm","points":[[0,0,0]]}],"ambient_roads":[{"name":"x","points":[[5,5,5]]}]}""", null), // single points
      LifeData.Parse(null, """{"oncoming":{"offset_m":-2.5,"points":[[1,2,3],[1,2,3]]},"bays":[{"side":"left","source":"osm","points":[]}]}""", null), // no length
    ];
    foreach (var life in missing) {
      var plan = TrafficPlan.Build(life, Route, 0, 0, 8, 12, 20, new Random(1));
      Assert.True(plan.IsEmpty);
      Assert.Null(plan.Oncoming); Assert.Empty(plan.Parked); Assert.Empty(plan.Distant);
    }
    Assert.True(TrafficPlan.Build(Life(Oncoming), Route, 0, 0, 0, 0, 0, new Random(1)).IsEmpty); // counts of 0
    Assert.True(TrafficPlan.Build(Life(Oncoming), [], 0, 0, 8, 12, 20, new Random(1)).IsEmpty);   // no loop to keep clear of
    Assert.Null(Lane.From(null, 0, 0));
    Assert.Null(Lane.From([[double.NaN, 0, 0], [1, 1, 1]], 0, 0));
    var none = new LaneTraffic(Lane.From([[0, 0, 0], [20, 0, 0]], 0, 0)!, 5, new Random(1)); // too short for even one gap: no cars
    Assert.Equal(0, none.Count);
    none.Tick(0.1f); none.Spread(0, 100);
    Assert.Equal(-1, none.Recycle(0, 260, 280, 520));
  }

  // ---- network mode's distant roads (ruling R16) --------------------------------------------------------------------------------------

  static double[][] Line(double e0, double n0, double e1, double n1) { // 2 m points, as the pipeline writes them
    var k = (int)Math.Ceiling(Math.Sqrt(Math.Pow(e1 - e0, 2) + Math.Pow(n1 - n0, 2)) / 2);
    return [.. Enumerable.Range(0, k + 1).Select(i => new[] { e0 + (e1 - e0) * i / k, n0 + (n1 - n0) * i / k, 25.0 })];
  }

  [Fact] public void JoinPieces_RejoinsChunkCuts_NeverAJunctionAForkOrTheOtherCarriageway() {
    // 500 m chunks. Long Rd eastbound climbs 1 in 50 (n = f(e)) over 0-2000 m, cut at the chunk edges e = 500, n = 500 (at e = 990) and
    // e = 1000: the 10 m it runs in the corner chunk is missing (the pipeline drops a piece under 20 m), and the second piece runs the other
    // way round (the line merge may turn one). Its westbound carriageway, 12 m north (g), is cut at its four chunk edges. Spur Rd's three
    // pieces meet at one point (a junction); Fork Rd's two start at one point and part (a fork whose third piece was dropped); Other Rd
    // touches Long Rd's end (another road); Gap Rd's pieces are 10 m apart but not at a chunk edge (a gap the M1 loop's line merge left too).
    static double F(double e) => 500 + 0.02 * (e - 990);
    static double G(double e) => F(e) + 12;
    AmbientRoad[] pieces = [
      new("Long Rd", Line(0, F(0), 500, F(500))), new("Long Rd", [.. Line(500, F(500), 990, 500).Reverse()]), new("Long Rd", Line(1000, F(1000), 2000, F(2000))),
      new("Long Rd", Line(2000, G(2000), 1000, G(1000))), new("Long Rd", Line(1000, G(1000), 500, G(500))),
      new("Long Rd", Line(500, G(500), 390, 500)), new("Long Rd", Line(390, 500, 0, G(0))),
      new("Spur Rd", Line(0, 1200, 300, 1200)), new("Spur Rd", Line(300, 1200, 600, 1200)), new("Spur Rd", Line(300, 1200, 300, 1400)),
      new("Fork Rd", Line(0, 1700, 100, 1700)), new("Fork Rd", Line(0, 1700, 100, 1760)),
      new("Other Rd", Line(2000, F(2000), 2600, F(2000))),
      new("Gap Rd", Line(0, 1900, 200, 1900)), new("Gap Rd", Line(210, 1900, 400, 1900)),
    ];
    var roads = TrafficPlan.JoinPieces(pieces, 500);
    var lng = roads.Where(r => r.Name == "Long Rd").ToArray();
    Assert.Equal(2, lng.Length);
    var e = Assert.Single(lng, r => Math.Abs(r.Points[0][1] - F(r.Points[0][0])) < 0.01);
    Assert.All(e.Points, p => Assert.Equal(F(p[0]), p[1], 6));      // eastbound, never joined to the westbound
    Assert.Equal((0, 2000), (e.Points.Min(p => p[0]), e.Points.Max(p => p[0]))); // whole: across the corner's gap
    var dir = Math.Sign(e.Points[^1][0] - e.Points[0][0]);
    for (var i = 1; i < e.Points.Length; i++) Assert.True(dir * (e.Points[i][0] - e.Points[i - 1][0]) > 0, $"point {i} doubles back");
    var w = Assert.Single(lng, r => r != e);
    Assert.All(w.Points, p => Assert.Equal(G(p[0]), p[1], 6));
    Assert.Equal((0, 2000), (w.Points.Min(p => p[0]), w.Points.Max(p => p[0])));
    Assert.Equal(w.Points.Length, w.Points.Select(p => p[0]).Distinct().Count()); // the shared end points once
    Assert.Equal(3, roads.Count(r => r.Name == "Spur Rd"));
    Assert.Equal(2, roads.Count(r => r.Name == "Fork Rd"));
    Assert.Equal(2, roads.Count(r => r.Name == "Gap Rd"));
    Assert.Single(roads, r => r.Name == "Other Rd");
    Assert.Empty(TrafficPlan.JoinPieces([new AmbientRoad("x", [[1, 2, 3]]), new AmbientRoad("y", [[double.NaN, 0, 0], [5, 5, 5]])], 500)); // no line
  }

  [Fact] public void NetworkDistant_NeverTouchesANetworkRoad_LongStretchesOnly() {
    // The synthetic network (NetworkCursorTests: a 1 km square A(0,0)-B(1000,0)-C-D with spurs, 7 m roads). South Rd runs 300 m south of it,
    // clear: driven both ways, whole. Cross Rd runs north up e = 500 and crosses A-B at n = 0: cut there (half-width + ClearM each side),
    // its 786 m south of the cut is driven, the 286 m north of it (under MinRoadM: cars would pop every few seconds) is not.
    var g = RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), NetworkLifeTests.Routes));
    AmbientRoad[] roads = [new("South Rd", Line(-500, -300, 1500, -300)), new("Cross Rd", Line(500, -800, 500, 300))];
    var lanes = TrafficPlan.NetworkDistant(roads, g, 0, 0, 20, new Random(3));
    Assert.Equal(4, lanes.Count);
    Assert.Equal(20, lanes.Sum(l => l.Count));
    Assert.Equal([2000, 2000, 786, 786], lanes.Select(l => Math.Round(l.Lane.LengthM, 1)).Order().Reverse()); // its 2 m points from n = -14
    Assert.Empty(TrafficPlan.NetworkDistant(roads, g, 0, 0, 0, new Random(3)));
    // Any part of a car (CarReachM of its centre) stays off every network road's carriageway: along the lanes and over 2 minutes of driving.
    AssertClear(lanes, Clearance(g));
  }

  /// <summary>Along every lane (each metre), and every car over 2 minutes of driving (each second), no car is on a network road.</summary>
  internal static void AssertClear(IEnumerable<LaneTraffic> lanes, Func<Vector3, double> clearance) {
    foreach (var lane in lanes)
      for (var d = 0f; d < lane.Lane.LengthM; d += 1) Assert.True(clearance(lane.Lane.At(d)) > 0, $"{d:0} m along a lane: {clearance(lane.Lane.At(d)):0.00} m");
    for (var t = 0; t < 1200; t++)
      foreach (var lane in lanes) {
        lane.Tick(0.1f);
        if (t % 10 == 0) for (var i = 0; i < lane.Count; i++) Assert.True(clearance(lane.Position(i)) > 0, $"a car at {t / 10} s");
      }
  }

  /// <summary>Half a car's length and a little: no part of a car is further than this from its centre.</summary>
  internal const double CarReachM = 3;

  /// <summary>How far a car centred at local p keeps off the nearest network carriageway (its half-width from its centreline), CarReachM
  /// allowed for the car itself: negative when part of it is on a road the rider can ride; FarM when no road is within FarM.</summary>
  internal static Func<Vector3, double> Clearance(RoadGraph g, double originE = 0, double originN = 0) {
    const double FarM = 50;
    var edges = g.Edges.Values.Select(x => (Edge: x, Pad: x.WidthM / 2 + CarReachM,
      E0: x.Points.Min(p => p.E), N0: x.Points.Min(p => p.N), E1: x.Points.Max(p => p.E), N1: x.Points.Max(p => p.N))).ToArray();
    return p => {
      double e = p.X + originE, n = -p.Z + originN, best = FarM;
      foreach (var (edge, pad, e0, n0, e1, n1) in edges) {
        if (e < e0 - pad - FarM || e > e1 + pad + FarM || n < n0 - pad - FarM || n > n1 + pad + FarM) continue;
        for (var i = 1; i < edge.Points.Count; i++) {
          TrackSample a = edge.Points[i - 1], b = edge.Points[i];
          double de = b.E - a.E, dn = b.N - a.N, l2 = de * de + dn * dn, s = l2 > 0 ? Math.Clamp(((e - a.E) * de + (n - a.N) * dn) / l2, 0, 1) : 0;
          best = Math.Min(best, double.Hypot(e - a.E - s * de, n - a.N - s * dn) - pad);
        }
      }
      return best;
    };
  }
}
