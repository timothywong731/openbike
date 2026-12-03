using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public static class WorldLoader {
  const int TileCells = 125;       // 250 m at 2 m cells
  const float LodSwitchM = 600f;
  const float RideableLift = 0.15f, SideLift = 0.10f, WaterLift = 0.3f;

  static (float, float, float) Hex(int rgb) => (((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);

  static (float, float, float) Palette(byte cls) => cls switch {
    1 => Hex(0x6fbf4a), 3 => Hex(0x4f9a45), 4 => Hex(0x8a9099), 2 => Hex(0x3f9fc4), _ => Hex(0xc9c2b4),
  };

  static MeshInstance3D Instance(Node parent, string name, MeshData data, Material? mat) {
    var mi = new MeshInstance3D { Name = name, Mesh = MeshConvert.ToArrayMesh(data, mat), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
    parent.AddChild(mi);
    return mi;
  }

  public static (WorldData world, Heightmap hm) Load(Node3D parent, string area) {
    var sw = Stopwatch.StartNew();
    var dir = $"res://world_data/{area}/";
    var world = WorldData.Parse(Godot.FileAccess.GetFileAsString(dir + "world.json"));
    var info = world.Terrain;
    var hm = Heightmap.FromBytes(Godot.FileAccess.GetFileAsBytes(dir + info.File), info);
    var landcover = Godot.FileAccess.GetFileAsBytes(dir + world.Landcover.File);
    double oe = world.Origin.E, on = world.Origin.N;
    GD.Print($"[world] data read {sw.ElapsedMilliseconds} ms");

    var terrainMat = GD.Load<Material>("res://style/materials/terrain.tres");
    var roadMat = GD.Load<Material>("res://style/materials/road.tres");
    var waterMat = GD.Load<Material>("res://style/materials/water.tres");
    var sideMat = (ShaderMaterial)((ShaderMaterial)roadMat).Duplicate();
    sideMat.SetShaderParameter("dashes", 0.0f);

    var root = new Node3D { Name = "World" };
    parent.AddChild(root);

    // Terrain: 250 m tiles, LOD0 (stride 1) inside 600 m, LOD1 (stride 4) beyond.
    var terrain = new Node3D { Name = "Terrain" };
    root.AddChild(terrain);
    for (var row0 = 0; row0 < info.Rows - 1; row0 += TileCells)
      for (var col0 = 0; col0 < info.Cols - 1; col0 += TileCells) {
        var size = Math.Min(TileCells, Math.Min(info.Cols - 1 - col0, info.Rows - 1 - row0));
        var hi = Instance(terrain, $"T{col0}_{row0}_L0", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 1, oe, on, Palette), terrainMat);
        hi.VisibilityRangeEnd = LodSwitchM;
        var lo = Instance(terrain, $"T{col0}_{row0}_L1", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 4, oe, on, Palette), terrainMat);
        lo.VisibilityRangeBegin = LodSwitchM;
      }
    GD.Print($"[world] terrain {sw.ElapsedMilliseconds} ms");

    // Roads: rideable = own mesh; the many side streets are merged per 250 m tile.
    var roads = new Node3D { Name = "Roads" };
    root.AddChild(roads);
    var buckets = new Dictionary<(int, int), List<MeshData>>();
    foreach (var r in world.Roads) {
      var pts = r.Points.Select(p => WorldFrame.ToLocal(p[0], p[1], p[2], oe, on)).ToList();
      if (r.Closed && pts.Count > 1 && System.Numerics.Vector3.Distance(pts[0], pts[^1]) < 0.01f) pts.RemoveAt(pts.Count - 1);
      if (pts.Count < 2) continue;
      var width = (float)(r.WidthM > 0 ? r.WidthM : 6);
      if (r.Rideable) {
        Instance(roads, "Road_" + r.Id, MeshBuilders.RoadRibbon(pts, width, r.Closed, RideableLift), roadMat);
      } else {
        var key = ((int)MathF.Floor(pts[0].X / 250f), (int)MathF.Floor(pts[0].Z / 250f));
        if (!buckets.TryGetValue(key, out var l)) buckets[key] = l = new();
        l.Add(MeshBuilders.RoadRibbon(pts, width, r.Closed, SideLift));
      }
    }
    foreach (var (k, l) in buckets) Instance(roads, $"Side_{k.Item1}_{k.Item2}", MeshBuilders.Merge(l), sideMat);
    GD.Print($"[world] roads {sw.ElapsedMilliseconds} ms ({buckets.Count} side-street tiles)");

    // Water: flat polygons at h.
    var water = new Node3D { Name = "Water" };
    root.AddChild(water);
    var wi = 0;
    foreach (var w in world.Water) {
      var poly = w.Polygon.Select(p => { var v = WorldFrame.ToLocal(p[0], p[1], 0, oe, on); return new System.Numerics.Vector2(v.X, v.Z); }).ToList();
      if (poly.Count < 3) continue;
      Instance(water, "Water" + wi++, MeshBuilders.FlatPolygon(poly, (float)w.H + WaterLift), waterMat);
    }
    GD.Print($"[world] load complete {sw.ElapsedMilliseconds} ms");
    return (world, hm);
  }
}
