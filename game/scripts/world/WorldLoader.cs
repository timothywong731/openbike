using System.Diagnostics;
using System.Text.Json;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Node-creating steps for a piece of world. Making them does the heavy work (meshes, transforms), which is safe off the
/// main thread; each step then adds one node under a parent, on the main thread (a streamed chunk runs a few per frame).</summary>
public sealed class Steps : List<Action<Node3D>> {
  /// <summary>How long making them took (a streamed chunk's worker time, for the log).</summary>
  public double BuildMs;
  public void RunAll(Node3D parent) { foreach (var s in this) s(parent); }
}

/// <summary>Materials and kit models the world is built with: loaded once on the main thread; world building only reads them.
/// Dispose when the world goes: the meshes it made are then freed with the last node using them, not at some later GC.</summary>
public sealed class WorldKit : IDisposable {
  public static readonly string[] Styles = { "nash_stucco", "brick", "modern", "civic" };
  public readonly ShaderMaterial Terrain = GD.Load<ShaderMaterial>("res://style/materials/terrain.tres");
  public readonly Material Road = GD.Load<Material>("res://style/materials/road.tres"), Water = GD.Load<Material>("res://style/materials/water.tres");
  public readonly ShaderMaterial Side;
  public readonly bool Palace = PalaceDressing.Available;
  public readonly ShaderMaterial PalaceRoad;
  public readonly Dictionary<string, Material> Buildings = Styles.ToDictionary(s => s, s => GD.Load<Material>($"res://style/materials/building_{s}.tres"));
  public readonly ArrayMesh[] Trees, Bushes;
  public readonly ArrayMesh Rail, Barrier, Light, Bench, Bin;
  // Built from primitive meshes, slow (tens of ms each): once here, at load, never while a chunk streams in.
  public readonly ArrayMesh Mosque = SceneryBuilder.MosqueMesh(), Tower = SceneryBuilder.TowerMesh(), Aviary = SceneryBuilder.AviaryMesh(), Pier = SceneryBuilder.PierMesh();
  public readonly QuadMesh Banner = SceneryBuilder.BannerCloth(); // the lamp-post banners' cloth: a streamed chunk's first one took ~17 ms to make
  public readonly float BarrierW;
  public readonly Aabb LightBox; // read on the main thread once: banners hang from the post (workers build chunks)

  public WorldKit() {
    Side = (ShaderMaterial)((ShaderMaterial)Road).Duplicate(); Side.SetShaderParameter("dashes", 0.0f);
    PalaceRoad = (ShaderMaterial)((ShaderMaterial)Road).Duplicate(); PalaceRoad.SetShaderParameter("palace", true);
    foreach (var m in Buildings.Values) ((ShaderMaterial)m).SetShaderParameter("sink_m", SceneryBuilder.SinkM);
    Trees = new[] { "tree_a", "tree_b", "tree_c" }.Select(n => AssetLibrary.Load(n, height: 1f, tint: new Color(1.0f, 1.45f, 1.0f))).ToArray();
    SceneryBuilder.Sway(Trees); // M5a: trees sway, in both worlds
    Rail = AssetLibrary.Load("fence", width: 2f);   // 2 m section; only X is stretched (before the yaw), so no shear
    Barrier = AssetLibrary.Load("barrier", width: 2.4f); BarrierW = Barrier.GetAabb().Size.X;
    Light = AssetLibrary.Load("streetlight", height: 5.5f); LightBox = Light.GetAabb(); Bench = AssetLibrary.Load("bench", width: 1.8f); Bin = AssetLibrary.Load("bin", height: 1.0f);
    Bushes = new[] { "bush_a", "bush_b" }.Select(n => AssetLibrary.Load(n, width: 1.8f, tint: new Color(1.0f, 1.5f, 1.1f))).ToArray();
  }

  public void Dispose() { // what this kit made (the loaded .tres materials are shared, cached resources: not ours to release)
    foreach (var o in Trees.Concat(Bushes).Concat([Rail, Barrier, Light, Bench, Bin, Mosque, Tower, Aviary, Pier])) o.Dispose();
    Banner.Dispose();
    Side.Dispose();
    PalaceRoad.Dispose();
  }
}

