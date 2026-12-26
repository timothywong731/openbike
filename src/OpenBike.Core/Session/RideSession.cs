using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Physics;
using OpenBike.Core.Riders;
using OpenBike.Core.Rides;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike.Core.Session;

/// <summary>Per-frame ride orchestrator. Does not own the connectors (or their reconnection): Finish/Dispose only unsubscribe.
/// Distance comes from physics; the rider rides the road network on <see cref="Cursor"/>, and laps, the race and the lap ghosts run
/// on route progress.</summary>
public sealed class RideSession : IDisposable {
  static readonly TimeSpan BikeStale = TimeSpan.FromSeconds(3), HrStale = TimeSpan.FromSeconds(5), HrHold = TimeSpan.FromSeconds(10);
  sealed record Stamped<T>(T Value, long Ts);

  readonly IBikeConnector _bike; readonly IHeartRateConnector? _hr;
  readonly RouteTrack? _track; readonly Profile _profile; readonly TimeProvider _time;
  readonly RiderPhysics _physics; readonly TrainerController _trainer; readonly RideRecorder _recorder;
  readonly Action<BikeReading> _onBike; readonly Action<LinkState> _onBikeState;
  readonly Action<HeartRateReading>? _onHr; readonly Action<LinkState>? _onHrState;
  readonly long _startTs;
  Stamped<BikeReading>? _lastBike; Stamped<HeartRateReading>? _lastHr; // immutable swaps, written on connector threads
  int _bikeLink, _hrLink;
  static readonly double ErgRearmS = 5;
  RideSnapshot? _last;
  double _pedalS; bool _rearm = true; // bailout: neutral SIM until 5 s of pedalling after a pause (and at the start)
  double _distance, _progress, _climbed, _lastH; bool _done;
  // The 1 Hz recording grid: from the session start, restarted at the first pedal stroke (see Tick).
  long _gridTs; DateTime _gridUtc; int _gridS; bool _pedalled;
  readonly GhostRace? _race; readonly LapGhosts? _lapGhosts;
  double _rideT; // the lap-ghost clock: wall time, as the race clock and the FIT
  long? _lastTickTs;
  int _raceLapsSeen;
  readonly PhysicsConstants _pc; readonly Func<double>? _draft; double _feltPct;
  readonly BotDirector? _bots;
  readonly string? _roamFrom; // null _track: a roam ride; the roam start's name (null: a route ride)

  /// <param name="draft">The rider's current draft saving (0..0.46), read each tick; null (no computer riders) rides as before drafting.</param>
  /// <param name="bots">Computer riders, started here (before the first frame) on this route, rider and physics; their pack gives the
  /// draft (unless <paramref name="draft"/> is given). Racing them needs <paramref name="race"/> (its clock, laps and locked turns) and
  /// no workout; a ghost race has no other bots. Null rides as before computer riders.</param>
  /// <param name="ranking">The destination ranking, so the junction prompt shows destination cards (display only on a route); null shows none.</param>
  public RideSession(IBikeConnector bike, IHeartRateConnector? hr, RouteTrack track, Profile profile, PhysicsConstants pc, string ridesDir, TimeProvider time, WorkoutPlayer? workout = null,
      GhostRace? race = null, LapGhosts? lapGhosts = null, bool simulated = false, Func<double>? draft = null, BotDirector? bots = null, DestinationRanking? ranking = null)
      : this(bike, hr, track, null, profile, pc, ridesDir, time, workout, race, lapGhosts, simulated, draft, bots, ranking) { }

  /// <summary>Roam: free riding from a destination on the network, with no laps, ghosts, bots, race or workout. Saved as route "roam".</summary>
  public RideSession(IBikeConnector bike, IHeartRateConnector? hr, RoamStart roam, Profile profile, PhysicsConstants pc, string ridesDir, TimeProvider time, bool simulated = false)
      : this(bike, hr, null, roam, profile, pc, ridesDir, time, null, null, null, simulated, null, null, null) { }

