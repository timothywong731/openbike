using OpenBike.Core.Ghosts;

namespace OpenBike.Core.Tests.Ghosts;

public class GhostRaceTests : IDisposable {
  readonly List<string> _dirs = new();
  public void Dispose() { foreach (var d in _dirs) try { Directory.Delete(d, true); } catch { } }

  string NewDir() { var d = Directory.CreateTempSubdirectory("ghostrace").FullName; _dirs.Add(d); return d; }
  GhostIndex EmptyIndex() => GhostIndex.Build(NewDir(), "r", 1, 1000);

  /// <summary>Seeds a ride, one sample per second, lap k ridden over lapSecs[k] seconds.</summary>
  GhostIndex SeededIndex(string stem, int[] lapSecs) {
    var dir = NewDir(); SeedRides.Laps(dir, stem, 1000, lapSecs);
    return GhostIndex.Build(dir, "r", 1, 1000);
  }
  // constant-speed ghost: v m/s for 4000 m
  static GhostCurve Ghost(double v, double len = 4000) => new(new[] { 0.0, len / v }, new[] { 0.0, len });

  [Fact] public void Waits_UntilFirstPedal_ThenGhostStartsTogether() {
    var r = new GhostRace(1, 1000, Ghost(10), EmptyIndex());
    var s = r.Tick(1, 0, 0);
    Assert.Equal(RacePhase.Waiting, s.Phase); Assert.Equal(0, s.ElapsedS); Assert.Null(s.GapS); Assert.Equal(0, s.GhostDistanceM);
    s = r.Tick(1, 0, 80);
    Assert.Equal(RacePhase.Racing, s.Phase); Assert.Equal(0, s.ElapsedS); Assert.Equal(0, s.GhostDistanceM);
    s = r.Tick(1, 9, 80);
    Assert.Equal(1, s.ElapsedS); Assert.Equal(10, s.GhostDistanceM!.Value, 6);
  }

  [Fact] public void Gap_PositiveWhenBehind_NegativeWhenAhead() {
    var r = new GhostRace(4, 1000, Ghost(10), EmptyIndex());
    r.Tick(1, 0, 80);
    var s = r.Tick(100, 900, 80);
    Assert.Equal(10, s.GapS!.Value, 6);
    s = r.Tick(10, 1100, 80); // 1100 m at 110 s; ghost reaches it at 110 s -> 0; go further
    s = r.Tick(10, 1300, 80); // 120 s, ghost at 130 s
    Assert.Equal(-10, s.GapS!.Value, 6);
  }

  [Fact] public void Gap_WhenGhostStoppedMidLap() {
    // 0-500 m in 50 s, plateau 20 s, then to 1000 m by 120 s
    var g = new GhostCurve(new[] { 0.0, 50, 70, 120 }, new[] { 0.0, 500, 500, 1000 });
    var r = new GhostRace(1, 1000, g, EmptyIndex());
    r.Tick(1, 0, 80);
    var s = r.Tick(60, 500, 80); // arrives 500 m at 60 s; ghost first arrival 50 s
    Assert.Equal(10, s.GapS!.Value, 6);
    Assert.Equal(500, s.GhostDistanceM!.Value, 6);
  }

  [Fact] public void LapResults_InterpolatedCrossing_WithRanks() {
    var r = new GhostRace(3, 1000, Ghost(10), EmptyIndex());
    r.Tick(1, 0, 80);
    r.Tick(50, 800, 80);                 // 16 m/s
    r.Tick(50, 1200, 80);                // cross 1000 at 50 + 25 = 75
    var s = r.Tick(100, 2000, 80);       // cross 2000 at exactly 200 -> lap2 = 125
    Assert.Equal(3, s.Lap);
    s = r.Tick(30, 3200, 80);            // 40 m/s: cross 3000 at 200 + 25 -> lap3 = 25
    Assert.Equal(RacePhase.Finished, s.Phase);
    var laps = s.Result!.Laps;
    Assert.Equal(75, laps[0].TimeS, 6); Assert.Equal(125, laps[1].TimeS, 6); Assert.Equal(25, laps[2].TimeS, 6);
    Assert.Equal(new[] { 1, 2, 1 }, laps.Select(l => l.Rank).ToArray());
    Assert.Equal(100, laps[0].GhostTimeS!.Value, 6);
  }

