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
  public readonly Material Road;
  public readonly ShaderMaterial Water = GD.Load<ShaderMaterial>("res://style/materials/water.tres");
  public readonly ShaderMaterial Side;
  /// <summary>markings.json (B4): with it, the London network's lines are TSRGD meshes (RoadMarks) and its kerbs are swept granite.</summary>
  public readonly MarkingsData Markings;
  public readonly Material Marks = GD.Load<Material>("res://style/materials/markings.tres");
  /// <summary>Side streets by surface: red asphalt, granite setts, York stone flags, gravel (markings.json's ways; asphalt is Side).</summary>
  public readonly ShaderMaterial SideRed, SideSett, SideFlags, SideGravel;
  readonly bool _ownRoad;
  internal readonly Material StreetPaving = GD.Load<Material>("res://style/materials/high_street_paving.tres");
  public readonly bool Palace = PalaceDressing.Available;
  public readonly int Quality = WorldDetailLevel.IndexOf(App.I.Settings.WorldDetail);
  public int Detail => Math.Min(Quality, WorldDetailLevel.High); // older placement tables have three levels
  public readonly float BushDensity = GraphicsPreset.For(App.I.Settings.WorldDetail).BushDensity;
  public readonly HashSet<string> Heritage;
  public readonly Dictionary<string, ArrayMesh> Urban;
  internal readonly FrontageDressing? Frontages;
  public readonly QuadMesh? UnionFlag;
  public readonly ShaderMaterial PalaceRoad;
  public bool WideMall => Palace || Heritage.Contains("admiralty-arch");
  internal readonly Material LondonBuildings = GD.Load<Material>("res://style/materials/building_london.tres");
  public readonly Dictionary<string, Material> Buildings = Styles.ToDictionary(s => s, s => GD.Load<Material>($"res://style/materials/building_{s}.tres"));
  /// <summary>Every tree's mesh by model name (game/assets/manifest/trees.json, from tools/assets/trees.py): near (LOD0) and far (LOD1),
  /// both swaying; variants that share a far LOD share the mesh.</summary>
  public readonly Dictionary<string, (ArrayMesh Near, ArrayMesh Far)> Trees = AssetLibrary.LoadLods("trees");
  public readonly ArrayMesh[] Bushes;
  /// <summary>park_kit.json (worldbuild.parkkit, delivery plan D P2) and its models as data for ParkKitDressing: none off the network.</summary>
  public readonly ParkKitData ParkKit;
  /// <summary>Regent's Park's terraces, Park Crescent and lodges (RegentsDressing): the buildings they replace; and the park's gate pier.</summary>
  public readonly RegentsSet Regents;
  public readonly ArrayMesh ParkPier;
  internal readonly ParkKitDressing.Models? ParkModels;
  /// <summary>levels.json (W4, worldbuild/levels.py): the raised decks, stairs and sunken squares LevelsDressing builds; none off the network.</summary>
  public readonly LevelsData Levels;
  internal readonly LevelsDressing.Models? LevelModels;
  /// <summary>car_parks.json (1.4, worldbuild/car_parks.py): the surface car parks CarParkDressing dresses and Ground paints as asphalt;
  /// none off the network. ParkedCars: the car kit merged, one mesh a model (VehicleFleet.Cars), loaded only when there are car parks.</summary>
  public readonly CarParksData CarParks;
  /// <summary>road_structures.json (1.4, worldbuild/road_structures.py): the ridden roads' decks, the bridges over them, their walls and
  /// barriers (RoadStructuresDressing); none off the network.</summary>
  public readonly RoadStructuresData RoadStructures;
  internal readonly RoadStructuresDressing.Models? RoadStructureModels;
  /// <summary>railways.json (1.4, worldbuild/railways.py): the open-air railways RailwayDressing draws; none off the network. RailwayKit:
  /// the rail kit as data (placeholders for any piece it lacks), loaded only when there are railways.</summary>
  public readonly RailwaysData Railways;
  internal readonly RailwayDressing.Kit? RailwayKit;
  internal readonly ArrayMesh[] ParkedCars;
  /// <summary>The area's vegetation.json (tree genera, hedges, flowerbeds, garden squares); empty when the area has none.</summary>
  public readonly VegetationData Vegetation;
  /// <summary>The understorey's meshes by name (game/assets/manifest/understorey.json, from tools/assets/understorey.py), swaying like the trees.</summary>
  public readonly Dictionary<string, ArrayMesh> Planting = OpenBike.World.Planting.Load();
  public readonly ArrayMesh Rail, Barrier, Light, Bench, Bin;
  // Built from primitive meshes, slow (tens of ms each): once here, at load, never while a chunk streams in.
  public readonly ArrayMesh Tower = SceneryBuilder.TowerMesh(), Aviary = SceneryBuilder.AviaryMesh(), Pier = SceneryBuilder.PierMesh();
  // The mosque's stand-in, only without its GLB or with --nearby-off: built on first use, at load on the main thread (the legacy
  // world's landmark step, the network's AreaLandmarks).
  readonly Lazy<ArrayMesh> _mosque = new(SceneryBuilder.MosqueMesh);
  public ArrayMesh Mosque => _mosque.Value;
  public readonly QuadMesh Banner = SceneryBuilder.BannerCloth(); // the lamp-post banners' cloth: a streamed chunk's first one took ~17 ms to make
  public readonly float BarrierW;
  public readonly Aabb LightBox; // read on the main thread once: banners hang from the post (workers build chunks)

  public WorldKit(string area) {
    Water.SetShaderParameter("reflection_steps", Quality > WorldDetailLevel.High ? 32 : Quality == WorldDetailLevel.High ? 16 : 0);
    Heritage = area == WorldLoader.NetworkArea ? HeritageDressing.Available() : [];
    Vegetation = WorldLoader.ReadVegetation(area);
    Urban = area == WorldLoader.NetworkArea ? UrbanDressing.Load() : AssetLibrary.LoadKit(false, family => family == "urban-kit");
    if (area == WorldLoader.NetworkArea) Frontages = new();
    if (Urban.ContainsKey("flagpole")) UnionFlag = UrbanDressing.FlagCloth();
    Markings = area == WorldLoader.NetworkArea ? WorldLoader.ReadMarkings(area) : MarkingsData.Empty;
    ParkKit = area == WorldLoader.NetworkArea ? WorldLoader.ReadParkKit(area) : ParkKitData.Empty;
    ParkModels = ParkKitDressing.Load(Urban);
    Levels = (area == WorldLoader.NetworkArea ? WorldLoader.ReadLevels(area) : LevelsData.Empty)
      .Without(id => NearbySite.Replaces(area, id, Heritage)); // 1.6.4 bridges-river: a heritage bridge draws its own footways
    LevelModels = Levels.Decks.Count + Levels.Stairs.Count + Levels.Sunken.Count > 0 ? LevelsDressing.Load(Urban) : null;
    CarParks = area == WorldLoader.NetworkArea ? WorldLoader.ReadCarParks(area) : CarParksData.Empty;
    RoadStructures = area == WorldLoader.NetworkArea ? WorldLoader.ReadRoadStructures(area) : RoadStructuresData.Empty;
    RoadStructureModels = RoadStructures.Any ? RoadStructuresDressing.Load(Urban) : null;
    Railways = area == WorldLoader.NetworkArea ? WorldLoader.ReadRailways(area) : RailwaysData.Empty;
    RailwayKit = Railways.Any ? RailwayDressing.Load(Urban) : null;
    ParkedCars = CarParks.CarParks.Count > 0 ? Traffic.ParkedMeshes() : [];
    if (ParkedCars.Length == 0) CarParks = CarParksData.Empty;
    Regents = area is WorldLoader.NetworkArea or WorldLoader.LegacyArea ? RegentsDressing.Load() : RegentsSet.Empty;
    ParkPier = Regents.Sites.Count > 0 && ResourceLoader.Exists(Regents.Dir + "regents-gate-pier.glb")
      ? AssetLibrary.Load("regents-gate-pier", dir: Regents.Dir, urban: true) : Pier;
    var road = GD.Load<ShaderMaterial>("res://style/materials/road.tres");
    RichMaterials.Begin(); // rich materials (Ultra): bound before the road and ground are copied
    foreach (var m in new[] { road, Terrain, StreetPaving, LondonBuildings }) RichMaterials.Bind(m);
    if (Markings.Any) { road = (ShaderMaterial)road.Duplicate(); road.SetShaderParameter("lines", false); _ownRoad = true; } // the meshes draw them
    Road = road;
    Side = (ShaderMaterial)road.Duplicate(); Side.SetShaderParameter("dashes", 0.0f);
    PalaceRoad = (ShaderMaterial)road.Duplicate(); PalaceRoad.SetShaderParameter("palace", true);
    PalaceRoad.SetShaderParameter("mall_lanes", WideMall && !Markings.Any);
    ShaderMaterial SideAs(string key, Variant value) { var m = (ShaderMaterial)Side.Duplicate(); m.SetShaderParameter(key, value); return m; }
    SideRed = SideAs("palace", true); SideSett = SideAs("surface", 1); SideFlags = SideAs("surface", 2); SideGravel = SideAs("surface", 3);
    foreach (var (style, m) in Buildings) {
      var wall = (ShaderMaterial)m;
      wall.SetShaderParameter("sink_m", SceneryBuilder.SinkM);
      wall.SetShaderParameter("brick", style == "brick");
      RichMaterials.Bind(wall);
    }
    if (Urban.TryGetValue("park-bench", out var bench))
      for (int s = 0; s < bench.GetSurfaceCount(); s++)
        bench.SurfaceSetMaterial(s, StreetKit.TintedMat(bench.SurfaceGetMaterial(s), timber: true));
    SceneryBuilder.Sway([.. Urban.Where(pair => pair.Key.EndsWith("-shrub")).Select(pair => pair.Value)]);
    SceneryBuilder.Sway([.. Trees.Values.SelectMany(t => new[] { t.Near, t.Far }).Distinct()]); // M5a: trees sway, in both worlds
    Rail = AssetLibrary.Load("fence", width: 2f);   // 2 m section; only X is stretched (before the yaw), so no shear
    Barrier = AssetLibrary.Load("barrier", width: 2.4f); BarrierW = Barrier.GetAabb().Size.X;
    Light = AssetLibrary.Load("streetlight", height: 5.5f); LightBox = Light.GetAabb(); Bench = AssetLibrary.Load("bench", width: 1.8f); Bin = AssetLibrary.Load("bin", height: 1.0f);
    Bushes = new[] { "bush_a", "bush_b" }.Select(n => AssetLibrary.Load(n, width: 1.8f, tint: new Color(1.0f, 1.5f, 1.1f))).ToArray();
  }

  public void Dispose() { // what this kit made (the loaded .tres materials are shared, cached resources: not ours to release)
    foreach (var o in Trees.Values.SelectMany(t => new[] { t.Near, t.Far }).Distinct().Concat(Bushes).Concat([Rail, Barrier, Light, Bench, Bin, Tower, Aviary, Pier, ParkPier]).Distinct()) o.Dispose(); // ParkPier is Pier without the Nash one
    if (_mosque.IsValueCreated) _mosque.Value.Dispose();
    Banner.Dispose();
    UnionFlag?.Dispose();
    Frontages?.Dispose();
    foreach (var mesh in Urban.Values.Concat(Planting.Values)) mesh.Dispose();
    ParkModels?.Finish?.Dispose(); // our handle on the kit's finish (the tiles' meshes hold their own)
    foreach (var m in LevelModels?.Mats ?? []) m.Dispose(); // likewise the levels kit's materials
    foreach (var m in ParkedCars) m.Dispose();
    if (RailwayKit is { } rk) { foreach (var m in rk.Own) { m.Dispose(); } rk.BallastMat.Dispose(); }
    Side.Dispose();
    PalaceRoad.Dispose();
    foreach (var m in new[] { SideRed, SideSett, SideFlags, SideGravel }) m.Dispose();
    if (_ownRoad) Road.Dispose();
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
  /// <summary>The area's markings.json (worldbuild/markings.py): empty when the area has none (older data, the single loop).</summary>
  public static MarkingsData ReadMarkings(string area) {
    var f = $"res://world_data/{area}/markings.json";
    return Godot.FileAccess.FileExists(f) ? MarkingsData.Parse(Godot.FileAccess.GetFileAsString(f)) : MarkingsData.Empty;
  }

  /// <summary>The area's park_kit.json (worldbuild/parkkit.py): empty when the area has none or it can't be read.</summary>
  public static ParkKitData ReadParkKit(string area) {
    var f = $"res://world_data/{area}/park_kit.json";
    return ParkKitData.Parse(Godot.FileAccess.FileExists(f) ? Godot.FileAccess.GetFileAsString(f) : null);
  }

  /// <summary>The area's car_parks.json (worldbuild/car_parks.py): empty when the area has none or it can't be read.</summary>
  public static CarParksData ReadCarParks(string area) {
    var f = $"res://world_data/{area}/car_parks.json";
    return CarParksData.Parse(Godot.FileAccess.FileExists(f) ? Godot.FileAccess.GetFileAsString(f) : null);
  }

  /// <summary>The area's road_structures.json (worldbuild/road_structures.py): empty when the area has none or it can't be read.</summary>
  public static RoadStructuresData ReadRoadStructures(string area) {
    var f = $"res://world_data/{area}/road_structures.json";
    return RoadStructuresData.Parse(Godot.FileAccess.FileExists(f) ? Godot.FileAccess.GetFileAsString(f) : null);
  }

  /// <summary>The area's railways.json (worldbuild/railways.py): empty when the area has none or it can't be read.</summary>
  public static RailwaysData ReadRailways(string area) {
    var f = $"res://world_data/{area}/railways.json";
    return RailwaysData.Parse(Godot.FileAccess.FileExists(f) ? Godot.FileAccess.GetFileAsString(f) : null);
  }

  /// <summary>The area's levels.json (worldbuild/levels.py): empty when the area has none or it can't be read.</summary>
  public static LevelsData ReadLevels(string area) {
    var f = $"res://world_data/{area}/levels.json";
    return LevelsData.Parse(Godot.FileAccess.FileExists(f) ? Godot.FileAccess.GetFileAsString(f) : null);
  }

  // Shared by the route picker and HUD, including direct starts that bypass the picker.
  static readonly Lazy<MapOverview> LondonMap = new(() => ReadOverview(NetworkArea));
  internal static MapOverview LondonOverview => LondonMap.Value;

  /// <summary>The area's overview.json, the route map's context (water, parks, main roads, place names); empty when the area has none
  /// (older data, the single-loop world) or it can't be read, and the map then shows the network's roads alone.</summary>
  public static MapOverview ReadOverview(string area) {
    var f = $"res://world_data/{area}/overview.json";
    if (!Godot.FileAccess.FileExists(f)) return MapOverview.Empty;
    try { return MapOverview.Parse(Godot.FileAccess.GetFileAsString(f)); }
    catch (Exception e) { GD.PushError($"{f} unreadable, the route map goes without it: {e.Message}"); return MapOverview.Empty; }
  }

  /// <summary>The area's vegetation.json (worldbuild.vegetation): empty when the area has none (older data) or it can't be read, and
  /// trees then take their species from the place alone, with no OSM hedges or flowerbeds.</summary>
  public static VegetationData ReadVegetation(string area) {
    var f = $"res://world_data/{area}/vegetation.json";
    if (!Godot.FileAccess.FileExists(f)) return VegetationData.Empty;
    try { return VegetationData.Parse(Godot.FileAccess.GetFileAsString(f)); }
    catch (Exception e) { GD.PushError($"{f} unreadable, the world goes without it: {e.Message}"); return VegetationData.Empty; }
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

  /// <summary>The Credits' world data: the areas the game ships and their attribution lines (OSM, EA, and the road markings' TSRGD
  /// Crown copyright from markings.json and the street kit's signs from street_furniture.json), each line once.</summary>
  public static List<string> Attribution() {
    var areas = new List<string>(); var lines = new List<string>();
    foreach (var (area, file) in new[] { (LegacyArea, "world.json"), (NetworkArea, "chunks/index.json"), (NetworkArea, "markings.json"),
      (NetworkArea, "street_furniture.json"), (NetworkArea, "park_kit.json"), (NetworkArea, "facades.json"), (NetworkArea, "levels.json"), (NetworkArea, "car_parks.json") }) {
      var f = $"res://world_data/{area}/{file}";
      if (!Godot.FileAccess.FileExists(f)) continue;
      try {
        using var doc = JsonDocument.Parse(Godot.FileAccess.GetFileAsString(f));
        if (doc.RootElement.TryGetProperty("attribution", out var a)) lines.AddRange(a.EnumerateArray().Select(x => x.GetString() ?? ""));
        areas.Add(area);
      } catch (JsonException e) { lines.Add($"({area} attribution unavailable: {e.Message})"); }
    }
    return [$"Areas: {string.Join(", ", areas.Distinct())}", .. lines.Distinct()];
  }

  const int TileCells = 125;       // 250 m at 2 m cells
  const float LodSwitchM = 600f, LodMarginM = 40f;
  const float FarLodDropM = 0.5f;   // far LOD sits below the near LOD and the roads, so chords can never poke through
  const float SkirtM = 3f;
  // The side streets merge per 500 m tile and surface, on the terrain's grid, so a streamed 500 m chunk makes one per surface (they were
  // 250 m tiles on the origin's grid: up to nine part tiles a chunk, each a draw call out to 1.4 km). A tile's range is from its centre,
  // so it grows by the half diagonal gained: the nearest street still fades out about 1.2 km away.
  const float SideTileM = 500f, SideRangeM = 1400f + (SideTileM - 250f) * 0.7071f;
  public const float RideableLift = 0.15f, SideLift = 0.10f, WaterLift = 0.05f;

  static (float, float, float) Hex(int rgb) => (((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f);

  // The far ground's vertex colours, the terrain shader's surfaces in sRGB (docs/art/surfaces.md): grass, wood, asphalt, water, York stone.
  static (float, float, float) Palette(byte cls) => cls switch {
    1 => Hex(0x69912b), 3 => Hex(0x577833), 4 => Hex(0x4a4752), 2 => Hex(0x3f9fc4), _ => Hex(0x878280),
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

  /// <summary>The terrain shader's surface weights per landcover cell (RGBA: paving, grass, wood, gravel; none = asphalt). A water cell
  /// reads as its bank (LandcoverShade: no 2 m grass staircase round a basin in paving); the Palace gardens' woods as lawn; the Trafalgar Square precinct as paving; Horse Guards Parade as gravel.
  /// <paramref name="red"/>: where the asphalt is the Mall's red (the roundabout round the Memorial, PalaceSite.InRedRing; the plaza before the Palace, InRedPlaza), one byte a
  /// cell; null where there is none. A grass cell on a heath, grassland or meadow (<paramref name="veg"/>'s heaths) reads as rough
  /// ground: grass with the woods' darker floor and gravel's sand (Barnes Common's heath and its sandy paths).</summary>
  /// <paramref name="asphalt"/>: where the ground is a car park's asphalt (car_parks.json), whatever the landcover says.
  static byte[] LandcoverWeights(byte[] lc, TerrainInfo info, bool palace, bool square, out byte[]? red, VegetationData? veg = null,
    Func<double, double, bool>? asphalt = null) {
    var rgba = new byte[info.Cols * info.Rows * 4];
    double ge1 = info.E0 + (info.Cols - 1) * info.CellM, gn1 = info.N0 + (info.Rows - 1) * info.CellM;
    var heaths = veg is null ? [] : veg.Meeting(veg.Heaths, info.E0, info.N0, ge1, gn1).Select(r => (Ring: r, Holes: veg.HolesOf(r),
      E0: r.Min(p => p[0]), E1: r.Max(p => p[0]), N0: r.Min(p => p[1]), N1: r.Max(p => p[1]))).ToArray();
    bool OnHeath(double e, double n) => heaths.Any(h => e >= h.E0 && e <= h.E1 && n >= h.N0 && n <= h.N1 && VegetationData.Inside(h.Ring, e, n)
      && !h.Holes.Any(q => VegetationData.Inside(q, e, n)));
    var shade = LandcoverShade.Classes(lc, info.Cols, info.Rows);
    red = null;
    for (var y = 0; y < info.Rows; y++) {       // texture top = north = last row
      var src = (info.Rows - 1 - y) * info.Cols;
      for (var x = 0; x < info.Cols; x++) {
        var cls = shade[src + x];
        double e = info.E0 + x * info.CellM, n = info.N0 + (info.Rows - 1 - y) * info.CellM;
        var (r, g, b, a) = cls switch { 0 => (1f, 0f, 0f, 0f), 1 => (0f, 1f, 0f, 0f), 3 => (0f, 0f, 1f, 0f), _ => (0f, 0f, 0f, 0f) };
        if (cls == 1 && heaths.Length > 0 && OnHeath(e, n)) (r, g, b, a) = (0f, 0.5f, 0.3f, 0.2f);
        if (palace && cls == 3) { var blend = (float)PalaceSite.GardenBlend(e, n); (g, b) = (blend, 1 - blend); }
        if (square && NearbySite.TrafalgarPrecinct(e, n)) (r, g, b, a) = (1, 0, 0, 0);   // the basins' floors too: paving round them
        if (cls is 0 or 4 && NearbySite.HorseGuardsParade(e, n)) (r, g, b, a) = (0, 0, 0, 1);
        var plaza = palace && cls is 0 or 4 && PalaceSite.InRedPlaza(e, n);   // the plaza before the Palace: red asphalt, paved or road
        if (plaza || asphalt?.Invoke(e, n) == true) (r, g, b, a) = (0, 0, 0, 0);
        if (palace && cls == 4 && PalaceSite.InRedRing(e, n) || plaza) (red ??= new byte[info.Cols * info.Rows])[y * info.Cols + x] = 255;
        var o = (y * info.Cols + x) * 4;
        rgba[o] = (byte)(r * 255); rgba[o + 1] = (byte)(g * 255); rgba[o + 2] = (byte)(b * 255); rgba[o + 3] = (byte)(a * 255);
      }
    }
    return rgba;
  }

  /// <summary>Terrain, roads and water of one world.json: the single-loop area, or one chunk of a network area (whose roads are its
  /// side streets: the network's own roads come from the graph, see <see cref="NetworkRoads"/>). Safe off the main thread.</summary>
  public static void Ground(Steps steps, WorldData world, Heightmap hm, byte[] landcover, WorldKit kit, Footpath[]? paths = null) {
    var info = world.Terrain;
    double oe = world.Origin.E, on = world.Origin.N;
    // The terrain material carries the landcover texture: made in the first step (main thread) from the bytes made here.
    var square = kit.Heritage.Contains("trafalgar-square");
    var parks = kit.CarParks.Meeting(info.E0, info.N0, info.E0 + info.Cols * info.CellM, info.N0 + info.Rows * info.CellM).ToArray();
    var rgb = LandcoverWeights(landcover, info, kit.Palace && world.Area == "london_p1", square, out var red, kit.Vegetation,
      parks.Length == 0 ? null : (e, n) => parks.Any(p => p.OnSurface(e, n)));
    var half = (float)info.CellM / 2;
    var north = WorldFrame.ToLocal(info.E0, info.N0 + (info.Rows - 1) * info.CellM, 0, oe, on);
    var stairs = HeritageDressing.Stairs(kit, info).Select(s => {
      var a = double.DegreesToRadians(s.StairBearing!.Value);
      return new Vector4((float)(s.E - oe), (float)(on - s.N), (float)Math.Sin(a), (float)-Math.Cos(a));
    }).ToArray();
    ShaderMaterial terrainMat = null!;
    steps.Add(_ => {
      terrainMat = (ShaderMaterial)kit.Terrain.Duplicate();
      if (stairs.Length > 0) {
        terrainMat.SetShaderParameter("stair_count", stairs.Length);
        terrainMat.SetShaderParameter("stairwells", stairs);
      }
      terrainMat.SetShaderParameter("grass_lift", LightRig.Of(App.I.Settings).GrassLift); // the ride's light (LightRig.GrassLift)
      using var image = Image.CreateFromData(info.Cols, info.Rows, false, Image.Format.Rgba8, rgb);
      using var texture = ImageTexture.CreateFromImage(image);
      terrainMat.SetShaderParameter("landcover", texture);
      if (red is not null) {
        using var redImage = Image.CreateFromData(info.Cols, info.Rows, false, Image.Format.R8, red);
        using var redTexture = ImageTexture.CreateFromImage(redImage);
        terrainMat.SetShaderParameter("red_ground", redTexture);
      }
      terrainMat.SetShaderParameter("lc_origin", new Vector2(north.X - half, north.Z - half));
      terrainMat.SetShaderParameter("lc_size", new Vector2(info.Cols * (float)info.CellM, info.Rows * (float)info.CellM));
    });

    // Terrain: 250 m tiles, LOD0 (stride 1) inside 600 m (fades out), LOD1 (stride 4) beyond, 0.5 m lower, both with skirts.
    // The authored memorial stands on its own basin floor, not on the heightmap's mound.
    Func<double, double, double, double>? ground = kit.Palace && world.Area == "london_p1" ? PalaceSite.MemorialGround : null;
    for (var row0 = 0; row0 < info.Rows - 1; row0 += TileCells)
      for (var col0 = 0; col0 < info.Cols - 1; col0 += TileCells) {
        var size = Math.Min(TileCells, Math.Min(info.Cols - 1 - col0, info.Rows - 1 - row0));
        Mesh(steps, $"T{col0}_{row0}_L0", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 1, oe, on, Palette, SkirtM, ground), () => terrainMat,
          rangeEnd: LodSwitchM, fade: true);
        Mesh(steps, $"T{col0}_{row0}_L1", MeshBuilders.TerrainTile(hm, landcover, info, col0, row0, size, 4, oe, on, Palette, SkirtM, ground), () => terrainMat,
          rangeBegin: LodSwitchM - LodMarginM, dropY: -FarLodDropM);
      }
    steps.Add(_ => terrainMat.Dispose()); // every tile holds it now

    // Roads: rideable = own mesh; the many side streets are merged per SideTileM tile.
    var buckets = new Dictionary<(int, int, int), List<MeshData>>(); // tile and surface (Side, red, setts, flags, gravel)
    foreach (var r in world.Roads) {
      var pts = r.Points.Select(p => WorldFrame.ToLocal(p[0], p[1], p[2], oe, on)).ToList();
      if (r.Closed && pts.Count > 1 && System.Numerics.Vector3.Distance(pts[0], pts[^1]) < 0.01f) pts.RemoveAt(pts.Count - 1);
      if (pts.Count < 2) continue;
      if (square && !r.Rideable && r.WidthM <= 4 && r.Name == "Trafalgar Square"
          && r.Points.Any(p => NearbySite.TrafalgarPrecinct(p[0], p[1]))) continue;
      var width = (float)(r.WidthM > 0 ? r.WidthM : 6);
      if (r.Rideable) {
        Mesh(steps, "Road_" + r.Id, MeshBuilders.RoadRibbon(pts, width, r.Closed, RideableLift), () => kit.Road, rangeEnd: 2500);
      } else {
        var tags = kit.Markings.Way(RoadMarks.WayId(r.Id));
        var surface = tags.Red != 0 ? 1 : tags.Surf switch { "sett" => 2, "flags" => 3, "gravel" => 4, _ => 0 };
        var key = ((int)Math.Floor((r.Points[0][0] - info.E0) / SideTileM), (int)Math.Floor((r.Points[0][1] - info.N0) / SideTileM), surface);
        if (!buckets.TryGetValue(key, out var l)) buckets[key] = l = new();
        var ribbon = MeshBuilders.RoadRibbon(pts, width, r.Closed, SideLift);
        for (var k = 1; k < ribbon.Colors.Length; k += 4) ribbon.Colors[k] = width / 16f; // the shader lays setts and flags across it
        if (kit.Palace && world.Area == "london_p1" && r.Points.Any(p => PalaceSite.InForecourt(p[0], p[1]) || PalaceSite.InMemorial(p[0], p[1]) || surface != 1 && PalaceSite.InRedPlaza(p[0], p[1])))
          ribbon = PalaceSite.ClearAuthoredGround(ribbon, oe, on, plaza: surface != 1);
        if (ribbon.Indices.Length > 0) l.Add(ribbon);
      }
    }
    // Mapped paths sit below street ribbons at crossings. Drape both edges on the terrain, especially on sloping banks.
    if (paths is not null && kit.Quality > 0) {
      foreach (var path in paths) {
        if (path.Kind != "osm" || path.Points.Length < 2) continue;
        var tags = kit.Markings.Way(path.Id[(path.Id.LastIndexOf('/') + 1)..]);
        if (tags.PathM is not (>= .9 and <= 4.5)) continue;
        var pts = path.Points.Select(p => WorldFrame.ToLocal(p[0], p[1], p[2], oe, on)).ToList();
        var ribbon = MeshBuilders.RoadRibbon(pts, (float)tags.PathM, path.Closed, 0);
        int surface = tags.Surf switch { "sett" => 2, "flags" => 3, "gravel" => 4, _ => 0 };
        for (int j = 0; j < ribbon.Positions.Length / 3; j++) {
          double e = oe + ribbon.Positions[j * 3], n = on - ribbon.Positions[j * 3 + 2];
          ribbon.Positions[j * 3 + 1] = (float)hm.HeightAt(e, n) + .043f + surface * .004f;
          ribbon.Colors[j * 4 + 1] = (float)tags.PathM / 16;
          ribbon.Colors[j * 4 + 2] = tags.Split == 1 ? .5f : .25f;
        }
        // The stair model supplies its own landing. Preserve the rest of each mapped path.
        if (stairs.Length > 0)
          ribbon = MeshBuilders.CutRibbon(ribbon, oe, on, (e, n) => stairs.Any(s => Math.Abs(e - oe - s.X) < 3.3 && Math.Abs(on - n - s.Y) < 3.3));
        else if (kit.Palace) ribbon = PalaceSite.ClearAuthoredGround(ribbon, oe, on, plaza: true);
        if (ribbon.Indices.Length == 0) continue;
        var key = ((int)Math.Floor((path.Points[0][0] - info.E0) / SideTileM), (int)Math.Floor((path.Points[0][1] - info.N0) / SideTileM), surface);
        if (!buckets.TryGetValue(key, out var batch)) buckets[key] = batch = new();
        batch.Add(ribbon);
      }
    }
    Material[] surfaces = [kit.Side, kit.SideRed, kit.SideSett, kit.SideFlags, kit.SideGravel];
    foreach (var (k, l) in buckets.Where(b => b.Value.Count > 0))
      Mesh(steps, $"Side_{k.Item1}_{k.Item2}" + (k.Item3 > 0 ? $"_{k.Item3}" : ""), MeshBuilders.Merge(l), () => surfaces[k.Item3], rangeEnd: SideRangeM, fade: true);

    // Water: flat polygons at h (terrain beneath is pushed 0.5 m lower by the pipeline), merged per side-street tile (a chunk: one mesh).
    var pools = new Dictionary<(int, int), List<MeshData>>();
    foreach (var w in world.Water) {
      if (kit.Palace && world.Area == "london_p1" && w.Polygon.All(p => PalaceSite.InMemorial(p[0], p[1]))) continue;
      if (square && w.Polygon.Length >= 3 && w.Polygon.All(p => NearbySite.TrafalgarPrecinct(p[0], p[1]))) continue;
      var poly = w.Polygon.Select(p => { var v = WorldFrame.ToLocal(p[0], p[1], 0, oe, on); return new System.Numerics.Vector2(v.X, v.Z); }).ToList();
      if (poly.Count < 3) continue;
      var key = ((int)Math.Floor((w.Polygon[0][0] - info.E0) / SideTileM), (int)Math.Floor((w.Polygon[0][1] - info.N0) / SideTileM));
      if (!pools.TryGetValue(key, out var l)) pools[key] = l = [];
      l.Add(MeshBuilders.FlatPolygon(poly, (float)w.H + WaterLift));
    }
    foreach (var (k, l) in pools.Where(p => p.Value.Any(m => m.Indices.Length > 0)))
      Mesh(steps, $"Water_{k.Item1}_{k.Item2}", MeshBuilders.Merge(l), () => kit.Water, rangeEnd: 2500);
  }

  /// <summary>The network's roads, one ribbon per graph edge, drawn whole (a few thousand quads) so they never wait for a chunk.
  /// Each edge sits a hair higher than the one before, so where edges overlap at a junction they don't flicker.</summary>
  public static void NetworkRoads(Node3D parent, RoadGraph g, Origin o, WorldKit kit) {
    var i = 0;
    foreach (var e in g.Edges.Values) {
      var pts = e.Points.Select(p => WorldFrame.ToLocal(p.E, p.N, p.H, o.E, o.N)).ToList();
      var mall = e.BaseId == "the-mall" && kit.WideMall;
      var red = mall || RoadMarks.Red(e.RoadName); // The Mall's ceremonial red asphalt, wide or not
      var width = (float)(e.WidthM > 0 ? e.WidthM : 6);
      var widths = mall ? e.Points.Select(p => (float)NearbySite.MallWidth(width, e.BaseOffsetM + p.RoadOffsetM)).ToArray() : null;
      if (e.Id == "exhibition-road") {
        // The paving runs across both footways. Keep the graph width at the vehicle running strip.
        using var stone = (ShaderMaterial)kit.Road.Duplicate();
        stone.SetShaderParameter("surface", 4);
        stone.SetShaderParameter("lines", false);
        var plaza = MeshBuilders.RoadRibbon(pts, 18, false, RideableLift);
        Instance(parent, "Road_Exhibition", MeshConvert.Arrays(plaza, out var mid), mid, stone);
        ExhibitionMasts(parent, e, o);
        continue;
      }
      var mesh = MeshBuilders.RoadRibbon(pts, width, false, RideableLift + 0.005f * (i++ % 4), widths);
      if (mall)
        for (var k = 0; k < e.Points.Count; k++) {
          var (left, right) = NearbySite.MallLaneMarks(e.BaseOffsetM + e.Points[k].RoadOffsetM);
          mesh.Colors[k * 8 + 1] = mesh.Colors[k * 8 + 5] = left;
          mesh.Colors[k * 8 + 2] = mesh.Colors[k * 8 + 6] = right;
        }
      var a = MeshConvert.Arrays(mesh, out var c);
      if (LondonFrontages.IsRoad(e.Id) && kit.Urban.Count > 0) {
        using var material = (ShaderMaterial)kit.Road.Duplicate();
        material.SetShaderParameter("street_width", width);
        material.SetShaderParameter("street_length", (float)e.LengthM);
        Instance(parent, "Road_" + e.Id, a, c, material);
      } else Instance(parent, "Road_" + e.Id, a, c, red ? kit.PalaceRoad : kit.Road);
    }
    if (kit.Heritage.Contains("admiralty-arch") && g.Edges.ContainsKey("the-mall")) {
      // The visual southern approach follows the secondary opening and rejoins the generated city road beyond it.
      (double E, double N, double H)[] south = [
        (529876, 180231, 7.30), (529894, 180241, 7.27), (529916, 180253, 7.29),
        (529945, 180266, 7.34), (529972.4333, 180285.6492, 7.30), (529981.8404, 180293.301, 7.12),
        (529991.2474, 180300.9527, 7.04), (530010.6, 180313.5, 7.43), (530024.5, 180319.3, 7.40)
      ];
      // Lift the adjoining fork a few millimetres above the main ribbon where they share the same red surface.
      var ribbon = MeshBuilders.RoadRibbon(south.Select(p => WorldFrame.ToLocal(p.E, p.N, p.H, o.E, o.N)).ToList(),
        5.5f, false, 0.184f, [1f, 4.5f, 5.5f, 5.5f, 5.5f, 5.5f, 5.5f, 5.5f, 1f]);
      using var material = (ShaderMaterial)kit.PalaceRoad.Duplicate();
      material.SetShaderParameter("dashes", 0f);
      var arrays = MeshConvert.Arrays(ribbon, out var centre);
      Instance(parent, "AdmiraltySouthApproach", arrays, centre, material);
    }
  }

  static void ExhibitionMasts(Node3D parent, GraphEdge edge, Origin o) {
    var steel = new Color("626b72"); var silver = new Color("abb4bb");
    var mast = new SceneryBuilder.Kit()
      .Cyl(.13f, .24f, 20, new(0, 10, 0), steel)
      .Cyl(.29f, .34f, 1.03f, new(0, .52f, 0), silver)
      .Cyl(.17f, .18f, 1.32f, new(0, 19.4f, 0), silver);
    foreach (var h in new[] { 8f, 13f, 17.8f }) {
      mast.Cyl(.25f, .25f, .23f, new(0, h, 0), silver);
      foreach (var sign in new[] { 1, -1 }) {
        mast.Box(new(.72f, .19f, .36f), new(sign * .49f, h, 0), steel);
        mast.Box(new(.53f, .07f, .28f), new(sign * .53f, h - .11f, 0), new Color("fff3cb"));
      }
    }
    using var model = mast.Build(SceneryBuilder.KitMat);
    var line = new Track([.. edge.Points.Select(q => new[] { q.E, q.N, q.H })]);
    List<Transform3D> row = [];
    for (double s = 21; s < edge.LengthM - 15; s += 25) {
      if (s is > 205 and < 230 or > 465 and < 490) continue; // Imperial College and Prince Consort roads
      var (e, n) = line.Offset(s, -4.4);
      var p = WorldFrame.ToLocal(e, n, line.At(s).H, o.E, o.N);
      row.Add(new Transform3D(Basis.Identity, new Vector3(p.X, p.Y, p.Z)));
    }
    SceneryBuilder.Multi(parent, "ExhibitionMasts", model, row, row[row.Count / 2].Origin, 920);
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
    using var kit = new WorldKit(area); // the built nodes hold what they use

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
