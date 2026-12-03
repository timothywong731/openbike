using System.Diagnostics;

namespace OpenBike.Core.Diagnostics;

/// <summary>Tiny thread-safe diagnostics log: the app sets <see cref="Sink"/>; Write never throws.</summary>
public static class DiagLog {
  static readonly long T0 = Stopwatch.GetTimestamp();
  static readonly object Gate = new();
  public static Action<string>? Sink { get; set; }

  public static void Write(string msg) {
    try {
      var sink = Sink; if (sink is null) return;
      var ms = (long)Stopwatch.GetElapsedTime(T0).TotalMilliseconds;
      lock (Gate) sink($"{DateTime.UtcNow:yyyy-MM-ddTHH:mm:ss.fffZ} +{ms}ms {msg}");
    } catch { }
  }

  /// <summary>Logs a gap when events arrive more than <c>thresholdS</c> apart, and the first event after <see cref="Reset"/>.</summary>
  public sealed class GapWatch(string tag, double thresholdS = 3) {
    long _last; // 0 = none since reset
    public void Reset() => Interlocked.Exchange(ref _last, 0);
    public void Tick() {
      var now = Stopwatch.GetTimestamp(); var prev = Interlocked.Exchange(ref _last, now);
      if (prev == 0) Write($"{tag} first notification after (re)attach");
      else if (Stopwatch.GetElapsedTime(prev, now).TotalSeconds > thresholdS) Write($"{tag} notification gap {Stopwatch.GetElapsedTime(prev, now).TotalSeconds:F1}s");
    }
  }
}
