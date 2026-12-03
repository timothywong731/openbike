namespace OpenBike.Core.Workouts;

public sealed record WorkoutState(int SegmentIndex, SegmentKind Kind, int? TargetW, double SegmentLeftS, double ElapsedS, double TotalS,
    int? NextTargetW, double? NextDurationS, string? Message, bool Paused, bool Complete, int IntensityPct, int? TargetCadence, RampResult? Ramp);

// The clock starts at the first pedal stroke; 3 s of zero cadence then pauses it (a ramp test ends instead).
public sealed class WorkoutPlayer {
  const double MessageS = 10, PauseAfterS = 3;
  readonly int _ftpW;
  readonly List<int> _samples = [];
  double _elapsed, _zeroS, _sampleAcc;
  bool _pedalled, _paused, _complete;
  int _intensity = 100;
  RampResult? _ramp;

  public WorkoutPlayer(Workout workout, int ftpW) { Workout = workout; _ftpW = ftpW; }
  public Workout Workout { get; }

  public WorkoutState Tick(double dtS, double cadenceRpm, int powerW) {
    if (!_complete && dtS > 0 && double.IsFinite(dtS)) {
      if (cadenceRpm > 0) { _pedalled = true; _zeroS = 0; }
      else if (_pedalled) _zeroS += dtS;
      var stopped = _zeroS > PauseAfterS;
      var steps = InRampSteps();
      _paused = !steps && (!_pedalled || stopped);
      if (_pedalled && !_paused) {
        _elapsed += dtS;
        if (steps) {
          _sampleAcc += dtS;
          for (; _sampleAcc >= 1; _sampleAcc -= 1) _samples.Add(powerW);
        }
        if (_elapsed >= Workout.DurationS || (steps && stopped)) Finish();
      }
    }
    return State();
  }

  public void Skip() {
    if (_complete) return;
    var i = Index();
    var s = Workout.Segments[i];
    if (InRampSteps()) { Finish(); return; }
    _elapsed = s.StartS + s.DurationS;
    if (i == Workout.Segments.Count - 1) Finish();
  }

  public void Nudge(int deltaPct) {
    if (!Workout.IsRampTest) _intensity = Math.Clamp(_intensity + deltaPct, 50, 150);
  }

  public void End() { if (!_complete) Finish(); }

  // A ramp test's warm-up is a Free segment and behaves like a normal workout; the Erg steps after it never pause.
  bool InRampSteps() => Workout.IsRampTest && Workout.Segments[Index()].Kind == SegmentKind.Erg;

  void Finish() {
    _complete = true;
    _paused = false;
    if (Workout.IsRampTest) _ramp = RampTest.FromPowerSamples(_samples);
  }

  int Index() {
    var segs = Workout.Segments;
    var i = 0;
    while (i < segs.Count - 1 && segs[i + 1].StartS <= _elapsed) i++;
    return i;
  }

  int? Target(WorkoutSegment s, double t) {
    if (s.Kind == SegmentKind.Free) return null;
    var f = s.DurationS > 0 ? t / s.DurationS : 0;
    var v = s.StartTarget + (s.EndTarget - s.StartTarget) * f;
    if (s.Unit == TargetUnit.FtpFraction) v *= _ftpW * _intensity / 100.0;
    return (int)Math.Round(v, MidpointRounding.AwayFromZero);
  }

  WorkoutState State() {
    var segs = Workout.Segments;
    var i = Index();
    var s = segs[i];
    var t = Math.Clamp(_elapsed - s.StartS, 0, s.DurationS);
    var next = i + 1 < segs.Count ? segs[i + 1] : null;
    var msg = s.Messages.Where(m => t >= m.OffsetS && t < m.OffsetS + MessageS).OrderBy(m => m.OffsetS).LastOrDefault()?.Text;
    return new WorkoutState(i, s.Kind, _complete ? null : Target(s, t), s.DurationS - t, _elapsed, Workout.DurationS,
      next is null ? null : Target(next, 0), next?.DurationS, _complete ? null : msg, _paused, _complete, _intensity, s.CadenceRpm, _ramp);
  }
}
