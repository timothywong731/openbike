namespace OpenBike.Core.Rides;

/// <summary>Ride-report numbers from a ride's 1 Hz power (one sample per recorded second).</summary>
public static class RideMetrics {
  /// <summary>Normalized power: the 4th root of the mean of the 4th power of the 30 s rolling average. Null under 30 samples.</summary>
  public static double? NormalizedPower(IReadOnlyList<int> power1Hz) {
    if (power1Hz.Count < 30) return null;
    double sum = 0, sum4 = 0;
    for (var i = 0; i < power1Hz.Count; i++) {
      sum += power1Hz[i];
      if (i >= 30) sum -= power1Hz[i - 30];
      if (i >= 29) sum4 += Math.Pow(sum / 30, 4);
    }
    return Math.Pow(sum4 / (power1Hz.Count - 29), 0.25);
  }

  /// <summary>Work done: Σ W·dt / 1000 with dt = 1 s.</summary>
  public static double Kilojoules(IReadOnlyList<int> power1Hz) => power1Hz.Sum(w => (double)w) / 1000;

  /// <summary>Food energy from the work done. The body turns about 24 % of the energy it burns into work at the pedals, and
  /// 1 kcal = 4.184 kJ, so kcal = kJ / 0.24 / 4.184 ≈ kJ × 1.0: the usual rule that kcal burnt about equals kJ of work.</summary>
  public static double Kcal(double kilojoules) => kilojoules;

  public static double AveragePower(IReadOnlyList<int> power1Hz) => power1Hz.Count == 0 ? 0 : power1Hz.Average(w => (double)w);

  /// <summary>The best average power over any <paramref name="seconds"/> in a row (mean-maximal power); null when the ride is shorter.</summary>
  public static double? BestAverage(IReadOnlyList<int> power1Hz, int seconds) {
    if (seconds <= 0 || power1Hz.Count < seconds) return null;
    long sum = 0, best = 0;
    for (var i = 0; i < power1Hz.Count; i++) {
      sum += power1Hz[i];
      if (i >= seconds) sum -= power1Hz[i - seconds];
      if (i >= seconds - 1 && sum > best) best = sum;
    }
    return (double)best / seconds;
  }
}
