using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Life in the sky, counts from the World detail setting, no shadows. Big soft low-poly clouds (merged icospheres, one MultiMesh)
/// drift with the wind at 120-220 m and wrap round a 3 km box that follows the camera (CloudDrift). Bird flocks circle the tree clusters at
/// 25-60 m and now and then glide to clusters near the camera (BirdFlocks; one MultiMesh, wings flapped by wing_flap.gdshader).</summary>
public partial class SkyLife : Node3D {
  /// <summary>Where the wind blows (local x east, z south): to the north-east, London's prevailing south-westerly. The trees sway with it.</summary>
  public static readonly Vector3 Wind = new(0.8f, 0, -0.6f);

  readonly (float X, float Y, float Z, Basis Shape)[] _cloud;
  readonly MultiMesh _clouds, _birds;
  readonly BirdFlocks _flocks;
  readonly LightRig _rig = LightRig.Of(App.I.Settings); // the clouds' colour, how many and how fast they drift (Weather)
  double _t;

  /// <param name="home">The start line (local): the first cloud box and flocks are round it, the clouds' altitude is above its height.</param>
  public SkyLife(LifeData life, WorldData world, Vector3 home, WorldDetailLevel detail) {
    Name = "SkyLife";
    var rng = new Random();
    float R(float lo, float hi) => lo + (float)rng.NextDouble() * (hi - lo);
    var half = (float)CloudDrift.HalfBoxM;
    _cloud = new (float, float, float, Basis)[(int)(detail.Clouds * Math.Clamp(_rig.CloudCover / 0.6f, 1f, 1.7f))]; // a cloudier sky, more of them
    for (var i = 0; i < _cloud.Length; i++) // 90-160 m across, 35-55 m tall
      _cloud[i] = (home.X + R(-half, half), home.Y + R(120, 220), home.Z + R(-half, half), Basis.FromEuler(new Vector3(0, R(0, MathF.Tau), 0)) * Basis.FromScale(new Vector3(R(45, 80), R(40, 60), R(35, 60))));
    _clouds = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = CloudMesh(rng), InstanceCount = _cloud.Length };
    AddChild(new MultiMeshInstance3D { Name = "Clouds", Multimesh = _clouds, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
      MaterialOverride = new StandardMaterial3D { ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, VertexColorUseAsAlbedo = true, VertexColorIsSrgb = true, CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        AlbedoColor = Tint(_rig.CloudLit) } }); // the time of day's cloud colour, as the sky shader's clouds

