using Godot;
using OpenBike.Core.World;
using V2 = System.Numerics.Vector2;

namespace OpenBike.World;

/// <summary>The six people (tools/assets/people.py, from Kenney's Animated Characters, CC0): a body and a skin each. The gantry crowd and
/// the Palace's visitors use them; the walkers have their own figures (pedestrians.json).</summary>
static class People {
  public const string Dir = "res://assets/models/people/";
  public static readonly (string Body, string Skin)[] Variants = [
    ("large", "criminal-masculine"), ("large", "adventurer"), ("feminine", "skater-feminine"),
    ("feminine", "skater-feminine-b"), ("large", "adventurer-b"), ("small", "skater-masculine"),
  ];
  public static Texture2D Skin(int variant) => GD.Load<Texture2D>($"{Dir}skin-{Variants[variant].Skin}.png");
}

/// <summary>People walking the footpaths and pavements round the camera (Pedestrians: pairs chat at benches and lake viewpoints), the
/// count from the World detail setting. Each is an instance of one of the pedestrian figures (tools/assets/pedestrians.py, listed in
/// pedestrians.json: ten adults, two children; vertex coloured, facing -Z); the instances of a figure share its imported
/// AnimationLibrary (walk, idle), every walk made to move WalkMps at speed 1. Within the animation range they run their AnimationPlayer (the walk clip at the pace they walk,
/// idle while they stand) and cast shadows; out to VisibleM they hold a frozen frame; beyond that they are hidden. Each pair gives a
/// chatter_loop emitter its position. Sits at the scene origin: local positions are world positions.</summary>
public partial class Walkers : Node3D {
  public const float VisibleM = 180;
  readonly float _animatedM = WorldDetailLevel.IndexOf(App.I.Settings.WorldDetail) switch { 3 => VisibleM, 2 => 105, _ => 60 };
  const float TurnRadS = 4, MaxAnimSpeed = 2.5f, ChatterDb = -10, ChatterRangeM = 30;
  const float WalkMps = 1.4f; // every figure's walk at speed 1 (pedestrians.py WALK_MPS; a child takes quicker steps)

  enum Mode { Hidden, Frozen, Walk, Idle }
  sealed class Person(Node3D node, AnimationPlayer anim, GeometryInstance3D mesh, float stride) {
    public readonly Node3D Node = node; public readonly AnimationPlayer Anim = anim; public readonly GeometryInstance3D Mesh = mesh;
    public readonly float Stride = stride;
    public Mode Mode = Mode.Hidden; public float Yaw;
    public WalkerGlance? Glance;
  }

  readonly Pedestrians _sim;
  readonly Person[] _people;
  readonly Func<double, double, double> _height; // ground height at BNG (e, n)
  readonly double _oe, _on;
  V2 _cam, _fwd;
  readonly Random _rng;
  bool _palace;
  readonly List<(int Walker, AmbientField.Emitter Sound)> _chatter = [];

  Walkers(Pedestrians sim, Func<double, double, double> height, double oe, double on, Random rng) {
    Name = "Walkers"; _sim = sim; _height = height; _oe = oe; _on = on;
    var m = AssetLibrary.Manifest;
    var figures = m.Group("pedestrian").Concat(m.Group("pedestrian-child")).Select(n => GD.Load<PackedScene>(m.Find(n)!.Dir + n + ".glb")).ToArray();
    var finish = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/pedestrian.gdshader") };
    _people = new Person[sim.Figures.Count];
    for (var i = 0; i < _people.Length; i++) {
      var node = figures[rng.Next(figures.Length)].Instantiate<Node3D>();
      node.Visible = false;
      AddChild(node);
      var anim = node.FindChildren("*", "AnimationPlayer", true, false).OfType<AnimationPlayer>().First();
      var mesh = node.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>().First();
      mesh.MaterialOverride = finish;
      mesh.SetInstanceShaderParameter("outfit", (i * 13 % 17) / 16f);
      mesh.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
      _people[i] = new Person(node, anim, mesh, WalkMps);
      if (i % 3 == 0 && node.FindChildren("*", "Skeleton3D", true, false).FirstOrDefault() is Skeleton3D rig && rig.FindBone("head") is var head && head >= 0) {
        var glance = new WalkerGlance { Head = head, Active = false };
        rig.AddChild(glance);
        _people[i].Glance = glance;
      }
    }
    _rng = rng;
  }

