using Godot;
using OpenBike.Core.Audio;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>The world's ambience, all on the Ambience bus. Looping 3D emitters (birds or leaves at each tree cluster, water at the lakes,
/// children far off at the big lakes, far traffic along the ambient roads, crowd murmur and clapping at the start line, and the landmarks'
/// fountains and crowds, AmbientSpots) share a pool of 12 AudioStreamPlayer3D, handed to the nearest emitters twice a second (at most 3
/// per sound); the rest stay silent. Random one-shots (horn and bus brakes near a road, dog, ducks near a lake, pigeons near trees or a
/// plaza, far church bells and a far clock tower) follow OneShotScheduler.Ambient's cooldowns. For later tasks: AddEmitter (the gantry's flag_flap_loop, walkers' chatter_loop), TryPlayAt for
/// cooled-down event sounds (car_pass when an oncoming car passes within 15 m) and PlayAt for any one-shot at a place.
/// Sits at the scene origin, so local positions are world positions.</summary>
public partial class AmbientField : Node3D {
  public const int PoolSize = 12;
  /// <summary>At most this many copies of one loop play at once, so far traffic can't fill the pool and a loop doesn't chorus with itself.</summary>
  public const int PerSound = 3;
  public const float UnitSize = 8, RangeM = 120;
  /// <summary>Marylebone Road and Park Road sit 110-180 m from the loop: at 120 m their hum would be silent almost everywhere.</summary>
  public const float TrafficRangeM = 250;
  const double ReassignS = 0.5;
  /// <summary>The Serpentine, Regent's Park boating lake and the like: children play round these, not round a pond.</summary>
  const double BigLakeM2 = 20000;

  /// <summary>A looping sound at a place. Set Position to move it (copied to its player every frame while it plays).</summary>
  public sealed class Emitter(string id, Vector3 position, float volumeDb, float rangeM) {
    public string Id { get; } = id;
    public Vector3 Position = position;
    public float VolumeDb { get; } = volumeDb;
    public float RangeM { get; } = rangeM;
  }

  readonly List<Emitter> _emitters = [];
  readonly AudioStreamPlayer3D[] _pool = new AudioStreamPlayer3D[PoolSize];
  readonly Emitter?[] _slot = new Emitter?[PoolSize];
  readonly List<(float K, Emitter E)> _near = [];
  readonly Dictionary<string, int> _perSound = [];
  readonly Random _rng = new();
  readonly OneShotScheduler _oneShots;
  readonly bool _log = OS.GetCmdlineUserArgs().Contains("--audio-log");
  readonly List<string> _fired = [];
  double _t, _reassignAt;
  Vector3 _ear;

  /// <summary>The start/finish line, where the crowd stands (the gantry); null without a start line in the world data.</summary>
  public Vector3? StartLine { get; private set; }

  public AmbientField() { Name = "AmbientField"; _oneShots = new OneShotScheduler(OneShotScheduler.Ambient, _rng); }

