using System.Collections.Concurrent;

namespace OpenBike.Core.Diagnostics;

/// <summary>Log lines written in order on a pool thread, so the thread that posts one never waits for the write. Godot's print writes
/// stdout and its log file before it returns, and that write can hold the main thread for 10 ms, or for 300 to 700 ms when the disk is
/// busy: a chunk's report line, printed as one of its main-thread steps, was the "slow Levels mesh" seen on richmond, ealing-broadway and
/// canary-wharf in 1.4.</summary>
public sealed class LogQueue(Action<string> sink) {
  readonly ConcurrentQueue<string> _lines = new();
  int _pending; // posted, not yet written: the Post that lifts it from 0 starts the one writer, which runs until it falls back to 0

  /// <summary>Queues a line and returns at once.</summary>
  public void Post(string line) {
    _lines.Enqueue(line);
    if (Interlocked.Increment(ref _pending) == 1) Task.Run(Drain);
  }

  void Drain() {
    do {
      if (_lines.TryDequeue(out var line))
        try { sink(line); } catch { } // a log line never takes its writer down
    } while (Interlocked.Decrement(ref _pending) > 0);
  }

  /// <summary>Waits until every line posted so far is written (before the engine goes, so none is written after); false on a timeout.</summary>
  public bool Flush(int timeoutMs = 3000) => SpinWait.SpinUntil(() => Volatile.Read(ref _pending) == 0, timeoutMs);
}
