using Godot;
using OpenBike.Core.Riders;
using OpenBike.Core.World;

namespace OpenBike;

// Local -Z is forward, origin on the ground under the bottom bracket. Player, ghosts and close riders use
// road_rider.py's joint-local meshes. RiderPoses bakes a smaller rig for the instanced pack.
public partial class RiderAvatar : Node3D {
  const float WheelR = 0.335f, CrankLen = 0.17f, Thigh = 0.45f, Shin = 0.45f, Upper = 0.30f, Fore = 0.30f, SideX = 0.10f;
  static readonly Vector3 Bb = new(0, 0.28f, 0), RearAxle = new(0, WheelR, 0.42f), FrontAxle = new(0, WheelR, -0.60f),
    Hip = new(0, 1.02f, 0.12f), Shoulder = new(0, 1.42f, -0.20f), Hand = new(0, 0.96f, -0.50f);
  internal static readonly Color Jersey = new("ff7a1a");
  static readonly Color Shorts = new("1a1a1a"), Skin = new("e0ac8a");
  internal static readonly Color Helmet = new("ffffff");
  protected static readonly Color Frame = new("2b2f36"), Tyre = new("222222"), Metal = new("9aa0a6"); // the bike's colours

  readonly Dictionary<Color, StandardMaterial3D> _mats = new();
  Node3D _rearWheel = null!, _frontWheel = null!;
  readonly MeshInstance3D[] _crank = new MeshInstance3D[2], _foot = new MeshInstance3D[2], _thigh = new MeshInstance3D[2], _shin = new MeshInstance3D[2], _upper = new MeshInstance3D[2], _fore = new MeshInstance3D[2];
  double _crankAngle, _wheelAngle; // crank 0 = right pedal at top, increasing = forward then down (PackRender's angles)
  internal bool PackPose { get; init; }

  /// <summary>The jersey's colour: set before adding to the tree, or later with SetJersey.</summary>
  public Color JerseyColor = Jersey;
  public void SetJersey(Color c) { JerseyColor = c; Paint(Mat(Jersey), c); }
  /// <summary>The helmet's colour (a computer rider's: BotRiders.Helmet); white as built.</summary>
  public void SetHelmet(Color c) => Paint(Mat(Helmet), c);

  /// <summary>Makes the whole rider see-through, 0 (solid, as built) to 1: a computer rider near the chase camera (BotRiders). Through its
  /// materials: the Mobile renderer ignores GeometryInstance3D.Transparency.</summary>
  public void SeeThrough(float t) {
    foreach (var m in _mats.Values) {
      m.Transparency = t > 0 ? BaseMaterial3D.TransparencyEnum.Alpha : BaseMaterial3D.TransparencyEnum.Disabled;
      m.DepthDrawMode = t > 0 ? BaseMaterial3D.DepthDrawModeEnum.Always : BaseMaterial3D.DepthDrawModeEnum.OpaqueOnly; // its own parts still hide each other
      m.AlbedoColor = m.AlbedoColor with { A = 1 - t };
    }
  }

