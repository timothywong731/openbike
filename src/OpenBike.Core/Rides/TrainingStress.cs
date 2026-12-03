namespace OpenBike.Core.Rides;

public static class TrainingStress {
  /// <summary>TSS of a ride from its 1 Hz power: NP = 4th root of the mean of (30-s rolling mean)^4, IF = NP / FTP,
  /// TSS = hours × IF² × 100. Null when FTP ≤ 0 or there are fewer than 30 samples.</summary>
  public static int? Tss(IReadOnlyList<int> power1Hz, int ftpW) {
    if (ftpW <= 0 || power1Hz.Count < 30) return null;
    double sum = 0, sum4 = 0;
    for (var i = 0; i < power1Hz.Count; i++) {
      sum += power1Hz[i];
      if (i >= 30) sum -= power1Hz[i - 30];
      if (i >= 29) sum4 += Math.Pow(sum / 30, 4);
    }
    var f = Math.Pow(sum4 / (power1Hz.Count - 29), 0.25) / ftpW;
    return (int)Math.Round(power1Hz.Count / 3600.0 * f * f * 100, MidpointRounding.AwayFromZero);
  }
}
