using Godot;
using OpenBike.Core.Audio;
using OpenBike.Core.Camera;
using OpenBike.Core.World;
using V2 = System.Numerics.Vector2;
using V3 = System.Numerics.Vector3;

namespace OpenBike.World;

/// <summary>Cars from Kenney's Car Kit (CC0), and the generic London bus and cab (tools/assets/vehicles.py; VehicleFleet says which
/// vehicle is which), laid out by TrafficPlan: oncoming cars driving the lane toward the rider, wheels turning,
/// kept round the camera (LaneTraffic.Recycle: they appear SpawnMinM-SpawnMaxM ahead, out of sight, and leave BehindM behind); parked
/// cars at the left kerb; cars both ways on the distant roads. Oncoming cars are pooled instances of their GLB (the wheels are nodes);
/// parked and distant cars are one merged mesh each. Every car is drawn within VisibleM. An oncoming car coming within PassM of the
/// camera plays its pass-by, by model (PassBy.Sound: bus_pass for the bus, cab_pass for the cab, car_pass for the rest; AmbientField
/// cools each down; the far traffic hum
/// and the horn are its emitters already). Sits at the scene
/// origin: local positions are world positions. Network mode (Network): RiderTraffic places the same pooled oncoming cars and a pool of
/// parked ones round the rider each frame (Ride gives it the rider's cursor and distance); the distant cars drive the area's ambient roads
/// (TrafficPlan.NetworkDistant), cut short where they meet a network road, so there a car fades out within EndFadeM of its road's end, and
/// in again at its start, instead of popping. The bus and cab face the other way to the kit and are true size, so they are turned and
/// scaled into the kit's frame; a moving one draws its LOD1 (one surface) beyond LodM, the distant ones always, parked cabs their LOD0.
/// Their vertex colour is their albedo, as the London kit's (AssetLibrary). A moving or parked car the chase camera comes up against
/// fades (NearCamera), so the camera never shows the inside of one or a frame filled by its side.</summary>
public partial class Traffic : Node3D {
  public const float VisibleM = 250, PassM = 15, EndFadeM = 40;
  const string Dir = "res://assets/models/cars/", OwnDir = "res://assets/models/vehicles/";
  const float CarScale = TrafficPlan.CarHalfM * 2 / 1.5f;   // the kit's cars are 1.5 units wide (sports cars 1.3)
  const float WheelR = 0.3f * CarScale, SpawnMinM = 280, SpawnMaxM = 520, BehindM = 260, LodM = 80;
  static readonly Dictionary<string, float> OwnWheelR = new() { [VehicleFleet.Bus] = .5f, [VehicleFleet.Cab] = .34f }; // vehicles.py

  /// <summary>The ride's sound (RideScene.StartRide); car_pass plays through it while it lives.</summary>
  public AmbientField? Ambient;
  readonly TrafficPlan? _plan;
  readonly ArrayMesh[] _parked, _distantMeshes; // merged, one per VehicleFleet.Parked / Distant model
  readonly Node3D[] _cars;
  readonly MeshInstance3D[][] _wheels;
  readonly float[] _roll, _wheelR, _steering; // _wheelR: metres, negative for a vehicle that faces -z (its wheels turn the other way about x)
  readonly bool[] _near;
  readonly Aabb[] _box; // each pooled oncoming car's parts, in its node's frame (NearCamera)
  readonly MeshInstance3D[][] _parts;
  readonly float[] _see;
  readonly List<MeshInstance3D> _still = []; // the M1 loop's parked cars
  readonly string[] _model; // each pooled oncoming car's model (VehicleFleet): its pass-by sound
  readonly MeshInstance3D[][] _distant;
  readonly IReadOnlyList<LaneTraffic> _distantLanes;
  float _at = float.NaN;
  readonly Origin _o = new(0, 0);
  // Network mode's parked cars: a mesh per car, keyed by its slot so a car that stays put is left alone.
  sealed class ParkedMesh(MeshInstance3D mi) {
    public readonly MeshInstance3D Mi = mi; public string? Edge; public int Slot; public Vector3 At; public bool Leaving; public Tween? Fade;
  }
  readonly List<ParkedMesh> _parkedCars = [];
  readonly List<SpotLight3D> _beams = []; readonly List<(Transform3D, Aabb)> _beamCars = []; // night: the nearest cars' headlights
  readonly bool[] _kept = new bool[64];
  NetworkCursor? _cursor; double _riderD; int _parkedVersion = -1;
  const float FadeS = 0.5f;

  /// <summary>Network mode's traffic model (null on the M1 loop).</summary>
  public RiderTraffic? Rider { get; }

