using Godot;
using OpenBike.Core.Audio;
using OpenBike.Core.Camera;
using OpenBike.Core.Session;
using OpenBike.Core.World;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>The rider's own sound, ticked once per ride frame: 2D wind, chain and freewheel loops on the Ambience bus following speed and
/// cadence (BikeLoops; silent while the ride menu is open; the wind quieter in a draft, BikeLoops.DraftWindDb), the tyres' rolling loop for
/// the road under them (Surface: RideScene sets it from the road's name, RoadSurfaces; one loop per surface, crossfading when it changes),
/// the frame's creak pedalling uphill, and the gameplay stings (RideStings) on the Effects bus, except the crowd cheer, which plays at the
/// start/finish gantry (AmbientField.PlayAt). In first person the drivetrain and tyres are 4 dB nearer (BikeLoops.NearDb).
/// Dev: --audio-log prints one line a second of ride time: loop levels, the ambient field's playing emitters, stings and one-shots fired.
/// --audio-surface &lt;asphalt|red|setts|gravel&gt; forces the rolling surface (to hear a loop the routes don't have yet).
/// Weather (LightRig.Of the settings, WeatherLoops): rain, gusts and snow's hush as 2D beds on the Ambience bus, and Windy lifts the speed wind.</summary>
public partial class BikeAudio : Node {
  // Effective levels (file loudness + these; the new files are mastered to about -16 LUFS, tools/sfx/master.py): wind about -26 LUFS at
  // 50 km/h, tyres -32 at 40 km/h, chain -38, freewheel -36, a creak -31. All under the wind: riders complain about loud road noise.
  const float WindDb = -8, ChainDb = -6, FreewheelDb = -14, RollDb = -16, CreakDb = -14, FadePerS = 3;
  // The weather beds (also -16 LUFS files): rain about -41 LUFS standing and -38 at 50 km/h, under the chain (-38) and the tyres (-36 at
  // 25 km/h), some 20 dB under the music (-14 LUFS files); Windy's gusts -32 (heard standing, under the speed wind's -22 at 50 km/h on
  // Windy); the snow's hush -40.
  const float RainDb = -22, GustsDb = -16, SnowDb = -24;
  readonly RideStings _stings; readonly AmbientField? _ambient;
  readonly bool _log = OS.GetCmdlineUserArgs().Contains("--audio-log");
  readonly RoadSurface? _forced = RoadSurfaces.FromTag(App.Arg(OS.GetCmdlineUserArgs(), "--audio-surface"));
  readonly List<string> _fired = [];
  readonly OneShotScheduler _creak = new([new("bike_creak", 8, 14, CreakDb)], new Random());
  readonly AudioStreamPlayer?[] _roll = new AudioStreamPlayer?[4]; readonly float[] _r = new float[4]; // per RoadSurface
  AudioStreamPlayer? _wind, _chain, _free, _rain, _gusts, _snow;
  readonly LightRig _rig = App.I is { } app ? LightRig.Of(app.Settings) : LightRig.For(null);
  float _w, _c, _f, _rn, _g, _sn, _draftDb; double _t, _clock, _logAt = 1;
  const float DraftDbPerS = 8; // the draft's wind drop eases in and out (the whole 8 dB in a second)

  /// <summary>The road under the tyres (RideScene, every frame).</summary>
  public RoadSurface Surface { get; set; }

  /// <summary>The crowd_cheer sting fired (a lap or the finish, crossing the line at the gantry): the crowd there cheers along.</summary>
  public event Action? Cheered;

  public BikeAudio(Workout? workout, AmbientField? ambient) { Name = "BikeAudio"; _stings = new RideStings(workout); _ambient = ambient; }

