using OpenBike.Core.Devices;

namespace OpenBike.Core.Physics;

/// <summary>Turns road gradient into rate-limited SIM-mode grade commands.</summary>
public sealed class TrainerController : IDisposable {
  static readonly long MinIntervalMs = 500;
  readonly IBikeConnector _bike; readonly TimeProvider _time; readonly Action<LinkState> _onState;
  long _lastTs; bool _resend; int _busy; int _force = 1; // 1 = next call must send (first call, or after a reconnect)

  public TrainerController(IBikeConnector bike, TimeProvider time) {
    _bike = bike; _time = time;
    _onState = s => { if (s == LinkState.Connected) Interlocked.Exchange(ref _force, 1); };
    bike.StateChanged += _onState;
  }

  public void Dispose() => _bike.StateChanged -= _onState;

  public double DifficultyPct { get; set; } = 50;
  public double? LastSentPct { get; private set; }

  public async Task UpdateSimAsync(double roadGradePct, CancellationToken ct) {
    if (Interlocked.Exchange(ref _busy, 1) == 1) return; // a send is already in flight
    try { await SendIfDueAsync(roadGradePct, ct); } finally { Volatile.Write(ref _busy, 0); }
  }

  async Task SendIfDueAsync(double roadGradePct, CancellationToken ct) {
    var l = _bike.Limits;
    var sent = Math.Clamp(Math.Round(roadGradePct * DifficultyPct / 100, 1), l.MinGradePct, l.MaxGradePct);
    if (!double.IsFinite(sent)) return;
    var force = Volatile.Read(ref _force) == 1;
    if (!force) {
      if (_time.GetElapsedTime(_lastTs).TotalMilliseconds < MinIntervalMs) return;
      if (!_resend && LastSentPct is { } last && Math.Abs(sent - last) < 0.1 - 1e-9) return;
    }
    Interlocked.Exchange(ref _force, 0);
    _lastTs = _time.GetTimestamp();
    var ok = false;
    try { ok = await _bike.SetGradeAsync(sent, ct); }
    catch (OperationCanceledException) { _resend = true; throw; }
    catch (Exception) { /* treated as a failed send */ }
    _resend = !ok; // retry, but only after the interval
    if (ok) LastSentPct = sent;
  }
}
