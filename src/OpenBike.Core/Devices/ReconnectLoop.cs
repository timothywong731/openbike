namespace OpenBike.Core.Devices;

/// <summary>Retries connect with backoff while the link is down; the last backoff value repeats.</summary>
public sealed class ReconnectLoop(Func<CancellationToken, Task> connect, TimeProvider time) : IDisposable {
  public static readonly TimeSpan[] Backoff = new[] { 1, 2, 4, 8, 15 }.Select(s => TimeSpan.FromSeconds(s)).ToArray();

  readonly object _gate = new();
  readonly CancellationTokenSource _cts = new();
  ITimer? _timer;
  bool _active;
  int _index;

  public void OnStateChanged(LinkState s) {
    lock (_gate) {
      if (s == LinkState.Connected) { _active = false; _index = 0; _timer?.Dispose(); _timer = null; }
      else if (s == LinkState.Disconnected && !_active && !_cts.IsCancellationRequested) { _active = true; Schedule(); }
    }
  }

  void Schedule() { // call under _gate
    var delay = Backoff[Math.Min(_index++, Backoff.Length - 1)];
    _timer?.Dispose();
    _timer = time.CreateTimer(_ => _ = Attempt(), null, delay, Timeout.InfiniteTimeSpan);
  }

  async Task Attempt() {
    lock (_gate) if (!_active) return;
    try { await connect(_cts.Token).ConfigureAwait(false); }
    catch (Exception e) when (e is not OperationCanceledException) { System.Diagnostics.Debug.WriteLine($"reconnect failed: {e.Message}"); }
    catch (OperationCanceledException) { }
    lock (_gate) if (_active && !_cts.IsCancellationRequested) Schedule(); // still down: try again
  }

  public void Dispose() { lock (_gate) { _active = false; _timer?.Dispose(); } _cts.Cancel(); _cts.Dispose(); }
}