  [Fact] public void Finish_InterpolatedTime_NewPbAndRank() {
    var r = new GhostRace(1, 1000, Ghost(10), EmptyIndex());
    r.Tick(1, 0, 80);
    var s = r.Tick(100, 2000, 80); // crosses 1000 at 50 s
    Assert.Equal(RacePhase.Finished, s.Phase);
    Assert.Equal(50, s.Result!.TimeS, 6); Assert.True(s.Result.NewPb); Assert.Equal(1, s.Result.Rank);
    Assert.Equal(100, s.Result.GhostTimeS!.Value, 6);
    Assert.Equal(1, s.Lap);
  }

  [Fact] public void StopMidRace_TimeKeepsRunning() {
    var r = new GhostRace(1, 1000, Ghost(10), EmptyIndex());
    r.Tick(1, 0, 80);
    r.Tick(10, 100, 80);
    var s = r.Tick(30, 100, 0);
    Assert.Equal(40, s.ElapsedS, 6); Assert.Equal(RacePhase.Racing, s.Phase);
    s = r.Tick(double.NaN, 100, 0); s = r.Tick(-5, 100, 0);
    Assert.Equal(40, s.ElapsedS, 6);
  }

  [Fact] public void NoGhost_TimeTrial_FirstPb() {
    var r = new GhostRace(1, 1000, null, EmptyIndex());
    r.Tick(1, 0, 80);
    var s = r.Tick(10, 500, 80);
    Assert.Null(s.GapS); Assert.Null(s.GhostDistanceM);
    s = r.Tick(10, 1000, 80);
    Assert.True(s.Result!.NewPb); Assert.Null(s.Result.GhostTimeS); Assert.Null(s.Result.Laps[0].GhostTimeS);
    Assert.Equal(1, s.Result.Laps[0].Rank);
  }

  [Fact] public void AfterFinish_TicksAreIgnored() {
    var r = new GhostRace(1, 1000, Ghost(10), EmptyIndex());
    r.Tick(1, 0, 80);
    var a = r.Tick(100, 1000, 80);
    var b = r.Tick(50, 2000, 80);
    Assert.Equal(RacePhase.Finished, b.Phase);
    Assert.Equal(a.ElapsedS, b.ElapsedS); Assert.Same(a.Result, b.Result);
  }

  [Fact] public void NaNAndDecreasingDistance_AreTreatedAsNoMovement() {
    var r = new GhostRace(1, 1000, Ghost(10), EmptyIndex());
    r.Tick(1, 0, 80);
    r.Tick(10, 500, 80);
    var s = r.Tick(10, double.NaN, 80);
    Assert.Equal(20, s.ElapsedS, 6); Assert.Equal(-30, s.GapS!.Value, 6); // 20 - 50
    s = r.Tick(10, 300, 80);
    Assert.Equal(30, s.ElapsedS, 6); Assert.Equal(-20, s.GapS!.Value, 6); // 30 - 50
  }

  [Fact] public void StartTickPastBoundary_LapTimeNotNegative() {
    var r = new GhostRace(2, 1000, null, EmptyIndex());
    r.Tick(1, 1500, 80);
    var s = r.Tick(10, 1600, 80);
    Assert.Equal(2, s.Lap);
    s = r.Tick(10, 2000, 80);
    Assert.All(s.Result!.Laps, l => Assert.True(l.TimeS >= 0));
  }

