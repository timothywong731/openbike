using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Workouts;

public class WorkoutPlayerTests {
  static WorkoutSegment Erg(double start, double dur, double a, double b, params CoachMessage[] msgs) =>
    new(start, dur, SegmentKind.Erg, a, b, TargetUnit.FtpFraction, null, msgs);

  static WorkoutPlayer Player(params WorkoutSegment[] segs) => new(new Workout("t", "", segs), 200);

  static WorkoutState Run(WorkoutPlayer p, double seconds, double cad = 85) {
    WorkoutState s = p.Tick(0, cad, 0);
    for (var i = 0; i < seconds; i++) s = p.Tick(1, cad, 0);
    return s;
  }

  [Fact] public void Targets_FollowSegments_And_Ramp_Interpolates() {
    var p = Player(Erg(0, 600, 0.5, 0.7), Erg(600, 300, 0.9, 0.9));
    Assert.Equal(120, Run(p, 300).TargetW);
    var s = Run(p, 300);
    Assert.Equal(1, s.SegmentIndex);
    Assert.Equal(180, s.TargetW);
    Assert.Equal(300, s.SegmentLeftS);
  }

  [Fact] public void AutoPause_AfterThreeSecondsAtZeroCadence_ResumesOnPedal() {
    var p = Player(Erg(0, 600, 1, 1));
    Run(p, 10);
    var s = Run(p, 3, cad: 0);
    Assert.False(s.Paused);
    s = p.Tick(0.1, 0, 0);
    Assert.True(s.Paused);
    var frozen = s.ElapsedS;
    Assert.Equal(frozen, p.Tick(5, 0, 0).ElapsedS);
    s = p.Tick(1, 85, 0);
    Assert.False(s.Paused);
    Assert.Equal(frozen + 1, s.ElapsedS);
  }

  [Fact] public void NoClockBeforeFirstPedal() {
    var p = Player(Erg(0, 600, 1, 1));
    var s = p.Tick(10, 0, 0);
    Assert.True(s.Paused);
    Assert.Equal(0, s.ElapsedS);
    var r = new WorkoutPlayer(RampTest.Create(), 200);
    s = r.Tick(10, 0, 0);
    Assert.False(s.Complete);
    Assert.Equal(0, s.ElapsedS);
    Assert.Null(s.Ramp);
  }

  [Fact] public void Messages_ShowForTenSeconds() {
    var p = Player(Erg(0, 100, 1, 1, new CoachMessage(5, "early"), new CoachMessage(12, "later")));
    Assert.Null(Run(p, 4).Message);
    Assert.Equal("early", Run(p, 1).Message);   // 5 s
    Assert.Equal("early", Run(p, 6).Message);   // 11 s
    Assert.Equal("later", Run(p, 1).Message);   // 12 s: newer wins
    Assert.Equal("later", Run(p, 9).Message);   // 21 s
    Assert.Null(Run(p, 1).Message);             // 22 s
  }

  [Fact] public void Nudge_ClampsTo50And150() {
    var p = Player(Erg(0, 600, 1, 1));
    Run(p, 1);
    for (var i = 0; i < 20; i++) p.Nudge(5);
    var s = p.Tick(0, 85, 0);
    Assert.Equal(150, s.IntensityPct);
    Assert.Equal(300, s.TargetW);
    for (var i = 0; i < 40; i++) p.Nudge(-5);
    Assert.Equal(50, p.Tick(0, 85, 0).IntensityPct);
  }

  [Fact] public void Skip_MovesToNextSegment() {
    var p = Player(Erg(0, 100, 0.5, 0.5), Erg(100, 100, 1, 1));
    Run(p, 10);
    p.Skip();
    var s = p.Tick(0, 85, 0);
    Assert.Equal(1, s.SegmentIndex);
    Assert.Equal(200, s.TargetW);
    Assert.Equal(100, s.ElapsedS);
    Assert.False(s.Complete);
  }

  [Fact] public void Skip_OnLastBlock_Completes() {
    var p = Player(Erg(0, 100, 0.5, 0.5));
    Run(p, 10);
    p.Skip();
    var s = p.Tick(0, 85, 0);
    Assert.True(s.Complete);
    Assert.Null(s.TargetW);
  }

  [Fact] public void Complete_AfterTotalDuration() {
    var p = Player(Erg(0, 10, 1, 1), new WorkoutSegment(10, 5, SegmentKind.Free, 0, 0, TargetUnit.FtpFraction, null, []));
    var s = Run(p, 14);
    Assert.False(s.Complete);
    Assert.Equal(SegmentKind.Free, s.Kind);
    Assert.Null(s.TargetW);
    s = p.Tick(1, 85, 0);
    Assert.True(s.Complete);
    Assert.Null(s.TargetW);
  }