  public override void _Ready() {
    foreach (var p in _people) {
      foreach (var lib in p.Anim.GetAnimationLibraryList()) // the library is shared by every instance of the body: looping is the same for all
        foreach (var a in p.Anim.GetAnimationLibrary(lib).GetAnimationList()) p.Anim.GetAnimationLibrary(lib).GetAnimation(a).LoopMode = Animation.LoopModeEnum.Linear;
      p.Anim.Play("walk");
      p.Anim.Seek(_rng.NextDouble() * p.Anim.CurrentAnimationLength, true); // out of step with each other
      p.Anim.Pause();
    }
  }

  /// <summary>Null when there are no footpaths near the route (footpaths.json missing: an older pipeline run) or the count is 0.</summary>
  /// <param name="benches">Bench positions (SceneryBuilder): walkers sometimes stop at them, as at a lake's nearest path point.</param>
  /// <param name="near">The start line (local): walkers start round it.</param>
  public static Walkers? Build(LifeData life, WorldData world, Heightmap hm, IEnumerable<Vector3> benches, int count, Vector3 near) {
    var road = world.Roads.FirstOrDefault(r => r.Rideable && r.Closed);
    if (road is null || count <= 0) return null;
    var sw = System.Diagnostics.Stopwatch.StartNew();
    double oe = world.Origin.E, on = world.Origin.N;
    V2 Flat(double e, double n) { var v = WorldFrame.ToLocal(e, n, 0, oe, on); return new(v.X, v.Z); }
    var stops = benches.Select(b => (new V2(b.X, b.Z), 3f))
      .Concat(life.Pois.Lakes.Select(l => (Flat(l.E, l.N), (float)Math.Sqrt(l.AreaM2 / Math.PI) + 40))); // the path point nearest the lake
    var net = FootpathNet.Build(life.Footpaths, road.Points, road.Closed, oe, on, stops, RegentsDressing.Load().WalkClearings()); // out of Park Crescent's colonnades, as NetworkLife
    var rng = new Random();
    var sim = new Pedestrians(net, count, new V2(near.X, near.Z), rng);
    GD.Print($"[walkers] {sim.Figures.Count} people ({sim.Walkers.Count(w => w.Pair)} pairs) on {net.Count} paths near the route ({life.Footpaths.Length} in footpaths.json), {sw.ElapsedMilliseconds} ms");
    return sim.Figures.Count == 0 ? null : new Walkers(sim, hm.HeightAt, oe, on, rng);
  }

  /// <summary>Network mode: walkers on the paths of the chunks loaded now (NetworkLife; Rebind as they change), heights from the chunks.
  /// Null when there are no paths near the start or the count is 0. <paramref name="busy"/>: more places crowds gather (local centre,
  /// radius): the high streets' pavements, so they are busier than the parks and the side streets.</summary>
  public static Walkers? Network(FootpathNet net, Func<double, double, double> height, Origin o, int count, Vector3 near, IEnumerable<(V2 At, float R)>? busy = null) {
    if (count <= 0) return null;
    var rng = new Random();
    var landmarks = Pedestrians.London.Select(l => { var v = WorldFrame.ToLocal(l.E, l.N, 0, o.E, o.N); return (new V2(v.X, v.Z), (float)l.RadiusM); }).Concat(busy ?? []).ToArray();
    var sim = new Pedestrians(net, count, new V2(near.X, near.Z), rng, landmarks); // crowds gather at the landmarks
    GD.Print($"[walkers] {sim.Figures.Count} people ({sim.Walkers.Count(w => w.Pair)} pairs) on {net.Count} streamed paths near the start");
    return sim.Figures.Count == 0 ? null : new Walkers(sim, height, o.E, o.N, rng) { _palace = PalaceDressing.Available };
  }

  /// <summary>The streamed chunks changed: everyone carries on where they are on the new net (Pedestrians.Rebind).</summary>
  public void Rebind(FootpathNet net) => _sim.Rebind(net, _cam, _fwd);