  /// <summary>The ride's field from the world-life data. Whatever is missing (an older pipeline run) is simply skipped.</summary>
  public static AmbientField Build(LifeData life, WorldData world) {
    var f = new AmbientField();
    Vector3 L(double e, double n, double z) { var v = WorldFrame.ToLocal(e, n, z, world.Origin.E, world.Origin.N); return new(v.X, v.Y, v.Z); }
    var i = 0;
    foreach (var c in life.Pois.TreeClusters) f.AddEmitter(i++ % 2 == 0 ? "birds_loop" : "leaves_loop", L(c.E, c.N, c.Z + 5), -3); // alternating: the nearest dozen cover more trees
    foreach (var k in life.Pois.Lakes) f.AddEmitter("water_loop", L(k.E, k.N, k.Z + 0.5), -2);
    foreach (var k in life.Pois.Lakes.Where(k => k.AreaM2 >= BigLakeM2)) f.AddEmitter("children_far_loop", L(k.E, k.N, k.Z + 1.5), -8, 200); // families by the boating lakes
    foreach (var s0 in AmbientSpots.For(world.Area)) f.AddEmitter(s0.Id, L(s0.E, s0.N, s0.H), s0.VolumeDb, s0.RangeM);
    foreach (var r in life.Lanes.AmbientRoads)
      for (var j = Math.Min(25, r.Points.Length / 2); j < r.Points.Length; j += 50) // ponytail: every ~100 m, as the points are 2 m apart
        if (r.Points[j] is { Length: >= 3 } p) f.AddEmitter("traffic_far_loop", L(p[0], p[1], p[2] + 1), -6, TrafficRangeM);
    if (life.Pois.Start is { } s) { // the gantry's crowd either side of the road; 7 m left of the heading is (-cos h, +sin h) in e/n
      double de = Math.Cos(s.HeadingRad) * 7, dn = Math.Sin(s.HeadingRad) * 7;
      f.AddEmitter("crowd_murmur_loop", L(s.E - de, s.N + dn, s.Z + 1.5), -10); // mastered to -16 LUFS (it was -43): about -26 at 8 m
      f.AddEmitter("crowd_clap_loop", L(s.E + de, s.N - dn, s.Z + 1.5), -6);
      f.StartLine = L(s.E, s.N, s.Z + 1.5);
    }
    GD.Print($"[audio] ambient field: {f._emitters.Count} emitters ({life.Pois.TreeClusters.Length} tree clusters, {life.Pois.Lakes.Length} lakes, {life.Lanes.AmbientRoads.Length} ambient roads, start {(life.Pois.Start is null ? "missing" : "found")})");
    return f;
  }

  public override void _Ready() {
    foreach (var r in OneShotScheduler.Ambient) AudioDirector.I?.LoadSfx(r.Id); // at the ride start, not mid-ride when first played (tens of ms)
    for (var i = 0; i < PoolSize; i++) AddChild(_pool[i] = Player3D(null, 0, RangeM));
  }

  static AudioStreamPlayer3D Player3D(AudioStream? s, float db, float rangeM) => new() {
    Stream = s, Bus = "Ambience", VolumeDb = db, UnitSize = UnitSize, MaxDistance = rangeM,
    AttenuationModel = AudioStreamPlayer3D.AttenuationModelEnum.InverseDistance,
  };

  public Emitter AddEmitter(string id, Vector3 pos, float volumeDb = 0, float rangeM = RangeM) {
    var e = new Emitter(id, pos, volumeDb, rangeM); _emitters.Add(e);
    AudioDirector.I?.LoadSfx(id); // loaded now (cached per id), not when the rider first comes in range
    return e;
  }

  /// <summary>One-shot at a place, freed when it ends. Loop ids are refused (they never end: use AddEmitter); a missing sound is silent.</summary>
  public void PlayAt(string id, Vector3 pos, float volumeDb = 0) {
    if (AudioFiles.IsLoop(id) || AudioDirector.I?.LoadSfx(id) is not { } s) return;
    var p = Player3D(s, volumeDb, RangeM); p.Position = pos;
    AddChild(p); p.Finished += p.QueueFree; p.Play();
    if (_log) _fired.Add(id);
  }

  /// <summary>A cooled-down event sound at a place (OneShotScheduler.Ambient: car_pass, bus_pass); false when it is held back.</summary>
  public bool TryPlayAt(string id, Vector3 pos) {
    if (_oneShots.TryFire(id, _t) is not { } r) return false;
    PlayAt(id, pos, r.VolumeDb);
    return true;
  }

  public override void _Process(double delta) {
    _t += delta;
    for (var i = 0; i < PoolSize; i++) if (_slot[i] is { } e && _pool[i].Position != e.Position) _pool[i].Position = e.Position; // moving emitters
    if (_t < _reassignAt || GetViewport().GetCamera3D() is not { } cam) return;
    _reassignAt = _t + ReassignS; _ear = cam.GlobalPosition;
    Reassign();
    if (_oneShots.Next(_t, Eligible) is { } r) OneShot(r);
  }