  [Fact] public void PopulatedIndex_SlowerThanBest_NoPbAndRanks() {
    var ix = SeededIndex("20260101-100000", [100, 120]); // best 2-lap 220; 1-laps 100, 120
    var r = new GhostRace(2, 1000, null, ix);
    r.Tick(1, 0, 80);
    r.Tick(150, 1000, 80);                 // lap 1 = 150 -> 2 indexed laps faster
    var s = r.Tick(110, 2000, 80);         // lap 2 = 110 -> only the 100 s lap is faster
    var res = s.Result!;
    Assert.Equal(260, res.TimeS, 6);
    Assert.False(res.NewPb); Assert.Equal(2, res.Rank);
    Assert.Equal(3, res.Laps[0].Rank); Assert.Equal(2, res.Laps[1].Rank);
  }

  [Fact] public void PopulatedIndex_FasterThanBest_IsPb() {
    var ix = SeededIndex("20260101-100000", [100, 120]);
    var r = new GhostRace(2, 1000, null, ix);
    r.Tick(1, 0, 80);
    var s = r.Tick(200, 2000, 80);
    Assert.True(s.Result!.NewPb); Assert.Equal(1, s.Result.Rank);
  }

  [Fact] public void SeveralLapsInOneTick_AllRecorded() {
    var r = new GhostRace(3, 1000, null, EmptyIndex());
    r.Tick(1, 0, 80);
    var s = r.Tick(90, 3000, 80);
    Assert.Equal(RacePhase.Finished, s.Phase);
    Assert.Equal(3, s.Result!.Laps.Count);
    Assert.All(s.Result.Laps, l => Assert.Equal(30, l.TimeS, 6));
    Assert.Equal(90, s.Result.TimeS, 6);
  }

  [Fact] public void GhostShorterThanRace_GhostTimesNull() {
    var r = new GhostRace(2, 1000, Ghost(10, 1500), EmptyIndex());
    r.Tick(1, 0, 80);
    r.Tick(100, 1000, 80);
    var s = r.Tick(100, 2000, 80);
    Assert.Equal(100, s.Result!.Laps[0].GhostTimeS!.Value, 6);
    Assert.Null(s.Result.Laps[1].GhostTimeS); Assert.Null(s.Result.GhostTimeS);
  }

  /// <summary>Races one lap of <paramref name="lapM"/> against the index's curve for <paramref name="e"/>; returns the result.</summary>
  static RaceResult RaceAgainst(GhostIndex ix, LapEffort e, double lapM) {
    var r = new GhostRace(e.Laps, lapM, ix.Curve(e), ix);
    r.Tick(1, 0, 80);
    return r.Tick(10_000, (e.Laps + 1) * lapM, 80).Result!;
  }

  [Theory, InlineData(1000.0), InlineData(3870.27), InlineData(4417.83)]
  public void IndexGhost_LaterLapWindow_HasGhostTime(double lapM) {
    var dir = NewDir(); SeedRides.Laps(dir, "20260101-100000", lapM, [300, 290, 310, 305]);
    var ix = GhostIndex.Build(dir, "r", 1, lapM);
    var e = ix.Efforts(1).Single(x => x.FirstLap == 3);
    var res = RaceAgainst(ix, e, lapM);
    Assert.NotNull(res.GhostTimeS); Assert.Equal(e.TimeS, res.GhostTimeS!.Value, 1e-6);
    Assert.Equal(e.TimeS, res.Laps.Single().GhostTimeS!.Value, 1e-6);
  }

  [Fact] public void IndexGhost_MovingStartLapOne_HasGhostTime() {
    var dir = NewDir(); SeedRides.Raw(dir, "20260101-100000", [(0, 3.41), (1, 10), (100, 1000), (110, 1100)]); // first record already moving
    var ix = GhostIndex.Build(dir, "r", 1, 1000);
    var e = ix.Efforts(1).Single();
    var res = RaceAgainst(ix, e, 1000);
    Assert.NotNull(res.GhostTimeS); Assert.Equal(e.TimeS, res.GhostTimeS!.Value, 1e-6);
  }
}
