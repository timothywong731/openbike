using System.Text.Json;

namespace OpenBike.Core.Rides;

/// <summary>A saved ride's per-second power, cadence and heart rate (one entry per second from the first record).</summary>
public sealed record RideSeries(int[] PowerW, int[] CadenceRpm, int?[] HeartRate) {
  /// <summary>Longest run of missing seconds filled in. ponytail: a guard against a corrupt timestamp, not a real ride pause.</summary>
  public const int MaxGapS = 3600;

  /// <summary>One entry per second: a repeated or earlier second is dropped, missing seconds count as zero power and cadence and no heart
  /// rate (so a best effort never spans a dropout).</summary>
  public static RideSeries FromRecords(IReadOnlyList<FitRecord> records) {
    List<int> p = [], c = []; List<int?> h = [];
    uint? last = null;
    foreach (var r in records) {
      if (last is { } l) {
        if (r.TimestampS <= l) continue;
        for (var gap = (int)Math.Min(r.TimestampS - l - 1, MaxGapS); gap > 0; gap--) { p.Add(0); c.Add(0); h.Add(null); }
      }
      last = r.TimestampS;
      p.Add(r.PowerW ?? 0); c.Add(r.CadenceRpm ?? 0); h.Add(r.HeartRate);
    }
    return new([.. p], [.. c], [.. h]);
  }

  public static RideSeries FromFit(Stream fit) => FromRecords(FitRecordReader.ReadRecords(fit));
}

/// <summary>Mean-maximal power: the best average power held for each of <see cref="Durations"/> seconds.</summary>
/// <param name="Watts">Per duration; null where the ride (or every ride) is shorter.</param>
public sealed record PowerCurve(IReadOnlyList<int> DurationsS, IReadOnlyList<double?> Watts) {
  /// <summary>1 s to 1 h, about evenly spaced on a log axis. ponytail: stops at 1 h; add 90 min / 2 h if longer rides become common.</summary>
  public static readonly int[] Durations = [1, 2, 3, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 300, 420, 600, 900, 1200, 1800, 2700, 3600];
  /// <summary>The report's headline numbers: 5 s, 1 min, 5 min and 20 min.</summary>
  public static readonly int[] Headline = [5, 60, 300, 1200];

  public double? At(int seconds) {
    for (var i = 0; i < DurationsS.Count; i++) if (DurationsS[i] == seconds) return Watts[i];
    return null;
  }

  public static PowerCurve Of(IReadOnlyList<int> power1Hz) => new(Durations, Durations.Select(d => RideMetrics.BestAverage(power1Hz, d)).ToArray());

  /// <summary>Each duration's best over the curves (all built on <see cref="Durations"/>).</summary>
  public static PowerCurve Best(IEnumerable<PowerCurve> curves) {
    var best = new double?[Durations.Length];
    foreach (var c in curves)
      for (var i = 0; i < best.Length; i++)
        if (c.Watts[i] is { } w && (best[i] is not { } b || w > b)) best[i] = w;
    return new(Durations, best);
  }

  static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

  /// <summary>The all-time best over the saved rides in <paramref name="ridesDir"/> (a FIT with its sidecar) of the same mode: as with ghosts,
  /// a simulated ride never counts as a real best, nor a real one against the simulator. A ride that can't be read is reported and skipped.
  /// ponytail: reads every FIT (~10 ms each); cache each ride's curve in its sidecar if the rides folder grows into the hundreds.</summary>
  public static PowerCurve Load(string ridesDir, bool simulated, Action<string, Exception>? onError = null) {
    var curves = new List<PowerCurve>();
    if (!Directory.Exists(ridesDir)) return Best(curves);
    foreach (var fit in Directory.EnumerateFiles(ridesDir, "*.fit")) {
      var side = Path.ChangeExtension(fit, ".json");
      if (!File.Exists(side)) continue; // a partial ride still being recorded, or not one of ours
      try {
        if (JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(side), Json) is not { } s || s.Simulated != simulated) continue;
        using var fs = File.OpenRead(fit);
        curves.Add(Of(RideSeries.FromFit(fs).PowerW));
      } catch (Exception e) { onError?.Invoke(fit, e); }
    }
    return Best(curves);
  }
}