  /// <summary>Parked cars: where they stand and which way they face (local x, z).</summary>
  public IReadOnlyList<(V3 Pos, V2 Fwd)> Parked => _plan?.Parked ?? [];

  Traffic(TrafficPlan plan, Random rng) : this(plan.Oncoming?.Count ?? 0, rng) {
    _plan = plan;
    foreach (var (p, f) in plan.Parked) { var mi = Car(_parked[rng.Next(_parked.Length)], true, p, f); _still.Add(mi); AddChild(mi); }
    (_distantLanes, _distant) = (plan.Distant, DistantCars(plan.Distant, rng));
  }

  Traffic(RiderTraffic rt, Origin o, IReadOnlyList<LaneTraffic> distant, Random rng) : this(rt.Count, rng, Enumerable.Range(0, rt.Count).Count(rt.Bus)) {
    Rider = rt; _o = o;
    foreach (var car in _cars) car.Visible = false;
    (_distantLanes, _distant) = (distant, DistantCars(distant, rng));
  }

  MeshInstance3D[][] DistantCars(IReadOnlyList<LaneTraffic> lanes, Random rng) {
    var cars = lanes.Select(l => Enumerable.Range(0, l.Count).Select(_ => Car(_distantMeshes[rng.Next(_distantMeshes.Length)], false)).ToArray()).ToArray();
    foreach (var c in cars.SelectMany(c => c)) { AddChild(c); if (NightLights.Dark > 0) c.AddChild(NightLights.CarLamps(c.Mesh.GetAabb())); } // lamps at night
    return cars;
  }

  // The pooled oncoming cars (instances of their GLB, wheels turning; the first `buses` are RiderTraffic's buses) and every model merged
  // to one mesh (parked and distant cars).
  Traffic(int n, Random rng, int buses = 0) {
    Name = "Traffic";
    var scenes = new Dictionary<string, PackedScene>();
    PackedScene Scene(string m) => scenes.TryGetValue(m, out var s) ? s : scenes[m] = GD.Load<PackedScene>(Own(m) ? $"{OwnDir}{m}.glb" : $"{Dir}{m}.glb");
    var far = new Dictionary<string, ArrayMesh>();   // the bus's and cab's LOD1, merged: distant cars and a moving one's far LOD
    ArrayMesh Far(string m) => far.TryGetValue(m, out var f) ? f : far[m] = Own(m) ? Merge(GD.Load<PackedScene>($"{OwnDir}{m}-lod1.glb"), true) : Merge(Scene(m), false);
    _parked = [.. VehicleFleet.Parked.Select(m => Merge(Scene(m), Own(m)))];
    _distantMeshes = [.. VehicleFleet.Distant.Select(Far)];
    _model = VehicleFleet.Oncoming(n, buses, rng);
    _cars = new Node3D[n]; _wheels = new MeshInstance3D[n][]; _roll = new float[n]; _steering = new float[n]; _wheelR = new float[n]; _near = new bool[n];
    _box = new Aabb[n]; _parts = new MeshInstance3D[n][]; _see = new float[n];
    for (var i = 0; i < n; i++) {
      var m = _model[i];
      var car = _cars[i] = Own(m) ? new Node3D() : Scene(m).Instantiate<Node3D>();
      car.Scale = Vector3.One * CarScale;
      if (Own(m)) { // turned and scaled into the kit's frame; LOD0 near, LOD1 (one surface) beyond LodM
        var model = Scene(m).Instantiate<Node3D>();
        model.Rotation = new Vector3(0, Mathf.Pi, 0); model.Scale = Vector3.One / CarScale;
        car.AddChild(model);
        foreach (var mi in Parts(model)) { mi.VisibilityRangeEnd = LodM; Finish(mi, true); }
        car.AddChild(new MeshInstance3D { Name = "far", Mesh = Far(m), VisibilityRangeBegin = LodM, VisibilityRangeEnd = VisibleM });
      } else foreach (var mi in Parts(car)) { mi.VisibilityRangeEnd = VisibleM; Finish(mi, false); }
      _wheelR[i] = Own(m) ? -OwnWheelR[m] : WheelR;
      // the four road wheels (the SUV's spare on its tailgate is "wheel-back"); their meshes are centred on the axle
      var wheels = Parts(car).Where(m => m.Name.ToString() is var s && s.StartsWith("wheel-") && (s.Contains("left") || s.Contains("right"))).ToArray();
      foreach (var w in wheels) w.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off; // under the body's shadow anyway: 4 fewer shadow draws a car
      _wheels[i] = wheels;
      _parts[i] = [.. Parts(car)];
      _box[i] = _parts[i].Select(mi => Within(mi, car) * mi.Mesh.GetAabb()).Aggregate((a, b) => a.Merge(b));
      if (NightLights.Dark > 0) car.AddChild(NightLights.CarLamps(_box[i])); // head and tail lamps at night
      AddChild(car);
    }
    (_distantLanes, _distant) = ([], []);
  }

