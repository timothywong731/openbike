using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Workouts;

public class RampTestTests {
  static WorkoutPlayer Fresh() => new(RampTest.Create(), 200);

  [Fact] public void RampTest_HasFreeWarmup_ThenSteps_At85Rpm() {
    var w = RampTest.Create();
    Assert.True(w.IsRampTest);
    Assert.Equal((SegmentKind.Free, 300.0), (w.Segments[0].Kind, w.Segments[0].DurationS));
    Assert.Equal((SegmentKind.Erg, 100.0, 85), (w.Segments[1].Kind, w.Segments[1].StartTarget, w.Segments[1].CadenceRpm));
    Assert.Equal(120.0, w.Segments[2].StartTarget);
    Assert.Equal(300 + 40 * 60, w.DurationS);
  }

  [Fact] public void RampTest_Steps_100Plus20PerMinute() {
    var p = Fresh();
    Assert.Null(p.Tick(0, 85, 0).TargetW);
    Assert.Equal(100, p.Tick(300, 85, 0).TargetW);
    Assert.Equal(120, p.Tick(60, 85, 0).TargetW);
    Assert.Equal(140, p.Tick(65, 85, 0).TargetW);
  }

  [Fact] public void RampTest_StopDuringWarmup_Pauses_DoesNotEnd() {
    var p = Fresh();
    p.Tick(10, 85, 0);
    var s = p.Tick(4, 0, 0);
    Assert.True(s.Paused);
    Assert.False(s.Complete);
    Assert.Equal(10, s.ElapsedS);
    Assert.False(p.Tick(1, 85, 0).Paused);
  }

  [Fact] public void RampTest_SkipDuringWarmup_GoesToFirstStep_SkipDuringSteps_Ends() {
    var p = Fresh();
    p.Tick(10, 85, 0);
    p.Skip();
    var s = p.Tick(0, 85, 0);
    Assert.Equal(1, s.SegmentIndex);
    Assert.Equal(100, s.TargetW);
    Assert.False(s.Complete);
    p.Tick(30, 85, 150);
    p.Skip();
    s = p.Tick(0, 85, 0);
    Assert.True(s.Complete);
    Assert.Equal(150, s.Ramp!.BestMinuteW);
  }

  [Fact] public void RampTest_EndsWhenPedallingStops_ResultIs75PctOfBestMinute() {
    var p = Fresh();
    var s = p.Tick(300, 85, 0);
    for (var i = 0; i < 300; i++) s = p.Tick(1, 85, s.TargetW!.Value);
    Assert.False(s.Complete);
    for (var i = 0; i < 3; i++) s = p.Tick(1, 0, 0);
    Assert.False(s.Complete);
    s = p.Tick(0.1, 0, 0);
    Assert.True(s.Complete);
    Assert.False(s.Paused);
    Assert.Equal(180, s.Ramp!.BestMinuteW);
    Assert.Equal(135, s.Ramp.FtpW);
  }

  [Fact] public void End_CompletesNormalWorkout_And_EndsRampTestWithResult() {
    var normal = new WorkoutPlayer(new Workout("t", "", [new WorkoutSegment(0, 100, SegmentKind.Erg, 1, 1, TargetUnit.FtpFraction, null, [])]), 200);
    normal.Tick(5, 85, 0);
    normal.End();
    var s = normal.Tick(0, 85, 0);
    Assert.True(s.Complete);
    Assert.Null(s.Ramp);

    var p = Fresh();
    p.Tick(300, 85, 0);
    p.Tick(60, 85, 200);
    p.End();
    s = p.Tick(0, 85, 0);
    Assert.True(s.Complete);
    Assert.Equal(200, s.Ramp!.BestMinuteW);
    Assert.Equal(150, s.Ramp.FtpW);
  }

  [Fact] public void Nudge_DoesNothingInRampTest() {
    var p = Fresh();
    p.Tick(300, 85, 0);
    p.Nudge(50);
    var s = p.Tick(0, 85, 0);
    Assert.Equal(100, s.IntensityPct);
    Assert.Equal(100, s.TargetW);
  }

  [Fact] public void RampTest_WarmupPowerNotSampled() {
    var p = Fresh();
    p.Tick(10, 85, 500);
    p.Skip();
    p.Tick(30, 85, 150);
    p.Skip();
    Assert.Equal(150, p.Tick(0, 85, 0).Ramp!.BestMinuteW);
  }

  [Fact] public void FromPowerSamples_BestRolling60s() {
    var samples = Enumerable.Repeat(100, 30).Concat(Enumerable.Repeat(300, 60)).Concat(Enumerable.Repeat(100, 30)).ToList();
    var r = RampTest.FromPowerSamples(samples);
    Assert.Equal(300, r.BestMinuteW);
    Assert.Equal(225, r.FtpW);
  }

  [Fact] public void FromPowerSamples_UnderAMinute_MeanOfAll() =>
    Assert.Equal(new RampResult(150, 113), RampTest.FromPowerSamples([100, 200]));

  [Fact] public void RampTest_SkipWhileStoppedInWarmup_WaitsForPedal_ThenRuns() {
    var p = Fresh();
    p.Tick(10, 85, 150); p.Tick(4, 0, 0); p.Skip();
    var s = p.Tick(5, 0, 0);
    Assert.False(s.Complete); Assert.True(s.Paused);
    var e = s.ElapsedS; s = p.Tick(1, 85, 150);
    Assert.False(s.Paused); Assert.True(s.ElapsedS > e);
  }
}