  public override void _Ready() {
    _wind = Loop("wind_loop"); _chain = Loop("chain_loop"); _free = Loop("freewheel_loop");
    foreach (var s in Enum.GetValues<RoadSurface>()) _roll[(int)s] = Loop(RoadSurfaces.LoopId(s));
    var wx = WeatherLoops.For(_rig.Rain, _rig.Snow, _rig.Wind, 0); // only the weather's own beds load: Clear loads none
    if (wx.Rain > 0) _rain = Loop("rain_loop");
    if (wx.Gusts > 0) _gusts = Loop("wind_strong_loop");
    if (wx.Snow > 0) _snow = Loop("snow_hush_loop");
    GD.Print($"[audio] weather beds: rain {wx.Rain:0.00} ({RainDb} dB), gusts {wx.Gusts:0.00} ({GustsDb} dB), snow {wx.Snow:0.00} ({SnowDb} dB), speed wind +{wx.WindBoostDb:0.0} dB");
    foreach (var id in RideStings.Ids.Append("bike_creak").Append("banner_pop")) AudioDirector.I?.LoadSfx(id); // a sound loads from disk when first played (tens of ms): now, not on the lap line or at a junction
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
    var near = (float)BikeLoops.NearDb(GetViewport().GetCamera3D() is ChaseCamera c ? c.View : CameraView.Chase);
    _draftDb = Mathf.MoveToward(_draftDb, (float)BikeLoops.DraftWindDb(s.DraftSaving), DraftDbPerS * (float)dt);
    var wx = WeatherLoops.For(_rig.Rain, _rig.Snow, _rig.Wind, s.SpeedKmh);
    _rn = Fade(_rain, _rn, wx.Rain, RainDb, dt); _g = Fade(_gusts, _g, wx.Gusts, GustsDb, dt); _sn = Fade(_snow, _sn, wx.Snow, SnowDb, dt);
    _w = Fade(_wind, _w, lv.Wind, WindDb + _draftDb + (float)wx.WindBoostDb, dt); _c = Fade(_chain, _c, lv.Chain, ChainDb + near, dt); _f = Fade(_free, _f, lv.Freewheel, FreewheelDb + near, dt);
    if (_wind is not null) _wind.PitchScale = (float)lv.WindPitch;
    var (roll, pitch) = BikeLoops.Roll(s.SpeedKmh, paused);
    var on = _forced ?? Surface;
    for (var i = 0; i < _roll.Length; i++) { // the road's loop fades up, the others down: a crossfade where the surface changes
      _r[i] = Fade(_roll[i], _r[i], i == (int)on ? roll : 0, RollDb + near, dt);
      if (_roll[i] is { } p) p.PitchScale = (float)pitch;
    }
    _clock += dt;
    if (_creak.Next(_clock, _ => BikeLoops.Creaks(s.GradePct, s.CadenceRpm, paused)) is { } cr) Creak(cr.VolumeDb + near);
    foreach (var id in _stings.Tick(s)) {
      if (id == "crowd_cheer" && _ambient?.StartLine is { } at) _ambient.PlayAt(id, at, -6); // laps and finishes are at the gantry: the crowd is there
      else AudioDirector.I?.PlaySting(id, id == "crowd_cheer" ? -6 : 0);
      if (id == "crowd_cheer") Cheered?.Invoke();
      if (_log) _fired.Add(id);
    }
    if (!_log || (_t += dt) < _logAt) return;
    _logAt += 1;
    GD.Print($"[audio-log] t={_t:0}s {s.SpeedKmh:0.0} km/h {s.CadenceRpm:0} rpm {s.GradePct:0.0}% menu={paused} near={near:0} | wind {Db(_w, WindDb + _draftDb + (float)wx.WindBoostDb)} x{lv.WindPitch:0.00} (draft {_draftDb:0.0} dB), chain {Db(_c, ChainDb + near)}, freewheel {Db(_f, FreewheelDb + near)}"
      + $", roll {on} {Db(_r[(int)on], RollDb + near)} x{pitch:0.00}{string.Concat(Enum.GetValues<RoadSurface>().Where(x => x != on && _r[(int)x] > 0.001f).Select(x => $" ({x} fading {_r[(int)x]:0.00})"))}"
      + $" | weather rain {Db(_rn, RainDb)}, gusts {Db(_g, GustsDb)}, snow {Db(_sn, SnowDb)}"
      + $" | {_ambient?.Describe()} | stings: {string.Join(", ", _fired)} | {AudioDirector.I?.BusLevels()}");
    _fired.Clear();
  }

  // The creak: a 2D one-shot with the bike loops on the Ambience bus (the ride menu's duck applies), freed when it ends.
  void Creak(float db) {
    if (AudioDirector.I?.LoadSfx("bike_creak") is not { } st) return;
    var p = new AudioStreamPlayer { Stream = st, Bus = "Ambience", VolumeDb = db, PitchScale = 0.9f + 0.2f * Random.Shared.NextSingle() }; // never twice the same
    AddChild(p); p.Finished += p.QueueFree; p.Play();
    if (_log) _fired.Add("bike_creak");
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
