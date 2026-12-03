using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public static class WorldLoader {
  /// <summary>The world rides take place in.</summary>
  public const string RideArea = "regents_park";
  /// <summary>The route rides follow in a world: its first route.</summary>
  public static RouteTrack RideRoute(WorldData w) => RouteTrack.Build(w, w.Routes[0].Id);
  /// <summary>The world data only (no scene); fine off the main thread.</summary>
  public static WorldData Read(string area) => WorldData.Parse(Godot.FileAccess.GetFileAsString($"res://world_data/{area}/world.json"));
  /// <summary>Optional world-life files beside world.json; any that are missing leave that part empty (walkers, traffic and emitters then skip).</summary>
  public static LifeData ReadLife(string area) {
    string? Opt(string f) { var p = $"res://world_data/{area}/{f}"; return Godot.FileAccess.FileExists(p) ? Godot.FileAccess.GetFileAsString(p) : null; }
    return LifeData.Parse(Opt("footpaths.json"), Opt("lanes.json"), Opt("poi.json"));
  }

  const int TileCells = 125;       // 250 m at 2 m cells
  const float LodSwitchM = 600f, LodMarginM = 40f;
  const float FarLodDropM = 0.5f;   // far LOD sits below the near LOD and the roads, so chords can never poke through
  const float SkirtM = 3f;
  const float RideableLift = 0.15f, SideLift = 0.10f, WaterLift = 0.05f;

  static (float, float, float) Hex(int rgb) => (((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);

  static (float, float, float) Palette(byte cls) => cls switch {
    1 => Hex(0x6fbf4a), 3 => Hex(0x4f9a45), 4 => Hex(0x8a9099), 2 => Hex(0x3f9fc4), _ => Hex(0xbdb6a6),
  };

  static MeshInstance3D Instance(Node parent, string name, MeshData data, Material? mat, float rangeEnd = 0, float rangeBegin = 0, float dropY = 0, bool fade = false) {
    var mesh = MeshConvert.ToArrayMesh(data, mat, out var centre);
    var mi = new MeshInstance3D { Name = name, Mesh = mesh, Position = centre + new Vector3(0, dropY, 0), CastShadow = GeometryInstance3D.ShadowCastingSetting.Off };
    mi.VisibilityRangeEnd = rangeEnd;
    mi.VisibilityRangeBegin = rangeBegin;
    if (fade && rangeEnd > 0) {
      mi.VisibilityRangeEndMargin = LodMarginM;
      mi.VisibilityRangeFadeMode = GeometryInstance3D.VisibilityRangeFadeModeEnum.Self;
    }
    parent.AddChild(mi);
    return mi;
  }

  static ImageTexture LandcoverTexture(byte[] lc, TerrainInfo info) {
    var rgb = new byte[info.Cols * info.Rows * 3];
    for (var y = 0; y < info.Rows; y++) {       // texture top = north = last row
      var src = (info.Rows - 1 - y) * info.Cols;
      for (var x = 0; x < info.Cols; x++) {
        var (r, g, b) = Palette(lc[src + x]);
        var o = (y * info.Cols + x) * 3;
        rgb[o] = (byte)Math.Round(r * 255); rgb[o + 1] = (byte)Math.Round(g * 255); rgb[o + 2] = (byte)Math.Round(b * 255);
      }
    }
    return ImageTexture.CreateFromImage(Image.CreateFromData(info.Cols, info.Rows, false, Image.Format.Rgb8, rgb));
  }

  /// <param name="banners">Lamp-post banners along the route (World detail Medium and High).</param>
  /// <returns>The world, its heightmap and where the benches stand (local).</returns>
  public static (WorldData world, Heightmap hm, List<Vector3> benches) Load(Node3D parent, string area, bool banners = true) {
    var sw = Stopwatch.StartNew();
    var dir = $"res://world_data/{area}/";
    var world = Read(area);
    var info = world.Terrain;
    var hm = Heightmap.FromBytes(Godot.FileAccess.GetFileAsBytes(dir + info.File), info);
    var landcover = Godot.FileAccess.GetFileAsBytes(dir + world.Landcover.File);
    double oe = world.Origin.E, on = world.Origin.N;
    GD.Print($"[world] data read {sw.ElapsedMilliseconds} ms; cell {info.CellM} m, grid {info.Cols}x{info.Rows}");

    var terrainMat = (ShaderMaterial)GD.Load<ShaderMaterial>("res://style/materials/terrain.tres").Duplicate();
    var half = (float)info.CellM / 2;
    var north = WorldFrame.ToLocal(info.E0, info.N0 + (info.Rows - 1) * info.CellM, 0, oe, on);
    terrainMat.SetShaderParameter("landcover", LandcoverTexture(landcover, info));
    terrainMat.SetShaderParameter("lc_origin", new Vector2(north.X - half, north.Z - half));
    terrainMat.SetShaderParameter("lc_size", new Vector2(info.Cols * (float)info.CellM, info.Rows * (float)info.CellM));
    var roadMat = GD.Load<Material>("res://style/materials/road.tres");
    var waterMat = GD.Load<Material>("res://style/materials/water.tres");
    var sideMat = (ShaderMaterial)((ShaderMaterial)roadMat).Duplicate();
    sideMat.SetShaderParameter("dashes", 0.0f);

    var root = new Node3D { Name = "World" };
    parent.AddChild(root);

    // Terrain: 250 m tiles, LOD0 (stride 1) inside 600 m (fades out), LOD1 (stride 4) beyond, 0.5 m lower, both with skirts.
    var terrain = new Node3D { Name = "Terrain" };
    root.AddChild(terrain);
    double minEdge = double.MaxValue;
    for (var i = 0; i < info.Cols; i += 10)
      minEdge = Math.Min(minEdge, Math.Min(hm.HeightAt(info.E0 + i * info.CellM, info.N0), hm.HeightAt(info.E0 + i * info.CellM, info.N0 + (info.Rows - 1) * info.CellM)));
    for (var i = 0; i < info.Rows; i += 10)
      minEdge = Math.Min(minEdge, Math.Min(hm.HeightAt(info.E0, info.N0 + i * info.CellM), hm.HeightAt(info.E0 + (info.Cols - 1) * info.CellM, info.N0 + i * info.CellM)));
    for (var row0 = 0; row0 < info.Rows - 1; row0 += TileCells)
      for (var col0 = 0; col0 < info.Cols - 1; col0 += TileCells) {
        var size = Math.Min(TileCells, Math.Min(info.Cols - 1 - col0, info.Rows - 1 - row0));
        Instance(terrain, $"T{col0}_{row0}_L0", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 1, oe, on, Palette, SkirtM), terrainMat,
          rangeEnd: LodSwitchM, fade: true);
        Instance(terrain, $"T{col0}_{row0}_L1", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 4, oe, on, Palette, SkirtM), terrainMat,
          rangeBegin: LodSwitchM - LodMarginM, dropY: -FarLodDropM);
      }
    // Beyond ground so the horizon never shows void; fog melts it away.
    terrain.AddChild(new MeshInstance3D {
      Name = "Beyond", Mesh = new PlaneMesh { Size = new Vector2(40000, 40000) }, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
      Position = new Vector3(0, (float)minEdge - 1.5f, 0),
      MaterialOverride = new StandardMaterial3D { AlbedoColor = new Color("c9c2b4"), Roughness = 1f },
    });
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
        Instance(roads, "Road_" + r.Id, MeshBuilders.RoadRibbon(pts, width, r.Closed, RideableLift), roadMat, rangeEnd: 2500);
      } else {
        var key = ((int)MathF.Floor(pts[0].X / 250f), (int)MathF.Floor(pts[0].Z / 250f));
        if (!buckets.TryGetValue(key, out var l)) buckets[key] = l = new();
        l.Add(MeshBuilders.RoadRibbon(pts, width, r.Closed, SideLift));
      }
    }
    foreach (var (k, l) in buckets) Instance(roads, $"Side_{k.Item1}_{k.Item2}", MeshBuilders.Merge(l), sideMat, rangeEnd: 1400, fade: true);
    GD.Print($"[world] roads {sw.ElapsedMilliseconds} ms ({buckets.Count} side-street tiles)");

    // Water: flat polygons at h (terrain beneath is pushed 0.5 m lower by the pipeline).
    var water = new Node3D { Name = "Water" };
    root.AddChild(water);
    var wi = 0;
    foreach (var w in world.Water) {
      var poly = w.Polygon.Select(p => { var v = WorldFrame.ToLocal(p[0], p[1], 0, oe, on); return new System.Numerics.Vector2(v.X, v.Z); }).ToList();
      if (poly.Count < 3) continue;
      Instance(water, "Water" + wi++, MeshBuilders.FlatPolygon(poly, (float)w.H + WaterLift), waterMat, rangeEnd: 2500);
    }
    var benches = SceneryBuilder.Build(root, world, hm, banners);
    GD.Print($"[world] load complete {sw.ElapsedMilliseconds} ms");
    return (world, hm, benches);
  }
}
