using OpenBike.Core.Devices;
using OpenBike.Core.Physics;
using OpenBike.Core.Rides;
using OpenBike.Core.World;

namespace OpenBike.Core.Session;

/// <summary>Per-frame ride orchestrator. Does not own the connectors: Finish/Dispose only unsubscribe.</summary>
public sealed class RideSession : IDisposable {
  static readonly TimeSpan BikeStale = TimeSpan.FromSeconds(3), HrStale = TimeSpan.FromSeconds(5);
  sealed record Stamped<T>(T Value, long Ts);

  readonly IBikeConnector _bike; readonly IHeartRateConnector? _hr;
  readonly RouteTrack _track; readonly Profile _profile; readonly TimeProvider _time;
  readonly RiderPhysics _physics; readonly TrainerController _trainer; readonly RideRecorder _recorder;
  readonly ReconnectLoop _bikeLoop; readonly ReconnectLoop? _hrLoop;
  readonly Action<BikeReading> _onBike; readonly Action<LinkState> _onBikeState;
  readonly Action<HeartRateReading>? _onHr; readonly Action<LinkState>? _onHrState;
  readonly long _startTs;
  Stamped<BikeReading>? _lastBike; Stamped<HeartRateReading>? _lastHr; // immutable swaps, written on connector threads
  int _bikeLink, _hrLink;
  double _distance, _climbed, _lastH; int _recordedS; bool _done;

  public RideSession(IBikeConnector bike, IHeartRateConnector? hr, RouteTrack track, Profile profile, PhysicsConstants pc, string ridesDir, TimeProvider time) {
    _bike = bike; _hr = hr; _track = track; _profile = profile; _time = time;
    _physics = RiderPhysics.WithSpeed(profile.WeightKg, pc, 0);
    _trainer = new TrainerController(bike, time) { DifficultyPct = profile.TrainerDifficultyPct };
    _startTs = time.GetTimestamp();
    _recorder = new RideRecorder(ridesDir, track.RouteId, track.LengthM, time.GetUtcNow().UtcDateTime);
    _lastH = track.Sample(0).H;

    _bikeLink = (int)bike.State;
    _bikeLoop = new ReconnectLoop(ct => bike.ConnectAsync(ct), time);
    _onBike = r => Volatile.Write(ref _lastBike, new(r, time.GetTimestamp()));
    _onBikeState = s => { Volatile.Write(ref _bikeLink, (int)s); _bikeLoop.OnStateChanged(s); };
    bike.Reading += _onBike; bike.StateChanged += _onBikeState;

    if (hr != null) {
      _hrLink = (int)hr.State;
      _hrLoop = new ReconnectLoop(ct => hr.ConnectAsync(ct), time);
      _onHr = r => Volatile.Write(ref _lastHr, new(r, time.GetTimestamp()));
      _onHrState = s => { Volatile.Write(ref _hrLink, (int)s); _hrLoop.OnStateChanged(s); };
      hr.Reading += _onHr; hr.StateChanged += _onHrState;
    }
  }

  public RideSnapshot Tick(double dtS) {
    ObjectDisposedException.ThrowIf(_done, this);
    var bikeLink = (LinkState)Volatile.Read(ref _bikeLink); var hrLink = (LinkState)Volatile.Read(ref _hrLink);
    var b = Volatile.Read(ref _lastBike);
    var live = bikeLink == LinkState.Connected && b != null && _time.GetElapsedTime(b.Ts) <= BikeStale;
    var power = live ? b!.Value.PowerW : 0;
    var cadence = live ? b!.Value.CadenceRpm : 0;
    var h = Volatile.Read(ref _lastHr);
    int? bpm = hrLink == LinkState.Connected && h != null && _time.GetElapsedTime(h.Ts) <= HrStale ? h.Value.Bpm : null;

    var grade = _track.GradeAheadPct(_distance);
    _physics.Step(power, grade, dtS);
    if (dtS > 0 && double.IsFinite(dtS)) _distance += _physics.SpeedMps * dtS;

    var pos = _track.Sample(_distance);
    if (pos.H > _lastH) _climbed += pos.H - _lastH;
    _lastH = pos.H;

    _trainer.UpdateSimAsync(grade, default).ContinueWith(
      t => System.Diagnostics.Debug.WriteLine($"UpdateSim failed: {t.Exception?.GetBaseException().Message}"),
      TaskContinuationOptions.OnlyOnFaulted);

    var elapsed = _time.GetElapsedTime(_startTs);
    if ((int)elapsed.TotalSeconds > _recordedS) {
      _recordedS = (int)elapsed.TotalSeconds;
      _recorder.Append(new RideSample(_time.GetUtcNow().UtcDateTime, power, cadence, bpm, _physics.SpeedMps, _distance, pos.H,
        pos.Lat, pos.Lon, live ? b!.Value.BalanceLeftPct : null, pos.RoadId, pos.RoadOffsetM, pos.Dir));
    }

    var len = _track.LengthM;
    return new RideSnapshot(power, power / _profile.WeightKg, bpm, cadence, _physics.SpeedMps * 3.6, _distance, elapsed, _climbed, grade,
      _track.Name, (int)(_distance / len) + 1, _distance % len / len, pos, bikeLink, hrLink);
  }

  public FinishedRide Finish() {
    if (_done) throw new InvalidOperationException("already finished");
    Unsubscribe();
    return _recorder.Finish();
  }

  public void Dispose() { Unsubscribe(); _recorder.Dispose(); }

  void Unsubscribe() {
    if (_done) return;
    _done = true;
    _bike.Reading -= _onBike; _bike.StateChanged -= _onBikeState;
    if (_hr != null) { _hr.Reading -= _onHr!; _hr.StateChanged -= _onHrState!; }
    _bikeLoop.Dispose(); _hrLoop?.Dispose();
  }
}
