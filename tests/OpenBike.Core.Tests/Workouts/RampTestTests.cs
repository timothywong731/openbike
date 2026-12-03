using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Workouts;

public class RampTestTests {
  [Fact] public void RampTest_Steps_100Plus20PerMinute() {
    var p = new WorkoutPlayer(RampTest.Create(), 200);
    Assert.Equal(100, p.Tick(0, 85, 0).TargetW);
    Assert.Equal(120, p.Tick(60, 85, 0).TargetW);
    Assert.Equal(140, p.Tick(65, 85, 0).TargetW);
  }

  [Fact] public void RampTest_EndsWhenPedallingStops_ResultIs75PctOfBestMinute() {
    var p = new WorkoutPlayer(RampTest.Create(), 200);
    var s = p.Tick(0, 85, 0);
    for (var i = 0; i < 300; i++) s = p.Tick(1, 85, s.TargetW!.Value);
    Assert.False(s.Complete);
    s = p.Tick(1, 0, 0);
    s = p.Tick(1, 0, 0);
    s = p.Tick(1, 0, 0);
    Assert.False(s.Complete);
    s = p.Tick(0.1, 0, 0);
    Assert.True(s.Complete);
    Assert.False(s.Paused);
    Assert.Equal(180, s.Ramp!.BestMinuteW);
    Assert.Equal(135, s.Ramp.FtpW);
  }

  [Fact] public void RampTest_Skip_EndsTest() {
    var p = new WorkoutPlayer(RampTest.Create(), 200);
    p.Tick(30, 85, 100);
    p.Skip();
    var s = p.Tick(0, 85, 0);
    Assert.True(s.Complete);
    Assert.Equal(100, s.Ramp!.BestMinuteW);
  }

  [Fact] public void FromPowerSamples_BestRolling60s() {
    var samples = Enumerable.Repeat(100, 30).Concat(Enumerable.Repeat(300, 60)).Concat(Enumerable.Repeat(100, 30)).ToList();
    var r = RampTest.FromPowerSamples(samples);
    Assert.Equal(300, r.BestMinuteW);
    Assert.Equal(225, r.FtpW);
  }

  [Fact] public void FromPowerSamples_UnderAMinute_MeanOfAll() =>
    Assert.Equal(new RampResult(150, 113), RampTest.FromPowerSamples([100, 200]));
}
