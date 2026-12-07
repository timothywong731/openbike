namespace OpenBike.Core.Workouts;

/// <summary>The six power zones, by fraction of FTP.</summary>
public static class PowerZones {
  static readonly string[] Names = ["Recovery", "Endurance", "Tempo", "Threshold", "VO2 Max", "Anaerobic"];

  public static int Of(double f) => f < 0.60 ? 1 : f <= 0.75 ? 2 : f < 0.90 ? 3 : f < 1.05 ? 4 : f < 1.19 ? 5 : 6;
  public static string Name(int zone) => Names[zone - 1];
}

public static class WorkoutStats {
  const double FreeFraction = 0.5;

  /// <summary>Training stress score; null when targets are absolute watts (no FTP to compare against).</summary>
  public static int? Tss(Workout w) => w.Segments.Any(s => s.Unit == TargetUnit.Watts) ? null : (int)Math.Round(Stress(w, 1));

  /// <summary>Effort 1–5 for the workout detail: the training stress (watt targets at the rider's FTP) up to 30, 50, 70, 90, or more.
  /// A ramp test is ridden to exhaustion: 5.</summary>
  public static int Effort(Workout w, int ftpW) {
    if (w.IsRampTest) return 5;
    var t = Stress(w, ftpW);
    return t <= 30 ? 1 : t <= 50 ? 2 : t <= 70 ? 3 : t <= 90 ? 4 : 5;
  }

  static double Stress(Workout w, int ftpW) {
    double F(double v, TargetUnit u) => u == TargetUnit.Watts ? v / Math.Max(1, ftpW) : v;
    double tss = 0;
    foreach (var s in w.Segments) {
      var (a, b) = s.Kind == SegmentKind.Free ? (FreeFraction, FreeFraction) : (F(s.StartTarget, s.Unit), F(s.EndTarget, s.Unit));
      tss += s.DurationS / 3600 * (a * a + a * b + b * b) / 3 * 100;
    }
    return tss;
  }

  /// <summary>Seconds in each of the six zones; free-ride seconds are not counted.</summary>
  public static double[] ZoneSeconds(Workout w, int ftpW) {
    var z = new double[6];
    foreach (var s in w.Segments.Where(s => s.Kind == SegmentKind.Erg)) {
      var n = (int)s.DurationS;
      for (var i = 0; i < n; i++) {
        var f = s.StartTarget + (s.EndTarget - s.StartTarget) * (i + 0.5) / s.DurationS;
        z[PowerZones.Of(s.Unit == TargetUnit.Watts ? f / ftpW : f) - 1]++;
      }
    }
    return z;
  }
}