  static bool Own(string model) => model is VehicleFleet.Bus or VehicleFleet.Cab;

  /// <summary>The scale a parked kit car stands at (CarParkDressing's MultiMeshes).</summary>
  internal const float ParkedScale = CarScale;

  /// <summary>VehicleFleet.Cars merged, one mesh a model, as the parked cars' (main thread: CarParkDressing's cars, WorldKit at load);
  /// none without the car kit.</summary>
  internal static ArrayMesh[] ParkedMeshes() => [.. VehicleFleet.Cars.Where(m => ResourceLoader.Exists($"{Dir}{m}.glb")).Select(m => Merge(GD.Load<PackedScene>($"{Dir}{m}.glb"), false))];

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

  /// <summary>Network mode: cars round the rider from RiderTraffic (NetworkLife feeds it the streamed chunks' bays and arches), and the
  /// distant cars on <paramref name="distant"/> (TrafficPlan.NetworkDistant).</summary>
  public static Traffic Network(RiderTraffic rt, Origin o, IReadOnlyList<LaneTraffic> distant, Random rng) => new(rt, o, distant, rng);

  /// <summary>Network mode, each ride frame: the rider's cursor and ride distance (RiderTraffic resolves the lanes against them).</summary>
  public void Ride(NetworkCursor cursor, double riderD) { _cursor = cursor; _riderD = riderD; }

  public override void _Process(double delta) {
    if (GetViewport().GetCamera3D() is not { } cam) return;
    var dt = (float)Math.Min(delta, 0.1);
    var c = cam.GlobalPosition;
    var chase = cam is not ChaseCamera { View: CameraView.FirstPerson }; // first person keeps the cars solid: the ones ahead are what the rider watches (NearCamera)
    if (Rider is { } rt) Network(rt, dt, c, chase);
    else if (_plan!.Oncoming is { } on) {
      var at = on.Lane.Project(new V2(c.X, c.Z));
      // a new camera place (the first frame, a ride starting, a dev shot): spread the cars along the road ahead of it, a few behind
      if (!(Math.Abs(on.Lane.Signed(at, _at)) < SpawnMaxM)) on.Spread(at - SpawnMaxM, SpawnMaxM + 100);
      else if (on.Recycle(at, BehindM, SpawnMinM, SpawnMaxM) is var k and >= 0) _near[k] = false;
      _at = at;
      on.Tick(dt);
      for (var i = 0; i < on.Count; i++) Drive(i, ToG(on.Position(i)), on.Forward(i), on.SpeedMps(i), dt, c, chase);
    }
    foreach (var mi in _still) See(mi, c, chase);
    if (NightLights.Dark > 0) { // the nearest moving vehicles' headlight beams on the road
      _beamCars.Clear();
      for (var i = 0; i < _cars.Length; i++) if (_cars[i].Visible) _beamCars.Add((_cars[i].GlobalTransform, _box[i]));
      NightLights.Headlights(this, _beams, _beamCars, c);
    }
    for (var l = 0; l < _distant.Length; l++) {
      var lane = _distantLanes[l];
      lane.Tick(dt);
      var fade = Rider is not null && !lane.Lane.Closed; // network mode: its road ends where it meets a network road (the M1 loop's are out of the way)
      for (var i = 0; i < lane.Count; i++) {
        var car = _distant[l][i];
        Put(car, ToG(lane.Position(i)), lane.Forward(i));
        if (!fade) continue;
        var t = Math.Clamp(1 - Math.Min(lane.D(i), lane.Lane.LengthM - lane.D(i)) / EndFadeM, 0, 1);
        if (car.Transparency != t) car.Transparency = t;
      }
    }
  }

