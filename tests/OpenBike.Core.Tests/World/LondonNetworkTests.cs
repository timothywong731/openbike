using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>A test on the built london_p1 world (game/world_data, gitignored: built locally and packed into the MSI). Without it the test
/// is reported as skipped, with the path it looked in.</summary>
public sealed class LondonDataAttribute : FactAttribute {
  public LondonDataAttribute() { if (!London.Available) Skip = $"london_p1 world data not found at {London.Dir} (gitignored; build it with tools/worldbuild)"; }
}

/// <summary>[LondonData] for a Theory: the same Skip rule.</summary>
public sealed class LondonTheoryAttribute : TheoryAttribute {
  public LondonTheoryAttribute() { if (!London.Available) Skip = $"london_p1 world data not found at {London.Dir} (gitignored; build it with tools/worldbuild)"; }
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

  // Exercise the old traffic and pacing circuits as custom paths without shipping them in the catalogue.
  public static RouteTrack ParkCircuit(bool both = false) {
    var graph = RoadGraph.Load(Data.Value.World);
    const string hyde = "north-carriage-drive west-carriage-drive-1 west-carriage-drive-2 west-carriage-drive-3 south-carriage-drive-1 south-carriage-drive-1~2 south-carriage-drive-2 -serpentine-road the-broadwalk";
    var path = both ? "outer-circle-2 outer-circle-3 outer-circle-1 baker-street orchard-street oxford-street marble-arch cumberland-gate " + hyde
        + " -cumberland-gate -marble-arch -oxford-street -orchard-street -baker-street" : hyde;
    return RouteTrack.Build(graph, graph.Plan(new("parks", "Parks", [.. path.Split(' ').Select(id => new RouteStep(id.TrimStart('-'), id.StartsWith('-') ? -1 : 1))])));
  }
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
    Assert.Contains("west-carriage-drive-1", London.CarEdges);
    Assert.Contains("west-carriage-drive-2", London.CarEdges);
    foreach (var id in new[] { "the-broadwalk", "broad-walk", "mount-walk", "park-lane", "cumberland-gate", "marble-arch", "wellington-arch", "constitution-hill" })
      Assert.DoesNotContain(id, London.CarEdges);
  }

  [LondonData] public void Ealing_ToTheRoyalExchange_StopsAtBank() {
    var track = London.Track("west-london-city");
    Assert.InRange(track.LengthM, 15700, 15800);
    var finish = track.Sample(track.LengthM + 100);
    Assert.InRange(finish.E, 532715, 532735);
    Assert.InRange(finish.N, 181100, 181130);
    Assert.Equal("mansion-house-street", finish.RoadId);
  }

  [LondonTheory]
  [InlineData("regents-park-outer-circle")]
  [InlineData("richmond-park-loop")]
  [InlineData("waterloo-oxford-circus")]
  [InlineData("canary-wharf-hyde-park")]
  [InlineData("west-london-city")]
  public void NewRide_DefaultRideStaysOnRoute_AndPromptsAtEveryRealJunction(string route) {
    var track = London.Track(route); var g = track.Graph;
    var cursor = new NetworkCursor(g, track.Plan, false);
    var seen = new List<(string Node, double At)>(); // each announcement: the junction and how far along the route it is
    for (double d = 0; d <= track.LengthM + 50; d += 5) {
      Assert.True(cursor.OnRoute, $"{route} left its route at {d} m");
      var sample = track.Sample(d);
      Assert.Equal((sample.RoadId, sample.Dir), (cursor.EdgeId, cursor.Dir));
      Assert.Equal(!track.Plan.Loop && d >= track.LengthM, cursor.Finished);
      if (cursor.Prompt is { } p) {
        seen.Add((p.NodeId, cursor.RouteProgressM + p.DistanceM));
        Assert.Single(p.Options, o => o.IsRoute);
        Assert.Equal(p.Options.First(o => o.IsRoute).Choice, p.Default);
      }
      cursor.Advance(5);
    }
    // A roundabout entrance can have three roads and only one legal exit. Announce every actual choice on each pass.
    var segs = track.Plan.Segments;
    double along = 0;
    for (int i = 0; i < segs.Count - (track.Plan.Loop ? 0 : 1); i++) {
      var (a, b) = (segs[i], segs[(i + 1) % segs.Count]);
      along += g.Edges[a.Edge].LengthM;
      if (a.Edge == b.Edge && a.Dir == -b.Dir) continue;
      var node = a.Dir == 1 ? g.Edges[a.Edge].To : g.Edges[a.Edge].From;
      if (g.Exits(node, g.Edges[a.Edge], a.Dir).Count >= 2) Assert.True(seen.Any(x => x.Node == node && Math.Abs(x.At - along) <= 10), $"{route}: junction {node} (after {a.Edge}, {along:0} m) was not announced on this pass");
    }
  }

  [LondonData] public void PalaceHub_FromSpurRoad_OffersTheMallAndConstitutionHill() {
    // W2: the Victoria Memorial is a junction. Ride Spur Road, then the Queen's Gardens ring piece, towards the hub (the node nearest
    // the Memorial): 150 m out, the prompt there offers The Mall and Constitution Hill.
    var g = RoadGraph.Load(London.Data.Value.World);
    double Off(string id) => double.Hypot(g.Nodes[id].E - PalaceSite.MemorialE, g.Nodes[id].N - PalaceSite.MemorialN);
    var hub = g.Nodes.Keys.MinBy(Off)!;
    var ring = g.Edges.Values.First(e => e.RoadName is "Queens Gardens" && (e.From == hub || e.To == hub));
    var joint = ring.From == hub ? ring.To : ring.From;
    var spur = g.Edges.Values.First(e => e.RoadName is "Spur Road" && (e.From == joint || e.To == joint));
    var plan = new RoutePlan("hub-test", "hub", [(spur.Id, spur.To == joint ? 1 : -1), (ring.Id, ring.To == hub ? 1 : -1)], spur.LengthM + ring.LengthM);
    var c = new NetworkCursor(g, plan, false);
    c.Advance(plan.LengthM - 150);
    var p = c.Prompt!;
    Assert.Equal(hub, p.NodeId);
    var names = p.Options.Select(o => o.RoadName).ToHashSet();
    Assert.Contains("The Mall", names); Assert.Contains("Constitution Hill", names);
  }

  [LondonData] public void VictoriaStreet_PastTheStation_IsAJunctionInRoam() {
    var g = RoadGraph.Load(London.Data.Value.World);
    double Off(string id, double e, double n) => double.Hypot(g.Nodes[id].E - e, g.Nodes[id].N - n);
    var vs = g.Edges.Values.Where(e => e.RoadName is "Victoria Street").MinBy(e => Math.Min(Off(e.From, 528877, 179164), Off(e.To, 528877, 179164)))!;
    int dir = Off(vs.To, 528877, 179164) < Off(vs.From, 528877, 179164) ? 1 : -1;
    var c = new NetworkCursor(g, vs, dir, vs.LengthM - 100, new DestinationRanking(g, []));
    var p = c.Prompt!;
    Assert.True(Off(p.NodeId, 528877, 179164) < 10, $"prompt at {p.NodeId}");
    Assert.Equal(2, p.Options.Count);
    Assert.All(p.Options, o => Assert.Equal("Buckingham Palace Road", o.RoadName));
  }

  [LondonData] public void Gantry_ClearOfEveryRoad_AtEveryRouteStart() {
    // Each route's arch stands across the road the rider comes in on, both pillars clear of every carriageway (+ the pillar's half-width),
    // within MaxBackM of the line. Three start at junctions where another road passes the line.
    foreach (var r in London.Data.Value.World.NetworkRoutes!) {
      var track = London.Track(r.Id);
      var a = GantryPlacement.For(track);
      Assert.True(a.HasValue, $"{r.Id}: no place for the gantry");
      var arch = a.Value;
      Assert.True(NetworkLifeTests.PillarMargin(arch, track.Graph) >= 0, $"{r.Id}: a pillar stands {-NetworkLifeTests.PillarMargin(arch, track.Graph):0.00} m into a road");
      var at = track.Sample(track.Plan.Loop ? -arch.BackM : track.LengthM - arch.BackM);
      Assert.Equal((at.E, at.N, at.HeadingRad), (arch.E, arch.N, arch.HeadingRad)); // on the route, across its road
      Assert.Equal(track.Graph.Edges[at.RoadId].WidthM, arch.RoadWidthM);
    }
  }

  [LondonData] public void Traffic_NeverOnTheRidersHalf_EveryRoute_AndOffRoute() {
    // Every route for a lap at 9 m/s and 10 Hz, then off route: Baker Street at Clarence Gate (n2, a 130 degree hairpin from the Outer
    // Circle), and a U-turn at Hyde Park Corner on the Hyde Park loop. Every tick, no moving car's body is on the rider's half of
    // the road over the next 250 m; parked cars stand at the rider's left kerb, beyond the riding line and its clearance.
    var corner = London.ParkCircuit().Graph.Edges["wellington-arch"].From;
    var rides = London.Data.Value.World.NetworkRoutes!.Select(r => (r.Id, Pick: (Node: "", Choice: TurnChoice.Straight), Metres: London.Track(r.Id).LengthM))
      .Append(("regents-park-outer-circle", ("n2", TurnChoice.Left), 3000)).Append(("hyde-park-loop", (corner, TurnChoice.UTurn), 4500));
    foreach (var (route, pick, metres) in rides) {
      var track = route == "hyde-park-loop" ? London.ParkCircuit() : London.Track(route);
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

  [LondonData] public void ParkedCars_KeepToTheMarkings_EveryRoute() {
    // The 0.12 review's finding: parked cars stood on the Outer Circle's double yellows at the default route's start. Every route for a
    // lap with the markings' rule: each parked car is checked from where it stands (which side of its edge, how far along), against the
    // OSM runs there: a bay or an untagged kerb (not on a town street), no bus lane on that side, and well clear of every crossing (its
    // centre at least CrossingClearM from the crossing line). Some cars still park.
    var m = MarkingsData.Parse(File.ReadAllText(Path.Combine(London.Dir, "markings.json")));
    Assert.True(m.Any);
    var parked = 0;
    foreach (var r in London.Data.Value.World.NetworkRoutes!) {
      var track = London.Track(r.Id);
      var t = new RiderTraffic(track.Graph, London.CarEdges, 8, 12, new Random(7), KerbParking.For(m, track.Graph.Edges.Values), KerbParking.BusRoad(m), 2);
      t.SetBays(London.Data.Value.Bays); t.SetCarFree(London.Data.Value.Arches);
      var c = new NetworkCursor(track.Graph, track.Plan, false);
      double d = 0; var version = -1;
      while (d < track.LengthM) {
        c.Advance(2); d += 2; t.Tick(0.2, c, d);
        if (t.ParkedVersion == version) continue;
        version = t.ParkedVersion;
        foreach (var pc in t.Parked) {
          parked++;
          var e = track.Graph.Edges[pc.Edge];
          var (s, lat, _) = NetworkLifeTests.Project(e, 1, pc.At.E, pc.At.N);
          var side = lat > 0 ? -1 : 1;
          var runs = m.Edges.GetValueOrDefault(pc.Edge) ?? [];
          for (var k = 0; k < runs.Length; k++) {
            var (from, to) = (k == 0 ? 0 : runs[k].From, k + 1 < runs.Length ? runs[k + 1].From : double.MaxValue);
            if (to <= s - 3 || from >= s + 3) continue;
            var w = m.Way(runs[k].Way); var rev = runs[k].Rev == 1;
            var kerb = (side < 0) != rev ? w.KerbL : w.KerbR;
            var where = $"{r.Id}: a parked car on {pc.Edge} {s:0} m along, {(side < 0 ? "left" : "right")} kerb, way {runs[k].Way}";
            Assert.True(kerb is null or "bay", $"{where}: kerb '{kerb}'");
            Assert.False(kerb is null && LondonFrontages.IsRoad(pc.Edge), $"{where}: an untagged town kerb (painted double yellow)");
            Assert.True(w.Bus is null || (w.Bus != "both" && w.Bus != ((side < 0) != rev ? "left" : "right")), $"{where}: in a bus lane");
          }
          foreach (var x in m.CrossingsNear(pc.At.E - 30, pc.At.N - 30, pc.At.E + 30, pc.At.N + 30))
            for (var i = 0; i + 1 < x.Points.Length; i++) {
              double[] a = x.Points[i], b = x.Points[i + 1];
              double dx = b[0] - a[0], dn = b[1] - a[1], u = Math.Clamp(((pc.At.E - a[0]) * dx + (pc.At.N - a[1]) * dn) / (dx * dx + dn * dn), 0, 1);
              var gap = double.Hypot(a[0] + dx * u - pc.At.E, a[1] + dn * u - pc.At.N);
              Assert.True(gap >= KerbParking.CrossingClearM, $"{r.Id}: a parked car on {pc.Edge} {gap:0.0} m from a {x.Kind} crossing");
            }
        }
      }
    }
    Assert.True(parked > 0, "no car parked anywhere");
  }

  [LondonData] public void Buses_OnTheTownMainRoads_NotInTheParks() {
    // G1: a bus runs where markings.json makes the road a bus road (an OSM bus lane, or secondary and up): on regents-hyde-park, Baker
    // Street, Orchard Street and Oxford Street; never the Outer Circle or the Hyde Park drives. Over a lap at High (two bus slots) one shows.
    var m = MarkingsData.Parse(File.ReadAllText(Path.Combine(London.Dir, "markings.json")));
    var busRoad = KerbParking.BusRoad(m)!;
    var track = London.ParkCircuit(true);
    var t = new RiderTraffic(track.Graph, London.CarEdges, 8, 0, new Random(11), null, busRoad, VehicleFleet.Buses(8));
    var c = new NetworkCursor(track.Graph, track.Plan, false);
    var on = new HashSet<string>();
    for (double d = 0; d < track.LengthM; ) {
      c.Advance(2); d += 2; t.Tick(0.2, c, d);
      for (var i = 0; i < t.Count; i++)
        if (t.Bus(i) && t.Shown(i)) on.Add(t.Way.First(s => t.D(i) >= s.D0 && t.D(i) <= s.End).Edge.Id);
    }
    Assert.NotEmpty(on);
    Assert.Subset(new HashSet<string> { "baker-street", "orchard-street", "oxford-street" }, on);
    Assert.All(new[] { "baker-street", "orchard-street", "oxford-street" }, e => Assert.True(busRoad(e, 150), e)); // Baker Street: its first 84 m are unclassified
    Assert.All(new[] { "outer-circle-1", "outer-circle-2", "north-carriage-drive", "west-carriage-drive-1", "west-carriage-drive-2", "south-carriage-drive-1" },
      e => Assert.False(busRoad(e, 50), e));
  }

  [LondonData] public void DistantTraffic_MaryleboneRoadWhole_NeverOnANetworkRoad() {
    // Ruling R16: the chunks' 67 ambient-road pieces (63 before the nine routes) join back into whole roads. Marylebone Road's two carriageways come out at M1's lengths
    // (its lanes.json: 1192 and 1153 m, in a smaller box) and Regent's Park's Park Road stays in pieces under MinRoadM.
    var pieces = London.AmbientPieces;
    Assert.Equal(67, pieces.Length);
    var roads = TrafficPlan.JoinPieces(pieces, ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json"))).ChunkM);
    double Len(AmbientRoad r) => Lane.From(r.Points, 0, 0)?.LengthM ?? 0;
    var mary = roads.Where(r => r.Name == "Marylebone Road").Select(Len).OrderDescending().ToArray();
    Assert.InRange(mary[0], 1150, 1250); Assert.InRange(mary[1], 1100, 1250);
    Assert.True(mary[2] < TrafficPlan.MinRoadM, $"{mary[2]:0} m");
    // The new southern corridor also includes Kingston's Park Road, joined across the 170500 N seam.
    var park = roads.Where(r => r.Name == "Park Road").ToArray();
    Assert.InRange(Len(Assert.Single(park, r => r.Points[0][1] < 171000)), 610, 620);
    Assert.Contains(park, r => r.Points[0][1] > 182000);
    Assert.All(park.Where(r => r.Points[0][1] >= 171000), r => Assert.True(Len(r) < TrafficPlan.MinRoadM, $"Park Road {Len(r):0} m"));
    // Both carriageways cross Baker Street (the network's connector): cut there, the long stretches east of it are driven both ways, and no
    // part of any car ever touches a network road's carriageway: along every lane, and over 2 minutes of driving.
    var w = London.Data.Value.World; var g = London.Track(w.NetworkRoutes![0].Id).Graph;
    var lanes = TrafficPlan.NetworkDistant(roads, g, w.Origin.E, w.Origin.N, 20, new Random(3));
    Assert.Equal(6, lanes.Count); // four on Marylebone Road, two on Kingston’s Park Road
    Assert.All(lanes, l => Assert.InRange(l.Lane.LengthM, TrafficPlan.MinRoadM, 1250));
    Assert.Equal(20, lanes.Sum(l => l.Count));
    TrafficTests.AssertClear(lanes, TrafficTests.Clearance(g, w.Origin.E, w.Origin.N));
  }
}
