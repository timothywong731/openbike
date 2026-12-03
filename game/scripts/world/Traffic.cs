using Godot;
using OpenBike.Core.World;
using V2 = System.Numerics.Vector2;
using V3 = System.Numerics.Vector3;

namespace OpenBike.World;

/// <summary>Cars from Kenney's Car Kit (CC0) laid out by TrafficPlan: oncoming cars driving the lane toward the rider, wheels turning,
/// kept round the camera (LaneTraffic.Recycle: they appear SpawnMinM-SpawnMaxM ahead, out of sight, and leave BehindM behind); parked
/// cars at the left kerb; cars both ways on the distant roads. Oncoming cars are pooled instances of their GLB (the wheels are nodes);
/// parked and distant cars are one merged mesh each. Every car is drawn within VisibleM. An oncoming car coming within PassM of the
/// camera plays car_pass (AmbientField cools it down; the far traffic hum and the horn are its emitters already). Sits at the scene
/// origin: local positions are world positions.</summary>
public partial class Traffic : Node3D {
  public const float VisibleM = 250, PassM = 15;
  const string Dir = "res://assets/models/cars/";
  const float CarScale = TrafficPlan.CarHalfM * 2 / 1.5f;   // the kit's cars are 1.5 units wide (sports cars 1.3)
  const float WheelR = 0.3f * CarScale, SpawnMinM = 280, SpawnMaxM = 520, BehindM = 260;
  static readonly string[] Models = ["sedan", "sedan-sports", "hatchback-sports", "suv", "suv-luxury", "van", "delivery"];

  /// <summary>The ride's sound (RideScene.StartRide); car_pass plays through it while it lives.</summary>
  public AmbientField? Ambient;
  readonly TrafficPlan _plan;
  readonly Node3D[] _cars;
  readonly MeshInstance3D[][] _wheels;
  readonly float[] _roll;
  readonly bool[] _near;
  readonly MeshInstance3D[][] _distant;
  float _at = float.NaN;

  /// <summary>Parked cars: where they stand and which way they face (local x, z).</summary>
  public IReadOnlyList<(V3 Pos, V2 Fwd)> Parked => _plan.Parked;

  Traffic(TrafficPlan plan, Random rng) {
    Name = "Traffic"; _plan = plan;
    var scenes = Models.Select(m => GD.Load<PackedScene>($"{Dir}{m}.glb")).ToArray();
    var merged = scenes.Select(Merge).ToArray();
    var n = plan.Oncoming?.Count ?? 0;
    _cars = new Node3D[n]; _wheels = new MeshInstance3D[n][]; _roll = new float[n]; _near = new bool[n];
    for (var i = 0; i < n; i++) {
      var car = _cars[i] = scenes[rng.Next(scenes.Length)].Instantiate<Node3D>();
      car.Scale = Vector3.One * CarScale;
      foreach (var mi in Parts(car)) mi.VisibilityRangeEnd = VisibleM;
      // the four road wheels (the SUV's spare on its tailgate is "wheel-back"); their meshes are centred on the axle
      var wheels = Parts(car).Where(m => m.Name.ToString() is var s && s.StartsWith("wheel-") && (s.Contains("left") || s.Contains("right"))).ToArray();
      foreach (var w in wheels) w.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off; // under the body's shadow anyway: 4 fewer shadow draws a car
      _wheels[i] = wheels;
      AddChild(car);
    }
    foreach (var (p, f) in plan.Parked) AddChild(Car(merged[rng.Next(merged.Length)], true, p, f));
    _distant = plan.Distant.Select(l => Enumerable.Range(0, l.Count).Select(_ => Car(merged[rng.Next(merged.Length)], false)).ToArray()).ToArray();
    foreach (var c in _distant.SelectMany(c => c)) AddChild(c);
  }