  // Oncoming car i at p facing fwd (local x, z): its wheels turn, and passing the camera it plays its pass-by.
  void Drive(int i, Vector3 p, V2 fwd, float speed, float dt, Vector3 cam, bool chase, float pitch = 0) {
    // Estimate front wheel angle from curvature, ignoring jumps when a pooled vehicle respawns.
    var car = _cars[i];
    var travel = car.Position.DistanceTo(p);
    var turn = Mathf.AngleDifference(car.Rotation.Y, Mathf.Atan2(fwd.X, fwd.Y));
    var wheelbase = _model[i] == VehicleFleet.Bus ? 5.8f : 2.65f;
    var angle = travel > .001f && travel < 3 ? Mathf.Atan(wheelbase * turn / travel) : 0f;
    _steering[i] = travel > 3 ? 0 : Mathf.Lerp(_steering[i], Mathf.Clamp(angle, -.52f, .52f), 1 - Mathf.Exp(-10 * dt));
    Put(car, p, fwd, pitch);
    var see = chase ? NearCamera.Transparency(Clear(_cars[i], _box[i], cam)) : 0;
    if (see != _see[i]) { _see[i] = see; foreach (var mi in _parts[i]) mi.Transparency = see; }
    _roll[i] = (_roll[i] + speed * dt / _wheelR[i]) % Mathf.Tau;
    foreach (var w in _wheels[i])
      w.Rotation = new Vector3(_roll[i], w.Position.Z * _wheelR[i] > 0 ? _steering[i] : 0, 0);
    var d = p.DistanceTo(cam);
    if (d < PassM && !_near[i]) {
      _near[i] = true;
      if (Ambient is { } a && IsInstanceValid(a)) a.TryPlayAt(PassBy.Sound(_model[i]), p);
    } else if (d > 2 * PassM) _near[i] = false;
  }

  // Network mode: RiderTraffic moves the cars on and says where they are; parked cars are re-placed when its list changes.
  void Network(RiderTraffic rt, float dt, Vector3 cam, bool chase) {
    if (_cursor is null) return; // the ride hasn't started
    rt.Tick(dt, _cursor, _riderD);
    for (var i = 0; i < rt.Count; i++) {
      if (!rt.Shown(i)) { if (_cars[i].Visible) _cars[i].Visible = false; _near[i] = false; continue; }
      var s = rt.Car(i);
      _cars[i].Visible = true;
      Drive(i, At(s), Fwd(s), (float)rt.SpeedMps(i), dt, cam, chase, (float)s.PitchRad);
    }
    if (rt.ParkedVersion != _parkedVersion) Park(rt, cam, first: _parkedVersion < 0);
    foreach (var pm in _parkedCars) // a car fading in or out (Park) keeps its tween
      if (pm.Mi.Visible && !pm.Leaving && !(pm.Fade?.IsValid() == true && pm.Fade.IsRunning())) See(pm.Mi, cam, chase);
  }

  // A parked car (one merged mesh) the camera comes up against fades (NearCamera).
  static void See(MeshInstance3D mi, Vector3 cam, bool chase) {
    var see = chase ? NearCamera.Transparency(Clear(mi, mi.Mesh.GetAabb(), cam)) : 0;
    if (mi.Transparency != see) mi.Transparency = see;
  }

  // How far the camera is from a vehicle's box (in its node's frame), in metres: every vehicle node is scaled by CarScale.
  static double Clear(Node3D n, Aabb box, Vector3 cam) {
    var l = n.GlobalTransform.AffineInverse() * cam;
    return NearCamera.Clearance(new V3(l.X, l.Y, l.Z), new V3(box.Position.X, box.Position.Y, box.Position.Z), new V3(box.End.X, box.End.Y, box.End.Z)) * CarScale;
  }

  // A part's transform in the frame of the vehicle node it is under.
  static Transform3D Within(Node3D part, Node3D car) {
    var xf = part.Transform;
    for (var n = part.GetParent(); n != car && n is Node3D p; n = n.GetParent()) xf = p.Transform * xf;
    return xf;
  }

  // The parked list changed: a car whose slot stays where it was is left alone; one whose slot went, or now stands at the other kerb (the
  // rider turned back), fades out where the camera can see it (within VisibleM, ahead) and vanishes where it can't; a new one fades in
  // where it can be seen. So no parked car jumps kerbs, or pops, in view.
  void Park(RiderTraffic rt, Vector3 cam, bool first) {
    _parkedVersion = rt.ParkedVersion;
    var fwd = -GetViewport().GetCamera3D().GlobalBasis.Z;
    bool Seen(Vector3 p) => !first && p.DistanceTo(cam) < VisibleM && (p - cam).Dot(fwd) > 0;
    var n = Math.Min(rt.Parked.Count, _kept.Length);
    Array.Clear(_kept, 0, n);
    foreach (var pm in _parkedCars) {
      if (pm.Edge is null || pm.Leaving) continue;
      var j = 0;
      while (j < n && !(rt.Parked[j].Edge == pm.Edge && rt.Parked[j].Slot == pm.Slot && At(rt.Parked[j].At).DistanceTo(pm.At) < 0.05f)) j++;
      if (j < n) { _kept[j] = true; continue; }
      pm.Edge = null;
      if (!Seen(pm.At)) { pm.Fade?.Kill(); pm.Mi.Visible = false; continue; }
      pm.Leaving = true;
      Fade(pm, 1).TweenCallback(Callable.From(() => { pm.Mi.Visible = false; pm.Leaving = false; }));
    }
    for (var j = 0; j < n; j++) {
      if (_kept[j]) continue;
      var pm = _parkedCars.Find(x => x.Edge is null && !x.Leaving);
      if (pm is null) { _parkedCars.Add(pm = new ParkedMesh(Car(_parked[0], true))); AddChild(pm.Mi); }
      var (spot, seed, edge, slot) = rt.Parked[j];
      (pm.Edge, pm.Slot, pm.At) = (edge, slot, At(spot));
      pm.Mi.Mesh = _parked[seed % _parked.Length];
      Put(pm.Mi, pm.At, Fwd(spot), (float)spot.PitchRad);
      pm.Fade?.Kill();
      pm.Mi.Transparency = Seen(pm.At) ? 1 : 0;
      pm.Mi.Visible = true;
      if (pm.Mi.Transparency > 0) Fade(pm, 0);
    }
  }