public static class WorldLoader {
  /// <summary>The M1 single-loop world: ridden when the network area is missing or fails to load (and by the --shot views).</summary>
  public const string LegacyArea = "regents_park";
  /// <summary>The network area (M5b): a road graph, preset routes and 500 m chunks.</summary>
  public const string NetworkArea = "london_p1";
  /// <summary>The route rides follow in a single-loop world: its first route.</summary>
  public static RouteTrack RideRoute(WorldData w) => RouteTrack.Build(w, w.Routes[0].Id);
  /// <summary>The world data only (no scene); fine off the main thread.</summary>
  public static WorldData Read(string area) => WorldData.Parse(Godot.FileAccess.GetFileAsString($"res://world_data/{area}/world.json"));
  /// <summary>Optional world-life files beside world.json; any that are missing leave that part empty (walkers, traffic and emitters then skip).</summary>
  public static LifeData ReadLife(string area) {
    string? Opt(string f) { var p = $"res://world_data/{area}/{f}"; return Godot.FileAccess.FileExists(p) ? Godot.FileAccess.GetFileAsString(p) : null; }
    return LifeData.Parse(Opt("footpaths.json"), Opt("lanes.json"), Opt("poi.json"));
  }
  /// <summary>The area's overview.json, the route map's context (water, parks, main roads, place names); empty when the area has none
  /// (older data, the single-loop world) or it can't be read, and the map then shows the network's roads alone.</summary>
  public static MapOverview ReadOverview(string area) {
    var f = $"res://world_data/{area}/overview.json";
    if (!Godot.FileAccess.FileExists(f)) return MapOverview.Empty;
    try { return MapOverview.Parse(Godot.FileAccess.GetFileAsString(f)); }
    catch (Exception e) { GD.PushError($"{f} unreadable, the route map goes without it: {e.Message}"); return MapOverview.Empty; }
  }

  /// <summary>A network area's ambient roads (distant traffic and its hum, ruling R16): every chunk's lanes.json pieces, joined back into
  /// whole roads (TrafficPlan.JoinPieces). A chunk without the file adds none. Read once, at the ride's start (about 0.3 MB in all).</summary>
  public static AmbientRoad[] NetworkAmbientRoads(ChunkIndex ix) => TrafficPlan.JoinPieces(ix.Chunks.SelectMany(c => {
    var f = $"res://world_data/{ix.Area}/chunks/{c.Id}/lanes.json";
    return Godot.FileAccess.FileExists(f) ? LifeData.Parse(null, Godot.FileAccess.GetFileAsString(f), null).Lanes.AmbientRoads : [];
  }), ix.ChunkM);

  /// <summary>The world rides take place in and its routes. Area is the folder; Chunks is set for a network world.</summary>
  public sealed record RideWorld(string Area, WorldData World, IReadOnlyList<RouteTrack> Routes, ChunkIndex? Chunks);

  /// <summary>The network area when it exists and loads (every route built), else the single loop. <paramref name="error"/> says why a
  /// network that exists didn't load (broken graph or JSON, or anything else: a null element in graph.json throws a NullReferenceException,
  /// and startup must still reach the menu).</summary>
  public static RideWorld ReadRideWorld(bool legacyOnly, out string? error) {
    error = null;
    var dir = $"res://world_data/{NetworkArea}/";
    if (!legacyOnly && Godot.FileAccess.FileExists(dir + "graph.json"))
      try {
        var ix = ChunkIndex.Parse(Godot.FileAccess.GetFileAsString(dir + "chunks/index.json"));
        var w = ix.World(Godot.FileAccess.GetFileAsString(dir + "graph.json"), Godot.FileAccess.GetFileAsString(dir + "routes.json"));
        var routes = w.NetworkRoutes!.Select(r => RouteTrack.Build(w, r.Id)).ToArray();
        if (routes.Length == 0) throw new ArgumentException("routes.json has no routes");
        return new RideWorld(NetworkArea, w, routes, ix);
      } catch (Exception e) {
        GD.PushError($"London network failed to load: {e}");
        error = $"The London map couldn't be loaded ({e.Message}) — riding Regent's Park";
      }
    var lw = Read(LegacyArea);
    return new RideWorld(LegacyArea, lw, [RideRoute(lw)], null);
  }

  /// <summary>The Credits' world data: the areas the game ships and their attribution lines (OSM and EA), each line once.</summary>
  public static List<string> Attribution() {
    var areas = new List<string>(); var lines = new List<string>();
    foreach (var (area, file) in new[] { (LegacyArea, "world.json"), (NetworkArea, "chunks/index.json") }) {
      var f = $"res://world_data/{area}/{file}";
      if (!Godot.FileAccess.FileExists(f)) continue;
      try {
        using var doc = JsonDocument.Parse(Godot.FileAccess.GetFileAsString(f));
        if (doc.RootElement.TryGetProperty("attribution", out var a)) lines.AddRange(a.EnumerateArray().Select(x => x.GetString() ?? ""));
        areas.Add(area);
      } catch (JsonException e) { lines.Add($"({area} attribution unavailable: {e.Message})"); }
    }
    return [$"Areas: {string.Join(", ", areas)}", .. lines.Distinct()];
  }

