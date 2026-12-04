using OpenBike.Core.Devices;

namespace OpenBike.Core.Physics;

/// <summary>Turns road gradient into rate-limited SIM grade commands, or a workout target into rate-limited ERG power commands. One send in flight at a time.</summary>
public sealed class TrainerController : IDisposable {
  static readonly long MinIntervalMs = 500;
  readonly IBikeConnector _bike; readonly TimeProvider _time; readonly Action<LinkState> _onState;
  long _lastTs; bool _resend; int _busy; bool _erg; int _force = 1; // 1 = next call must send (first call, or after a reconnect)

  public TrainerController(IBikeConnector bike, TimeProvider time) {
    _bike = bike; _time = time;
    _onState = s => { if (s == LinkState.Connected) Interlocked.Exchange(ref _force, 1); };
    bike.StateChanged += _onState;
  }

  public void Dispose() => _bike.StateChanged -= _onState;

  public double DifficultyPct { get; set; } = 50;
  public double? LastSentPct { get; private set; }

  /// <summary>SIM draft feel: percent grade taken off the sent grade after Difficulty, then clamped and rate-limited like grade. The
  /// caller smooths it (DraftModel.SmoothFelt). ERG never uses it.</summary>
  public double DraftOffsetPct { get; set; }

  /// <summary>Last ERG target the bike accepted; null once the controller is back in SIM mode.</summary>
  public int? LastSentW { get; private set; }

  public async Task UpdateSimAsync(double roadGradePct, CancellationToken ct) {
    if (Interlocked.Exchange(ref _busy, 1) == 1) return; // a send is already in flight
    try { SwitchMode(false); await SendIfDueAsync(roadGradePct, ct); } finally { Volatile.Write(ref _busy, 0); }
  }

  public async Task UpdateErgAsync(int targetW, CancellationToken ct) {
    if (Interlocked.Exchange(ref _busy, 1) == 1) return;
    try { SwitchMode(true); await SendErgIfDueAsync(targetW, ct); } finally { Volatile.Write(ref _busy, 0); }
  }

  void SwitchMode(bool erg) {
    if (_erg == erg) return;
    _erg = erg; Interlocked.Exchange(ref _force, 1);
    if (!erg) LastSentW = null;
  }

  async Task SendErgIfDueAsync(int targetW, CancellationToken ct) {
    var l = _bike.Limits; var step = l.PowerStepW > 0 ? l.PowerStepW : 5;
    var sent = Math.Clamp((int)Math.Round(targetW / (double)step, MidpointRounding.AwayFromZero) * step, l.MinPowerW, l.MaxPowerW);
    if (Volatile.Read(ref _force) == 0) {
      var ms = _time.GetElapsedTime(_lastTs).TotalMilliseconds;
      if (_resend) { if (ms < MinIntervalMs) return; }
      else {
        var d = LastSentW is { } last ? Math.Abs(sent - last) : int.MaxValue;
        if (!(d >= step && ms >= 1000 || d >= 20 && ms >= 250)) return;
      }
    }
    Interlocked.Exchange(ref _force, 0);
    _lastTs = _time.GetTimestamp();
    var ok = false;
    try { ok = await _bike.SetTargetPowerAsync(sent, ct); }
    catch (OperationCanceledException) { _resend = true; throw; }
    catch (Exception) { /* treated as a failed send */ }
    _resend = !ok;
    if (ok) LastSentW = sent;
  }

  async Task SendIfDueAsync(double roadGradePct, CancellationToken ct) {
    var l = _bike.Limits;
    var sent = Math.Clamp(Math.Round(roadGradePct * DifficultyPct / 100 - DraftOffsetPct, 1), l.MinGradePct, l.MaxGradePct);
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
