using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Buildings (merged per 250 m tile per style), trees and railings (MultiMesh per tile), landmark dressing and junction barriers.</summary>
public static class SceneryBuilder {
  const float TileM = 250f, SinkM = 1.5f;
  const float BuildingRange = 1500, TreeRange = 800, RailRange = 400, BarrierRange = 500;

  static readonly string[] Styles = { "nash_stucco", "brick", "modern", "civic" };
  static readonly Color Trunk = new("7a5638"), GreenA = new("5db84a"), GreenB = new("48a34a"), GreenC = new("6cc24f");

  static readonly Material KitMat = new StandardMaterial3D { VertexColorUseAsAlbedo = true, VertexColorIsSrgb = true, Roughness = 1f };
  static readonly Material KitMatNoFog = new StandardMaterial3D { VertexColorUseAsAlbedo = true, VertexColorIsSrgb = true, Roughness = 1f, DisableFog = true };

  // Primitive kit: boxes/spheres/cylinders baked into one vertex-coloured mesh.
  sealed class Kit {
    readonly List<Vector3> _v = new(), _n = new();
    readonly List<Color> _c = new();
    readonly List<int> _i = new();
    public Kit Add(Mesh m, Vector3 pos, Color c, Vector3? scale = null) {
      var a = m.SurfaceGetArrays(0);
      var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
      var n = a[(int)Mesh.ArrayType.Normal].AsVector3Array();
      var idx = a[(int)Mesh.ArrayType.Index].AsInt32Array();
      var s = scale ?? Vector3.One; var off = _v.Count;
      for (var k = 0; k < v.Length; k++) { _v.Add(v[k] * s + pos); _n.Add((n[k] / s).Normalized()); _c.Add(c); }
      foreach (var i in idx) _i.Add(i + off);
      return this;
    }
    public Kit Box(Vector3 size, Vector3 pos, Color c) => Add(new BoxMesh { Size = size }, pos, c);
    public Kit Ball(float r, Vector3 pos, Color c, float sy = 1f) => Add(new SphereMesh { Radius = r, Height = 2 * r, RadialSegments = 10, Rings = 5 }, pos, c, new Vector3(1, sy, 1));
    public Kit Cyl(float rTop, float rBot, float h, Vector3 pos, Color c, int seg = 10) => Add(new CylinderMesh { TopRadius = rTop, BottomRadius = rBot, Height = h, RadialSegments = seg, Rings = 1 }, pos, c);
    public ArrayMesh Build(Material mat) {
      var arrays = new Godot.Collections.Array();
      arrays.Resize((int)Mesh.ArrayType.Max);
      arrays[(int)Mesh.ArrayType.Vertex] = _v.ToArray();
      arrays[(int)Mesh.ArrayType.Normal] = _n.ToArray();
      arrays[(int)Mesh.ArrayType.Color] = _c.ToArray();
      arrays[(int)Mesh.ArrayType.Index] = _i.ToArray();
      var mesh = new ArrayMesh();
      mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
      mesh.SurfaceSetMaterial(0, mat);
      return mesh;
    }
  }

  // Unit-height trees (origin at the foot); instances scale uniformly by height_m.
  static ArrayMesh[] TreeMeshes() => new[] {
    new Kit().Cyl(0.03f, 0.04f, 0.4f, new(0, 0.2f, 0), Trunk, 6).Ball(0.3f, new(0, 0.62f, 0), GreenA, 1.15f).Build(KitMat),
    new Kit().Cyl(0.03f, 0.045f, 0.45f, new(0, 0.22f, 0), Trunk, 6).Ball(0.27f, new(0, 0.55f, 0), GreenB).Ball(0.2f, new(0.12f, 0.8f, 0.05f), GreenB).Ball(0.2f, new(-0.1f, 0.74f, -0.08f), GreenC).Build(KitMat),
    new Kit().Cyl(0.025f, 0.04f, 0.35f, new(0, 0.18f, 0), Trunk, 6).Ball(0.26f, new(0, 0.45f, 0), GreenC, 0.9f).Ball(0.22f, new(0.02f, 0.68f, 0), GreenA, 1.1f).Ball(0.15f, new(0, 0.9f, 0), GreenB).Build(KitMat),
  };