  // The 12 emitters nearest for their range (3 at most per sound) get a player; one that leaves the dozen stops, one that joins starts.
  void Reassign() {
    _near.Clear(); _perSound.Clear();
    foreach (var e in _emitters) { var k = e.Position.DistanceTo(_ear) / e.RangeM; if (k < 1) _near.Add((k, e)); }
    _near.Sort((a, b) => a.K.CompareTo(b.K));
    _near.RemoveAll(n => (_perSound[n.E.Id] = _perSound.GetValueOrDefault(n.E.Id) + 1) > PerSound); // in order: keeps the nearest 3
    if (_near.Count > PoolSize) _near.RemoveRange(PoolSize, _near.Count - PoolSize);
    for (var i = 0; i < PoolSize; i++)
      if (_slot[i] is { } e && !_near.Exists(n => n.E == e)) { _pool[i].Stop(); _slot[i] = null; }
    foreach (var (_, e) in _near) {
      if (Array.IndexOf(_slot, e) >= 0) continue; // already playing
      var i = Array.IndexOf(_slot, null);
      if (i < 0 || AudioDirector.I?.LoadSfx(e.Id) is not { } s) continue; // missing sound: silent
      var p = _pool[i]; _slot[i] = e;
      p.Stream = s; p.VolumeDb = e.VolumeDb; p.MaxDistance = e.RangeM; p.Position = e.Position;
      p.Play((float)(_rng.NextDouble() * s.GetLength())); // a random start, so neighbouring copies of one loop never play in step
    }
  }

  Emitter? Nearest(string id, float withinM) {
    Emitter? best = null;
    foreach (var e in _emitters) if (e.Id == id && e.Position.DistanceTo(_ear) is var d && d < withinM) { best = e; withinM = d; }
    return best;
  }

  Emitter? SourceFor(string id) => id switch {
    "ducks" => Nearest("water_loop", RangeM),
    "car_horn" or "bus_brakes" => Nearest("traffic_far_loop", TrafficRangeM),
    "pigeons" => Nearest("plaza_crowd_loop", 140) ?? Nearest("birds_loop", RangeM) ?? Nearest("leaves_loop", RangeM),
    _ => null };
  // ducks near a lake, a horn or a bus's brakes near a road, pigeons in a square or under trees
  bool Eligible(string id) => id is not ("ducks" or "car_horn" or "bus_brakes" or "pigeons") || SourceFor(id) is not null;

  void OneShot(OneShotRule r) {
    if (r.Id is "church_bells_far" or "clock_chime_far") { // far across the city: no direction
      if (AudioDirector.I?.LoadSfx(r.Id) is not { } s) return;
      var p = new AudioStreamPlayer { Stream = s, Bus = "Ambience", VolumeDb = r.VolumeDb };
      AddChild(p); p.Finished += p.QueueFree; p.Play();
      if (_log) _fired.Add(r.Id);
      return;
    }
    // ponytail: toward the lake or road but at most 40 m off (the data has lake centroids, not shores), pigeons 15 m; a dog anywhere 20-45 m away
    var at = SourceFor(r.Id) is { } src
      ? _ear + (src.Position - _ear).LimitLength(r.Id == "pigeons" ? 15 : 40)
      : _ear + Vector3.Forward.Rotated(Vector3.Up, (float)(_rng.NextDouble() * Mathf.Tau)) * (20 + 25 * (float)_rng.NextDouble());
    PlayAt(r.Id, at, r.VolumeDb);
  }

  /// <summary>Dev log (--audio-log): the playing emitters with their distance, and the one-shots since the last call.</summary>
  public string Describe() {
    var on = new List<string>();
    for (var i = 0; i < PoolSize; i++) if (_slot[i] is { } e) on.Add($"{e.Id} {e.Position.DistanceTo(_ear):0}m");
    var s = $"emitters {on.Count}/{PoolSize} (of {_emitters.Count}): {string.Join(", ", on)} | one-shots: {string.Join(", ", _fired)}";
    _fired.Clear();
    return s;
  }
}
