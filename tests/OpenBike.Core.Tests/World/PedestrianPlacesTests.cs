using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class PedestrianPlacesTests {
  // Local frame as PeopleTests: Vector2(x, z) = (e, -n), origin 0, 0; a road along e at n = 0 and a path 50 m north of it.
  static readonly double[][] Road = [[0, 0, 30], [400, 0, 30]];
  static Footpath P(params (double E, double N)[] pts) => new("p", "osm", false, pts.Select(p => new[] { p.E, p.N, 30.0 }).ToArray());

  [Fact] public void WalkersAvoidTheParallelCarriagewayAndTubeStairs() {
    var side = WalkerClearance.SideRoads([new("side", "Procter Street", false, false, 7, Road)]);
    Assert.True(side.Near(27, 3.4, 0));
    Assert.False(side.Near(27, 6, 0));
    var site = new HeritageSite("tube", 50, 20) { StairBearing = 90 };
    var stairs = new FootpathNet.Roads([(site.Flight(), false, 1.9f)], 0, 0);
    Assert.False(stairs.Clear(new(52, -20)));
    Assert.True(stairs.Clear(new(50, -23)));
  }

  [Fact] public void Landmarks_DrawACrowd() {
    // A landmark 40 m round (300, 50): 20% of the path, yet most people start there and most respawns land there; without it, a fifth.
    var net = FootpathNet.Build([P((0, 50), (400, 50))], Road, false, 0, 0);
    var spot = (At: new Vector2(300, -50), R: 40f);
    float Share(Pedestrians p) => p.Figures.Count(f => Vector2.Distance(f.Position, spot.At) < spot.R) / (float)p.Figures.Count;
    var crowd = new Pedestrians(net, 40, new Vector2(200, 0), new Random(4), [spot]);
    var plain = new Pedestrians(net, 40, new Vector2(200, 0), new Random(4));
    Assert.True(Share(crowd) > .5f, $"{Share(crowd):P0} at the landmark");
    Assert.InRange(Share(plain), .05f, .4f);
    for (var t = 0; t < 2000; t++) crowd.Tick(.1f, new Vector2(200, 0), Vector2.UnitX); // walking on and pausing: still gathered
    Assert.True(Share(crowd) > .4f, $"{Share(crowd):P0} at the landmark after 200 s");
  }

  [Fact] public void Landmarks_GatherACrowd_AsTheRiderComes() {
    // Riding 40 km/h (60 fps) toward a landmark 60 m round, 900 m on: those out of sight behind go ahead to it while it is in the
    // respawn ring, so on arrival about half of everyone is there; with no landmark, its stretch of path holds its fair share.
    // a town grid: streets every 50 m both ways (pavements 20 m off the ridden road), so the landmark is a small part of the ring
    Footpath[] grid = [.. new[] { -180.0, -130, -80, -30, 20, 70, 120, 170 }.Select(n => P([.. Enumerable.Range(0, 401).Select(i => (i * 4.0, n))])),
      .. Enumerable.Range(0, 33).Select(k => P([.. Enumerable.Range(0, 91).Select(i => (k * 50.0 + 5, -200.0 + i * 4))]))];
    var net = FootpathNet.Build(grid, [[0, 0, 30], [1600, 0, 30]], false, 0, 0);
    var spot = (At: new Vector2(900, -20), R: 60f);
    float Arrive((Vector2, float)[]? spots) {
      var people = new Pedestrians(net, 40, Vector2.Zero, new Random(3), spots);
      for (var x = 0f; x < 880; x += 11f / 60) people.Tick(1 / 60f, new Vector2(x, 0), Vector2.UnitX);
      return people.Figures.Count(f => Vector2.Distance(f.Position, spot.At) < spot.R) / (float)people.Figures.Count;
    }
    Assert.InRange(Arrive([spot]), .4f, .7f); // most, and the streets keep some (CrowdShare)
    Assert.True(Arrive(null) < .35f, $"{Arrive(null):P0} with no landmark");
  }

  [Fact] public void Landmarks_TickAndPick_AllocateNothing() {
    // A real allocation shows in every walk; the runtime, busy with the tests running beside this one, can put a few KB on this thread
    // once (as Traffic_SteadyRiding_AllocatesNothing found), so a walk that shows any is walked again, afresh, up to twice.
    long bytes = 0;
    for (var walk = 0; walk < 3 && (walk == 0 || bytes != 0); walk++) {
      var net = FootpathNet.Build([P([.. Enumerable.Range(0, 201).Select(i => (i * 2.0, 20.0))])], Road, false, 0, 0);
      (Vector2, float)[] spots = [(new Vector2(150, -20), 40)];
      var people = new Pedestrians(net, 12, new Vector2(200, 0), new Random(2), spots);
      var rng = new Random(1);
      for (var i = 0; i < 100; i++) { people.Tick(0.1f, new Vector2(i * 4, 0), Vector2.UnitX); net.Pick(rng, new Vector2(200, 0), 50, 150, Vector2.UnitX, spots); }
      var before = GC.GetAllocatedBytesForCurrentThread();
      for (var i = 0; i < 1000; i++) {
        people.Tick(0.1f, new Vector2(i * 4 % 800, 0), Vector2.UnitX);
        Assert.NotNull(net.Pick(rng, new Vector2(200, 0), 50, 150, Vector2.UnitX, spots));
      }
      bytes = GC.GetAllocatedBytesForCurrentThread() - before;
    }
    Assert.Equal(0, bytes);
  }

  [Fact] public void London_Landmarks_AreTheFour() {
    Assert.Equal(4, Pedestrians.London.Length);
    Assert.All(Pedestrians.London, l => Assert.InRange(l.RadiusM, 30, 120));
    // Trafalgar Square's crowd spot (OSM) is one of them
    Assert.Contains(Pedestrians.London, l => Math.Abs(l.E - 530014) < 1 && Math.Abs(l.N - 180440) < 1);
  }

  static GraphEdge Edge(string id, double width) => new(id, id, "a", "b",
    [.. Enumerable.Range(0, 51).Select(i => new TrackSample(i * 20, 0, 0, 0, 0, Math.PI / 2, id, i * 20, 1))], 1000, width);

  [Fact] public void WalkerClearance_TheWideMall_ByItsDrawnWidth() {
    // The Mall is drawn up to 18 m wide (NearbySite.MallWidth) on its 9 m ride width: walkers keep clear of what is drawn, so none walks
    // its carriageway 7 m out; with no wide Mall (or another road), the ride width as before; the Mall's narrow ends stay narrow.
    var mall = Edge("the-mall", 9);
    FootpathNet.Roads Roads(GraphEdge e, bool wide) => new(WalkerClearance.Cuts([e], wide), 0, 0);
    Assert.False(Roads(mall, true).Clear(new Vector2(400, -7)));
    Assert.True(Roads(mall, true).Clear(new Vector2(400, -9 - FootpathNet.PadM - .1f)));
    Assert.True(Roads(mall, false).Clear(new Vector2(400, -7)));
    Assert.True(Roads(Edge("baker-street", 9), true).Clear(new Vector2(400, -7)));
    Assert.True(Roads(mall, true).Clear(new Vector2(4, -7)), "its west end is still 9 m wide");
  }
}
