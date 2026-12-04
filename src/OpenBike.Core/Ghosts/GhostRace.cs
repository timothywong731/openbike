namespace OpenBike.Core.Ghosts;

public enum RacePhase { Waiting, Racing, Finished }
public sealed record LapResult(int Lap, double TimeS, double? GhostTimeS, int Rank);
public sealed record RaceResult(double TimeS, double? GhostTimeS, bool NewPb, int Rank, IReadOnlyList<LapResult> Laps);
public sealed record RaceState(RacePhase Phase, int Laps, int Lap, double ElapsedS, double? GapS, double? GhostDistanceM, RaceResult? Result);

/// <summary>Pure race logic: rider vs. a ghost curve over N laps of a looping route. Distances are route progress (a race locks the
/// turns, so it is the ride distance).</summary>
public sealed class GhostRace {
  readonly int _laps; readonly double _lapM; readonly GhostCurve? _ghost; readonly GhostIndex _index;
  readonly List<LapResult> _results = new();
  RacePhase _phase = RacePhase.Waiting;
  double _elapsed, _prevD, _lastLapT;
  RaceResult? _final;

  public string GhostLabel { get; }
  public GhostIndex Index => _index;
  /// <summary>Laps completed so far, with the exact interpolated crossing times.</summary>
  public IReadOnlyList<LapResult> CompletedLaps => _results;

  public GhostRace(int laps, double lapLengthM, GhostCurve? ghost, GhostIndex index, string ghostLabel = "PB") {
    if (laps < 1) throw new ArgumentOutOfRangeException(nameof(laps));
    if (!(lapLengthM > 0)) throw new ArgumentOutOfRangeException(nameof(lapLengthM));
    _laps = laps; _lapM = lapLengthM; _ghost = ghost; _index = index; GhostLabel = ghostLabel;
  }

  public RaceState Tick(double dtS, double distanceM, double cadenceRpm) {
    if (_phase == RacePhase.Waiting) {
      if (cadenceRpm > 0) { _phase = RacePhase.Racing; _prevD = double.IsFinite(distanceM) ? distanceM : 0; }
    } else if (_phase == RacePhase.Racing) {
      double dt = double.IsFinite(dtS) && dtS > 0 ? dtS : 0;
      double d0 = _prevD, d1 = double.IsFinite(distanceM) ? Math.Max(distanceM, d0) : d0;
      double t0 = _elapsed;
      _elapsed = t0 + dt; _prevD = d1;
      for (int k = _results.Count + 1; k <= _laps && k * _lapM <= d1; k++) {
        double tc = d1 > d0 ? Math.Max(t0, t0 + (k * _lapM - d0) / (d1 - d0) * dt) : t0;
        RecordLap(k, tc);
      }
      if (_results.Count == _laps) {
        _phase = RacePhase.Finished;
        _elapsed = _lastLapT;
        _final = Finish();
      }
    }
    return Snapshot();
  }

  // 1 cm slack: float error and the FIT's 1 cm distance resolution (TimeAt clamps to the curve's end).
  double? GhostTimeTo(double dM) => _ghost != null && _ghost.LengthM >= dM - 0.01 ? _ghost.TimeAt(dM) : null;

  void RecordLap(int k, double tc) {
    double lapT = tc - _lastLapT;
    double? g = GhostTimeTo(k * _lapM) is { } a && GhostTimeTo((k - 1) * _lapM) is { } b ? a - b : null;
    int rank = _index.Rank(1, lapT) + _results.Count(r => r.TimeS < lapT);
    _results.Add(new LapResult(k, lapT, g, rank));
    _lastLapT = tc;
  }

  RaceResult Finish() {
    double t = _lastLapT;
    var best = _index.Best(_laps);
    return new RaceResult(t, GhostTimeTo(_laps * _lapM), best == null || t < best.TimeS, _index.Rank(_laps, t), _results.ToArray());
  }

  RaceState Snapshot() {
    if (_phase == RacePhase.Waiting) return new RaceState(_phase, _laps, 1, 0, null, 0, null);
    double? gap = _phase == RacePhase.Racing && _ghost != null ? _elapsed - _ghost.TimeAt(_prevD) : null;
    double? gd = _ghost?.DistanceAt(_elapsed);
    int lap = _phase == RacePhase.Finished ? _laps : _results.Count + 1;
    return new RaceState(_phase, _laps, lap, _elapsed, gap, gd, _final);
  }
}