    var clusters = life.Pois.TreeClusters.Select(c => WorldFrame.ToLocal(c.E, c.N, c.Z, world.Origin.E, world.Origin.N)).ToArray();
    _flocks = new BirdFlocks(clusters, detail.Flocks, new System.Numerics.Vector3(home.X, home.Y, home.Z), rng);
    _birds = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseCustomData = true, Mesh = BirdMesh(), InstanceCount = _flocks.Birds.Count };
    AddChild(new MultiMeshInstance3D { Name = "Birds", Multimesh = _birds, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
      MaterialOverride = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/wing_flap.gdshader") } });
    Update(home);
    GD.Print($"[sky] {_cloud.Length} clouds, {detail.Flocks} flocks of birds ({_birds.InstanceCount} birds, {clusters.Length} tree clusters)");
  }

  public override void _Process(double delta) {
    _t += delta;
    var cam = GetViewport().GetCamera3D()?.GlobalPosition ?? Vector3.Zero;
    _flocks.Tick(delta, new System.Numerics.Vector3(cam.X, cam.Y, cam.Z));
    Update(cam);
  }

  void Update(Vector3 cam) {
    var drift = Wind * (float)(CloudDrift.SpeedMps * _rig.Wind * _t);
    for (var i = 0; i < _cloud.Length; i++) {
      var (x0, y, z0, shape) = _cloud[i];
      double x = CloudDrift.Wrap(x0 + drift.X, cam.X), z = CloudDrift.Wrap(z0 + drift.Z, cam.Z);
      _clouds.SetInstanceTransform(i, new Transform3D(shape.Scaled(Vector3.One * (float)CloudDrift.EdgeScale(x - cam.X, z - cam.Z)), new Vector3((float)x, y, (float)z)));
    }
    var b = _flocks.Birds;
    for (var i = 0; i < b.Count; i++) {
      var (p, f) = (b[i].Position, b[i].Forward);
      _birds.SetInstanceTransform(i, new Transform3D(Basis.LookingAt(new Vector3(f.X, f.Y, f.Z), Vector3.Up), new Vector3(p.X, p.Y, p.Z)));
      _birds.SetInstanceCustomData(i, new Color(b[i].Gliding ? 0 : 1, i * 0.618f % 1, 0, 0)); // flapping, wingbeat phase
    }
  }

  static Color Tint(Rgb c) => new(c.R, c.G, c.B);

  // A cumulus about 2 x 0.9 x 1.2 units: seven flat-shaded icospheres along x, biggest in the middle, cut flat at y = 0. Vertex colours bake
  // the light for the unshaded material: white tops, blue-grey bellies.
  static ArrayMesh CloudMesh(Random rng) {
    var st = new SurfaceTool(); st.Begin(Mesh.PrimitiveType.Triangles);
    var ico = Icosphere();
    for (var k = 0; k < 7; k++) {
      var x = -0.8f + k * 1.6f / 6;
      var r = 0.3f + 0.22f * (1 - MathF.Abs(x)) + (float)rng.NextDouble() * 0.08f;
      var c = new Vector3(x, r * 0.3f, ((float)rng.NextDouble() - 0.5f) * 0.35f);
      foreach (var (a, b, d) in ico) {
        Vector3 P(Vector3 q) { q = c + q * r; q.Y = Math.Max(q.Y, 0); return q; }
        Vector3 pa = P(a), pb = P(b), pd = P(d);
        var n = (pb - pa).Cross(pd - pa);
        if (n.LengthSquared() < 1e-10f) continue; // squashed flat into the base
        var up = Mathf.Abs(n.Normalized().Y) * Mathf.Sign((a + b + d).Y); // outward normal's height, -1 (belly) .. 1 (top)
        var shade = Mathf.Lerp(0.84f, 1f, up * 0.5f + 0.5f);
        st.SetColor(new Color(shade * 0.96f, shade * 0.98f, shade));
        st.AddVertex(pa); st.AddVertex(pb); st.AddVertex(pd);
      }
    }
    return st.Commit();
  }

  // Unit icosphere, one subdivision (80 faces).
  static List<(Vector3, Vector3, Vector3)> Icosphere() {
    var t = (1 + MathF.Sqrt(5)) / 2;
    var v = new Vector3[] { new(-1, t, 0), new(1, t, 0), new(-1, -t, 0), new(1, -t, 0), new(0, -1, t), new(0, 1, t), new(0, -1, -t), new(0, 1, -t), new(t, 0, -1), new(t, 0, 1), new(-t, 0, -1), new(-t, 0, 1) }
      .Select(p => p.Normalized()).ToArray();
    int[] f = [0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8, 3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1];
    var tris = new List<(Vector3, Vector3, Vector3)>();
    for (var i = 0; i < f.Length; i += 3) {
      Vector3 a = v[f[i]], b = v[f[i + 1]], c = v[f[i + 2]], ab = (a + b).Normalized(), bc = (b + c).Normalized(), ca = (c + a).Normalized();
      tris.Add((a, ab, ca)); tris.Add((b, bc, ab)); tris.Add((c, ca, bc)); tris.Add((ab, bc, ca));
    }
    return tris;
  }

  // A low-poly bird, nose to -Z: a diamond body, a tail fan and two swept wings along x (the flap axis). 2.3 m wingspan: bigger than life,
  // so it reads as a bird, not a speck, at 25-60 m.
  static ArrayMesh BirdMesh() {
    var st = new SurfaceTool(); st.Begin(Mesh.PrimitiveType.Triangles);
    void T(Vector3 a, Vector3 b, Vector3 c) { st.SetNormal((b - a).Cross(c - a).Normalized()); st.AddVertex(a * 1.8f); st.AddVertex(b * 1.8f); st.AddVertex(c * 1.8f); }
    Vector3 nose = new(0, 0, -0.35f), tail = new(0, 0.02f, 0.25f), top = new(0, 0.07f, -0.05f), bot = new(0, -0.06f, -0.05f);
    foreach (var s in new Vector3[] { new(-0.07f, 0, -0.05f), new(0.07f, 0, -0.05f) }) { T(nose, top, s); T(nose, s, bot); T(tail, s, top); T(tail, bot, s); }
    T(tail, new Vector3(-0.1f, 0.02f, 0.42f), new Vector3(0.1f, 0.02f, 0.42f));
    foreach (var x in new[] { -1f, 1f }) {
      Vector3 rf = new(0.06f * x, 0.01f, -0.12f), rb = new(0.06f * x, 0.01f, 0.1f), mf = new(0.36f * x, 0.02f, -0.1f), tip = new(0.65f * x, 0.02f, 0.12f);
      T(rf, mf, rb); T(mf, tip, rb);
    }
    return st.Commit();
  }
}
