namespace OpenBike.Core.Workouts;

public sealed record RampResult(int BestMinuteW, int FtpW);

public static class RampTest {
  public static Workout Create(int startW = 100, int stepW = 20, int stepS = 60, int maxSteps = 40, int warmupS = 300) {
    var segs = new List<WorkoutSegment> { new(0, warmupS, SegmentKind.Free, 0, 0, TargetUnit.Watts, null, []) };
    for (var i = 0; i < maxSteps; i++) {
      double w = startW + i * stepW;
      segs.Add(new WorkoutSegment(warmupS + (double)i * stepS, stepS, SegmentKind.Erg, w, w, TargetUnit.Watts, 85, []));
    }
    return new Workout("Ramp test", "Ramp until you can't hold the pace", segs, IsRampTest: true);
  }

  // Best 60-s rolling mean; FTP = 75 % of it. Fewer than 60 samples: mean of all.
  public static RampResult FromPowerSamples(IReadOnlyList<int> power1Hz) {
    if (power1Hz.Count == 0) return new RampResult(0, 0);
    var win = Math.Min(60, power1Hz.Count);
    long sum = 0, best = 0;
    for (var i = 0; i < power1Hz.Count; i++) {
      sum += power1Hz[i];
      if (i >= win) sum -= power1Hz[i - win];
      if (i >= win - 1 && sum > best) best = sum;
    }
    var mean = (double)best / win;
    return new RampResult((int)Math.Round(mean, MidpointRounding.AwayFromZero), (int)Math.Round(0.75 * mean, MidpointRounding.AwayFromZero));
  }
}
