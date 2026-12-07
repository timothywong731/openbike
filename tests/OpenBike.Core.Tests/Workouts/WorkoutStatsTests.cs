using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Workouts;

public class WorkoutStatsTests {
  static WorkoutSegment Seg(double start, double dur, double a, double b, SegmentKind k = SegmentKind.Erg, TargetUnit u = TargetUnit.FtpFraction) =>
    new(start, dur, k, a, b, u, null, []);
  static Workout W(params WorkoutSegment[] s) => new("t", "d", s);

  [Fact] public void PowerZones_Boundaries() {
    (double f, int z)[] cases = [(0.59, 1), (0.60, 2), (0.75, 2), (0.76, 3), (0.89, 3), (0.90, 4), (1.04, 4), (1.05, 5), (1.18, 5), (1.19, 6)];
    foreach (var (f, z) in cases) Assert.Equal(z, PowerZones.Of(f));
    Assert.Equal(["Recovery", "Endurance", "Tempo", "Threshold", "VO2 Max", "Anaerobic"], Enumerable.Range(1, 6).Select(PowerZones.Name));
  }

  [Fact] public void Tss_SteadyHourAtFtp_Is100_RampUsesMeanSquare_RampTestNull() {
    Assert.Equal(100, WorkoutStats.Tss(W(Seg(0, 3600, 1, 1))));
    // ramp 0->1 for an hour: mean square 1/3
    Assert.Equal(33, WorkoutStats.Tss(W(Seg(0, 3600, 0, 1))));
    Assert.Equal(25, WorkoutStats.Tss(W(Seg(0, 3600, 0.5, 0.5, SegmentKind.Free))));
    Assert.Null(WorkoutStats.Tss(RampTest.Create()));
  }

  [Fact] public void ZoneSeconds_SumsToNonFreeDuration() {
    var w = W(Seg(0, 100, 0.5, 0.5), Seg(100, 60, 0, 0, SegmentKind.Free), Seg(160, 40, 200, 200, u: TargetUnit.Watts), Seg(200, 100, 0.5, 1.3));
    var z = WorkoutStats.ZoneSeconds(w, 200);
    Assert.Equal(6, z.Length);
    Assert.Equal(240, z.Sum());
    Assert.True(z[0] >= 100 && z[3] >= 40);
  }

  [Fact] public void Effort_BandsTheTrainingStress() {
    Assert.Equal(1, WorkoutStats.Effort(W(Seg(0, 1800, 0.5, 0.5)), 200)); // TSS 12.5
    Assert.Equal(2, WorkoutStats.Effort(W(Seg(0, 2700, 0.75, 0.75)), 200)); // 42
    Assert.Equal(3, WorkoutStats.Effort(W(Seg(0, 3600, 0.8, 0.8)), 200)); // 64
    Assert.Equal(4, WorkoutStats.Effort(W(Seg(0, 3600, 0.9, 0.9)), 200)); // 81
    Assert.Equal(5, WorkoutStats.Effort(W(Seg(0, 3600, 1, 1)), 200)); // 100
  }

  [Fact] public void Effort_WattTargetsUseTheRidersFtp_RampTestIsMax() {
    var w = W(Seg(0, 3600, 200, 200, u: TargetUnit.Watts));
    Assert.Equal(5, WorkoutStats.Effort(w, 200));
    Assert.Equal(1, WorkoutStats.Effort(w, 400)); // 25
    Assert.Equal(5, WorkoutStats.Effort(RampTest.Create(), 200));
  }
}