  RideSession(IBikeConnector bike, IHeartRateConnector? hr, RouteTrack? track, RoamStart? roam, Profile profile, PhysicsConstants pc, string ridesDir, TimeProvider time,
      WorkoutPlayer? workout, GhostRace? race, LapGhosts? lapGhosts, bool simulated, Func<double>? draft, BotDirector? bots, DestinationRanking? ranking) {
    if (bots is not null && (bots.Mode == BotMode.Race) != (race is not null && workout is null)) // the race counts unless in a workout
      throw new ArgumentException(bots.Mode == BotMode.Race ? "racing the bots takes the session's race, and no workout" : "a ghost race runs without bots", nameof(bots));
    if (track is not null) bots?.Start(track, profile, pc); // before anything is opened: a director already used elsewhere throws here
    Workout = workout; _race = race; _lapGhosts = lapGhosts; _pc = pc; _bots = bots;
    _draft = draft ?? (bots is null ? null : () => bots.Pack.HumanSaving);
    if (track is not null) {
      Cursor = new NetworkCursor(track.Graph, track.Plan, turnsLocked: workout == null && race != null, ranking); // a race locks the turns
      _lastH = track.Sample(0).H;
    } else if (roam is not null) {
      var (edge, dir, s) = RoamStart.Place(roam.Graph, roam.Ranking, roam.From);
      Cursor = new NetworkCursor(roam.Graph, edge, dir, s, roam.Ranking);
      _roamFrom = roam.From.Name; _lastH = Cursor.Position.H;
    } else throw new ArgumentNullException(nameof(roam));
    _bike = bike; _hr = hr; _track = track; _profile = profile; _time = time;
    _physics = RiderPhysics.WithSpeed(profile.WeightKg, pc, 0);
    _trainer = new TrainerController(bike, time) { DifficultyPct = profile.TrainerDifficultyPct };
    _startTs = _gridTs = time.GetTimestamp(); _gridUtc = time.GetUtcNow().UtcDateTime;
    _recorder = new RideRecorder(ridesDir, track?.RouteId ?? "roam", track?.LengthM ?? 0, _gridUtc, simulated, BotModes.Flag(bots?.Mode ?? BotMode.Off));

    _onBike = r => Volatile.Write(ref _lastBike, new(r, time.GetTimestamp()));
    _onBikeState = s => Volatile.Write(ref _bikeLink, (int)s);
    bike.Reading += _onBike; bike.StateChanged += _onBikeState;
    _bikeLink = (int)bike.State; // read after subscribing: closes the startup race

    if (hr != null) {
      _onHr = r => Volatile.Write(ref _lastHr, new(r, time.GetTimestamp()));
      _onHrState = s => Volatile.Write(ref _hrLink, (int)s);
      hr.Reading += _onHr; hr.StateChanged += _onHrState;
      _hrLink = (int)hr.State;
    }
  }

  /// <summary>The rider on the road network: the game shows its junction prompt and passes it the rider's turn choices.</summary>
  public NetworkCursor Cursor { get; }
  public WorkoutPlayer? Workout { get; }
  /// <summary>The ride's files' path without the extension (RideRecorder.Stem): its screenshots are named after it (RideShotFiles).</summary>
  public string FilesStem => _recorder.Stem;
  public bool ErgEnabled { get; set; } = true;
  /// <summary>How much of the draft the trainer feels in SIM, 0..100 (AppSettings.DraftFeelPct).</summary>
  public double DraftFeelPct { get; set; } = 100;
  public void SkipBlock() => Workout?.Skip();
  public void NudgeIntensity(int deltaPct) => Workout?.Nudge(deltaPct);
  public void EndWorkout() => Workout?.End();

  /// <summary>Turns the rider round where they are (the U-turn tile, the Down key): false with turns locked (a race). On the route it
  /// leaves it there, for the recorder too; turning back onto it at that same point rejoins it.</summary>
  public bool UTurn() {
    double p0 = Cursor.RouteProgressM; bool was = Cursor.OnRoute;
    if (_done || !Cursor.UTurn()) return false;
    if (was && !Cursor.OnRoute) _recorder.LeftRoute(_distance);
    else if (!was && Cursor.OnRoute) { _recorder.Rejoined(_distance, _progress); _progress += Cursor.RouteProgressM - p0; } // 0: same point
    return true;
  }

