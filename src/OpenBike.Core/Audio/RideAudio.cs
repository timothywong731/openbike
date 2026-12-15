using OpenBike.Core.Camera;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;

namespace OpenBike.Core.Audio;

/// <summary>Linear levels 0..1 for the bike's 2D loops; WindPitch is 0.9..1.1.</summary>
public readonly record struct BikeLoopLevels(double Wind, double WindPitch, double Chain, double Freewheel);

public static class BikeLoops {
  public const double WindFromKmh = 8, WindFullKmh = 50, FreewheelFromKmh = 6;

  /// <summary>Wind rises linearly from silent at 8 km/h to full at 50 km/h (pitch 0.9 to 1.1); the chain plays while the pedals turn; the
  /// freewheel ticks when coasting above 6 km/h. All silent while paused (the ride menu is open) or on a bad reading.</summary>
  public static BikeLoopLevels For(double speedKmh, double cadenceRpm, bool paused) {
    if (paused || !double.IsFinite(speedKmh) || !double.IsFinite(cadenceRpm)) return new(0, 0.9, 0, 0);
    var t = Math.Clamp((speedKmh - WindFromKmh) / (WindFullKmh - WindFromKmh), 0, 1);
    return new(t, 0.9 + 0.2 * t, cadenceRpm > 0 ? 1 : 0, cadenceRpm <= 0 && speedKmh > FreewheelFromKmh ? 1 : 0);
  }

  public const double RollFromKmh = 3, RollFullKmh = 40;
  /// <summary>The tyres on the road (RoadSurfaces.LoopId): silent at 3 km/h rising to full at 40 km/h, pitch 0.85 to 1.15 so a sett's
  /// rattle and the gravel's crunch quicken with speed. Silent while paused (the ride menu) or on a bad reading.</summary>
  public static (double Level, double Pitch) Roll(double speedKmh, bool paused) {
    if (paused || !double.IsFinite(speedKmh)) return (0, 0.85);
    var t = Math.Clamp((speedKmh - RollFromKmh) / (RollFullKmh - RollFromKmh), 0, 1);
    return (t, 0.85 + 0.3 * t);
  }

  /// <summary>The drivetrain and tyres in first person: the camera is the rider's head, a metre above the chain, not 5 m behind.</summary>
  public static double NearDb(CameraView view) => view == CameraView.FirstPerson ? 4 : 0;

  public const double CreakGradePct = 2.5;
  /// <summary>The frame creaks under load: pedalling up 2.5 % or more (London is flat; Constitution Hill and The Broad Walk qualify).</summary>
  public static bool Creaks(double gradePct, double cadenceRpm, bool paused) => !paused && cadenceRpm > 0 && gradePct >= CreakGradePct;

  public const double DraftWindDropDb = -8, DraftWindFullSaving = 0.4;
  /// <summary>The wind loop's drop in a draft (dB): linear from 0 at no saving to −8 dB at a 40 % saving, and no further.</summary>
  public static double DraftWindDb(double saving) => double.IsFinite(saving) ? DraftWindDropDb * Math.Clamp(saving / DraftWindFullSaving, 0, 1) : 0;
}

/// <summary>Linear levels 0..1 for the weather beds (rain_loop, wind_strong_loop, snow_hush_loop), and the speed wind's lift in dB.</summary>
public readonly record struct WeatherLoopLevels(double Rain, double Gusts, double Snow, double WindBoostDb);

public static class WeatherLoops {
  public const double GustsFromWind = 1.5, GustsFullWind = 3.5, WindBoostMaxDb = 4;

  /// <summary>From the Weather setting's LightRig.Rain, Snow and Wind: rain at 70 % standing still rising to full with the speed wind
  /// (8-50 km/h: more of it hits you); gusts from Wind 1.5 (calm 1, Rain 1.8) to full at Windy's 3.5, which also lifts the speed wind
  /// loop up to 4 dB; snow's hush as it falls. The menu doesn't silence them: the Ambience bus ducks, as for the world's ambience.</summary>
  public static WeatherLoopLevels For(double rain, double snow, double wind, double speedKmh) {
    static double C(double x) => double.IsFinite(x) ? Math.Clamp(x, 0, 1) : 0;
    var v = C((speedKmh - BikeLoops.WindFromKmh) / (BikeLoops.WindFullKmh - BikeLoops.WindFromKmh));
    var g = C((wind - GustsFromWind) / (GustsFullWind - GustsFromWind));
    return new(C(rain) * (0.7 + 0.3 * v), g, C(snow), WindBoostMaxDb * g);
  }
}

/// <param name="Auto">Plays on its own when due; otherwise only on an event (TryFire, e.g. a car passing).</param>
public sealed record OneShotRule(string Id, double MinGapS, double JitterS, float VolumeDb, bool Auto = true);

/// <summary>Cooldowns for ambient one-shots over long rides: each id waits MinGapS plus a random 0..JitterS between plays, and automatic ones
/// are never closer together than SpacingS, so nothing repeats on a beat or piles up. Time is ride seconds; the RNG is injected for tests.</summary>
public sealed class OneShotScheduler {
  public const double SpacingS = 10;

