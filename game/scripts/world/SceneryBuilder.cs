using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Buildings (merged per 250 m tile per style), trees (swaying) and railings (MultiMesh per tile), landmark dressing, junction barriers,
/// park furniture and lamp-post banners.</summary>
public static class SceneryBuilder {
  const float TileM = 250f;
  const float SinkM = 1.5f;   // walls start this far below base_h; pushed to building.gdshader as sink_m so the window grid stays aligned
  const float BuildingRange = 1500, TreeRange = 800, RailRange = 400, BarrierRange = 500, PropRange = 350;
  const float BannerW = 0.7f;

  static readonly string[] Styles = { "nash_stucco", "brick", "modern", "civic" };

  /// <summary>A w x h m cloth (a subdivided quad, pinned along its left edge: UV.x = 0) in the flag_wave shader; amp = wave at the free edge, m.</summary>
  internal static QuadMesh Cloth(float w, float h, int segW, int segH, float amp) {
    var mat = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/flag_wave.gdshader") };
    mat.SetShaderParameter("width_m", w); mat.SetShaderParameter("amplitude", amp);
    return new QuadMesh { Size = new Vector2(w, h), SubdivideWidth = segW, SubdivideDepth = segH, Material = mat };
  }

  // Trees sway: each imported surface gets the foliage_sway shader with its own albedo (the three trees share their leaf and wood colours).
  static void Sway(ArrayMesh[] meshes) {
    var shader = GD.Load<Shader>("res://style/shaders/foliage_sway.gdshader");
    var mats = new Dictionary<Color, ShaderMaterial>();
    foreach (var m in meshes)
      for (var s = 0; s < m.GetSurfaceCount(); s++) {
        if (m.SurfaceGetMaterial(s) is not BaseMaterial3D bm) continue;
        if (!mats.TryGetValue(bm.AlbedoColor, out var sm)) {
          mats[bm.AlbedoColor] = sm = new ShaderMaterial { Shader = shader };
          sm.SetShaderParameter("albedo", bm.AlbedoColor); sm.SetShaderParameter("wind_dir", new Vector2(SkyLife.Wind.X, SkyLife.Wind.Z));
        }
        m.SurfaceSetMaterial(s, sm);
      }
  }

  internal static readonly Material KitMat = new StandardMaterial3D { VertexColorUseAsAlbedo = true, VertexColorIsSrgb = true, Roughness = 1f };
  static readonly Material KitMatNoFog = new StandardMaterial3D { VertexColorUseAsAlbedo = true, VertexColorIsSrgb = true, Roughness = 1f, DisableFog = true };

  // Primitive kit: boxes/spheres/cylinders baked into one vertex-coloured mesh (the gantry uses it too).
  internal sealed class Kit {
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

  static ArrayMesh GatePiersMesh(float width) {
    var k = new Kit(); var stone = new Color("e6dcc6"); var cap = new Color("cfc4ab");
    foreach (var x in new[] { -width / 2 - 0.9f, width / 2 + 0.9f })
      k.Box(new(0.9f, 3f, 0.9f), new(x, 1.5f, 0), stone).Box(new(1.2f, 0.3f, 1.2f), new(x, 3.15f, 0), cap).Box(new(0.6f, 0.4f, 0.6f), new(x, 3.5f, 0), stone);
    return k.Build(KitMat);
  }

  // Deterministic position hash (replaces a Random so worlds are identical run to run).
  static int Hash(double e, double n) { unchecked { var h = (long)(e * 131.0) * 73856093L ^ (long)(n * 131.0) * 19349663L; h ^= h >> 15; h *= 0x2c1b3c6dL; h ^= h >> 12; return (int)(h & 0x7fffffff); } }

  static (int, int) Tile(float x, float z) => ((int)MathF.Floor(x / TileM), (int)MathF.Floor(z / TileM));
  static Vector3 TileCentre((int, int) t) => new((t.Item1 + 0.5f) * TileM, 0, (t.Item2 + 0.5f) * TileM);

