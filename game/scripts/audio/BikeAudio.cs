using Godot;
using OpenBike.Core.Audio;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>The rider's own sound, ticked once per ride frame: 2D wind, chain and freewheel loops on the Ambience bus following speed and
/// cadence (BikeLoops; silent while the ride menu is open; the wind quieter in a draft, BikeLoops.DraftWindDb), and the gameplay stings (RideStings) on the Effects bus, except the crowd cheer,
/// which plays at the start/finish gantry (AmbientField.PlayAt).
/// Dev: --audio-log prints one line a second of ride time: loop levels, the ambient field's playing emitters, stings and one-shots fired.</summary>
public partial class BikeAudio : Node {
  const float WindDb = -8, ChainDb = -18, FreewheelDb = -14, FadePerS = 3; // under everything: riders complain about loud road noise
  readonly RideStings _stings; readonly AmbientField? _ambient;
  readonly bool _log = OS.GetCmdlineUserArgs().Contains("--audio-log");
  readonly List<string> _fired = [];
  AudioStreamPlayer? _wind, _chain, _free;
  float _w, _c, _f, _draftDb; double _t, _logAt = 1;
  const float DraftDbPerS = 8; // the draft's wind drop eases in and out (the whole 8 dB in a second)

  /// <summary>The crowd_cheer sting fired (a lap or the finish, crossing the line at the gantry): the crowd there cheers along.</summary>
  public event Action? Cheered;

  public BikeAudio(Workout? workout, AmbientField? ambient) { Name = "BikeAudio"; _stings = new RideStings(workout); _ambient = ambient; }

  public override void _Ready() {
    _wind = Loop("wind_loop"); _chain = Loop("chain_loop"); _free = Loop("freewheel_loop");
    foreach (var id in RideStings.Ids) AudioDirector.I?.LoadSfx(id); // a sound loads from disk when first played (tens of ms): now, not on the lap line
  }

  AudioStreamPlayer? Loop(string id) {
    if (AudioDirector.I?.LoadSfx(id) is not { } s) return null; // missing: silent
    var p = new AudioStreamPlayer { Stream = s, Bus = "Ambience", VolumeDb = -80 };
    AddChild(p); p.Play(); p.StreamPaused = true;
    return p;
  }

  public void Tick(RideSnapshot s, double dt) {
    var paused = AudioDirector.I?.RidePaused ?? false;
    var lv = BikeLoops.For(s.SpeedKmh, s.CadenceRpm, paused);
    _draftDb = Mathf.MoveToward(_draftDb, (float)BikeLoops.DraftWindDb(s.DraftSaving), DraftDbPerS * (float)dt);
    _w = Fade(_wind, _w, lv.Wind, WindDb + _draftDb, dt); _c = Fade(_chain, _c, lv.Chain, ChainDb, dt); _f = Fade(_free, _f, lv.Freewheel, FreewheelDb, dt);
    if (_wind is not null) _wind.PitchScale = (float)lv.WindPitch;
    foreach (var id in _stings.Tick(s)) {
      if (id == "crowd_cheer" && _ambient?.StartLine is { } at) _ambient.PlayAt(id, at, -6); // laps and finishes are at the gantry: the crowd is there
      else AudioDirector.I?.PlaySting(id, id == "crowd_cheer" ? -6 : 0);
      if (id == "crowd_cheer") Cheered?.Invoke();
      if (_log) _fired.Add(id);
    }
    if (!_log || (_t += dt) < _logAt) return;
    _logAt += 1;
    GD.Print($"[audio-log] t={_t:0}s {s.SpeedKmh:0.0} km/h {s.CadenceRpm:0} rpm menu={paused} | wind {Db(_w, WindDb + _draftDb)} x{lv.WindPitch:0.00} (draft {_draftDb:0.0} dB), chain {Db(_c, ChainDb)}, freewheel {Db(_f, FreewheelDb)}"
      + $" | {_ambient?.Describe()} | stings: {string.Join(", ", _fired)} | {AudioDirector.I?.BusLevels()}");
    _fired.Clear();
  }

  static string Db(float lin, float baseDb) => lin > 0.001f ? $"{lin:0.00} ({baseDb + Mathf.LinearToDb(lin):0.0} dB)" : "off";

  static float Fade(AudioStreamPlayer? p, float cur, double target, float db, double dt) {
    cur = Mathf.MoveToward(cur, (float)target, FadePerS * (float)dt); // ~0.3 s fades: no click when the pedals stop
    if (p is null) return cur;
    p.StreamPaused = cur <= 0.001f;
    p.VolumeDb = db + Mathf.LinearToDb(Math.Max(cur, 0.001f));
    return cur;
  }
}