  /// <param name="dtS">Frame time for physics and distance (the caller may cap it so a hitch doesn't teleport the rider). The race and
  /// lap-ghost clocks run on the wall clock instead, as the FIT does, so a lap shown in the ride equals the lap read back from the FIT.</param>
  public RideSnapshot Tick(double dtS) {
    if (_done) return _last ?? throw new InvalidOperationException("session ended before first Tick");
    var now = _time.GetTimestamp();
    var wallDt = _lastTickTs is long prev ? _time.GetElapsedTime(prev, now).TotalSeconds : dtS; // the first tick has no previous one: as before
    _lastTickTs = now;
    if (!double.IsFinite(wallDt) || wallDt < 0) wallDt = 0;
    var bikeLink = (LinkState)Volatile.Read(ref _bikeLink); var hrLink = (LinkState)Volatile.Read(ref _hrLink);
    var b = Volatile.Read(ref _lastBike);
    var live = bikeLink == LinkState.Connected && b != null && _time.GetElapsedTime(b.Ts) <= BikeStale;
    var power = live ? b!.Value.PowerW : 0;
    var cadence = live ? b!.Value.CadenceRpm : 0;
    var h = Volatile.Read(ref _lastHr);
    int? bpm = hrLink == LinkState.Connected && h != null && _time.GetElapsedTime(h.Ts) <= HrStale ? h.Value.Bpm : null;
    int? heldBpm = bpm is null && h != null && _time.GetElapsedTime(h.Ts) <= HrHold ? h.Value.Bpm : null; // HUD only, never recorded

    double? balance = live ? b!.Value.BalanceLeftPct : null;
    // The first pedal stroke (when the race and lap clocks start) records a sample at the line, before this frame's step, and restarts
    // the grid there: the FIT's departure is then the race's start. Grid samples are stamped anchor + k s, so all share one sub-second
    // offset and the FIT's whole-second timestamps keep their differences exact.
    if (!_pedalled && cadence > 0) {
      _pedalled = true; _gridTs = now; _gridUtc = _time.GetUtcNow().UtcDateTime; _gridS = 0;
      Record(_gridUtc, power, cadence, bpm, balance, Pos());
    }

    var wasFinished = Cursor.Finished;
    var grade = Grade();
    var saving = _draft?.Invoke() ?? 0;
    saving = double.IsFinite(saving) ? Math.Clamp(saving, 0, DraftModel.GroupCap) : 0; // a provider can't push the drag area out of range
    _physics.Step(power, grade, dtS, 1 - saving);
    if (dtS > 0 && double.IsFinite(dtS)) Move(_physics.SpeedMps * dtS);

    var pos = Pos();
    if (pos.H > _lastH) _climbed += pos.H - _lastH;
    _lastH = pos.H;

    WorkoutState? ws = null;
    var ergW = (int?)null; var simGrade = grade; var ergBlock = false;
    if (Workout != null) {
      ws = Workout.Tick(bikeLink == LinkState.Connected ? dtS : 0, cadence, power); // clock frozen while Windows says the bike is down
      if (ws.Paused) _rearm = true;
      if (ws.Paused || cadence <= 0) _pedalS = 0;
      else if ((_pedalS += dtS) >= ErgRearmS) _rearm = false;
      if (ws.Kind == SegmentKind.Erg && !ws.Complete && ws.TargetW is int w && ErgEnabled) {
        ergBlock = true;
        if (_rearm) simGrade = 0; else ergW = w;
      }
    }
    // SIM draft feel, smoothed: it eases to nothing in an ERG block and back after. The block's bailout grade is neutral at once, exactly 0.
    if (_draft != null) {
      var felt = ergBlock ? 0 : Math.Clamp(DraftFeelPct, 0, 100) / 100 * DraftModel.FeltGradePct(saving, _physics.SpeedMps, _profile.WeightKg + _pc.BikeMassKg, _pc);
      _trainer.DraftOffsetPct = _feltPct = ergBlock && _rearm ? 0 : DraftModel.SmoothFelt(_feltPct, felt, dtS);
    }
    if (bikeLink == LinkState.Connected) (ergW is int e ? _trainer.UpdateErgAsync(e, default) : _trainer.UpdateSimAsync(simGrade, default)).ContinueWith(
      t => System.Diagnostics.Debug.WriteLine($"Trainer update failed: {t.Exception?.GetBaseException().Message}"),
      TaskContinuationOptions.OnlyOnFaulted);

    var elapsed = _time.GetElapsedTime(_startTs);
    int k = (int)_time.GetElapsedTime(_gridTs, now).TotalSeconds;
    // Include the finish between grid ticks, with a distinct whole-second FIT timestamp.
    if (!wasFinished && (k > _gridS || Cursor.Finished)) {
      _gridS = Math.Max(k, _gridS + 1);
      Record(_gridUtc.AddSeconds(_gridS), power, cadence, bpm, balance, pos);
    }

    // Ghosts: none in a workout; a race shows its single ghost; otherwise the free-ride lap ghosts.
    RaceState? rs = null; IReadOnlyList<GhostView>? ghosts = null; LapEvent? lap = null; double lapElapsed = 0;
    if (Workout == null && _race != null) {
      rs = _race.Tick(wallDt, _progress, cadence);
      ghosts = rs.Phase == RacePhase.Racing && rs.GhostDistanceM is double gd ? [new GhostView(_race.GhostLabel, gd, rs.GapS)] : [];
      lap = RaceLap();
      lapElapsed = rs.Phase == RacePhase.Finished ? 0 : rs.ElapsedS - _race.CompletedLaps.Sum(l => l.TimeS);
    } else if (Workout == null && _lapGhosts != null) {
      _rideT += wallDt;
      (ghosts, lap, lapElapsed) = _lapGhosts.Tick(_rideT, _progress, cadence);
    }

    // The bots after the rider: they see where the rider now is (off the route: no draft, nobody new), and the race's clock.
    IReadOnlyList<BotView>? views = null;
    if (_bots is not null) {
      _bots.Step(dtS, new RiderState(0, _progress, 0, _physics.SpeedMps, Cursor.OnRoute ? 1 : 0), pos.E, pos.N, rs, wallDt);
      views = _bots.Pack.Views;
    }

    string name = "Roam from " + _roamFrom; int lapNo = 1; double lapFraction = 0; RoamState? roam = null;
    if (_track is { } t) {
      var len = t.LengthM;
      int laps = (int)(_progress / len);
      if ((laps + 1) * len <= _progress) laps++; // waiting on a lap line k x L, progress / L can round just below k
      (name, lapNo, lapFraction) = (t.Name, laps + 1, laps * len == _progress ? 0 : _progress % len / len);
      if (!t.Plan.Loop) (lapNo, lapFraction) = (1, Math.Min(1, _progress / len));
    } else roam = new RoamState(_roamFrom!, Cursor.Goal?.Name, Cursor.GoalDistanceM, Cursor.Arrived?.Name);
    return _last = new RideSnapshot(power, power / _profile.WeightKg, bpm, cadence, _physics.SpeedMps * 3.6, _distance, elapsed, _climbed, grade,
      name, lapNo, lapFraction, pos, bikeLink, hrLink, heldBpm, ws, _trainer.LastSentW, ErgEnabled,
      rs, ghosts, lap, lapElapsed, _progress, views, saving, _bots?.Group?.State, _bots?.Race?.Standings, roam)
      { Gear = bikeLink == LinkState.Connected ? _bike.Gear : null };
  }