  /// <summary>Where everyone is (local x, z) and which way they face.</summary>
  public IReadOnlyList<Pedestrians.Figure> Figures => _sim.Figures;

  /// <summary>Each pair chats (chatter_loop, quiet and short-range) as it walks and while it stands.</summary>
  public void Chatter(AmbientField ambient) {
    _chatter.Clear();
    for (var k = 0; k < _sim.Walkers.Count; k++)
      if (_sim.Walkers[k].Pair) _chatter.Add((k, ambient.AddEmitter("chatter_loop", Vector3.Zero, ChatterDb, ChatterRangeM)));
  }

  public override void _Process(double delta) {
    if (GetViewport().GetCamera3D() is not { } cam) return;
    var c = cam.GlobalPosition; var f = -cam.GlobalBasis.Z;
    var fwd = new V2(f.X, f.Z);
    (_cam, _fwd) = (new V2(c.X, c.Z), fwd.LengthSquared() > 1e-6f ? V2.Normalize(fwd) : V2.Zero);
    _sim.Tick((float)delta, _cam, _fwd);
    var figures = _sim.Figures;
    var reserved = _palace ? PalaceSite.VisitorReserve(_people.Length, c.X + _oe, _on - c.Z) : 0;
    for (var i = 0; i < _people.Length; i++) {
      var (fig, p) = (figures[i], _people[i]);
      var d = new Vector2(fig.Position.X - c.X, fig.Position.Y - c.Z).Length();
      var mode = i >= _people.Length - reserved || d > VisibleM ? Mode.Hidden : d > _animatedM ? Mode.Frozen : fig.Walking ? Mode.Walk : Mode.Idle;
      if (p.Glance is { } glance) {
        float angle = Mathf.AngleDifference(p.Yaw, Mathf.Atan2(fig.Position.X - c.X, fig.Position.Y - c.Z));
        float target = mode is Mode.Walk or Mode.Idle && d < 14 && Math.Abs(angle) < 1.9f
          ? Mathf.Clamp(angle, -.65f, .65f) * Mathf.SmoothStep(0, 1, (14 - d) / 6) : 0;
        glance.Yaw = Mathf.MoveToward(glance.Yaw, target, 2.1f * (float)delta);
        glance.Active = Math.Abs(glance.Yaw) > .001f;
      }
      if (mode == Mode.Hidden) {
        if (p.Mode != Mode.Hidden) { p.Node.Visible = false; p.Anim.Pause(); p.Mode = Mode.Hidden; }
        continue;
      }
      var yaw = Mathf.Atan2(fig.Facing.X, fig.Facing.Y) + Mathf.Pi; // the figures face -Z
      p.Yaw = p.Mode == Mode.Hidden ? yaw : p.Yaw + Mathf.Clamp(Mathf.AngleDifference(p.Yaw, yaw), -TurnRadS * (float)delta, TurnRadS * (float)delta);
      p.Node.Position = new Vector3(fig.Position.X, (float)_height(fig.Position.X + _oe, _on - fig.Position.Y), fig.Position.Y);
      p.Node.Rotation = new Vector3(0, p.Yaw, 0);
      if (mode == Mode.Walk) p.Anim.SpeedScale = Math.Min(_sim.Walkers[fig.Walker].Speed / p.Stride, MaxAnimSpeed);
      if (mode == p.Mode) continue;
      if (p.Mode == Mode.Hidden) p.Node.Visible = true;
      switch (mode) {
        case Mode.Frozen: p.Anim.Pause(); break;
        case Mode.Walk: p.Anim.Play("walk", 0.25); break;
        case Mode.Idle: p.Anim.Play("idle", 0.4); p.Anim.SpeedScale = 1; break;
      }
      p.Mesh.CastShadow = mode == Mode.Frozen ? GeometryInstance3D.ShadowCastingSetting.Off : GeometryInstance3D.ShadowCastingSetting.On;
      p.Mode = mode;
    }
    foreach (var (k, s) in _chatter) {
      var w = _sim.Walkers[k].Position;
      s.Position = new Vector3(w.X, (float)_height(w.X + _oe, _on - w.Y) + 1.5f, w.Y);
    }
  }
}