  Tween Fade(ParkedMesh pm, float to) {
    pm.Fade?.Kill();
    var tw = pm.Fade = pm.Mi.CreateTween();
    tw.TweenProperty(pm.Mi, "transparency", to, FadeS);
    return tw;
  }

  Vector3 At(RiderTraffic.Spot s) { var v = WorldFrame.ToLocal(s.E, s.N, s.H + WorldLoader.RideableLift, _o.E, _o.N); return new(v.X, v.Y, v.Z); }
  static V2 Fwd(RiderTraffic.Spot s) => new((float)Math.Sin(s.HeadingRad), (float)-Math.Cos(s.HeadingRad)); // bearing to local (x east, z south)

  static Vector3 ToG(V3 v) => new(v.X, v.Y, v.Z);
  static void Put(Node3D n, Vector3 p, V2 fwd, float pitch = 0) {
    n.Position = p;
    n.Rotation = new Vector3(-pitch, Mathf.Atan2(fwd.X, fwd.Y), 0); // +Z forward, positive X rotation tips the nose down
  }

  static MeshInstance3D Car(Mesh mesh, bool shadow, V3? p = null, V2? fwd = null) {
    var mi = new MeshInstance3D { Mesh = mesh, Scale = Vector3.One * CarScale, VisibilityRangeEnd = VisibleM,
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off };
    if (p is { } at) Put(mi, ToG(at), fwd!.Value);
    return mi;
  }

  static IEnumerable<MeshInstance3D> Parts(Node car) => car.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>();

  // One surface for the whole car (every part shares the kit's colormap material), so a parked or distant car is one draw call. The bus
  // and cab (own) are turned and scaled into the kit's frame, with the same paint and glass response as the moving vehicles.
  static ArrayMesh Merge(PackedScene scene, bool own) {
    var car = scene.Instantiate<Node3D>();
    var st = new SurfaceTool();
    Material? mat = null;
    var frame = own ? new Transform3D(Basis.FromEuler(new Vector3(0, Mathf.Pi, 0)).Scaled(Vector3.One / CarScale), Vector3.Zero) : Transform3D.Identity;
    foreach (var mi in Parts(car)) {
      var xf = Within(mi, car);
      for (var s = 0; s < mi.Mesh.GetSurfaceCount(); s++) st.AppendFrom(mi.Mesh, s, frame * xf);
      mat ??= Finish(mi.GetActiveMaterial(0), own, false);
    }
    var mesh = st.Commit();
    mesh.SurfaceSetMaterial(0, mat);
    car.Free();
    return mesh;
  }

  static readonly Dictionary<(Material, bool), Material> Finishes = [];
  static Material Finish(Material m, bool own, bool wheel) {
    if (m is not BaseMaterial3D b || (!own && b.AlbedoTexture is null)) return m;
    if (Finishes.TryGetValue((m, wheel), out var cached)) return cached;
    var mat = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/vehicle.gdshader") };
    mat.SetShaderParameter("painted", own);
    mat.SetShaderParameter("wheel", wheel);
    if (!own) mat.SetShaderParameter("palette", b.AlbedoTexture);
    return Finishes[(m, wheel)] = mat;
  }
  static void Finish(MeshInstance3D mi, bool own) {
    var wheel = mi.Name.ToString().StartsWith("wheel-");
    for (var s = 0; s < mi.Mesh.GetSurfaceCount(); s++)
      mi.SetSurfaceOverrideMaterial(s, Finish(mi.Mesh.SurfaceGetMaterial(s), own, wheel));
  }
}