  /// <summary>Moves the rider <paramref name="ds"/> metres. On the route, progress moves with the ride distance (on the M1 loop it is
  /// the ride distance, to the bit); off it, it waits where the rider left. The recorder gets the exact leave and rejoin points.</summary>
  // ponytail: one leave or rejoin per step. A rejoin then a leave can't share one (leaving takes a pick, which only the nearest junction
  // gets, and crossing the rejoin junction clears it); a leave then a rejoin would need a way back to the junction shorter than one
  // frame's travel (about 2 m at the game's 0.1 s cap). Step junction to junction (Cursor.Prompt.DistanceM) if such roads ever exist.
  void Move(double ds) {
    if (_track is null) { _distance += ds; Cursor.Advance(ds); return; }
    double d0 = _distance, p0 = Cursor.RouteProgressM; bool was = Cursor.OnRoute;
    _distance += ds; Cursor.Advance(ds);
    if (Cursor.Finished) {
      _distance = d0 + Math.Max(0, _track.LengthM - _progress);
      if (!was) _recorder.Rejoined(d0, _progress);
      _progress = _track.LengthM;
      return;
    }
    if (was && Cursor.OnRoute) { _progress += ds; return; }
    double on = Cursor.RouteProgressM - p0; // this step's metres on the route: up to the leave point, or on from the rejoin
    if (was) { _progress = RouteSpan.OnLine(_progress + on, _track.LengthM); _recorder.LeftRoute(d0 + on); }
    else if (Cursor.OnRoute) { _recorder.Rejoined(_distance - on, _progress); _progress += on; }
  }

  // On the route the rider is where the route's track puts their progress (on the M1 loop, as before: start offset and all); off it,
  // where the cursor is, with the grade over the 10 m ahead on the way it will go.
  TrackSample Pos() => Cursor.OnRoute ? _track!.Sample(_progress) : Cursor.Position;
  double Grade() {
    if (Cursor.OnRoute) return _track!.GradeAheadPct(_progress);
    var a = Cursor.AheadProfile(10);
    return (a[1].H - a[0].H) / 10 * 100.0;
  }

  void Record(DateTime utc, int power, double cadence, int? bpm, double? balance, TrackSample pos) =>
    _recorder.Append(new RideSample(utc, power, cadence, bpm, _physics.SpeedMps, _distance, pos.H, pos.Lat, pos.Lon, balance, pos.RoadId, pos.RoadOffsetM, pos.Dir));

  /// <summary>Lap events for laps the race has newly completed, using its exact crossing times.</summary>
  LapEvent? RaceLap() {
    var laps = _race!.CompletedLaps; LapEvent? ev = null;
    while (_raceLapsSeen < laps.Count) {
      int i = _raceLapsSeen++;
      ev = GhostReplays.MakeEvent(i + 1, laps[i].TimeS, _race.Index, laps.Take(i).Select(l => l.TimeS).ToList());
    }
    return ev;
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
    // Don't leave the Atom holding an ERG target. Direct send: the controller's _busy flag could drop it; connectors don't throw.
    if ((LinkState)Volatile.Read(ref _bikeLink) == LinkState.Connected) _ = _bike.SetGradeAsync(0, default);
    _bike.Reading -= _onBike; _bike.StateChanged -= _onBikeState;
    if (_hr != null) { _hr.Reading -= _onHr!; _hr.StateChanged -= _onHrState!; }
    _trainer.Dispose();
  }
}