  const int TileCells = 125;       // 250 m at 2 m cells
  const float LodSwitchM = 600f, LodMarginM = 40f;
  const float FarLodDropM = 0.5f;   // far LOD sits below the near LOD and the roads, so chords can never poke through
  const float SkirtM = 3f;
  public const float RideableLift = 0.15f, SideLift = 0.10f, WaterLift = 0.05f;

  static (float, float, float) Hex(int rgb) => (((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);

  static (float, float, float) Palette(byte cls) => cls switch {
    1 => Hex(0x6fbf4a), 3 => Hex(0x4f9a45), 4 => Hex(0x8a9099), 2 => Hex(0x3f9fc4), _ => Hex(0xbdb6a6),
  };

  /// <summary>Adds a mesh built from <see cref="MeshConvert.Arrays"/> at its centre (main thread).</summary>
  public static MeshInstance3D Instance(Node parent, string name, Godot.Collections.Array arrays, Vector3 centre, Material? mat, float rangeEnd = 0, float rangeBegin = 0,
      float dropY = 0, bool fade = false, bool shadow = false) {
    using var mesh = MeshConvert.Mesh(arrays, mat); // the node holds the mesh: it is freed with the node, not by the GC
    arrays.Dispose();                               // the surface data is on the GPU now: free its copy
    var mi = new MeshInstance3D { Name = name, Mesh = mesh, Position = centre + new Vector3(0, dropY, 0),
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off };
    mi.VisibilityRangeEnd = rangeEnd;
    mi.VisibilityRangeBegin = rangeBegin;
    if (fade && rangeEnd > 0) {
      mi.VisibilityRangeEndMargin = LodMarginM;
      mi.VisibilityRangeFadeMode = GeometryInstance3D.VisibilityRangeFadeModeEnum.Self;
    }
    parent.AddChild(mi);
    return mi;
  }

  /// <summary>A step adding <paramref name="data"/> as a mesh; the arrays are built now (on the calling thread).</summary>
  static void Mesh(Steps steps, string name, MeshData data, Func<Material?> mat, float rangeEnd = 0, float rangeBegin = 0, float dropY = 0, bool fade = false) {
    var a = MeshConvert.Arrays(data, out var c);
    steps.Add(p => Instance(p, name, a, c, mat(), rangeEnd, rangeBegin, dropY, fade));
  }

  static byte[] LandcoverRgb(byte[] lc, TerrainInfo info, bool palace) {
    var rgb = new byte[info.Cols * info.Rows * 3];
    for (var y = 0; y < info.Rows; y++) {       // texture top = north = last row
      var src = (info.Rows - 1 - y) * info.Cols;
      for (var x = 0; x < info.Cols; x++) {
        var (r, g, b) = Palette(lc[src + x]);
        if (palace && lc[src + x] is 1 or 3) {
          var blend = (float)PalaceSite.GardenBlend(info.E0 + x * info.CellM, info.N0 + (info.Rows - 1 - y) * info.CellM);
          r = float.Lerp(r, 0.40f, blend); g = float.Lerp(g, 0.53f, blend); b = float.Lerp(b, 0.23f, blend);
        }
        var o = (y * info.Cols + x) * 3;
        rgb[o] = (byte)Math.Round(r * 255); rgb[o + 1] = (byte)Math.Round(g * 255); rgb[o + 2] = (byte)Math.Round(b * 255);
      }
    }
    return rgb;
  }

  /// <summary>Terrain, roads and water of one world.json: the single-loop area, or one chunk of a network area (whose roads are its
  /// side streets: the network's own roads come from the graph, see <see cref="NetworkRoads"/>). Safe off the main thread.</summary>
  public static void Ground(Steps steps, WorldData world, Heightmap hm, byte[] landcover, WorldKit kit) {
    var info = world.Terrain;
    double oe = world.Origin.E, on = world.Origin.N;
    // The terrain material carries the landcover texture: made in the first step (main thread) from the bytes made here.
    var rgb = LandcoverRgb(landcover, info, kit.Palace && world.Area == "london_p1");
    var half = (float)info.CellM / 2;
    var north = WorldFrame.ToLocal(info.E0, info.N0 + (info.Rows - 1) * info.CellM, 0, oe, on);
    ShaderMaterial terrainMat = null!;
    steps.Add(_ => {
      terrainMat = (ShaderMaterial)kit.Terrain.Duplicate();
      using var image = Image.CreateFromData(info.Cols, info.Rows, false, Image.Format.Rgb8, rgb);
      using var texture = ImageTexture.CreateFromImage(image);
      terrainMat.SetShaderParameter("landcover", texture);
      terrainMat.SetShaderParameter("lc_origin", new Vector2(north.X - half, north.Z - half));
      terrainMat.SetShaderParameter("lc_size", new Vector2(info.Cols * (float)info.CellM, info.Rows * (float)info.CellM));
    });

    // Terrain: 250 m tiles, LOD0 (stride 1) inside 600 m (fades out), LOD1 (stride 4) beyond, 0.5 m lower, both with skirts.
    for (var row0 = 0; row0 < info.Rows - 1; row0 += TileCells)
      for (var col0 = 0; col0 < info.Cols - 1; col0 += TileCells) {
        var size = Math.Min(TileCells, Math.Min(info.Cols - 1 - col0, info.Rows - 1 - row0));
        Mesh(steps, $"T{col0}_{row0}_L0", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 1, oe, on, Palette, SkirtM), () => terrainMat,
          rangeEnd: LodSwitchM, fade: true);
        Mesh(steps, $"T{col0}_{row0}_L1", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 4, oe, on, Palette, SkirtM), () => terrainMat,
          rangeBegin: LodSwitchM - LodMarginM, dropY: -FarLodDropM);
      }
    steps.Add(_ => terrainMat.Dispose()); // every tile holds it now

    // Roads: rideable = own mesh; the many side streets are merged per 250 m tile.
    var buckets = new Dictionary<(int, int), List<MeshData>>();
    foreach (var r in world.Roads) {
      var pts = r.Points.Select(p => WorldFrame.ToLocal(p[0], p[1], p[2], oe, on)).ToList();
      if (r.Closed && pts.Count > 1 && System.Numerics.Vector3.Distance(pts[0], pts[^1]) < 0.01f) pts.RemoveAt(pts.Count - 1);
      if (pts.Count < 2) continue;
      var width = (float)(r.WidthM > 0 ? r.WidthM : 6);
      if (r.Rideable) {
        Mesh(steps, "Road_" + r.Id, MeshBuilders.RoadRibbon(pts, width, r.Closed, RideableLift), () => kit.Road, rangeEnd: 2500);
      } else {
        var key = ((int)MathF.Floor(pts[0].X / 250f), (int)MathF.Floor(pts[0].Z / 250f));
        if (!buckets.TryGetValue(key, out var l)) buckets[key] = l = new();
        if (kit.Palace && world.Area == "london_p1" && r.Points.Any(p => PalaceSite.InForecourt(p[0], p[1]))) {
          for (var j = 0; j + 1 < pts.Count; j++) {
            var a = r.Points[j]; var b = r.Points[j + 1];
            if (!PalaceSite.InForecourt((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
              l.Add(MeshBuilders.RoadRibbon([pts[j], pts[j + 1]], width, false, SideLift));
          }
        } else l.Add(MeshBuilders.RoadRibbon(pts, width, r.Closed, SideLift));
      }
    }
    foreach (var (k, l) in buckets.Where(b => b.Value.Count > 0)) Mesh(steps, $"Side_{k.Item1}_{k.Item2}", MeshBuilders.Merge(l), () => kit.Side, rangeEnd: 1400, fade: true);

    // Water: flat polygons at h (terrain beneath is pushed 0.5 m lower by the pipeline).
    var wi = 0;
    foreach (var w in world.Water) {
      if (kit.Palace && world.Area == "london_p1" && w.Polygon.All(p => PalaceSite.InMemorial(p[0], p[1]))) continue;
      var poly = w.Polygon.Select(p => { var v = WorldFrame.ToLocal(p[0], p[1], 0, oe, on); return new System.Numerics.Vector2(v.X, v.Z); }).ToList();
      if (poly.Count < 3) continue;
      Mesh(steps, "Water" + wi++, MeshBuilders.FlatPolygon(poly, (float)w.H + WaterLift), () => kit.Water, rangeEnd: 2500);
    }
  }

  /// <summary>The network's roads, one ribbon per graph edge, drawn whole (a few thousand quads) so they never wait for a chunk.
  /// Each edge sits a hair higher than the one before, so where edges overlap at a junction they don't flicker.</summary>
  public static void NetworkRoads(Node3D parent, RoadGraph g, Origin o, WorldKit kit) {
    var i = 0;
    foreach (var e in g.Edges.Values) {
      var pts = e.Points.Select(p => WorldFrame.ToLocal(p.E, p.N, p.H, o.E, o.N)).ToList();
      var mesh = MeshBuilders.RoadRibbon(pts, (float)(e.WidthM > 0 ? e.WidthM : 6), false, RideableLift + 0.005f * (i++ % 4));
      var palace = kit.Palace && e.Id == "the-mall";
      if (palace) for (var v = 0; v < mesh.Uvs.Length / 2; v++) mesh.Colors[v * 4] = (float)PalaceSite.MallBlend(mesh.Uvs[v * 2 + 1]);
      var a = MeshConvert.Arrays(mesh, out var c);
      Instance(parent, "Road_" + e.Id, a, c, palace ? kit.PalaceRoad : kit.Road);
    }
  }

  /// <summary>The single-loop world (M1), built at once.</summary>
  /// <param name="banners">Lamp-post banners along the route (World detail Medium and High).</param>
  /// <returns>The world, its heightmap and where the benches stand (local).</returns>
  public static (WorldData world, Heightmap hm, List<Vector3> benches) Load(Node3D parent, string area, bool banners = true) {
    var sw = Stopwatch.StartNew();
    var dir = $"res://world_data/{area}/";
    var world = Read(area);
    var info = world.Terrain;
    var hm = Heightmap.FromBytes(Godot.FileAccess.GetFileAsBytes(dir + info.File), info);
    var landcover = Godot.FileAccess.GetFileAsBytes(dir + world.Landcover.File);
    GD.Print($"[world] data read {sw.ElapsedMilliseconds} ms; cell {info.CellM} m, grid {info.Cols}x{info.Rows}");
    using var kit = new WorldKit(); // the built nodes hold what they use

    var root = new Node3D { Name = "World" };
    parent.AddChild(root);
    var ground = new Steps();
    Ground(ground, world, hm, landcover, kit);
    ground.RunAll(root);
    // Beyond ground so the horizon never shows void; fog melts it away.
    double minEdge = double.MaxValue;
    for (var i = 0; i < info.Cols; i += 10)
      minEdge = Math.Min(minEdge, Math.Min(hm.HeightAt(info.E0 + i * info.CellM, info.N0), hm.HeightAt(info.E0 + i * info.CellM, info.N0 + (info.Rows - 1) * info.CellM)));
    for (var i = 0; i < info.Rows; i += 10)
      minEdge = Math.Min(minEdge, Math.Min(hm.HeightAt(info.E0, info.N0 + i * info.CellM), hm.HeightAt(info.E0 + (info.Cols - 1) * info.CellM, info.N0 + i * info.CellM)));
    root.AddChild(Beyond(minEdge - 1.5));
    GD.Print($"[world] terrain, roads and water {sw.ElapsedMilliseconds} ms");
    var benches = SceneryBuilder.Build(root, world, hm, landcover, kit, banners);
    GD.Print($"[world] load complete {sw.ElapsedMilliseconds} ms");
    return (world, hm, benches);
  }

  /// <summary>A network area's far ground (ChunkIndex.Far), one mesh drawn whole: under the chunks' ground where they are in, the
  /// ground itself past them and past the corridor's edge (main thread, at load).</summary>
  /// <returns>Its heightmap (landmarks no chunk covers stand on it).</returns>
  public static Heightmap Far(Node parent, ChunkIndex ix) {
    var dir = $"res://world_data/{ix.Area}/chunks/"; var info = ix.Far!.Terrain;
    var hm = Heightmap.FromBytes(Godot.FileAccess.GetFileAsBytes(dir + info.File), info);
    var lc = Godot.FileAccess.GetFileAsBytes(dir + ix.Far.Landcover);
    if (lc.Length != info.Cols * info.Rows) throw new ArgumentException($"far landcover is {lc.Length} bytes, not {info.Cols}x{info.Rows}");
    var a = MeshConvert.Arrays(MeshBuilders.TerrainTile(hm, lc, info, 0, 0, Math.Min(info.Cols, info.Rows) - 1, 1, ix.Origin.E, ix.Origin.N, Palette), out var c);
    Instance(parent, "FarGround", a, c, SceneryBuilder.KitMat);
    return hm;
  }

  /// <summary>Ground beyond the world's edge at height <paramref name="h"/>, so the horizon never shows void.</summary>
  public static MeshInstance3D Beyond(double h) => new() {
    Name = "Beyond", Mesh = new PlaneMesh { Size = new Vector2(40000, 40000) }, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
    Position = new Vector3(0, (float)h, 0),
    MaterialOverride = new StandardMaterial3D { AlbedoColor = new Color("c9c2b4"), Roughness = 1f },
  };
}