  public override void _Ready() {
    if (!PackPose) {
      LoadRoadRider();
      Apply(0, 0, 0);
      return;
    }
    foreach (var (a, b, r) in new[] { (Bb, new Vector3(0, 0.88f, 0.12f), 0.018f), (new Vector3(0, 0.88f, 0.12f), new Vector3(0, 0.90f, -0.42f), 0.016f),
        (Bb, new Vector3(0, 0.64f, -0.45f), 0.022f), (Bb, RearAxle, 0.012f), (new Vector3(0, 0.88f, 0.12f), RearAxle, 0.010f),
        (new Vector3(0, 0.92f, -0.44f), new Vector3(0, 0.58f, -0.46f), 0.020f), (new Vector3(0, 0.62f, -0.46f), FrontAxle, 0.014f),
        (new Vector3(0, 0.92f, -0.44f), new Vector3(0, 0.96f, -0.50f), 0.016f) })
      Tube(this, a, b, r, Mat(Frame));
    Box(this, new Vector3(0.42f, 0.025f, 0.025f), new Vector3(0, 0.96f, -0.50f), Frame);
    Box(this, new Vector3(0.12f, 0.04f, 0.26f), new Vector3(0, 0.90f, 0.14f), Frame);
    Tube(this, new Vector3(0, 0.88f, 0.12f), new Vector3(0, 0.92f, 0.12f), 0.010f, Mat(Metal));

    _rearWheel = Wheel(RearAxle); _frontWheel = Wheel(FrontAxle);

    for (var i = 0; i < 2; i++) {
      _crank[i] = Part(new CylinderMesh { TopRadius = 0.012f, BottomRadius = 0.012f, Height = CrankLen }, Metal);
      _foot[i] = Box(this, new Vector3(0.09f, 0.06f, 0.26f), Vector3.Zero, Shorts);
      _thigh[i] = Part(new CapsuleMesh { Radius = 0.068f, Height = Thigh + 0.1f }, Shorts);
      _shin[i] = Part(new CapsuleMesh { Radius = 0.048f, Height = Shin + 0.08f }, Skin);
      _upper[i] = Part(new CapsuleMesh { Radius = 0.045f, Height = Upper + 0.08f }, Jersey);
      _fore[i] = Part(new CapsuleMesh { Radius = 0.036f, Height = Fore + 0.08f }, Skin);
    }
    Part(new CapsuleMesh { Radius = 0.15f, Height = (Shoulder - Hip).Length() + 0.24f }, Jersey, (Hip + Shoulder) / 2, (Shoulder - Hip).Normalized());
    Part(new SphereMesh { Radius = 0.10f, Height = 0.20f }, Skin, Shoulder + new Vector3(0, 0.12f, -0.08f));
    var helmet = Part(new SphereMesh { Radius = 0.115f, Height = 0.23f }, Helmet, Shoulder + new Vector3(0, 0.17f, -0.08f));
    helmet.Scale = new Vector3(1, 0.85f, 1.35f);
    // Faceted (art bible section 1): 8 sides under 0.25 m across, 10 above.
    foreach (var mi in FindChildren("*", "MeshInstance3D", true, false).Cast<MeshInstance3D>()) {
      switch (mi.Mesh) {
        case CapsuleMesh m: m.RadialSegments = m.Radius > 0.125f ? 10 : 8; m.Rings = 2; break;
        case SphereMesh m: m.RadialSegments = 8; m.Rings = 4; break;
        case CylinderMesh m: m.RadialSegments = 6; m.Rings = 0; break;
        case TorusMesh m: m.RingSegments = 6; break;
      }
      mi.Mesh = Flat(mi.Mesh);
    }
    Apply(0, 0, 0);
  }

  void LoadRoadRider() {
    var model = GD.Load<PackedScene>("res://assets/models/rider/road-rider.glb").Instantiate<Node3D>();
    AddChild(model);
    var parts = model.FindChildren("*", "MeshInstance3D", true, false).Cast<MeshInstance3D>().ToDictionary(m => m.Name.ToString());
    _rearWheel = parts["RearWheel"];
    _frontWheel = parts["FrontWheel"];
    for (var i = 0; i < 2; i++) {
      var side = i == 0 ? "R" : "L";
      _crank[i] = parts["Crank" + side];
      _thigh[i] = parts["Quad" + side];
      _shin[i] = parts["Calf" + side];
      _foot[i] = parts["Shoe" + side];
    }
    // Unique per rig so fading a bot or changing its kit never paints the rest of the pack.
    var bike = Mat(Frame);
    bike.AlbedoColor = Colors.White;
    bike.VertexColorUseAsAlbedo = true;
    bike.Roughness = .41f;
    bike.Metallic = .18f;
    var clothing = Mat(Skin);
    if (clothing.Transparency == BaseMaterial3D.TransparencyEnum.Disabled) {
      // Keep the ghost's translucent tint. On solid riders lift the vertex colours in shade.
      clothing.VertexColorUseAsAlbedo = true;
      clothing.AlbedoColor = Albedo(Colors.White);
      clothing.Emission = Colors.White;
      clothing.EmissionOperator = BaseMaterial3D.EmissionOperatorEnum.Multiply;
    }
    foreach (var part in parts.Values) {
      for (var s = 0; s < part.Mesh.GetSurfaceCount(); s++) {
        var finish = part.Mesh.SurfaceGetMaterial(s).ResourceName;
        part.SetSurfaceOverrideMaterial(s, finish switch {
          "Kit" => Mat(Jersey), "Shell" => Mat(Helmet), "Bike" => bike, "Clothing" => clothing,
          _ => throw new InvalidDataException($"Unknown road rider material {finish}")
        });
      }
    }
  }