  /// <summary>Null when lanes.json is missing (an older pipeline run) or its lanes give no cars.</summary>
  public static Traffic? Build(LifeData life, WorldData world, RouteTrack track, WorldDetailLevel detail) {
    var sw = System.Diagnostics.Stopwatch.StartNew();
    double oe = world.Origin.E, on = world.Origin.N;
    var route = new V2[(int)(track.LengthM / 2)];   // the loop's centreline in ride order, every 2 m
    for (var i = 0; i < route.Length; i++) { var s = track.Sample(i * 2.0); var v = WorldFrame.ToLocal(s.E, s.N, 0, oe, on); route[i] = new V2(v.X, v.Z); }
    var rng = new Random();
    var plan = TrafficPlan.Build(life, route, oe, on, detail.Oncoming, detail.Parked, detail.Distant, rng);
    GD.Print($"[traffic] {plan.Oncoming?.Count ?? 0} oncoming, {plan.Parked.Count} parked, {plan.Distant.Sum(l => l.Count)} distant on {plan.Distant.Count} lanes, {sw.ElapsedMilliseconds} ms");
    return plan.IsEmpty ? null : new Traffic(plan, rng);
  }

  public override void _Process(double delta) {
    if (GetViewport().GetCamera3D() is not { } cam) return;
    var dt = (float)Math.Min(delta, 0.1);
    var c = cam.GlobalPosition;
    if (_plan.Oncoming is { } on) {
      var at = on.Lane.Project(new V2(c.X, c.Z));
      // a new camera place (the first frame, a ride starting, a dev shot): spread the cars along the road ahead of it, a few behind
      if (!(Math.Abs(on.Lane.Signed(at, _at)) < SpawnMaxM)) on.Spread(at - SpawnMaxM, SpawnMaxM + 100);
      else if (on.Recycle(at, BehindM, SpawnMinM, SpawnMaxM) is var k and >= 0) _near[k] = false;
      _at = at;
      on.Tick(dt);
      for (var i = 0; i < on.Count; i++) {
        var p = ToG(on.Position(i));
        Put(_cars[i], p, on.Forward(i));
        _roll[i] = (_roll[i] + on.SpeedMps(i) * dt / WheelR) % Mathf.Tau;
        foreach (var w in _wheels[i]) w.Rotation = new Vector3(_roll[i], 0, 0);   // about the axle (x): forward is +z
        var d = p.DistanceTo(c);
        if (d < PassM && !_near[i]) {
          _near[i] = true;
          if (Ambient is { } a && IsInstanceValid(a)) a.TryPlayAt("car_pass", p);
        } else if (d > 2 * PassM) _near[i] = false;
      }
    }
    for (var l = 0; l < _distant.Length; l++) {
      var lane = _plan.Distant[l];
      lane.Tick(dt);
      for (var i = 0; i < lane.Count; i++) Put(_distant[l][i], ToG(lane.Position(i)), lane.Forward(i));
    }
  }

  static Vector3 ToG(V3 v) => new(v.X, v.Y, v.Z);
  static void Put(Node3D n, Vector3 p, V2 fwd) { n.Position = p; n.Rotation = new Vector3(0, Mathf.Atan2(fwd.X, fwd.Y), 0); } // the kit faces +z

  static MeshInstance3D Car(Mesh mesh, bool shadow, V3? p = null, V2? fwd = null) {
    var mi = new MeshInstance3D { Mesh = mesh, Scale = Vector3.One * CarScale, VisibilityRangeEnd = VisibleM,
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off };
    if (p is { } at) Put(mi, ToG(at), fwd!.Value);
    return mi;
  }

  static IEnumerable<MeshInstance3D> Parts(Node car) => car.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>();

  // One surface for the whole car (every part shares the kit's colormap material), so a parked or distant car is one draw call.
  static ArrayMesh Merge(PackedScene scene) {
    var car = scene.Instantiate<Node3D>();
    var st = new SurfaceTool();
    Material? mat = null;
    foreach (var mi in Parts(car)) {
      var xf = mi.Transform;
      for (var n = mi.GetParent(); n != car && n is Node3D p; n = n.GetParent()) xf = p.Transform * xf;
      for (var s = 0; s < mi.Mesh.GetSurfaceCount(); s++) st.AppendFrom(mi.Mesh, s, xf);
      mat ??= mi.GetActiveMaterial(0);
    }
    var mesh = st.Commit();
    mesh.SurfaceSetMaterial(0, mat);
    car.Free();
    return mesh;
  }
}
