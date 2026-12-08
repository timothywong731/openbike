using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class PeopleTests {
  // Local frame: Vector2(x, z) = (e, -n) with the origin at 0, 0. The route is a straight road along e at n = 0.
  static readonly double[][] Road = [[0, 0, 30], [400, 0, 30]];

  static Footpath P(bool closed, params (double E, double N)[] pts) => new("p", "osm", closed, pts.Select(p => new[] { p.E, p.N, 30.0 }).ToArray());
  static FootpathNet Net(Footpath[] paths, params (Vector2 At, float WithinM)[] stops) => FootpathNet.Build(paths, Road, false, 0, 0, stops);
  static float FromRoad(Vector2 p) => p.X < 0 ? p.Length() : p.X > 400 ? Vector2.Distance(p, new(400, 0)) : Math.Abs(p.Y);

  [Fact] public void Walker_FollowsPolyline_TurnsAtEnd() {
    var net = Net([P(false, (0, 50), (100, 50))]);           // 100 m east-west, 50 m north of the road (z = -50)
    var w = new Walker(net, 0, 90, 1, 1.4f, false);
    var rng = new Random(1);
    for (var i = 0; i < 100; i++) { w.Tick(0.1f, rng); Assert.Equal(-50, w.Position.Y, 3); } // 10 s: 10 m to the end, 4 m back
    Assert.Equal(-1, w.Dir);
    Assert.Equal(96, w.Position.X, 2);
    Assert.Equal(-1, w.Forward.X, 3);
    for (var i = 0; i < 3000; i++) { w.Tick(0.1f, rng); Assert.InRange(w.Position.X, 0, 100); } // to and fro, both ways, on the line

    // At an end that meets another path it sometimes turns round and sometimes walks on along the other path.
    var joined = Net([P(false, (0, 50), (100, 50)), P(false, (100, 50), (100, 150))]);
    int turned = 0, switched = 0;
    for (var seed = 0; seed < 40; seed++) {
      var j = new Walker(joined, 0, 99, 1, 1.4f, false);
      j.Tick(1, new Random(seed));
      if (j.Path == 0) { turned++; Assert.Equal(-1, j.Dir); }
      else { switched++; Assert.Equal(1, j.Path); Assert.Equal(1, j.Dir); Assert.True(j.Position.Y < -50); } // north, away from the junction
    }
    Assert.True(turned > 5 && switched > 5, $"turned {turned}, switched {switched}");
  }

  [Fact] public void Walker_PausesThenResumes() {
    var net = Net([P(false, (0, 50), (100, 50))], (new Vector2(50, -52), 3)); // a bench 2 m off the path, half way
    var w = new Walker(net, 0, 40, 1, 1.4f, false);
    var rng = new Random(3);
    double t = 0, pausedS = 0;
    while (!w.Paused && t < 20) { w.Tick(0.1f, rng, pauseChance: 1); t += 0.1; }
    Assert.True(w.Paused);
    Assert.Equal(50, w.Position.X, 3);                                       // stopped at the bench
    while (w.Paused) { w.Tick(0.1f, rng, pauseChance: 1); pausedS += 0.1; if (w.Paused) Assert.Equal(50, w.Position.X, 3); }
    Assert.InRange(pausedS, Walker.MinPauseS, Walker.MaxPauseS + 0.2);
    Assert.Equal(1, w.Dir);                                                   // walks on the same way
    for (var i = 0; i < 20; i++) w.Tick(0.1f, rng, pauseChance: 1);
    Assert.False(w.Paused);                                                   // the same bench doesn't hold it again
    Assert.True(w.Position.X > 52);
  }

  [Fact] public void MissingWorldData_Skips() {
    foreach (var paths in new[] { LifeData.Parse(null, null, null).Footpaths, LifeData.Parse("{not json", null, null).Footpaths,
                                  [P(false, (5, 50))], [new Footpath("e", "osm", false, [])] }) { // absent, damaged, under 2 points
      var net = Net(paths);
      Assert.Equal(0, net.Count);
      var people = new Pedestrians(net, 40, Vector2.Zero, new Random(1));
      people.Tick(0.1f, Vector2.Zero, Vector2.UnitX);
      Assert.Empty(people.Figures);
      Assert.Empty(people.Walkers);
    }
  }

  [Fact] public void Walkers_NeverStepIntoTheRoad() {
    static (double, double)[] Line(double e0, double n0, double e1, double n1) {
      var k = (int)Math.Ceiling(Math.Sqrt((e1 - e0) * (e1 - e0) + (n1 - n0) * (n1 - n0)) / 2);
      return Enumerable.Range(0, k + 1).Select(i => (e0 + (e1 - e0) * i / k, n0 + (n1 - n0) * i / k)).ToArray();
    }
    var net = Net([
      P(false, Line(100, -60, 100, 60)),       // crosses the road
      P(false, Line(0, 3, 400, 3)),            // runs along it, 3 m off: on the carriageway's edge
      P(false, Line(0, 5.5, 400, 5.5)),        // the pavement
      P(false, Line(0, -5.5, 400, -5.5)),
      P(false, Line(200, 5.5, 200, 80)),       // park paths off the pavements
      P(false, Line(300, -5.5, 300, -80)),
      P(false, Line(50, 400, 60, 420)),        // too far from the route (dropped)
    ]);
    Assert.All(net.Paths.SelectMany(p => p.Points), p => Assert.True(FromRoad(p) >= FootpathNet.ClearM, $"{p} is {FromRoad(p)} m from the road"));
    Assert.DoesNotContain(net.Paths, p => p.Points.Any(q => Math.Abs(q.Y + 3) < 0.01f));            // the 3 m path is gone
    Assert.DoesNotContain(net.Paths, p => p.Points.Any(q => q.Y < -390));
    Assert.Equal(2, net.Paths.Count(p => p.Points.All(q => Math.Abs(q.X - 100) < 0.01f)));          // the crossing is cut in two

    var people = new Pedestrians(net, 40, new Vector2(100, 0), new Random(5));
    Assert.Equal(40, people.Figures.Count);
    Assert.Contains(people.Walkers, w => w.Pair);
    var cam = new Vector2(0, 0);
    for (var i = 0; i < 6000; i++) {                                         // 10 minutes, the camera riding up and down the road
      cam.X = 200 + 190 * MathF.Sin(i * 0.1f / 60);
      people.Tick(0.1f, cam, Vector2.UnitX);
      foreach (var f in people.Figures) {
        Assert.True(FromRoad(f.Position) >= 4.0f, $"a walker at {f.Position} is {FromRoad(f.Position)} m from the road");
        Assert.InRange(f.Facing.Length(), 0.99f, 1.01f);
      }
    }
  }

  [Fact] public void Pedestrians_PairsWalkTogether_WithinRangeOfTheCamera() {
    var net = Net([P(false, Enumerable.Range(0, 201).Select(i => (i * 2.0, 20.0)).ToArray())], (new Vector2(200, -21), 3)); // a bench
    var people = new Pedestrians(net, 12, new Vector2(200, 0), new Random(2));
    Assert.Equal(12, people.Figures.Count);
    Assert.Equal(3, people.Walkers.Count(w => w.Pair));                       // a quarter of the people walk in pairs
    var chats = 0;
    for (var i = 0; i < 6000; i++) {                                          // 10 minutes
      people.Tick(0.1f, new Vector2(200, 0), Vector2.UnitX);
      foreach (var (w, k) in people.Walkers.Select((w, k) => (w, k)).Where(x => x.w.Pair)) {
        var two = people.Figures.Where(f => f.Walker == k).ToArray();
        Assert.Equal(2, two.Length);
        Assert.Equal(2 * Pedestrians.PairSideM, Vector2.Distance(two[0].Position, two[1].Position), 3);
        if (w.Paused) { chats++; Assert.True(Vector2.Dot(two[0].Facing, two[1].Facing) < -0.99f); } // chatting: face to face
      }
      Assert.All(people.Walkers, w => Assert.InRange(w.Speed, Pedestrians.MinSpeed, Pedestrians.MaxSpeed));
      Assert.All(people.Figures, f => Assert.Equal(f.Walking, !people.Walkers[f.Walker].Paused));
    }
    Assert.True(chats > 0);
  }

  [Fact] public void Pedestrians_TickAndPick_AllocateNothing() {
    var net = Net([P(false, Enumerable.Range(0, 201).Select(i => (i * 2.0, 20.0)).ToArray())], (new Vector2(200, -21), 3));
    var people = new Pedestrians(net, 12, new Vector2(200, 0), new Random(2));
    var rng = new Random(1);
    for (var i = 0; i < 100; i++) { people.Tick(0.1f, new Vector2(i * 4, 0), Vector2.UnitX); net.Pick(rng, new Vector2(200, 0), 50, 150, Vector2.UnitX); } // warm up
    // A real allocation shows in every pass; the runtime (tiering, the tests running beside this one) can put a few KB on this thread
    // once (seen in a full run), so a pass that shows any is run again, up to twice (as BotDirectorTests and RiderListTests do).
    long bytes = 0;
    for (var pass = 0; pass < 3 && (pass == 0 || bytes != 0); pass++) {
      var before = GC.GetAllocatedBytesForCurrentThread();
      for (var i = 0; i < 1000; i++) { // the camera rides away, so walkers are recycled (one Pick a tick) as in the game
        people.Tick(0.1f, new Vector2(i * 4 % 800, 0), Vector2.UnitX);
        Assert.NotNull(net.Pick(rng, new Vector2(200, 0), 50, 150, Vector2.UnitX));
      }
      bytes = GC.GetAllocatedBytesForCurrentThread() - before;
    }
    Assert.Equal(0, bytes);
  }

  [Fact] public void Build_CutsPathsOutOfTheExtraClearings() {
    // A colonnade 60 m north of the road, its column line along e from 100 to 200 at n = 60, as a clearing of 2 m; the path runs along it.
    (double[][], bool, float)[] colonnade = [([[100, 60], [200, 60]], false, 2f)];
    var path = P(false, [.. Enumerable.Range(0, 151).Select(i => (i * 2.0, 60.5))]);
    var net = FootpathNet.Build([path], Road, false, 0, 0, cuts: colonnade);
    Assert.Equal(2, net.Count);                                           // the two ends, west and east of the colonnade
    Assert.All(net.Paths.SelectMany(p => p.Points), p => Assert.True(p.X <= 100 - 1.9f || p.X >= 200 + 1.9f, $"{p} is in the colonnade"));
    Assert.Single(FootpathNet.Build([path], Road, false, 0, 0).Paths);    // and without it, one path straight through
  }

  [Fact] public void PavedGround_FollowsTheTerrainShadersMix() {
    // A 10 x 10 grid of 2 m cells from (0, 0): paving (0) in columns 0-4, grass (1) in 5-7, water (2) in 8, road (4) in 9; a precinct
    // over the grass's top row (n 18) draws it paved, but never the water.
    var g = new TerrainInfo("", 0, 0, 2, 10, 10);
    var lc = new byte[100];
    for (var y = 0; y < 10; y++) for (var x = 0; x < 10; x++) lc[y * 10 + x] = (byte)(x < 5 ? 0 : x < 8 ? 1 : x == 8 ? 2 : 4);
    var ground = FootpathNet.PavedGround(lc, g);
    Assert.True(ground(4, 5));            // paving
    Assert.True(ground(8.9, 5));          // the bilinear mix still mostly paving (cells 4 and 5 at 55:45)
    Assert.False(ground(9.1, 5));         // mostly grass
    Assert.False(ground(12, 5));          // lawn
    Assert.False(ground(16, 5));          // water: drawn as grass under its plane
    Assert.True(ground(50, 50));          // off the grid: the neighbouring chunk decides
    var precinct = FootpathNet.PavedGround(lc, g, (e, n) => n >= 17);
    Assert.True(precinct(12, 17.9));      // the precinct's cells read as paving
    Assert.False(precinct(16.2, 17.9));   // water stays water
    Assert.False(precinct(12, 5));
  }

  [Fact] public void Cut_KeepsMappedPathsOverLawnButNotPavementsAndNeitherOverWater() {
    // An OSM path and an invented pavement 50 m north of the road from e 0 to 300, over lawn from e 100 to 200 and a lake from 230 to 260:
    // a walker walks a mapped park path on the grass (its ribbon is not drawn yet), never a pavement over a lawn, and neither crosses water.
    var roads = new FootpathNet.Roads([(Road, false, FootpathNet.ClearM)], 0, 0);
    var xy = Enumerable.Range(0, 151).Select(i => new[] { i * 2.0, 50.0, 0 }).ToArray();
    Footpath osm = new("osm-1", "osm", false, xy), pavement = new("pavement-left-e", "pavement", false, xy);
    Func<double, double, bool> paved = (e, _) => e < 100 || e > 200 && (e < 230 || e > 260), dry = (e, _) => e < 230 || e > 260;
    var o = FootpathNet.Cut([osm], roads, 0, 0, paved, dry);
    Assert.Equal(2, o.Count);                                                        // over the lawn, cut only at the lake
    Assert.All(o.SelectMany(p => p.Points), p => Assert.True(p.X <= 230 || p.X >= 260, $"{p} is in the lake"));
    Assert.Contains(o.SelectMany(p => p.Points), p => p.X is > 120 and < 180);
    var v = FootpathNet.Cut([pavement], roads, 0, 0, paved, dry);
    Assert.Equal(3, v.Count);                                                        // off the lawn and the lake
    Assert.All(v.SelectMany(p => p.Points), p => Assert.True(p.X <= 100 || p.X >= 200 && p.X <= 230 || p.X >= 260, $"{p} is off the paving"));
    Assert.Single(FootpathNet.Cut([pavement], roads, 0, 0));                         // no ground given: one path
  }

  [Fact] public void DryGround_IsFalseOnlyWhereWaterIsHalfTheMix() {
    var g = new TerrainInfo("", 0, 0, 2, 10, 10);
    var lc = new byte[100];
    for (var y = 0; y < 10; y++) for (var x = 0; x < 10; x++) lc[y * 10 + x] = (byte)(x < 5 ? 1 : x < 8 ? 2 : 0);   // grass, water, paving
    var dry = FootpathNet.DryGround(lc, g);
    Assert.True(dry(4, 5));               // lawn
    Assert.True(dry(8.9, 5));             // mostly grass (cells 4 and 5 at 55:45)
    Assert.False(dry(9.1, 5));            // mostly water
    Assert.False(dry(12, 5));
    Assert.True(dry(16, 5));              // paving
    Assert.True(dry(50, 50));             // off the grid: the neighbouring chunk decides
  }

  [Fact] public void CrowdExcitement_RisesFor4sThenSettles() {
    var c = new CrowdExcitement();
    Assert.Equal(1, c.Tick(0.1));
    c.Cheer();
    double t = 0, prev = 1;
    while ((t += 0.05) < CrowdExcitement.CheerS + 1) {
      var l = c.Tick(0.05);
      if (t < CrowdExcitement.RiseS - 0.01) Assert.True(l > prev && l < CrowdExcitement.Peak, $"rising at {t}: {l}");
      else if (t > CrowdExcitement.RiseS + 0.01 && t < CrowdExcitement.CheerS - CrowdExcitement.FallS - 0.01) Assert.Equal(CrowdExcitement.Peak, l, 6);
      else if (t > CrowdExcitement.CheerS - CrowdExcitement.FallS + 0.01 && t < CrowdExcitement.CheerS - 0.01) Assert.True(l < prev && l > 1, $"easing at {t}: {l}");
      else if (t > CrowdExcitement.CheerS + 0.01) Assert.Equal(1, l);    // 4 s after the cheer: at rest
      prev = l;
    }
    c.Cheer(); c.Tick(1); c.Cheer();                                       // the next lap's cheer starts it again
    Assert.Equal(CrowdExcitement.Peak, c.Tick(2), 6);
  }
}
