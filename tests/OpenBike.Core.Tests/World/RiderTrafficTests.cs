using System.Text.Json.Nodes;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>RiderTraffic with the markings: parked cars only where the rider's left kerb allows it (KerbParking), buses only on bus roads.
/// The network is NetworkLifeTests' square; C-D (C at (1000, 1000) to D at (0, 1000), 9 m wide) carries the bays and the tags.</summary>
public class RiderTrafficTests {
  static RoadGraph Graph() {
    var json = JsonNode.Parse(NetworkCursorTests.Graph())!;
    foreach (var e in json["edges"]!.AsArray()) {
      e!["cars"] = (string)e["id"]! is not ("j1w" or "j2e");
      if ((string)e["id"]! is "cd") e["widthM"] = 9.0;
    }
    return RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(json.ToJsonString(), NetworkLifeTests.Routes));
  }

  // One OSM way over the whole of an edge (rev: it runs the other way), and crossings as [e, n] line pairs.
  static MarkingsData Marks(string edge, string tags, int rev = 0, string crossings = "") => MarkingsData.Parse($$"""
    {"ways": {"w": {{tags}}}, "edges": {"{{edge}}": [{"from": 0, "to": 1000, "way": "w", "rev": {{rev}}}]}, "crossings": [{{crossings}}]}
    """);

  static Func<string, double, double, int, bool> Kerb(MarkingsData m) => KerbParking.For(m, Graph().Edges.Values)!;

  [Fact] public void Kerb_BayOrUntaggedOnly_ByWaySide() {
    var p = Kerb(Marks("cd", """{"hw": "unclassified", "kerb_l": "bay", "kerb_r": "dy"}"""));
    Assert.True(p("cd", 100, 106, -1));   // left of C to D (the way's left): a bay
    Assert.False(p("cd", 100, 106, 1));   // its right: double yellow
    p = Kerb(Marks("cd", """{"hw": "unclassified", "kerb_l": "bay", "kerb_r": "dy"}""", rev: 1));
    Assert.False(p("cd", 100, 106, -1));  // the way runs D to C: the edge's left is the way's right
    Assert.True(p("cd", 100, 106, 1));
    foreach (var kerb in new[] { "dy", "dr", "sy" }) Assert.False(Kerb(Marks("cd", $$"""{"hw": "unclassified", "kerb_l": "{{kerb}}"}"""))("cd", 100, 106, -1));
    Assert.True(Kerb(Marks("cd", """{"hw": "unclassified"}"""))("cd", 100, 106, -1)); // untagged
    Assert.True(p("ab", 100, 106, -1));   // an edge with no runs
  }

  [Fact] public void Kerb_NeverInABusOrCycleLane() {
    Assert.False(Kerb(Marks("cd", """{"hw": "primary", "bus": "left"}"""))("cd", 100, 106, -1));
    Assert.True(Kerb(Marks("cd", """{"hw": "primary", "bus": "left"}"""))("cd", 100, 106, 1));
    Assert.False(Kerb(Marks("cd", """{"hw": "primary", "bus": "left"}""", rev: 1))("cd", 100, 106, 1));
    Assert.False(Kerb(Marks("cd", """{"hw": "unclassified", "cycle": "both"}"""))("cd", 100, 106, 1));
  }

  [Fact] public void Kerb_TownStreetsUntaggedAreDoubleYellow() {
    // RoadMarks paints an untagged kerb on Baker, Orchard and Oxford Street double yellow (central London's are almost all restricted).
    var tags = """{"hw": "primary"}""";
    Assert.False(Kerb(Marks("baker-street", tags))("baker-street", 100, 106, -1));
    Assert.True(Kerb(Marks("baker-street", """{"hw": "primary", "kerb_l": "bay"}"""))("baker-street", 100, 106, -1));
    Assert.True(Kerb(Marks("cd", tags))("cd", 100, 106, -1));
  }

  [Fact] public void Kerb_ClearOfCrossingsAndTheirZigZags() {
    // A zebra across C-D at E 600 (400 m along it from C): nothing within 1.5 + 16 m of its line, at either kerb.
    var p = Kerb(Marks("cd", """{"hw": "unclassified"}""", crossings: """{"kind": "zebra", "points": [[600, 990], [600, 1010]]}"""));
    Assert.Equal(17.5, KerbParking.CrossingClearM);
    Assert.False(p("cd", 380, 386, -1)); Assert.False(p("cd", 414, 420, 1)); Assert.False(p("cd", 397, 403, -1));
    Assert.True(p("cd", 376, 382.4, -1)); Assert.True(p("cd", 417.6, 424, 1));
  }

  [Fact] public void Kerb_SpansFollowThePaint_AGapBelongsToTheWayBefore() {
    // Runs leave 2 m gaps at way joins; RoadMarks paints each way's tags from its run's start to the next run's start.
    var m = MarkingsData.Parse("""
      {"ways": {"a": {"hw": "unclassified", "kerb_l": "bay"}, "b": {"hw": "unclassified", "kerb_l": "dr"}},
       "edges": {"cd": [{"from": 0, "to": 300, "way": "a"}, {"from": 302, "to": 1000, "way": "b"}]}}
      """);
    var p = Kerb(m);
    Assert.True(p("cd", 294, 301, -1));
    Assert.False(p("cd", 297, 303, -1));
    Assert.False(p("cd", 500, 506, -1));
  }

  [Fact] public void Kerb_NoMarkings_NoRule() => Assert.Null(KerbParking.For(MarkingsData.Empty, Graph().Edges.Values));

  [Fact] public void OncomingCarsFaceDownTheClimb() {
    var g = Graph();
    var t = new RiderTraffic(g, g.Edges.Keys, 8, 0, new Random(3));
    var c = new NetworkCursor(g, g.Route("square"), false);
    c.Advance(120);
    t.Tick(.1, c, 120);
    // A to B climbs 5 m in 1000 m. The oncoming lane runs towards A.
    var cars = Enumerable.Range(0, t.Count).Where(t.Shown).Select(t.Car).ToArray();
    Assert.NotEmpty(cars);
    Assert.All(cars, car => Assert.Equal(-Math.Atan(.005), car.PitchRad, 9));
  }

  [Fact] public void Parked_OnlyAtTheRidersLeftKerbWhereItAllows() {
    // C-D has bays on its south kerb (left of C to D) all along; the markings make that kerb a bay and the north one double yellow.
    // Riding west the cars park at the south kerb; after the U-turn at D the rider's left is the north kerb, so none park on C-D. With
    // no rule (the legacy world, no markings) they park at the north kerb as before.
    foreach (var ruled in new[] { true, false }) {
      var g = Graph();
      var t = new RiderTraffic(g, g.Edges.Keys.Where(k => k is not ("j1w" or "j2e")), 0, 12, new Random(3),
        ruled ? KerbParking.For(Marks("cd", """{"hw": "unclassified", "kerb_l": "bay", "kerb_r": "dy"}"""), g.Edges.Values) : null);
      t.SetBays([new("left", "fallback", [[990, 997.4, 0], [10, 997.4, 0]], "cd")]);
      var c = new NetworkCursor(g, g.Route("square"), false);
      double r = 0;
      void Ride(double m) { for (var x = 0.0; x < m; x += 1) { c.Advance(1); r += 1; t.Tick(1 / 9.0, c, r); } }
      Ride(2300);
      Assert.Equal(("cd", 1), (c.EdgeId, c.Dir));
      Assert.Contains(t.Parked, p => p.Edge == "cd");
      Assert.All(t.Parked.Where(p => p.Edge == "cd"), p => Assert.Equal(1000 - 3.4, p.At.N, 2));
      Assert.All(t.Parked.Where(p => p.Edge == "cd"), p => Assert.Equal(-Math.Atan(.005), p.At.PitchRad, 9));
      Ride(500); c.Choose(TurnChoice.UTurn); Ride(400);
      Assert.Equal(("cd", -1), (c.EdgeId, c.Dir));
      if (ruled) Assert.DoesNotContain(t.Parked, p => p.Edge == "cd");
      else Assert.Contains(t.Parked, p => p.Edge == "cd" && Math.Abs(p.At.N - 1003.4) < 0.01);
    }
  }

  [Fact] public void OncomingCarsKeepTheWholeBodyBetweenRiderAndTrack() {
    var g = Graph();
    var markings = Marks("cd", """{"hw":"primary","track":"right"}""");
    Assert.False(Kerb(markings)("cd", 100, 106, 1));
    var t = new RiderTraffic(g, g.Edges.Keys, 8, 0, new Random(5), markings: markings);
    var c = new NetworkCursor(g, g.Route("square"), false);
    int seen = 0;
    for (int r = 1; r <= 4200; r++) {
      c.Advance(1); t.Tick(1 / 9.0, c, r);
      for (int i = 0; i < t.Count; i++) {
        if (!t.Shown(i)) continue;
        var seg = t.Way.First(s => t.D(i) >= s.D0 && t.D(i) <= s.End);
        if (seg.Edge.Id != "cd" || seg.Dir != 1 || t.D(i) - seg.D0 < 12 || seg.End - t.D(i) < 12) continue;
        var car = t.Car(i);
        var offset = -NetworkLifeTests.Project(seg.Edge, seg.Dir, car.E, car.N).Lat;
        Assert.InRange(offset, .75 + TrafficPlan.CarHalfM, 4.5 - RoadMarkings.TrackInsetM - TrafficPlan.CarHalfM);
        seen++;
      }
    }
    Assert.True(seen > 0);
  }

  [Fact] public void Buses_OnlyOnBusRoads_ClearOfTheRidersSide() {
    // Two bus slots of eight; only Park Rd (B-C) and C-D are bus roads. Over three laps every shown bus is on a bus road, and so is the
    // whole way from the rider to it; it drives BusLaneM out, its inner side where a car's is; buses do show; cars still drive elsewhere.
    var g = Graph();
    var t = new RiderTraffic(g, g.Edges.Keys.Where(k => k is not ("j1w" or "j2e")), 8, 0, new Random(5), null, (e, _) => e is "bc" or "cd", 2);
    Assert.Equal(RiderTraffic.LaneM - TrafficPlan.CarHalfM, RiderTraffic.BusLaneM - RiderTraffic.BusHalfM, 9);
    var c = new NetworkCursor(g, g.Route("square"), false);
    double r = 0; int buses = 0, cars = 0;
    string EdgeAt(double d) => t.Way.First(s => d >= s.D0 && d <= s.End).Edge.Id;
    for (var tick = 0; tick < 3 * 4000; tick++) {
      c.Advance(1); r += 1; t.Tick(1 / 9.0, c, r);
      for (var i = 0; i < t.Count; i++) {
        if (!t.Shown(i)) continue;
        if (!t.Bus(i)) { if (EdgeAt(t.D(i)) is not ("bc" or "cd")) cars++; continue; }
        buses++;
        for (var d = Math.Max(r, t.Way[0].D0); d <= t.D(i); d += 2) Assert.True(EdgeAt(d) is "bc" or "cd", $"a bus {t.D(i) - r:0} m ahead, off a bus road at {d - r:0} m");
        var seg = t.Way.First(s => t.D(i) >= s.D0 && t.D(i) <= s.End);
        var (spot, at) = (t.Car(i), t.D(i) - seg.D0);
        var p = NetworkLifeTests.Project(seg.Edge, seg.Dir, spot.E, spot.N);
        if (at > 10 && at < seg.Edge.LengthM - 10) Assert.Equal(-RiderTraffic.BusLaneM, p.Lat, 2); // right of the rider's way
      }
    }
    Assert.True(buses > 0, "no bus ever showed");
    Assert.True(cars > 0, "no car off the bus roads");
    Assert.False(t.Bus(2));
  }
}