  static ArrayMesh RailingMesh() {
    var k = new Kit(); var black = new Color("1c1c1f");
    k.Box(new(2, 0.05f, 0.05f), new(0, 1.15f, 0), black).Box(new(2, 0.04f, 0.04f), new(0, 0.25f, 0), black);
    foreach (var x in new[] { -0.95f, 0.95f }) k.Box(new(0.07f, 1.2f, 0.07f), new(x, 0.6f, 0), black);
    for (var i = 0; i < 9; i++) k.Box(new(0.025f, 1.0f, 0.025f), new(-0.8f + i * 0.2f, 0.65f, 0), black);
    return k.Build(KitMat);
  }

  static ArrayMesh BarrierMesh(float width) {
    var k = new Kit(); var white = new Color("f4f4f0"); var red = new Color("d63a2f");
    var n = Math.Max(4, (int)(width / 1.2f)) & ~1; var seg = width / n;
    for (var i = 0; i < n; i++) k.Box(new(seg, 0.22f, 0.08f), new(-width / 2 + seg * (i + 0.5f), 0.95f, 0), i % 2 == 0 ? white : red);
    for (var i = 0; i < n; i++) k.Box(new(seg, 0.22f, 0.08f), new(-width / 2 + seg * (i + 0.5f), 0.6f, 0), i % 2 == 0 ? red : white);
    foreach (var x in new[] { -width / 2, width / 2 }) k.Box(new(0.12f, 1.2f, 0.12f), new(x, 0.6f, 0), white);
    return k.Build(KitMat);
  }

  static (int, int) Tile(float x, float z) => ((int)MathF.Floor(x / TileM), (int)MathF.Floor(z / TileM));
  static Vector3 TileCentre((int, int) t) => new((t.Item1 + 0.5f) * TileM, 0, (t.Item2 + 0.5f) * TileM);