  static void Multi(Node parent, string name, Mesh mesh, List<Transform3D> xf, Vector3 centre, float range) {
    var mm = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = mesh, InstanceCount = xf.Count };
    for (var i = 0; i < xf.Count; i++) mm.SetInstanceTransform(i, new Transform3D(xf[i].Basis, xf[i].Origin - centre));
    parent.AddChild(new MultiMeshInstance3D { Name = name, Multimesh = mm, Position = centre, VisibilityRangeEnd = range, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
  }

  static (double e, double n) Centroid(double[][] ring) => (ring.Average(p => p[0]), ring.Average(p => p[1]));

  /// <param name="banners">Lamp-post banners (World detail Medium and High).</param>
  /// <returns>Where the benches stand (local): walkers stop at some of them.</returns>
  public static List<Vector3> Build(Node3D root, WorldData world, Heightmap hm, bool banners = true) {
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
    foreach (var m in mats.Values) ((ShaderMaterial)m).SetShaderParameter("sink_m", SinkM);
    foreach (var (k, l) in buckets) {
      var mesh = MeshConvert.ToArrayMesh(MeshBuilders.Merge(l), mats[k.Item2], out var centre);
      buildings.AddChild(new MeshInstance3D { Name = $"B_{k.Item1.Item1}_{k.Item1.Item2}_{k.Item2}", Mesh = mesh, Position = centre, VisibilityRangeEnd = BuildingRange });
    }
    GD.Print($"[scenery] buildings {sw.ElapsedMilliseconds} ms ({buckets.Count} tile/style meshes)");

    // Trees: round deciduous pack models chosen by height bucket; seeded yaw and +-15 % scale; one MultiMesh per tile per model.
    var trees = new Node3D { Name = "Trees" };
    scenery.AddChild(trees);
    var treeMeshes = new[] { "tree_a", "tree_b", "tree_c" }.Select(n => AssetLibrary.Load(n, height: 1f, tint: new Color(1.0f, 1.45f, 1.0f))).ToArray();
    Sway(treeMeshes);
    var tb = new Dictionary<((int, int), int), List<Transform3D>>();
    foreach (var t in world.Trees) {
      var ht = (float)t[3]; var p = L(t[0], t[1], t[2]);
      var seed = Hash(t[0], t[1]);
      var type = ht < 9.5f ? 0 : ht < 12.5f ? 1 : 2;
      var rot = (seed >> 8 & 1023) / 1024f * MathF.Tau;
      var sc = ht * (0.85f + 0.3f * ((seed >> 20 & 255) / 255f));
      var key = (Tile(p.X, p.Z), type);
      if (!tb.TryGetValue(key, out var l)) tb[key] = l = new();
      l.Add(new Transform3D(Basis.FromEuler(new Vector3(0, rot, 0)).Scaled(Vector3.One * sc), p));
    }
    foreach (var (k, l) in tb) Multi(trees, $"Tr_{k.Item1.Item1}_{k.Item1.Item2}_{k.Item2}", treeMeshes[k.Item2], l, TileCentre(k.Item1), TreeRange);
    GD.Print($"[scenery] trees {sw.ElapsedMilliseconds} ms ({world.Trees.Length} trees, {tb.Count} multimeshes)");

    // Railings: a segment every ~2 m along each run, yawed to the run direction.
    var rails = new Node3D { Name = "Railings" };
    scenery.AddChild(rails);
    var railMesh = AssetLibrary.Load("fence", width: 2f);   // 2 m section; only X is stretched (before the yaw), so no shear
    var rb = new Dictionary<(int, int), List<Transform3D>>();
    var nRail = 0;
    foreach (var run in world.Railings) {
      var pts = run.Select(p => L(p[0], p[1], p[2])).ToList();
      for (var i = 0; i + 1 < pts.Count; i++) {
        var a = pts[i]; var d = pts[i + 1] - a; var len = new Vector3(d.X, 0, d.Z).Length();
        if (len < 0.1f) continue;
        var yaw = Basis.FromEuler(new Vector3(0, MathF.Atan2(-d.Z, d.X), 0));
        var count = Math.Max(1, (int)MathF.Round(len / 2f));
        for (var s = 0; s < count; s++) {
          var pos = a + d * ((s + 0.5f) / count);
          var key = Tile(pos.X, pos.Z);
          if (!rb.TryGetValue(key, out var l)) rb[key] = l = new();
          l.Add(new Transform3D(yaw * Basis.FromScale(new Vector3(len / count / 2f, 1.3f, 1)), pos)); nRail++;   // stretch along the run so it has no gaps
        }
      }
    }
    foreach (var (k, l) in rb) Multi(rails, $"Rail_{k.Item1}_{k.Item2}", railMesh, l, TileCentre(k), RailRange);
    GD.Print($"[scenery] railings {sw.ElapsedMilliseconds} ms ({nRail} segments)");

    // Junction barriers: non-rideable road ends within 10 m of the Outer Circle get a striped barrier set back across the side road.
    var barriers = new Node3D { Name = "Barriers" };
    scenery.AddChild(barriers);
    // Loop segments in a 25 m spatial hash (each segment registered in every cell its bbox touches).
    const float Cell = 25f;
    var segs = new List<(Vector2 a, Vector2 b)>();
    var hash = new Dictionary<(int, int), List<int>>();
    foreach (var r in world.Roads.Where(r => r.Rideable)) {
      var pts = r.Points.Select(p => L(p[0], p[1], p[2])).ToList();
      for (var i = 0; i + 1 < pts.Count; i++) {
        var a = new Vector2(pts[i].X, pts[i].Z); var b = new Vector2(pts[i + 1].X, pts[i + 1].Z);
        var idx = segs.Count; segs.Add((a, b));
        for (var cx = (int)MathF.Floor(Math.Min(a.X, b.X) / Cell); cx <= (int)MathF.Floor(Math.Max(a.X, b.X) / Cell); cx++)
          for (var cz = (int)MathF.Floor(Math.Min(a.Y, b.Y) / Cell); cz <= (int)MathF.Floor(Math.Max(a.Y, b.Y) / Cell); cz++) {
            if (!hash.TryGetValue((cx, cz), out var l)) hash[(cx, cz)] = l = new();
            l.Add(idx);
          }
      }
    }
    bool NearLoop(Vector3 p, float radius = 10f) {
      var q = new Vector2(p.X, p.Z); int cx = (int)MathF.Floor(q.X / Cell), cz = (int)MathF.Floor(q.Y / Cell);
      for (var dx = -1; dx <= 1; dx++)
        for (var dz = -1; dz <= 1; dz++)
          if (hash.TryGetValue((cx + dx, cz + dz), out var l))
            foreach (var i in l) {
              var (a, b) = segs[i]; var ab = b - a;
              var t = ab.LengthSquared() < 1e-6f ? 0 : Mathf.Clamp((q - a).Dot(ab) / ab.LengthSquared(), 0, 1);
              if (q.DistanceTo(a + ab * t) <= radius) return true;
            }
      return false;
    }
    var bxf = new Dictionary<(int, int), List<Transform3D>>();   // per tile; pack barrier units laid side by side across the road
    var barrierMesh = AssetLibrary.Load("barrier", width: 2.4f);
    var barrierW = barrierMesh.GetAabb().Size.X;
    var gxf = new Dictionary<((int, int), float), List<Transform3D>>();   // gate piers, same keys
    foreach (var r in world.Roads.Where(r => !r.Rideable)) {
      if (r.Points.Length < 2) continue;
      var w = MathF.Round((float)(r.WidthM > 0 ? r.WidthM : 6));
      var isGate = (r.Name ?? "").EndsWith(" Gate");
      for (var end = 0; end < 2; end++) {
        var e0 = r.Points[end == 0 ? 0 : ^1];
        if (!NearLoop(L(e0[0], e0[1], e0[2]))) continue;   // lazy: only the endpoint is converted before the test
        var seq = r.Points.Select(p => L(p[0], p[1], p[2])).ToList();
        if (end == 1) seq.Reverse();
        var want = 12f; var pos = seq[^1]; var dir = seq[^1] - seq[^2];   // walk 12 m in from the junction
        for (var i = 0; i + 1 < seq.Count; i++) {
          var seg = seq[i + 1] - seq[i]; var sl = seg.Length(); dir = seg;
          if (sl < 1e-4f) continue;
          if (want <= sl) { pos = seq[i] + seg / sl * want; break; }
          want -= sl; pos = seq[i + 1];
        }
        if (NearLoop(pos, 4f)) continue;   // road runs along the loop (parallel path): not a junction
        var yaw = MathF.Atan2(-dir.Z, dir.X) + MathF.PI / 2;   // length axis across the road
        var xf = new Transform3D(Basis.FromEuler(new Vector3(0, yaw, 0)), new Vector3(pos.X, pos.Y + 0.1f, pos.Z));
        var bkey = Tile(pos.X, pos.Z);
        if (!bxf.TryGetValue(bkey, out var bl)) bxf[bkey] = bl = new();
        var nb = Math.Max(1, (int)MathF.Ceiling(w / barrierW));
        for (var u = 0; u < nb; u++) bl.Add(xf * new Transform3D(Basis.Identity, new Vector3((u + 0.5f) / nb * w - w / 2, 0, 0)) * new Transform3D(Basis.FromScale(new Vector3(w / nb / barrierW, 1, 1)), Vector3.Zero));
        var key = (bkey, w);
        if (isGate) { if (!gxf.TryGetValue(key, out var gl)) gxf[key] = gl = new(); gl.Add(xf); }
      }
    }
    var gateMeshes = new Dictionary<float, ArrayMesh>();
    foreach (var (k, l) in bxf) Multi(barriers, $"Barrier_{k.Item1}_{k.Item2}", barrierMesh, l, TileCentre(k), BarrierRange);
    foreach (var (k, l) in gxf) {
      if (!gateMeshes.TryGetValue(k.Item2, out var gm)) gateMeshes[k.Item2] = gm = GatePiersMesh(k.Item2);
      Multi(barriers, $"Gate_{k.Item1.Item1}_{k.Item1.Item2}_w{k.Item2}", gm, l, TileCentre(k.Item1), BarrierRange);
    }
    GD.Print($"[scenery] barriers {sw.ElapsedMilliseconds} ms ({bxf.Values.Sum(l => l.Count)} barrier units, {gxf.Values.Sum(l => l.Count)} gates)");

    // Park-side furniture along the Outer Circle (clockwise, so the park is on the right of travel): street lights, bushes, bench + bin pairs.
    var furniture = new Node3D { Name = "Furniture" };
    scenery.AddChild(furniture);
    var info = world.Terrain;
    var landcover = Godot.FileAccess.GetFileAsBytes($"res://world_data/{world.Area}/{world.Landcover.File}");
    bool Is(double e, double n, params byte[] classes) {
      int c = (int)((e - info.E0) / info.CellM + 0.5), r = (int)((n - info.N0) / info.CellM + 0.5);
      return c >= 0 && r >= 0 && c < info.Cols && r < info.Rows && Array.IndexOf(classes, landcover[r * info.Cols + c]) >= 0;
    }
    var loop = world.Roads.First(r => r.Rideable && r.Closed);
    var halfRoad = (float)(loop.WidthM > 0 ? loop.WidthM : 7) / 2;
    var lightMesh = AssetLibrary.Load("streetlight", height: 5.5f);
    var benchMesh = AssetLibrary.Load("bench", width: 1.8f);
    var binMesh = AssetLibrary.Load("bin", height: 1.0f);
    var bushMeshes = new[] { "bush_a", "bush_b" }.Select(n => AssetLibrary.Load(n, width: 1.8f, tint: new Color(1.0f, 1.5f, 1.1f))).ToArray();
    var lights = new Dictionary<(int, int), List<Transform3D>>(); var benches = new Dictionary<(int, int), List<Transform3D>>(); var bins = new Dictionary<(int, int), List<Transform3D>>();
    var flags = new Dictionary<(int, int), List<Transform3D>>(); var line = new Polyline(loop.Points);
    // A banner hangs from brackets on the post below the lamp arm: pole edge at the post (light-local z: post centre + radius), free edge
    // toward the road (+Z), face to the traffic.
    var onPost = new Transform3D(new Basis(Vector3.Back, Vector3.Up, Vector3.Left), new Vector3(0, 3.3f, lightMesh.GetAabb().Position.Z + 0.2f + 0.15f + BannerW / 2));
    var bushes = new Dictionary<((int, int), int), List<Transform3D>>();
    void Put<K>(Dictionary<K, List<Transform3D>> d, K key, Transform3D xf) where K : notnull { if (!d.TryGetValue(key, out var l)) d[key] = l = new(); l.Add(xf); }
    // Point beside the loop: off m to the right of the centreline (EN tangent (te,tn) -> right (tn,-te)); yaw so the model's -Z faces the road.
    (Vector3 pos, Basis face) Beside(double e, double n, double te, double tn, float off, float along = 0) {
      var e2 = e + tn * off + te * along; var n2 = n - te * off + tn * along;
      var pos = L(e2, n2, hm.HeightAt(e2, n2));
      var toRoad = new Vector3((float)-tn, 0, (float)-te);   // local: x = east, z = -north; EN direction back to the centreline is (-tn, te)
      return (pos, Basis.LookingAt(toRoad, Vector3.Up));
    }
    double dist = 0, nextLight = 10, nextBush = 3, nextBench = 100;
    for (var i = 0; i + 1 < loop.Points.Length; i++) {
      var a = loop.Points[i]; var b = loop.Points[i + 1];
      var seg = Math.Sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]));
      if (seg < 1e-4) continue;
      double te = (b[0] - a[0]) / seg, tn = (b[1] - a[1]) / seg;
      for (; nextLight < dist + seg; nextLight += 35) {
        var f = nextLight - dist; var (pos, face) = Beside(a[0] + te * f, a[1] + tn * f, te, tn, halfRoad + 1.5f);
        if (!Is(a[0] + te * f + tn * (halfRoad + 1.5), a[1] + tn * f - te * (halfRoad + 1.5), 1, 3)) continue;   // grass or wood only
        var light = new Transform3D(face.Rotated(Vector3.Up, MathF.PI), pos);   // model's arm points +Z
        Put(lights, Tile(pos.X, pos.Z), light);
        // banners: on the post nearest each 120 m mark (posts are 35 m apart, so exactly one is within 17.5 m), on straights only
        if (banners && Math.Abs(nextLight - Math.Round(nextLight / 120) * 120) < 17.5 && line.TurnRad(nextLight, 30) < 0.1) Put(flags, Tile(pos.X, pos.Z), light * onPost);
      }
      for (; nextBush < dist + seg; nextBush += 8) {
        var f = nextBush - dist; var h = Hash(a[0] + te * f, a[1] + tn * f);
        var off = halfRoad + 2f + (h & 1023) / 1023f * 13f;
        var e2 = a[0] + te * f + tn * off; var n2 = a[1] + tn * f - te * off;
        if (!Is(e2, n2, 1)) continue;
        var pos = L(e2, n2, hm.HeightAt(e2, n2)); var sc = 0.8f + 0.7f * ((h >> 10 & 255) / 255f);
        var type = h >> 18 & 1;
        Put(bushes, (Tile(pos.X, pos.Z), type), new Transform3D(Basis.FromEuler(new Vector3(0, (h >> 19 & 1023) / 1024f * MathF.Tau, 0)).Scaled(Vector3.One * sc), pos));
      }
      for (; nextBench < dist + seg; nextBench += 200) {
        var f = nextBench - dist; var e0 = a[0] + te * f; var n0 = a[1] + tn * f;
        if (!Is(e0 + tn * (halfRoad + 2.5), n0 - te * (halfRoad + 2.5), 1, 3)) continue;
        var (bp, bf) = Beside(e0, n0, te, tn, halfRoad + 2.5f);
        Put(benches, Tile(bp.X, bp.Z), new Transform3D(bf, bp));
        var (np, nf) = Beside(e0, n0, te, tn, halfRoad + 2.5f, 2.2f);
        Put(bins, Tile(np.X, np.Z), new Transform3D(nf, np));
      }
      dist += seg;
    }
    // Gates: one bench and one bin on the park side of each pier pair (the side nearer the loop's centre); bench faces the Outer Circle.
    var loopL = loop.Points.Where((_, j) => j % 3 == 0).Select(q => L(q[0], q[1], q[2])).ToList();
    var parkCentre = new Vector3(loopL.Average(q => q.X), 0, loopL.Average(q => q.Z));
    foreach (var (k, l) in gxf)
      foreach (var xf in l) {
        var o = k.Item2 / 2 + 2.6f;
        var side = (xf.Origin + xf.Basis.X * o - parkCentre).Length() < (xf.Origin - xf.Basis.X * o - parkCentre).Length() ? 1f : -1f;
        var bp = xf.Origin + xf.Basis.X * o * side - new Vector3(0, 0.1f, 0);
        var np = bp + xf.Basis.Z * 1.8f;
        var near = loopL.MinBy(q => new Vector2(q.X - bp.X, q.Z - bp.Z).LengthSquared());
        var face = Basis.LookingAt(new Vector3(near.X - bp.X, 0, near.Z - bp.Z), Vector3.Up);
        Put(benches, Tile(bp.X, bp.Z), new Transform3D(face, bp));
        Put(bins, Tile(np.X, np.Z), new Transform3D(face, np));
      }
    foreach (var (k, l) in lights) Multi(furniture, $"Light_{k.Item1}_{k.Item2}", lightMesh, l, TileCentre(k), PropRange);
    foreach (var (k, l) in benches) Multi(furniture, $"Bench_{k.Item1}_{k.Item2}", benchMesh, l, TileCentre(k), PropRange);
    foreach (var (k, l) in bins) Multi(furniture, $"Bin_{k.Item1}_{k.Item2}", binMesh, l, TileCentre(k), PropRange);
    foreach (var (k, l) in bushes) Multi(furniture, $"Bush_{k.Item1.Item1}_{k.Item1.Item2}_{k.Item2}", bushMeshes[k.Item2], l, TileCentre(k.Item1), PropRange);
    if (flags.Count > 0) { var cloth = Cloth(BannerW, 1.5f, 6, 3, 0.05f); foreach (var (k, l) in flags) Multi(furniture, $"Banner_{k.Item1}_{k.Item2}", cloth, l, TileCentre(k), PropRange); }
    GD.Print($"[scenery] furniture {sw.ElapsedMilliseconds} ms ({lights.Values.Sum(l => l.Count)} lights, {flags.Values.Sum(l => l.Count)} banners, {bushes.Values.Sum(l => l.Count)} bushes, {benches.Values.Sum(l => l.Count)} benches, {bins.Values.Sum(l => l.Count)} bins)");