  /// <summary>A ride's ambient one-shots: at least 45 s plus jitter apart; the horn at most once every 3 min, at -8 dB. The far church
  /// bells and the far clock tower are 2D, about -32 LUFS as heard (their files are mastered to -16, tools/sfx/master.py); the pass-bys are
  /// events (Traffic: PassBy.Sound for the car), the bus and cab a little over a car.</summary>
  public static readonly OneShotRule[] Ambient = [
    new("car_horn", 180, 180, -8), new("dog_bark", 60, 90, -8), new("ducks", 45, 75, -4), new("church_bells_far", 300, 300, -16),
    new("clock_chime_far", 420, 420, -16), new("bus_brakes", 120, 150, 0), new("pigeons", 60, 90, -4),
    new("car_pass", 45, 30, -4, Auto: false), new("bus_pass", 90, 60, 3, Auto: false), new("cab_pass", 45, 30, 1, Auto: false)];

  readonly Random _rng;
  readonly List<OneShotRule> _rules = [];
  readonly List<double> _next = []; // per rule: the earliest ride time it may play again
  double _lastAuto = double.NegativeInfinity;

  /// <param name="nowS">Ride time at the start: automatic ones first play after their gap; event ones may play at once.</param>
  public OneShotScheduler(IEnumerable<OneShotRule> rules, Random rng, double nowS = 0) {
    _rng = rng;
    foreach (var r in rules) { _rules.Add(r); _next.Add(r.Auto ? nowS + Gap(r) : nowS); }
  }

  double Gap(OneShotRule r) => r.MinGapS + _rng.NextDouble() * r.JitterS;

  /// <summary>The automatic one-shot to play now (at most one per call), or null. A due one that <paramref name="eligible"/> refuses (no lake
  /// near for the ducks) waits until it's accepted.</summary>
  public OneShotRule? Next(double nowS, Func<string, bool>? eligible = null) {
    if (nowS - _lastAuto < SpacingS) return null;
    for (var i = 0; i < _rules.Count; i++) {
      var r = _rules[i];
      if (!r.Auto || _next[i] > nowS || eligible?.Invoke(r.Id) == false) continue;
      _next[i] = nowS + Gap(r); _lastAuto = nowS;
      return r;
    }
    return null;
  }

  /// <summary>An event one-shot (a car passing): its rule when its cooldown has passed (and restarts it), null when held back or unknown.</summary>
  public OneShotRule? TryFire(string id, double nowS) {
    var i = _rules.FindIndex(r => r.Id == id);
    if (i < 0 || _next[i] > nowS) return null;
    _next[i] = nowS + Gap(_rules[i]);
    return _rules[i];
  }
}

/// <summary>Gameplay stings from the ride's snapshots (one Tick per frame; ids for AudioDirector.PlaySting):
/// a lap plays lap / pb_fanfare / medal and the crowd cheers at the line; a race plays go on the first pedal stroke (no countdown exists) and
/// finish_win or finish_lose (the finish wins over its last lap); a workout beeps the last 3 s of each block that isn't free ride and lasts
/// over 3 s, then interval_tone at the change, and workout_complete or ramp_result at the end.</summary>
public sealed class RideStings(Workout? workout) {
  int _seg = -1; double _left; bool _cue, _done; RacePhase? _phase;

  /// <summary>Every sting Tick can play (the game loads them at the ride start, so none loads from disk mid-ride).</summary>
  public static readonly IReadOnlyList<string> Ids =
    ["lap", "pb_fanfare", "medal", "crowd_cheer", "go", "finish_win", "finish_lose", "interval_tone", "countdown_beep", "workout_complete", "ramp_result"];

  /// <summary>pb_fanfare for a new best lap, medal for 2nd or 3rd; lap otherwise, and for the very first lap on the route (nothing to beat).</summary>
  public static string ForLap(LapEvent e) => e.DeltaVsPbS is null ? "lap" : e.Rank switch { 1 => "pb_fanfare", 2 or 3 => "medal", _ => "lap" };

  /// <summary>A time trial with no ghost is a win when it set the PB.</summary>
  static bool Won(RaceResult r) => r.GhostTimeS is { } g ? g >= r.TimeS : r.NewPb;

  public IReadOnlyList<string> Tick(RideSnapshot s) {
    List<string>? o = null;
    void Add(string id) => (o ??= []).Add(id);
    if (s.Workout is { } w && workout is not null) {
      if (w.Complete) { if (!_done) Add(w.Ramp is null ? "workout_complete" : "ramp_result"); }
      else if (w.SegmentIndex != _seg) { if (_seg >= 0 && _cue) Add("interval_tone"); }
      else if (_cue && w.SegmentLeftS <= 3 && Math.Ceiling(w.SegmentLeftS) < _left) Add("countdown_beep"); // crossed 3, 2 or 1 s left this frame
      _done = w.Complete;
      if (!w.Complete && w.SegmentIndex < workout.Segments.Count) {
        var seg = workout.Segments[w.SegmentIndex];
        (_seg, _left, _cue) = (w.SegmentIndex, w.SegmentLeftS, seg.Kind != SegmentKind.Free && seg.DurationS > 3);
      }
    }
    var finished = false;
    if (s.Race is { } r && r.Phase != _phase) {
      if (r.Phase == RacePhase.Racing && _phase == RacePhase.Waiting) Add("go");
      if (r.Phase == RacePhase.Finished && r.Result is { } res) { Add(Won(res) ? "finish_win" : "finish_lose"); Add("crowd_cheer"); finished = true; }
      _phase = r.Phase;
    }
    if (s.LapCompleted is { } e && !finished) { Add(ForLap(e)); Add("crowd_cheer"); }
    return o ?? (IReadOnlyList<string>)[];
  }
}