  static void Multi(Node parent, string name, Mesh mesh, List<Transform3D> xf, Vector3 centre, float range) {
    var mm = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = mesh, InstanceCount = xf.Count };
    for (var i = 0; i < xf.Count; i++) mm.SetInstanceTransform(i, new Transform3D(xf[i].Basis, xf[i].Origin - centre));
    parent.AddChild(new MultiMeshInstance3D { Name = name, Multimesh = mm, Position = centre, VisibilityRangeEnd = range, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
  }

  static (double e, double n) Centroid(double[][] ring) => (ring.Average(p => p[0]), ring.Average(p => p[1]));

  public static void Build(Node3D root, WorldData world, Heightmap hm) {
    var sw = Stopwatch.StartNew();
    double oe = world.Origin.E, on = world.Origin.N;
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
    var scenery = new Node3D { Name = "Scenery" };
    root.AddChild(scenery);

    // Buildings: per tile per style. Dressed landmarks are replaced by Dressing models.
    var buildings = new Node3D { Name = "Buildings" };
    scenery.AddChild(buildings);
    var buckets = new Dictionary<((int, int), string), List<MeshData>>();
    Building? mosque = null, tower = null;
    foreach (var b in world.Buildings) {
      if (b.Name == "London Central Mosque") { mosque = b; continue; }
      if (b.Name == "BT Tower") { tower = b; continue; }
      var fp = b.Footprint.Select(p => { var v = WorldFrame.ToLocal(p[0], p[1], 0, oe, on); return new System.Numerics.Vector2(v.X, v.Z); }).ToList();
      if (fp.Count < 3) continue;
      var key = (Tile(fp.Average(p => p.X), fp.Average(p => p.Y)), Styles.Contains(b.Style) ? b.Style : "brick");
      if (!buckets.TryGetValue(key, out var l)) buckets[key] = l = new();
      l.Add(MeshBuilders.Extrude(fp, (float)b.BaseH - SinkM, (float)b.HeightM + SinkM));
    }
    var mats = Styles.ToDictionary(s => s, s => GD.Load<Material>($"res://style/materials/building_{s}.tres"));
    foreach (var (k, l) in buckets) {
      var mesh = MeshConvert.ToArrayMesh(MeshBuilders.Merge(l), mats[k.Item2], out var centre);
      buildings.AddChild(new MeshInstance3D { Name = $"B_{k.Item1.Item1}_{k.Item1.Item2}_{k.Item2}", Mesh = mesh, Position = centre, VisibilityRangeEnd = BuildingRange });
    }
    GD.Print($"[scenery] buildings {sw.ElapsedMilliseconds} ms ({buckets.Count} tile/style meshes)");

    // Trees: bucket by height; one MultiMesh per tile per type.
    var trees = new Node3D { Name = "Trees" };
    scenery.AddChild(trees);
    var treeMeshes = TreeMeshes();
    var tb = new Dictionary<((int, int), int), List<Transform3D>>();
    foreach (var t in world.Trees) {
      var ht = (float)t[3]; var p = L(t[0], t[1], t[2]);
      var type = ht < 9.5f ? 0 : ht < 12.5f ? 1 : 2;
      var rot = (float)(((int)(t[0] * 7.3 + t[1] * 3.1) & 1023) / 1024.0 * Math.Tau);   // deterministic from position
      var key = (Tile(p.X, p.Z), type);
      if (!tb.TryGetValue(key, out var l)) tb[key] = l = new();
      l.Add(new Transform3D(Basis.FromEuler(new Vector3(0, rot, 0)).Scaled(Vector3.One * ht), p));
    }
    foreach (var (k, l) in tb) Multi(trees, $"Tr_{k.Item1.Item1}_{k.Item1.Item2}_{k.Item2}", treeMeshes[k.Item2], l, TileCentre(k.Item1), TreeRange);
    GD.Print($"[scenery] trees {sw.ElapsedMilliseconds} ms ({world.Trees.Length} trees, {tb.Count} multimeshes)");

    // Railings: a segment every ~2 m along each run, yawed to the run direction.
    var rails = new Node3D { Name = "Railings" };
    scenery.AddChild(rails);
    var railMesh = RailingMesh();
    var rb = new Dictionary<(int, int), List<Transform3D>>();
    var nRail = 0;
    foreach (var run in world.Railings) {
      var pts = run.Select(p => L(p[0], p[1], p[2])).ToList();
      for (var i = 0; i + 1 < pts.Count; i++) {
        var a = pts[i]; var d = pts[i + 1] - a; var len = new Vector3(d.X, 0, d.Z).Length();
        if (len < 0.1f) continue;
        var basis = Basis.FromEuler(new Vector3(0, MathF.Atan2(-d.Z, d.X), 0));
        var count = Math.Max(1, (int)MathF.Round(len / 2f));
        for (var s = 0; s < count; s++) {
          var pos = a + d * ((s + 0.5f) / count);
          var key = Tile(pos.X, pos.Z);
          if (!rb.TryGetValue(key, out var l)) rb[key] = l = new();
          l.Add(new Transform3D(basis.Scaled(new Vector3(len / count / 2f, 1, 1)), pos)); nRail++;   // stretch so the run has no gaps
        }
      }
    }
    foreach (var (k, l) in rb) Multi(rails, $"Rail_{k.Item1}_{k.Item2}", railMesh, l, TileCentre(k), RailRange);
    GD.Print($"[scenery] railings {sw.ElapsedMilliseconds} ms ({nRail} segments)");

    // Junction barriers: non-rideable road ends within 10 m of the Outer Circle get a striped barrier set back across the side road.
    var barriers = new Node3D { Name = "Barriers" };
    scenery.AddChild(barriers);
    var loops = world.Roads.Where(r => r.Rideable).Select(r => r.Points.Select(p => L(p[0], p[1], p[2])).ToList()).ToList();
    float DistToLoop(Vector3 p) {
      var best = float.MaxValue;
      var q = new Vector2(p.X, p.Z);
      foreach (var pts in loops)
        for (var i = 0; i + 1 < pts.Count; i++) {
          var a = new Vector2(pts[i].X, pts[i].Z); var ab = new Vector2(pts[i + 1].X, pts[i + 1].Z) - a;
          var t = ab.LengthSquared() < 1e-6f ? 0 : Mathf.Clamp((q - a).Dot(ab) / ab.LengthSquared(), 0, 1);
          best = Math.Min(best, q.DistanceTo(a + ab * t));
        }
      return best;
    }
    var bxf = new Dictionary<float, List<Transform3D>>();   // keyed by road width
    foreach (var r in world.Roads.Where(r => !r.Rideable)) {
      var pts = r.Points.Select(p => L(p[0], p[1], p[2])).ToList();
      if (pts.Count < 2) continue;
      var w = MathF.Round((float)(r.WidthM > 0 ? r.WidthM : 6));
      for (var end = 0; end < 2; end++) {
        var seq = end == 0 ? pts : Enumerable.Reverse(pts).ToList();
        if (DistToLoop(seq[0]) > 10f) continue;
        var want = 12f; var pos = seq[^1]; var dir = seq[^1] - seq[^2];   // walk 12 m in from the junction
        for (var i = 0; i + 1 < seq.Count; i++) {
          var seg = seq[i + 1] - seq[i]; var sl = seg.Length(); dir = seg;
          if (sl < 1e-4f) continue;
          if (want <= sl) { pos = seq[i] + seg / sl * want; break; }
          want -= sl; pos = seq[i + 1];
        }
        var yaw = MathF.Atan2(-dir.Z, dir.X) + MathF.PI / 2;   // length axis across the road
        if (!bxf.TryGetValue(w, out var l)) bxf[w] = l = new();
        l.Add(new Transform3D(Basis.FromEuler(new Vector3(0, yaw, 0)), new Vector3(pos.X, pos.Y + 0.1f, pos.Z)));
      }
    }
    var nb = 0;
    foreach (var (w, l) in bxf) {
      Multi(barriers, $"Barrier_w{w}", BarrierMesh(w), l, new Vector3(l.Average(t => t.Origin.X), 0, l.Average(t => t.Origin.Z)), BarrierRange);
      nb += l.Count;
    }
    GD.Print($"[scenery] barriers {sw.ElapsedMilliseconds} ms ({nb})");

    // Landmark dressing.
    var dressing = new Node3D { Name = "Dressing" };
    scenery.AddChild(dressing);
    if (mosque is not null) Mosque(dressing, mosque, L);
    if (tower is not null) BtTower(dressing, tower, L);
    Aviary(dressing, hm, L);
    GD.Print($"[scenery] complete {sw.ElapsedMilliseconds} ms");
  }

  static Node3D Landmark(Node parent, string name, double e, double n, double h, Func<double, double, double, Vector3> L) {
    var node = new Node3D { Name = name, Position = L(e, n, h) };
    node.SetMeta("bng_e", e); node.SetMeta("bng_n", n);
    parent.AddChild(node);
    return node;
  }

  static void Mosque(Node parent, Building b, Func<double, double, double, Vector3> L) {
    var (e, n) = Centroid(b.Footprint);
    var node = Landmark(parent, "LondonCentralMosque", e, n, b.BaseH, L);
    var cream = new Color("f1ead8"); var gold = new Color("e0b43c"); var white = new Color("f7f5ee");
    var k = new Kit()
      .Box(new(34, 11, 30), new(0, 5f, 0), cream).Box(new(36, 0.8f, 32), new(0, 11.2f, 0), white)
      .Cyl(8.5f, 9f, 3f, new(0, 13f, 0), cream, 16).Ball(9f, new(0, 14.2f, 0), gold, 0.9f).Cyl(0.3f, 0.3f, 4f, new(0, 24f, 0), gold, 6).Ball(0.7f, new(0, 26.3f, 0), gold)
      .Cyl(1.6f, 1.9f, 38f, new(22, 19f, -14), white, 12).Cyl(2.4f, 2.4f, 0.8f, new(22, 33f, -14), white, 12)   // minaret
      .Cyl(1.3f, 1.5f, 6f, new(22, 41f, -14), white, 12).Cyl(0.05f, 1.3f, 5f, new(22, 46.5f, -14), gold, 12);
    node.AddChild(new MeshInstance3D { Name = "Mesh", Mesh = k.Build(KitMat), Rotation = new Vector3(0, FootprintYaw(b), 0) });
  }

  // Long-edge direction of the footprint, so the hall lines up with the real plot.
  static float FootprintYaw(Building b) {
    double best = 0, bl = 0;
    for (var i = 0; i < b.Footprint.Length; i++) {
      var p = b.Footprint[i]; var q = b.Footprint[(i + 1) % b.Footprint.Length];
      var l = Math.Sqrt((q[0] - p[0]) * (q[0] - p[0]) + (q[1] - p[1]) * (q[1] - p[1]));
      if (l > bl) { bl = l; best = Math.Atan2(-(q[1] - p[1]), q[0] - p[0]); }   // local x east, z = -north
    }
    return (float)best;
  }

  static void BtTower(Node parent, Building b, Func<double, double, double, Vector3> L) {
    var (e, n) = Centroid(b.Footprint);
    var node = Landmark(parent, "BTTower", e, n, b.BaseH, L);
    var grey = new Color("d6dae0"); var glass = new Color("5d7690"); var white = new Color("f4f4f2");
    var k = new Kit()
      .Cyl(4.2f, 5.5f, 112f, new(0, 56f, 0), grey, 14)
      .Cyl(8.2f, 8.2f, 7f, new(0, 116f, 0), white, 16)               // dish gallery
      .Cyl(6.8f, 8f, 4f, new(0, 121f, 0), glass, 16)
      .Cyl(8.2f, 6.5f, 8f, new(0, 127f, 0), grey, 16)
      .Cyl(5.2f, 5.2f, 12f, new(0, 137f, 0), glass, 16)              // restaurant band
      .Cyl(4.2f, 4.2f, 25f, new(0, 155.5f, 0), grey, 14)
      .Cyl(0.5f, 1.4f, 20f, new(0, 178f, 0), white, 8)               // mast
      .Cyl(0.1f, 0.5f, 10f, new(0, 193f, 0), white, 6);
    node.AddChild(new MeshInstance3D { Name = "Mesh", Mesh = k.Build(KitMatNoFog) });
  }

  static void Aviary(Node parent, Heightmap hm, Func<double, double, double, Vector3> L) {
    // ponytail: no Snowdon Aviary feature in the OSM extract; fixed BNG fallback.
    const double e = 527930, n = 183700;
    var node = Landmark(parent, "SnowdonAviary", e, n, hm.HeightAt(e, n), L);
    var grey = new Color("aab2bd"); var dark = new Color("6b737e");
    var k = new Kit()
      .Cyl(0.0f, 14f, 9f, new(-6, 4.5f, 0), grey, 8).Cyl(0.0f, 16f, 13f, new(6, 6.5f, 2), grey, 8).Cyl(0.0f, 11f, 7f, new(0, 3.5f, -9), grey, 8);
    foreach (var (x, z, h) in new[] { (-6f, 0f, 14f), (6f, 2f, 19f), (0f, -9f, 11f) }) k.Cyl(0.12f, 0.2f, h, new(x, h / 2, z), dark, 6);
    node.AddChild(new MeshInstance3D { Name = "Mesh", Mesh = k.Build(KitMat) });
  }
}