    // Landmark dressing.
    var dressing = new Node3D { Name = "Dressing" };
    scenery.AddChild(dressing);
    if (mosque is not null) Mosque(dressing, mosque, L);
    if (tower is not null) BtTower(dressing, tower, L);
    Aviary(dressing, hm, L);
    // Hand-placed props: drop them into this scene without touching code.
    if (ResourceLoader.Exists("res://world/regents_park/Dressing.tscn")) dressing.AddChild(GD.Load<PackedScene>("res://world/regents_park/Dressing.tscn").Instantiate());
    GD.Print($"[scenery] complete {sw.ElapsedMilliseconds} ms");
    return benches.Values.SelectMany(l => l).Select(x => x.Origin).ToList();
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
    // ponytail: no Snowdon Aviary in OSM (Overpass nwr[name~Snowdon Aviary] checked once, empty); fixed BNG inside London Zoo, north bank of the canal.
    const double e = 527985, n = 183645;
    var node = Landmark(parent, "SnowdonAviary", e, n, hm.HeightAt(e, n), L);
    var grey = new Color("aab2bd"); var dark = new Color("6b737e");
    var k = new Kit()
      .Cyl(0.0f, 14f, 9f, new(-6, 4.5f, 0), grey, 8).Cyl(0.0f, 16f, 13f, new(6, 6.5f, 2), grey, 8).Cyl(0.0f, 11f, 7f, new(0, 3.5f, -9), grey, 8);
    foreach (var (x, z, h) in new[] { (-6f, 0f, 14f), (6f, 2f, 19f), (0f, -9f, 11f) }) k.Cyl(0.12f, 0.2f, h, new(x, h / 2, z), dark, 6);
    node.AddChild(new MeshInstance3D { Name = "Mesh", Mesh = k.Build(KitMat) });
  }
}