  [Theory] [InlineData(0)] [InlineData(-1)] [InlineData(double.NaN)] [InlineData(double.PositiveInfinity)]
  public void BadDt_AdvancesNoTime(double dt) {
    var p = Player(Erg(0, 600, 1, 1));
    Run(p, 5);
    var s = p.Tick(dt, 85, 0);
    Assert.Equal(5, s.ElapsedS);
    Assert.False(s.Paused);
  }

  static WorkoutState Feed(WorkoutPlayer p, int seconds, int power) {
    var s = p.Tick(0, 85, power);
    for (var i = 0; i < seconds; i++) s = p.Tick(1, 85, power);
    return s;
  }

  [Fact] public void Results_StarsAndAverages() {
    var p = Player(Erg(0, 60, 1, 1), Erg(60, 60, 1, 1), new WorkoutSegment(120, 60, SegmentKind.Free, 0, 0, TargetUnit.FtpFraction, null, []));
    Feed(p, 60, 200);
    Feed(p, 60, 150);
    var s = Feed(p, 60, 120);
    Assert.True(s.Complete);
    Assert.Equal(3, s.Results.Count);
    Assert.Equal(new SegmentResult(0, 200, 200, 60, 2), s.Results[0]);
    Assert.Equal(new SegmentResult(1, 200, 150, 60, 0), s.Results[1]);
    Assert.Equal(new SegmentResult(2, null, 120, 60, 0), s.Results[2]);
  }

  [Fact] public void Results_HalfStar_WhenInTargetBetween50And80Pct() {
    var p = Player(Erg(0, 60, 1, 1));
    Feed(p, 40, 200);
    var s = Feed(p, 20, 100);
    Assert.Equal(1, s.Results.Single().Stars);
    Assert.Equal(167, s.Results.Single().AvgPowerW);
  }

  [Fact] public void Results_SkippedEarly_ZeroStars_AndEndAppendsCurrent() {
    var p = Player(Erg(0, 100, 1, 1), Erg(100, 100, 1, 1));
    Feed(p, 40, 200);
    p.Skip();
    var s = p.Tick(0, 85, 0);
    Assert.Equal(0, s.Results.Single().Stars);
    Assert.Equal(40, s.Results.Single().RiddenS);
    Feed(p, 60, 200);
    p.End();
    s = p.Tick(0, 85, 0);
    Assert.True(s.Complete);
    Assert.Equal(2, s.Results.Count);
    Assert.Equal(new SegmentResult(1, 200, 200, 60, 2), s.Results[1]);
  }

  [Fact] public async Task Tick_WithGapBetweenSegments_Terminates() {
    var p = Player(Erg(0, 10, 1, 1), Erg(20, 10, 1, 1));   // gap of 10 s; DurationS (20) < last end (30)
    var s = await Task.Run(() => p.Tick(100, 85, 200)).WaitAsync(TimeSpan.FromSeconds(5));
    Assert.True(s.Complete);
    Assert.Equal(2, s.Results.Count);
    Assert.Equal(10, s.Results[0].RiddenS);
    p.Skip();   // no-op after completion, must not hang either
  }

  [Fact] public void Tick_SpanningBoundary_SplitsResultsPerSegment() {
    var p = Player(Erg(0, 60, 1, 1), Erg(60, 60, 1, 1));
    var s = p.Tick(90, 85, 200);
    Assert.Equal(new SegmentResult(0, 200, 200, 60, 2), s.Results.Single());
    s = p.Tick(30, 85, 100);
    Assert.True(s.Complete);
    Assert.Equal(new SegmentResult(1, 200, 150, 60, 1), s.Results[1]);
  }

  [Fact] public void Results_PausedTimeNotRidden() {
    var p = Player(Erg(0, 100, 1, 1));
    Feed(p, 20, 200);
    for (var i = 0; i < 3; i++) p.Tick(1, 0, 0);   // grace seconds still count
    Assert.True(p.Tick(10, 0, 0).Paused);           // paused: not ridden
    Feed(p, 20, 200);
    p.End();
    Assert.Equal(43, p.Tick(0, 85, 0).Results.Single().RiddenS);
  }

  [Fact] public void Results_RampTestStep() {
    var p = new WorkoutPlayer(RampTest.Create(), 200);
    p.Tick(300, 85, 0);
    var s = p.Tick(60, 85, 100);
    Assert.Equal(new SegmentResult(0, null, 0, 300, 0), s.Results[0]);
    Assert.Equal(new SegmentResult(1, 100, 100, 60, 2), s.Results[1]);
    Assert.Equal(2, s.Results.Count);
  }

  [Fact] public void End_RightAfterBoundary_AppendsEmptyNextOnly() {
    var p = Player(Erg(0, 10, 1, 1), Erg(10, 10, 1, 1));
    p.Tick(10, 85, 200);
    p.End();
    var s = p.Tick(0, 85, 0);
    Assert.Equal(new[] { 0, 1 }, s.Results.Select(r => r.Index));
    Assert.Equal(new SegmentResult(1, 200, null, 0, 0), s.Results[1]);
    Assert.Equal(2, s.Results[0].Stars);
  }
}
