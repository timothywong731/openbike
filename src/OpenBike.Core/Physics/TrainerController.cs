using OpenBike.Core.Devices;

namespace OpenBike.Core.Physics;

/// <summary>Turns road gradient into rate-limited SIM-mode grade commands.</summary>
public sealed class TrainerController {
  static readonly long MinIntervalMs = 500;
  readonly IBikeConnector _bike; readonly TimeProvider _time;
  long _lastTs; int _force = 1; // 1 = next call must send (first call, or after a reconnect)

  public TrainerController(IBikeConnector bike, TimeProvider time) {
    _bike = bike; _time = time;
    bike.StateChanged += s => { if (s == LinkState.Connected) Interlocked.Exchange(ref _force, 1); };
  }

  public double DifficultyPct { get; set; } = 50;
  public double? LastSentPct { get; private set; }

  public async Task UpdateSimAsync(double roadGradePct, CancellationToken ct) {
    var l = _bike.Limits;
    var sent = Math.Clamp(Math.Round(roadGradePct * DifficultyPct / 100, 1), l.MinGradePct, l.MaxGradePct);
    var force = Volatile.Read(ref _force) == 1;
    if (!force) {
      var ms = _time.GetElapsedTime(_lastTs).TotalMilliseconds;
      if (Math.Abs(sent - LastSentPct!.Value) < 0.1 - 1e-9 || ms < MinIntervalMs) return;
    }
    Interlocked.Exchange(ref _force, 0);
    _lastTs = _time.GetTimestamp(); LastSentPct = sent;
    if (!await _bike.SetGradeAsync(sent, ct)) Interlocked.Exchange(ref _force, 1); // retry on next call
  }
}
