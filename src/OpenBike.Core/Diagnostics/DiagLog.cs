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

  /// <summary>
  /// Logs a gap when events arrive more than <c>thresholdS</c> apart, and the first event after <see cref="Reset"/> with how long it took
  /// since the OS reported the link up (the timestamp passed to Reset by an attach that actually runs) and since the first drop
  /// (<see cref="Dropped"/>: "reattach total").
  /// </summary>
  public sealed class GapWatch(string tag, double thresholdS = 3) {
    long _last, _drop, _up; // 0 = none since reset / since the last first-notification
    /// <param name="osConnectedTs">Stopwatch timestamp of the OS Connected event that led to this attach; 0 = none (no "after OS Connected" figure).</param>
    public void Reset(long osConnectedTs = 0) { Interlocked.Exchange(ref _up, osConnectedTs); Interlocked.Exchange(ref _last, 0); }
    public void Dropped() => Interlocked.CompareExchange(ref _drop, Stopwatch.GetTimestamp(), 0); // keeps the first drop of a flapping link
    public void Tick() {
      var now = Stopwatch.GetTimestamp(); var prev = Interlocked.Exchange(ref _last, now);
      if (prev == 0) {
        var up = Interlocked.Exchange(ref _up, 0); var drop = Interlocked.Exchange(ref _drop, 0);
        Write($"{tag} first notification after (re)attach"
          + (up != 0 ? $" ({Stopwatch.GetElapsedTime(up, now).TotalMilliseconds:F0}ms after OS Connected)" : "")
          + (drop != 0 ? $"; reattach total {Stopwatch.GetElapsedTime(drop, now).TotalMilliseconds:F0}ms (drop -> first notification)" : ""));
      }
      else if (Stopwatch.GetElapsedTime(prev, now).TotalSeconds > thresholdS) Write($"{tag} notification gap {Stopwatch.GetElapsedTime(prev, now).TotalSeconds:F1}s");
    }
  }
}
