namespace OpenBike.Core.Rides;

public static class TrainingStress {
  /// <summary>TSS of a ride from its 1 Hz power: IF = NP / FTP (RideMetrics.NormalizedPower), TSS = hours × IF² × 100.
  /// Null when FTP ≤ 0 or there are fewer than 30 samples.</summary>
  public static int? Tss(IReadOnlyList<int> power1Hz, int ftpW) {
    if (ftpW <= 0 || RideMetrics.NormalizedPower(power1Hz) is not { } np) return null;
    var f = np / ftpW;
    return (int)Math.Round(power1Hz.Count / 3600.0 * f * f * 100, MidpointRounding.AwayFromZero);
  }
}
