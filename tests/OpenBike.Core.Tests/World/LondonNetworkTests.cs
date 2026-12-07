using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>A test on the built london_p1 world (game/world_data, gitignored: built locally and packed into the MSI). Without it the test
/// is reported as skipped, with the path it looked in.</summary>
public sealed class LondonDataAttribute : FactAttribute {
  public LondonDataAttribute() { if (!London.Available) Skip = $"london_p1 world data not found at {London.Dir} (gitignored; build it with tools/worldbuild)"; }
}

static class London {
  public static readonly string Dir = Path.Combine(Root() ?? ".", "game", "world_data", "london_p1");
  public static bool Available => File.Exists(Path.Combine(Dir, "graph.json")) && File.Exists(Path.Combine(Dir, "chunks", "index.json"));

  static string? Root() {
    var d = AppContext.BaseDirectory;
    while (d != null && !File.Exists(Path.Combine(d, "OpenBike.sln"))) d = Path.GetDirectoryName(d);
    return d;
  }

  public static readonly Lazy<(WorldData World, ParkingBay[] Bays, (double E, double N, double R)[] Arches)> Data = new(() => {
    var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(Dir, "chunks", "index.json")));
    var w = ix.World(File.ReadAllText(Path.Combine(Dir, "graph.json")), File.ReadAllText(Path.Combine(Dir, "routes.json")));
    var none = new FootpathNet.Roads([], 0, 0);
    var life = ix.Chunks.Select(c => Path.Combine(Dir, "chunks", c.Id)).Select(d => ChunkLife.Parse([],
      File.ReadAllText(Path.Combine(d, "lanes.json")), File.ReadAllText(Path.Combine(d, "world.json")), none, 0, 0)).ToArray();
    return (w, life.SelectMany(l => l.Bays).ToArray(), life.SelectMany(l => l.Arches).ToArray());
  });

  public static RouteTrack Track(string route) => RouteTrack.Build(Data.Value.World, route);
  /// <summary>Every chunk's lanes.json ambient-road pieces, as the game reads them (WorldLoader.NetworkAmbientRoads joins them).</summary>
  public static AmbientRoad[] AmbientPieces => [.. Directory.GetFiles(Path.Combine(Dir, "chunks"), "lanes.json", SearchOption.AllDirectories)
    .SelectMany(f => LifeData.Parse(null, File.ReadAllText(f), null).Lanes.AmbientRoads)];
  public static string[] CarEdges => [.. Data.Value.World.Graph!.Edges.Where(e => e.Cars).Select(e => e.Id)];
}

/// <summary>World life on the real London network: what the synthetic tests in NetworkLifeTests check, on the data the game rides.</summary>
public class LondonNetworkTests {
  [LondonData] public void Graph_CarriesTheCarFlag_AndNoParkPathThatLosesItsKerbsCarriesCars() {
    // RoadMarks kerbs a car edge end to end (MarkRoad.Cars): West Carriage Drive over the Serpentine Bridge keeps both kerbs.
    var g = RoadGraph.Load(London.Data.Value.World);
    Assert.Equal(London.CarEdges.Order(), g.Edges.Values.Where(e => e.Cars).Select(e => e.Id).Order());
    Assert.Contains("west-carriage-drive", London.CarEdges);
    foreach (var id in new[] { "the-broadwalk", "park-lane", "cumberland-gate", "marble-arch", "wellington-arch", "constitution-hill" })
      Assert.DoesNotContain(id, London.CarEdges);
  }

  [LondonData] public void Gantry_ClearOfEveryRoad_AtEveryRouteStart() {
    // Each route's arch stands across the road the rider comes in on, both pillars clear of every carriageway (+ the pillar's half-width),
    // within MaxBackM of the line. Three of the four start at junctions where another road passes the line.
    foreach (var r in London.Data.Value.World.NetworkRoutes!) {
      var track = London.Track(r.Id);
      var a = GantryPlacement.For(track);
      Assert.True(a.HasValue, $"{r.Id}: no place for the gantry");
      var arch = a.Value;
      Assert.True(NetworkLifeTests.PillarMargin(arch, track.Graph) >= 0, $"{r.Id}: a pillar stands {-NetworkLifeTests.PillarMargin(arch, track.Graph):0.00} m into a road");
      var at = track.Sample(-arch.BackM);
      Assert.Equal((at.E, at.N, at.HeadingRad), (arch.E, arch.N, arch.HeadingRad)); // on the route, across its road
      Assert.Equal(track.Graph.Edges[at.RoadId].WidthM, arch.RoadWidthM);
    }
  }

