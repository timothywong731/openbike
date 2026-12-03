namespace OpenBike.Core.Workouts;

public sealed record WorkoutState(int SegmentIndex, SegmentKind Kind, int? TargetW, double SegmentLeftS, double ElapsedS, double TotalS,
    int? NextTargetW, double? NextDurationS, string? Message, bool Paused, bool Complete, int IntensityPct, int? TargetCadence, RampResult? Ramp,
    IReadOnlyList<SegmentResult> Results);

public sealed record SegmentResult(int Index, int? TargetW, int? AvgPowerW, double RiddenS, int Stars);

// The clock starts at the first pedal stroke; 3 s of zero cadence then pauses it (a ramp test ends instead).
public sealed class WorkoutPlayer {
  const double MessageS = 10, PauseAfterS = 3;
  readonly int _ftpW;
  readonly List<int> _samples = [];
  double _elapsed, _zeroS, _sampleAcc;
  bool _pedalled, _paused, _complete;
  int _intensity = 100;
  RampResult? _ramp;
  readonly List<SegmentResult> _results = [];
  IReadOnlyList<SegmentResult> _snap = [];
  double _ridden, _powerS, _inTargetS;

  public WorkoutPlayer(Workout workout, int ftpW) { Workout = workout; _ftpW = ftpW; }
  public Workout Workout { get; }

  public WorkoutState Tick(double dtS, double cadenceRpm, int powerW) {
    if (!_complete && dtS > 0 && double.IsFinite(dtS)) {
      if (cadenceRpm > 0) { _pedalled = true; _zeroS = 0; }
      else if (_pedalled) _zeroS += dtS;
      var stopped = _zeroS > PauseAfterS;
      var steps = InRampSteps();
      _paused = !_pedalled || !steps && stopped;
      if (_pedalled && !_paused) {
        if (steps) {
          _sampleAcc += dtS;
          for (; _sampleAcc >= 1; _sampleAcc -= 1) _samples.Add(powerW);
        }
        // Split dt at segment boundaries so each result only sees its own time. Every pass either
        // consumes time, closes a segment and moves on, or finishes, so gaps between segments can't hang it.
        for (var rem = dtS; rem > 0 && !_complete;) {
          var i = Index();
          var seg = Workout.Segments[i];
          var left = Math.Max(seg.StartS + seg.DurationS - _elapsed, 0);
          var chunk = Math.Min(rem, left);
          Accumulate(seg, chunk, powerW);
          rem -= chunk;
          if (rem > 0 || chunk >= left) EndSegment(i);
          else _elapsed += chunk;
        }
        if (!_complete && steps && stopped) Finish();
      }
    }
    return State();
  }

  public void Skip() {
    if (_complete) return;
    var i = Index();
    if (InRampSteps()) { Finish(); return; }
    EndSegment(i);
    if (Workout.IsRampTest) { _pedalled = false; _zeroS = 0; } // re-arm "pedal to start" for the steps
  }

  // Closes segment i, then moves the clock to the next segment's start (or finishes after the last).
  void EndSegment(int i) {
    var segs = Workout.Segments;
    Close(i);
    _elapsed = Math.Max(_elapsed, segs[i].StartS + segs[i].DurationS);
    if (i == segs.Count - 1) Finish();
    else if (segs[i + 1].StartS > _elapsed) _elapsed = segs[i + 1].StartS;
  }

  public void Nudge(int deltaPct) {
    if (!Workout.IsRampTest) _intensity = Math.Clamp(_intensity + deltaPct, 50, 150);
  }

  public void End() { if (!_complete) Finish(); }

  // A ramp test's warm-up is a Free segment and behaves like a normal workout; the Erg steps after it never pause.
  bool InRampSteps() => Workout.IsRampTest && Workout.Segments[Index()].Kind == SegmentKind.Erg;

  void Finish() {
    Close(Index());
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

  double TargetD(WorkoutSegment s, double t) {
    var f = s.DurationS > 0 ? t / s.DurationS : 0;
    var v = s.StartTarget + (s.EndTarget - s.StartTarget) * f;
    return s.Unit == TargetUnit.FtpFraction ? v * _ftpW * _intensity / 100.0 : v;
  }

  int? Target(WorkoutSegment s, double t) =>
    s.Kind == SegmentKind.Free ? null : (int)Math.Round(TargetD(s, t), MidpointRounding.AwayFromZero);

  void Accumulate(WorkoutSegment s, double dt, int powerW) {
    _ridden += dt;
    _powerS += dt * powerW;
    if (s.Kind == SegmentKind.Free) return;
    var tgt = TargetD(s, Math.Clamp(_elapsed - s.StartS + dt / 2, 0, s.DurationS));
    if (Math.Abs(powerW - tgt) <= 0.1 * tgt) _inTargetS += dt;
  }

  int _nextToClose;

  // Appends the result for segment i (once) from what was accumulated while it was current.
  void Close(int i) {
    if (i < _nextToClose) return;
    _nextToClose = i + 1;
    var s = Workout.Segments[i];
    var stars = 0;
    if (s.Kind == SegmentKind.Erg && _ridden >= s.DurationS / 2 && _ridden > 0) {
      var share = _inTargetS / _ridden;
      stars = share >= 0.8 ? 2 : share >= 0.5 ? 1 : 0;
    }
    _results.Add(new SegmentResult(i, s.Kind == SegmentKind.Free ? null : Target(s, s.DurationS / 2),
      _ridden > 0 ? (int)Math.Round(_powerS / _ridden, MidpointRounding.AwayFromZero) : null, _ridden, stars));
    _snap = _results.ToArray();
    _ridden = _powerS = _inTargetS = 0;
  }

  WorkoutState State() {
    var segs = Workout.Segments;
    var i = Index();
    var s = segs[i];
    var t = Math.Clamp(_elapsed - s.StartS, 0, s.DurationS);
    var next = i + 1 < segs.Count ? segs[i + 1] : null;
    var msg = s.Messages.Where(m => t >= m.OffsetS && t < m.OffsetS + MessageS).OrderBy(m => m.OffsetS).LastOrDefault()?.Text;
    return new WorkoutState(i, s.Kind, _complete ? null : Target(s, t), s.DurationS - t, _elapsed, Workout.DurationS,
      next is null ? null : Target(next, 0), next?.DurationS, _complete ? null : msg, _paused, _complete, _intensity, s.CadenceRpm, _ramp, _snap);
  }
}