  // A flat-shaded copy of a part, its material kept: each face lit by its own normal, turned to the side the part's normals face.
  static ArrayMesh Flat(Mesh mesh) {
    var a = mesh.SurfaceGetArrays(0);
    var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array(); var n = a[(int)Mesh.ArrayType.Normal].AsVector3Array(); var ix = a[(int)Mesh.ArrayType.Index].AsInt32Array();
    var fv = new Vector3[ix.Length]; var fn = new Vector3[ix.Length];
    for (var t = 0; t < ix.Length; t += 3) {
      var f = (v[ix[t + 1]] - v[ix[t]]).Cross(v[ix[t + 2]] - v[ix[t]]).Normalized();
      if (f.Dot(n[ix[t]] + n[ix[t + 1]] + n[ix[t + 2]]) < 0) f = -f;
      for (var k = t; k < t + 3; k++) { fv[k] = v[ix[k]]; fn[k] = f; }
    }
    var arrays = new Godot.Collections.Array(); arrays.Resize((int)Mesh.ArrayType.Max);
    arrays[(int)Mesh.ArrayType.Vertex] = fv; arrays[(int)Mesh.ArrayType.Normal] = fn;
    var flat = new ArrayMesh(); flat.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays); flat.SurfaceSetMaterial(0, mesh.SurfaceGetMaterial(0));
    return flat;
  }

  /// <summary>Pedals at cadenceRpm and rolls at speedMps for dtS.</summary>
  public void Apply(double cadenceRpm, double speedMps, double dtS) => Pose(PackRender.Advance(_crankAngle, cadenceRpm, dtS), speedMps, dtS);

  /// <summary>Sets the cranks at crankRad and rolls the wheels at speedMps for dtS.</summary>
  public void Pose(double crankRad, double speedMps, double dtS) {
    _crankAngle = crankRad;
    _wheelAngle = (_wheelAngle + speedMps / WheelR * dtS) % Mathf.Tau;
    _rearWheel.Rotation = _frontWheel.Rotation = new Vector3(-(float)_wheelAngle, 0, 0); // top of wheel moves toward -Z
    for (var i = 0; i < 2; i++) {
      var side = i == 0 ? 1 : -1; // 0 = right (+X), 1 = left
      var a = (float)_crankAngle + i * Mathf.Pi;
      if (!PackPose) {
        // The cleat stays on the pedal through the ankle's small heel lift on the return stroke.
        var rotation = new Basis(Vector3.Right, -a);
        var cleat = Bb + rotation * new Vector3(side * .104f, CrankLen, 0);
        var pitch = new Basis(Vector3.Right, .135f * Mathf.Sin(a));
        var joint = cleat + pitch * new Vector3(0, .095f, .076f);
        var seat = new Vector3(side * .104f, Hip.Y, Hip.Z);
        var bend = Knee(seat, joint, .44f, .44f, 1);
        _crank[i].Transform = new Transform3D(rotation, Bb);
        _foot[i].Transform = new Transform3D(pitch, cleat);
        _thigh[i].Transform = new Transform3D(new Basis(new Quaternion(Vector3.Up, (bend - seat).Normalized())), seat);
        _shin[i].Transform = new Transform3D(new Basis(new Quaternion(Vector3.Up, (joint - bend).Normalized())), bend);
        continue;
      }
      var pedal = Bb + new Vector3(side * SideX, CrankLen * Mathf.Cos(a), -CrankLen * Mathf.Sin(a));
      var ankle = pedal + new Vector3(0, 0.09f, 0.07f);
      var hip = new Vector3(side * SideX, Hip.Y, Hip.Z);
      var knee = Knee(hip, ankle, Thigh, Shin, 1);
      Limb(_crank[i], Bb + new Vector3(side * SideX, 0, 0), pedal);
      _foot[i].Position = pedal + new Vector3(0, 0.05f, -0.04f);
      Limb(_thigh[i], hip, knee); Limb(_shin[i], knee, ankle);
      var sh = new Vector3(side * 0.17f, Shoulder.Y, Shoulder.Z); var hand = new Vector3(side * 0.20f, Hand.Y, Hand.Z);
      var elbow = Knee(sh, hand, Upper, Fore, -1);
      Limb(_upper[i], sh, elbow); Limb(_fore[i], elbow, hand);
    }
  }

  // Two-bone IK in the YZ plane (x is equal at both ends). Unreachable targets stretch the chain straight.
  static Vector3 Knee(Vector3 root, Vector3 target, float a, float b, int bend) {
    var d = target - root; d.X = 0;
    var len = Mathf.Min(d.Length(), a + b - 0.001f);
    var dir = d.Normalized();
    var x = (len * len + a * a - b * b) / (2 * len); // distance along dir to the knee's foot-of-perpendicular
    var h = Mathf.Sqrt(Mathf.Max(a * a - x * x, 0));
    var perp = new Vector3(0, -dir.Z, dir.Y) * bend;
    return root + dir * x + perp * h;
  }

  static void Limb(MeshInstance3D m, Vector3 a, Vector3 b) {
    m.Position = (a + b) / 2;
    m.Basis = new Basis(new Quaternion(Vector3.Up, (b - a).Normalized()));
  }

  StandardMaterial3D Mat(Color c) {
    if (!_mats.TryGetValue(c, out var m)) _mats[c] = m = NewMat(c == Jersey ? JerseyColor : c);
    return m;
  }

  /// <summary>The material for one part colour (called once per colour, while _Ready builds the model).</summary>
  protected virtual StandardMaterial3D NewMat(Color c) => Paint(new StandardMaterial3D { Roughness = 0.7f }, c);

  /// <summary>The ride's light (the Time of day setting): how far a rider's colours are darkened and its shade lifted.</summary>
  internal static LightRig Light => App.I is { } app ? LightRig.Of(app.Settings) : LightRig.For(null);

  /// <summary>The bike's own colours (frame, tyres, metal): authored, never lifted.</summary>
  internal static bool Bike(Color c) => c == Frame || c == Tyre || c == Metal;

  /// <summary>The material colour for one of a rider's colours: clothes, skin and tints through RiderAlbedo (art bible section 2: capped,
  /// and darker than the colour itself so the sunlit rider keeps it and doesn't bloom), the bike's as authored. The HUD shows the colours.</summary>
  internal static Color Albedo(Color c) {
    if (Bike(c)) return c;
    var l = c.SrgbToLinear(); var (r, g, b) = RiderAlbedo.Of(l.R, l.G, l.B, Light.RiderScale);
    return new Color(r, g, b, l.A).LinearToSrgb();
  }

  /// <summary>Gives a rider material colour <paramref name="c"/>: its Albedo, and for clothes and skin the light's RiderLift of it as
  /// emission (the bounce the world's shade_lift stands for), so a rider in shade or riding into the sun keeps its colour.</summary>
  internal static StandardMaterial3D Paint(StandardMaterial3D m, Color c) {
    m.AlbedoColor = Albedo(c);
    var lift = Bike(c) ? 0 : Light.RiderLift;
    (m.EmissionEnabled, m.Emission, m.EmissionEnergyMultiplier) = (lift > 0, m.AlbedoColor with { A = 1 }, lift);
    return m;
  }

  MeshInstance3D Part(PrimitiveMesh mesh, Color c, Vector3? at = null, Vector3? up = null) {
    mesh.Material = Mat(c);
    var m = new MeshInstance3D { Mesh = mesh, Position = at ?? Vector3.Zero };
    if (up is { } u) m.Basis = new Basis(new Quaternion(Vector3.Up, u));
    AddChild(m);
    return m;
  }

  MeshInstance3D Box(Node parent, Vector3 size, Vector3 at, Color c) {
    var m = new MeshInstance3D { Mesh = new BoxMesh { Size = size, Material = Mat(c) }, Position = at };
    parent.AddChild(m);
    return m;
  }

  static void Tube(Node parent, Vector3 a, Vector3 b, float r, Material mat) {
    var m = new MeshInstance3D { Mesh = new CylinderMesh { TopRadius = r, BottomRadius = r, Height = (b - a).Length(), Material = mat, RadialSegments = 8 } };
    parent.AddChild(m);
    Limb(m, a, b);
  }

  Node3D Wheel(Vector3 axle) {
    var w = new Node3D { Position = axle };
    AddChild(w);
    var tyre = new MeshInstance3D { Mesh = new TorusMesh { InnerRadius = 0.275f, OuterRadius = WheelR, Material = Mat(Tyre), Rings = 24, RingSegments = 8 }, RotationDegrees = new Vector3(0, 0, 90) };
    w.AddChild(tyre);
    for (var i = 0; i < 3; i++)
      w.AddChild(new MeshInstance3D { Mesh = new BoxMesh { Size = new Vector3(0.01f, 0.55f, 0.012f), Material = Mat(Metal) }, RotationDegrees = new Vector3(i * 60, 0, 0) });
    return w;
  }
}