  [LondonData] public void Traffic_NeverOnTheRidersHalf_EveryRoute_AndOffRoute() {
    // Every route for a lap at 9 m/s and 10 Hz, then off route: Baker Street at Clarence Gate (n2, a 130 degree hairpin from the Outer
    // Circle), and a U-turn at Hyde Park Corner (n10) on the Hyde Park loop. Every tick, no moving car's body is on the rider's half of
    // the road over the next 250 m; parked cars stand at the rider's left kerb, beyond the riding line and its clearance.
    var rides = London.Data.Value.World.NetworkRoutes!.Select(r => (r.Id, Pick: (Node: "", Choice: TurnChoice.Straight), Metres: London.Track(r.Id).LengthM))
      .Append(("regents-park-outer-circle", ("n2", TurnChoice.Left), 3000)).Append(("hyde-park-loop", ("n10", TurnChoice.UTurn), 4500)); // n10 is 3593 m in
    foreach (var (route, pick, metres) in rides) {
      var track = London.Track(route);
      var t = new RiderTraffic(track.Graph, London.CarEdges, 8, 12, new Random(7));
      t.SetBays(London.Data.Value.Bays); t.SetCarFree(London.Data.Value.Arches);
      var c = new NetworkCursor(track.Graph, track.Plan, false);
      double r = 0; int shown = 0, ticks = 0, version = -1;
      var picked = pick.Node == "";
      while (r < metres) {
        c.Advance(0.9); r += 0.9; ticks++;
        if (!picked && c.Prompt is { } p && p.NodeId == pick.Node && p.DistanceM < 150) { c.Choose(pick.Choice); picked = true; }
        t.Tick(0.1, c, r);
        Assert.True(NetworkLifeTests.Intrusion(t, c, r) is null, $"{route} at {r:0} m: {NetworkLifeTests.Intrusion(t, c, r)}");
        shown += Enumerable.Range(0, t.Count).Count(t.Shown);
        if (t.ParkedVersion == version) continue;
        version = t.ParkedVersion;
        foreach (var pc in t.Parked) {
          var at = t.Way.Select(s => NetworkLifeTests.Project(s.Edge, s.Dir, pc.At.E, pc.At.N)).Where(x => x.Inside).MinBy(x => Math.Abs(x.Lat));
          Assert.True(at.Lat - TrafficPlan.CarHalfM >= TrafficPlan.RiderLeftM + TrafficPlan.RiderHalfM + TrafficPlan.PassM - 1e-3, $"{route}: a parked car's inside edge at {at.Lat - TrafficPlan.CarHalfM:0.0000} m");
        }
      }
      Assert.True(picked, $"{route}: never reached {pick.Node}");
      Assert.True(shown > 0, $"{route}: no cars");
    }
  }

  [LondonData] public void DistantTraffic_MaryleboneRoadWhole_NeverOnANetworkRoad() {
    // Ruling R16: the chunks' 63 ambient-road pieces join back into whole roads. Marylebone Road's two carriageways come out at M1's lengths
    // (its lanes.json: 1192 and 1153 m, in a smaller box) and Park Road stays in pieces under MinRoadM, as on the M1 loop.
    var pieces = London.AmbientPieces;
    Assert.Equal(63, pieces.Length);
    var roads = TrafficPlan.JoinPieces(pieces, ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json"))).ChunkM);
    double Len(AmbientRoad r) => Lane.From(r.Points, 0, 0)?.LengthM ?? 0;
    var mary = roads.Where(r => r.Name == "Marylebone Road").Select(Len).OrderDescending().ToArray();
    Assert.InRange(mary[0], 1150, 1250); Assert.InRange(mary[1], 1100, 1250);
    Assert.True(mary[2] < TrafficPlan.MinRoadM, $"{mary[2]:0} m");
    Assert.All(roads.Where(r => r.Name == "Park Road"), r => Assert.True(Len(r) < TrafficPlan.MinRoadM, $"Park Road {Len(r):0} m"));
    // Both carriageways cross Baker Street (the network's connector): cut there, the long stretches east of it are driven both ways, and no
    // part of any car ever touches a network road's carriageway: along every lane, and over 2 minutes of driving.
    var w = London.Data.Value.World; var g = London.Track(w.NetworkRoutes![0].Id).Graph;
    var lanes = TrafficPlan.NetworkDistant(roads, g, w.Origin.E, w.Origin.N, 20, new Random(3));
    Assert.Equal(4, lanes.Count);
    Assert.All(lanes, l => Assert.InRange(l.Lane.LengthM, TrafficPlan.MinRoadM, 1250));
    Assert.Equal(20, lanes.Sum(l => l.Count));
    TrafficTests.AssertClear(lanes, TrafficTests.Clearance(g, w.Origin.E, w.Origin.N));
  }
}
