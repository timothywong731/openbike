using System.Numerics;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class WorldLifeTests {
  [Theory]
  [InlineData("Ultra", 50, 5, true, 40, 40, 8, 12, 20, 6)]
  [InlineData("High", 40, 5, true, 40, 40, 8, 12, 20, 6)]
  [InlineData("Medium", 25, 3, true, 25, 24, 5, 9, 15, 4)]
  [InlineData("Low", 15, 1, false, 12, 12, 3, 6, 10, 2)]
  [InlineData(" low ", 15, 1, false, 12, 12, 3, 6, 10, 2)]
  [InlineData("bogus", 40, 5, true, 40, 40, 8, 12, 20, 6)] // unknown: the default, High
  [InlineData(null, 40, 5, true, 40, 40, 8, 12, 20, 6)]
  public void DetailCounts(string? setting, int clouds, int flocks, bool banners, int walkers, int spectators, int oncoming, int parked, int distant, int botRigs) =>
    Assert.Equal(new WorldDetailLevel(clouds, flocks, banners, walkers, spectators, oncoming, parked, distant, botRigs), WorldDetailLevel.For(setting));

  [Theory]
  [InlineData("Low", 0)]
  [InlineData(" medium ", 1)]
  [InlineData("HIGH", 2)]
  [InlineData("Ultra", 3)]
  [InlineData("bogus", 2)] // unknown or missing: High, the default, as For
  [InlineData(null, 2)]
  public void DetailSelection_MenuIndex(string? setting, int index) {
    Assert.Equal(["Low", "Medium", "High", "Ultra"], WorldDetailLevel.Names);
    Assert.Equal(index, WorldDetailLevel.IndexOf(setting));
    Assert.Equal(WorldDetailLevel.For(setting), WorldDetailLevel.For(WorldDetailLevel.Names[index])); // the menu shows what For draws
  }

  [Fact] public void CloudWrap_DriftsAndWrapsRoundTheCamera() {
    Assert.Equal(-1400, CloudDrift.Wrap(1600, 0), 6);  // out past one edge, back in at the other
    Assert.Equal(1400, CloudDrift.Wrap(-1600, 0), 6);
    Assert.Equal(700, CloudDrift.Wrap(700, 0), 6);     // inside: unchanged
    Assert.Equal(2100, CloudDrift.Wrap(5100, 2500), 6); // the box follows the camera: [1000, 4000) round x = 2500
    for (double t = 0; t < 1800; t += 7) Assert.InRange(CloudDrift.Wrap(1000 + CloudDrift.SpeedMps * t, 0), -1500, 1500); // 30 min of drift
    Assert.Equal(1, CloudDrift.EdgeScale(0, 1000), 6); // inside the fade band
    Assert.Equal(0, CloudDrift.EdgeScale(1500, 0), 6); // at the edge: gone, so a wrap never pops
    Assert.InRange(CloudDrift.EdgeScale(-1350, 200), 0.01, 0.99);
  }

  static Vector3[] Clusters() => Enumerable.Range(0, 12).Select(i => new Vector3(i % 4 * 150, 30, i / 4 * 150)).ToArray(); // 150 m grid, ground at 30 m

  [Fact] public void BirdFlocks_CircleInTheBand_AndSometimesGlide() {
    var c = Clusters();
    var f = new BirdFlocks(c, 5, Vector3.Zero, new Random(7));
    Assert.Equal(5, f.Homes.Count);
    Assert.All(Enumerable.Range(0, 5), i => Assert.InRange(f.Birds.Count(b => b.Flock == i), 6, 12));
    int glides = 0, glidingFrames = 0;
    for (var t = 0.0; t < 1200; t += 0.1) {
      var before = f.Homes.ToArray();
      f.Tick(0.1, Vector3.Zero);
      glides += Enumerable.Range(0, 5).Count(i => f.Homes[i] != before[i]);
      foreach (var b in f.Birds) {
        Assert.InRange(b.Position.Y - 30, BirdFlocks.MinAltM, BirdFlocks.MaxAltM);
        if (b.Gliding) { glidingFrames++; continue; }
        var home = c[f.Homes[b.Flock]];
        Assert.InRange(new Vector2(b.Position.X - home.X, b.Position.Z - home.Z).Length(), 0, BirdFlocks.MaxReachM); // circling its cluster
      }
    }
    Assert.InRange(glides, 5, 5 * 1200 / 45); // occasionally: every flock at least once in 20 min, never more than once per 45 s
    Assert.True(glidingFrames > 0);
    Assert.All(f.Birds, b => Assert.InRange(b.Forward.Length(), 0.99f, 1.01f));
  }

  [Fact] public void BirdFlocks_SameSeedSameFlight() {
    var a = new BirdFlocks(Clusters(), 3, Vector3.Zero, new Random(3));
    var b = new BirdFlocks(Clusters(), 3, Vector3.Zero, new Random(3));
    for (var i = 0; i < 3000; i++) { a.Tick(0.1, Vector3.Zero); b.Tick(0.1, Vector3.Zero); }
    Assert.Equal(a.Birds.Select(x => x.Position), b.Birds.Select(x => x.Position));
  }

  [Fact] public void BirdFlocks_NoClustersNoBirds() => Assert.Empty(new BirdFlocks([], 5, Vector3.Zero, new Random(1)).Birds);

  [Fact] public void Polyline_TurnTellsStraightsFromBends() {
    var pts = Enumerable.Range(0, 101).Select(i => new[] { i * 2.0, 0, 0 })          // 200 m east,
      .Concat(Enumerable.Range(1, 100).Select(i => new[] { 200.0, i * 2.0, 0 })).ToArray(); // then 200 m north
    var p = new Polyline(pts);
    Assert.Equal(400, p.LengthM, 6);
    Assert.Equal(0, p.TurnRad(100, 30), 6);
    Assert.Equal(Math.PI / 2, p.TurnRad(200, 30), 6);
    Assert.Equal(Math.PI / 4, p.TurnRad(185, 30), 6); // the corner is inside the window 15 m before it
    Assert.Equal(0, p.TurnRad(300, 30), 6);
  }

  static RideSnapshot Snap(int lap, RaceState? race = null) =>
    new(0, 0, null, 0, 0, 0, TimeSpan.Zero, 0, 0, "Loop", lap, 0, default, LinkState.Connected, LinkState.Connected, Race: race);

  [Fact] public void GantryBoard_MirrorsTheHud() {
    Assert.Equal("LAP 1", GantryBoard.Text(Snap(1)));
    Assert.Equal("LAP 3", GantryBoard.Text(Snap(3)));
    Assert.Equal("READY", GantryBoard.Text(Snap(1, new RaceState(RacePhase.Waiting, 3, 1, 0, null, 0, null))));         // no countdown: the race starts on the first pedal stroke
    Assert.Equal("GO", GantryBoard.Text(Snap(1, new RaceState(RacePhase.Racing, 3, 1, 1.2, null, 0, null))));          // the HUD's GO! banner
    Assert.Equal("LAP 2/3", GantryBoard.Text(Snap(2, new RaceState(RacePhase.Racing, 3, 2, 400, null, 0, null))));
    Assert.Equal("FINISH", GantryBoard.Text(Snap(4, new RaceState(RacePhase.Finished, 3, 3, 1200, null, 0, null))));
    Assert.Same(GantryBoard.Text(Snap(5)), GantryBoard.Text(Snap(5))); // called every frame: the same string while the lap is unchanged
  }
}
