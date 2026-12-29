using System.Diagnostics;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Buildings (merged per 250 m tile per style), trees (swaying) and railings (MultiMesh per tile), landmark dressing, junction barriers,
/// park-side furniture and lamp-post banners. Build: the single-loop world at once; Chunk: one streamed chunk of a network area, as steps.</summary>
public static class SceneryBuilder {
  const float TileM = 250f;
  public const float SinkM = 1.5f;   // walls start this far below base_h; pushed to building.gdshader as sink_m so the window grid stays aligned
  const float BuildingRange = 1500, TreeRange = 800, TreeNearM = 320, TreeFadeM = 40, RailRange = 400, BarrierRange = 500, PropRange = 350;
  const float BannerW = 0.7f;

  /// <summary>A w x h m cloth (a subdivided quad, pinned along its left edge: UV.x = 0) in the flag_wave shader; amp = wave at the free edge, m.</summary>
  /// <summary>The lamp-post banner's cloth (WorldKit makes it once, on the main thread).</summary>
  internal static QuadMesh BannerCloth() => Cloth(BannerW, 1.5f, 6, 3, 0.05f);

  internal static QuadMesh Cloth(float w, float h, int segW, int segH, float amp) {
    var mat = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/flag_wave.gdshader") };
    mat.SetShaderParameter("width_m", w); mat.SetShaderParameter("amplitude", amp);
    return new QuadMesh { Size = new Vector2(w, h), SubdivideWidth = segW * 2, SubdivideDepth = segH * 2, Material = mat };
  }

  // Trees sway: each imported surface gets the foliage_sway shader with its own albedo (every tree mesh is one white-albedo surface).
  internal static void Sway(ArrayMesh[] meshes) {
    var shader = GD.Load<Shader>("res://style/shaders/foliage_sway.gdshader");
    var mats = new Dictionary<Color, ShaderMaterial>();
    foreach (var m in meshes)
      for (var s = 0; s < m.GetSurfaceCount(); s++) {
        if (m.SurfaceGetMaterial(s) is not BaseMaterial3D bm) continue;
        if (!mats.TryGetValue(bm.AlbedoColor, out var sm)) {
          mats[bm.AlbedoColor] = sm = new ShaderMaterial { Shader = shader };
          sm.SetShaderParameter("foliage", Foliage.Leaves.Value);
          sm.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
          sm.SetShaderParameter("quality", WorldDetailLevel.IndexOf(App.I.Settings.WorldDetail));
          sm.SetShaderParameter("albedo", bm.AlbedoColor); sm.SetShaderParameter("wind_dir", new Vector2(SkyLife.Wind.X, SkyLife.Wind.Z));
        }
        m.SurfaceSetMaterial(s, sm);
      }
    foreach (var sm in mats.Values) sm.Dispose(); // the meshes hold them
  }

  internal static readonly Material KitMat = new StandardMaterial3D { VertexColorUseAsAlbedo = true, VertexColorIsSrgb = true, Roughness = 1f };
  static readonly Material KitMatNoFog = new StandardMaterial3D { VertexColorUseAsAlbedo = true, VertexColorIsSrgb = true, Roughness = 1f, DisableFog = true };

  // Primitive kit: boxes/spheres/cylinders baked into one vertex-coloured mesh (the gantry uses it too; main thread: primitive meshes build on it).
  internal sealed class Kit {
    readonly List<Vector3> _v = new(), _n = new();
    readonly List<Color> _c = new();
    readonly List<int> _i = new();
    // A primitive's arrays, kept on disk by its shape (AssetLibrary.OnDisk): read back, each would stall the GPU for about a frame.
    Kit Add(FormattableString shape, Func<PrimitiveMesh> make, Vector3 pos, Color c, Vector3? scale = null) {
      var key = FormattableString.Invariant(shape);
      var a = AssetLibrary.OnDisk("shape-" + key.Md5Text(), key, 1, () => { using var m = make(); return [m.SurfaceGetArrays(0)]; })[0];
      var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
      var n = a[(int)Mesh.ArrayType.Normal].AsVector3Array();
      var idx = a[(int)Mesh.ArrayType.Index].AsInt32Array();
      var s = scale ?? Vector3.One; var off = _v.Count;
      for (var k = 0; k < v.Length; k++) { _v.Add(v[k] * s + pos); _n.Add((n[k] / s).Normalized()); _c.Add(c); }
      foreach (var i in idx) _i.Add(i + off);
      return this;
    }
    public Kit Box(Vector3 size, Vector3 pos, Color c) => Add($"box {size.X} {size.Y} {size.Z}", () => new BoxMesh { Size = size }, pos, c);
    public Kit Ball(float r, Vector3 pos, Color c, float sy = 1f) =>
      Add($"ball {r}", () => new SphereMesh { Radius = r, Height = 2 * r, RadialSegments = 10, Rings = 5 }, pos, c, new Vector3(1, sy, 1));
    public Kit Cyl(float rTop, float rBot, float h, Vector3 pos, Color c, int seg = 10) =>
      Add($"cyl {rTop} {rBot} {h} {seg}", () => new CylinderMesh { TopRadius = rTop, BottomRadius = rBot, Height = h, RadialSegments = seg, Rings = 1 }, pos, c);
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

  /// <summary>One stone gate pier; a gate is a pair, 0.9 m beyond each kerb (GatePiers).</summary>
  public static ArrayMesh PierMesh() {
    var stone = new Color("e6dcc6"); var cap = new Color("cfc4ab");
    return new Kit().Box(new(0.9f, 3f, 0.9f), new(0, 1.5f, 0), stone).Box(new(1.2f, 0.3f, 1.2f), new(0, 3.15f, 0), cap).Box(new(0.6f, 0.4f, 0.6f), new(0, 3.5f, 0), stone).Build(KitMat);
  }
  static void GatePiers(Dictionary<(int, int), List<Transform3D>> pxf, Transform3D xf, float w) {
    foreach (var x in new[] { -w / 2 - 0.9f, w / 2 + 0.9f }) Put(pxf, Tile(xf.Origin.X, xf.Origin.Z), xf * new Transform3D(Basis.Identity, new Vector3(x, 0, 0)));
  }

  // Deterministic position hash (replaces a Random so worlds are identical run to run); the trees' seed.
  static int Hash(double e, double n) => TreeSizing.Seed(e, n);

  const string Bollard = "black-bollard";
  // The Mall's ship-topped lamp standards (tools/assets/mall_lamp.py): paired across the road every 55 m, as Historic England's 44 standards
  // (list entry 1239084) line its 1 km both sides and the Memorial circus, through the Palace's stretch too (palace.py's forecourt has
  // its own four, PalaceDressing). They batch in half tiles at the tiles' prop switch: a whole tile only keeps a lamp in a rider's reach
  // at LOD0, so one 40-60 m ahead could cross-fade near a tile's corner; a half tile keeps every lamp within 100 m sharp (BatchLodTests).
  internal const string MallLamp = "mall-crown-lamp", WestminsterLamp = "westminster-lamp";
  const float MallLampM = (float)MallFlags.LampPitchM, PropLodFadeM = 20, MallLampCellM = TileM / 2;
  const double MouthClearM = 0.6, MallLampSlideM = 4; // furniture keeps this radius out of a crossing mouth; a Mall lamp pair slides at most this far
  const double RowSlideM = 8; // a kerb lamp slides at most this far along the kerb out of an OSM stand row's gap, else it is left out
  // Footprints the street kit keeps off (the models' bounds): a lamp's base, a bin (and a bench's depth), half a bench, a railing section;
  // a town street's lamp with the reach of the hanging baskets ParkKitDressing hangs on most of them (0.86 m along the kerb), so a bus
  // shelter's roof stands clear of them.
  const float LampR = 0.35f, BinR = 0.3f, BenchHalfM = 0.9f, RailR = 0.05f, RailHalfM = 1.0f, BasketLampR = 0.9f;
  static readonly float PropLodM = BatchLod.SwitchM(TileM, PropLodFadeM);
  // The batch tiles sit on the BNG grid (WorldFrame.Grid), so a streamed 500 m chunk holds four whole tiles, not six part ones (and the
  // Mall lamps' half tiles nest in them).
  // ponytail: one world at a time, so one grid; Build and Chunk set it from the world's origin (every chunk shares it).
  static (float X, float Z) _grid;
  internal static (int, int) Tile(float x, float z, float cellM = TileM) => ((int)MathF.Floor((x - _grid.X) / cellM), (int)MathF.Floor((z - _grid.Z) / cellM));
  internal static Vector3 TileCentre((int, int) t, float cellM = TileM) => new(_grid.X + (t.Item1 + 0.5f) * cellM, 0, _grid.Z + (t.Item2 + 0.5f) * cellM);
  static float LightCellM(string model) => model == MallLamp ? MallLampCellM : TileM;

  internal static void Multi(Node parent, string name, Mesh mesh, List<Transform3D> xf, Vector3 centre, float range, bool shadow = false,
      List<Color>? custom = null) =>
    Multi(parent, name, mesh, Packed(xf, centre, custom), centre, range, shadow, custom: custom is not null);

  /// <summary>A MultiMesh's instance buffer: per instance the three basis rows, each followed by its origin component, relative to
  /// <paramref name="centre"/>, then its custom data when given (StreetKit.Custom). Made where the transforms are (a chunk's worker), so
  /// its step hands it over in one write.</summary>
  internal static float[] Packed(List<Transform3D> xf, Vector3 centre, List<Color>? custom = null) {
    var stride = custom is null ? 12 : 16;
    var b = new float[xf.Count * stride];
    for (var i = 0; i < xf.Count; i++) {
      var (m, o, k) = (xf[i].Basis, xf[i].Origin - centre, i * stride);
      (b[k], b[k + 1], b[k + 2], b[k + 3]) = (m.X.X, m.Y.X, m.Z.X, o.X);
      (b[k + 4], b[k + 5], b[k + 6], b[k + 7]) = (m.X.Y, m.Y.Y, m.Z.Y, o.Y);
      (b[k + 8], b[k + 9], b[k + 10], b[k + 11]) = (m.X.Z, m.Y.Z, m.Z.Z, o.Z);
      if (custom is not null) (b[k + 12], b[k + 13], b[k + 14], b[k + 15]) = (custom[i].R, custom[i].G, custom[i].B, custom[i].A);
    }
    return b;
  }

  /// <summary>One MultiMesh node from a <see cref="Packed"/> buffer, seen from <paramref name="begin"/> to <paramref name="range"/> m
  /// (its centre's distance); a fade cross-fades that threshold over ±fade m instead of switching at once.
  /// Self fade is Forward+ only: on Mobile it acts as Disabled without hysteresis, so there the ± margins are the hysteresis of one clean switch.
  /// With <paramref name="custom"/> the buffer carries each instance's variation (StreetKit.Custom) and the model draws in its tinted
  /// copy (StreetKit.Tinted, street_prop.gdshader).</summary>
  internal static void Multi(Node parent, string name, Mesh mesh, float[] buffer, Vector3 centre, float range, bool shadow,
      float begin = 0, float beginFade = 0, float endFade = 0, bool custom = false) {
    using var mm = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseCustomData = custom,
      Mesh = custom && mesh is ArrayMesh am && AssetLibrary.Masked(am) ? StreetKit.Tinted(am) : mesh, InstanceCount = buffer.Length / (custom ? 16 : 12), Buffer = buffer }; // the node holds it
    parent.AddChild(new MultiMeshInstance3D { Name = name, Multimesh = mm, Position = centre, VisibilityRangeBegin = begin, VisibilityRangeEnd = range,
      VisibilityRangeBeginMargin = beginFade, VisibilityRangeEndMargin = endFade,
      VisibilityRangeFadeMode = beginFade + endFade > 0 && RenderingServer.GetCurrentRenderingMethod() == "forward_plus" ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off });
  }

  /// <summary>Trees of one model as two steps, one buffer write each: the full mesh while the batch's centre is within TreeNearM, the
  /// far LOD from there to TreeRange, the two cross-fading over ±TreeFadeM so a tile never pops. The buffer is made here, by the caller.</summary>
  internal static Action<Node3D>[] TreeSteps(string name, (ArrayMesh Near, ArrayMesh Far) model, List<Transform3D> xf, Vector3 centre, bool shadow) {
    var buffer = Packed(xf, centre);
    return [p => Multi(p, name, model.Near, buffer, centre, TreeNearM, shadow, endFade: TreeFadeM),
            p => Multi(p, name + "_far", model.Far, buffer, centre, TreeRange, shadow, TreeNearM, beginFade: TreeFadeM)];
  }

  /// <summary>One tile's trees: a near batch per model (TreeSteps' first step) and a far batch per far mesh, which a species' variants
  /// share (trees.json), so a tile draws at most one far batch per species beyond TreeNearM. Same centre and ranges as TreeSteps: the
  /// near and far batches cross-fade as one.</summary>
  static List<Action<Node3D>> TileTreeSteps(string name, WorldKit kit, List<(string Model, List<Transform3D> Xf)> models, Vector3 centre, bool shadow) {
    var steps = new List<Action<Node3D>>();
    foreach (var (model, xf) in models) { var buffer = Packed(xf, centre); var mesh = kit.Trees[model].Near;
      steps.Add(p => Multi(p, $"{name}_{model}", mesh, buffer, centre, TreeNearM, shadow, endFade: TreeFadeM)); }
    foreach (var far in models.GroupBy(m => kit.Trees[m.Model].Far)) { var buffer = Packed([.. far.SelectMany(m => m.Xf)], centre);
      steps.Add(p => Multi(p, $"{name}_{far.Key.ResourceName}", far.Key, buffer, centre, TreeRange, shadow, TreeNearM, beginFade: TreeFadeM)); }
    return steps;
  }

  /// <summary>Props with a far LOD (a manifest's lod1) as two steps, as TreeSteps: LOD0 to PropLodM from the batch, LOD1 from there to
  /// PropRange (or <paramref name="range"/>: a landmark's statues, seen as far as it is), cross-fading over ±PropLodFadeM. The batch must
  /// fit in a 250 m tile (PropLodM is sized for one).</summary>
  internal static Action<Node3D>[] LodPropSteps(string name, Mesh near, Mesh far, List<Transform3D> xf, Vector3 centre, bool shadow, float range = PropRange,
      List<Color>? custom = null) {
    var buffer = Packed(xf, centre, custom); var tinted = custom is not null;
    return [p => Multi(p, name, near, buffer, centre, PropLodM, shadow, endFade: PropLodFadeM, custom: tinted),
            p => Multi(p, name + "_far", far, buffer, centre, range, shadow, PropLodM, beginFade: PropLodFadeM, custom: tinted)];
  }
  static void Put<K>(Dictionary<K, List<Transform3D>> d, K key, Transform3D xf) where K : notnull { if (!d.TryGetValue(key, out var l)) d[key] = l = new(); l.Add(xf); }

  static (double e, double n) Centroid(double[][] ring) => (ring.Average(p => p[0]), ring.Average(p => p[1]));

  static (double[][] Ring, double MinE, double MaxE, double MinN, double MaxN)[] Banks(WorldData world) => world.Water.Where(w => w.Polygon.Length >= 3).Select(w => (
      Ring: w.Polygon, MinE: w.Polygon.Min(p => p[0]), MaxE: w.Polygon.Max(p => p[0]),
      MinN: w.Polygon.Min(p => p[1]), MaxN: w.Polygon.Max(p => p[1]))).ToArray();

  static Func<double, double, byte[], bool> Landcover(WorldData world, byte[] landcover) {
    var info = world.Terrain;
    var water = Banks(world);
    return (e, n, classes) => {
      int c = (int)((e - info.E0) / info.CellM + 0.5), r = (int)((n - info.N0) / info.CellM + 0.5);
      if (c < 0 || r < 0 || c >= info.Cols || r >= info.Rows || Array.IndexOf(classes, landcover[r * info.Cols + c]) < 0) return false;
      // Coarse cover cells can say grass inside the actual shoreline, especially on the loop.
      foreach (var w in water)
        if (e >= w.MinE && e <= w.MaxE && n >= w.MinN && n <= w.MaxN && InWater(w.Ring, e, n)) return false;
      return true;
    };
  }

  /// <summary>The single-loop world's scenery (M1), built at once.</summary>
  /// <param name="banners">Lamp-post banners (World detail Medium and High).</param>
  /// <returns>Where the benches stand (local): walkers stop at some of them.</returns>
  public static List<Vector3> Build(Node3D root, WorldData world, Heightmap hm, byte[] landcover, WorldKit kit, bool banners = true) {
    var sw = Stopwatch.StartNew();
    double oe = world.Origin.E, on = world.Origin.N;
    _grid = WorldFrame.Grid(oe, on, TileM);
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
    var steps = new Steps();
    var is_ = Landcover(world, landcover);
    Common(steps, world, kit, (_, _) => true, (e, n) => is_(e, n, ParkCover), ridden: Ridden(world.Roads.Where(r => r.Rideable).Select(r => (r.Points, r.WidthM))));
    var gates = LoopBarriers(steps, world, kit);
    var loop = world.Roads.First(r => r.Rideable && r.Closed);
    var lamps = new List<Vector3>();
    var (benches, bins) = Furniture(steps, [(loop.Points, loop.WidthM, RoadDressing.Loop, 0)], hm, is_, kit, L, _ => true, banners, lamps: lamps);
    // Gates: one bench and one bin on the park side of each pier pair (the side nearer the loop's centre); bench faces the Outer Circle.
    var loopL = loop.Points.Where((_, j) => j % 3 == 0).Select(q => L(q[0], q[1], q[2])).ToList();
    var parkCentre = new Vector3(loopL.Average(q => q.X), 0, loopL.Average(q => q.Z));
    foreach (var (w, xf) in gates) {
      var o = w / 2 + 2.6f;
      var side = (xf.Origin + xf.Basis.X * o - parkCentre).Length() < (xf.Origin - xf.Basis.X * o - parkCentre).Length() ? 1f : -1f;
      var bp = xf.Origin + xf.Basis.X * o * side - new Vector3(0, 0.1f, 0);
      var np = bp + xf.Basis.Z * 1.8f;
      var near = loopL.MinBy(q => new Vector2(q.X - bp.X, q.Z - bp.Z).LengthSquared());
      var face = Basis.LookingAt(new Vector3(near.X - bp.X, 0, near.Z - bp.Z), Vector3.Up);
      Put(benches, Tile(bp.X, bp.Z), new Transform3D(face, bp));
      Put(bins, Tile(np.X, np.Z), new Transform3D(face, np));
    }
    PropSteps(steps, benches, bins, kit);
    var roads = new LineIndex();
    foreach (var r in world.Roads) roads.Add(r.Points, (r.WidthM > 0 ? r.WidthM : 6) / 2);
    Planting.Add(steps, world, hm, kit, (_, _) => true, roads, WorldLoader.ReadLife(world.Area).Footpaths, is_, // M1's footpaths: kept clear, and tufted
      Planting.Props(oe, on, lamps, benches, bins));
    steps.Add(p => Aviary(p, hm, L, kit));
    if (kit.Regents.Sites.Count > 0) steps.Add(p => p.AddChild(new RegentsDressing { Origin = (oe, on), Regents = kit.Regents })); // the Nash terraces, as the network's
    // Hand-placed props: drop them into this scene without touching code.
    steps.Add(p => { if (ResourceLoader.Exists("res://world/regents_park/Dressing.tscn")) p.AddChild(GD.Load<PackedScene>("res://world/regents_park/Dressing.tscn").Instantiate()); });
    var scenery = new Node3D { Name = "Scenery" };
    root.AddChild(scenery);
    steps.RunAll(scenery);
    GD.Print($"[scenery] complete {sw.ElapsedMilliseconds} ms ({gates.Count} gates)");
    return benches.Values.SelectMany(l => l).Select(x => x.Origin).ToList();
  }

  // The two Blackfriars spans and Castle Baynard's roof leave no room for tree crowns or street lamps.
  static bool UnderCover(double e, double n) =>
    (e is >= 531621 and <= 531664 or >= 531705 and <= 531750) && n is >= 180820 and <= 180839
    || e is >= 531847 and <= 532151 && n is >= 180865 and <= 180881;

  /// <summary>One chunk of a network area: its buildings, trees and railings, the arches the network runs through, the barriers from its
  /// barriers.json, and the furniture each network road is dressed with (RoadDressings) where it crosses the chunk; banners with
  /// World detail Medium and High. Safe off the main thread.</summary>
  public static void Chunk(Steps steps, WorldData chunk, Heightmap hm, byte[] landcover, ChunkBarrier[] barriers, IEnumerable<GraphEdge> edges, ChunkInfo c, WorldKit kit,
      bool banners, Footpath[] footpaths, Func<double, double, double> frontageHeight, IEnumerable<(double[][] Footprint, double FaceM)>? models = null) {
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    _grid = WorldFrame.Grid(oe, on, TileM);
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    var district = new LineIndex();
    var districtStreets = new LineIndex();
    if (chunk.Area == "london_p1" && kit.Urban.Count > 0)
      foreach (var e in edges.Where(e => UrbanDressing.Lane(e.Id) || UrbanDressing.ParkEdge(e.Id))) {
        var park = UrbanDressing.ParkEdge(e.Id);
        var points = e.Points.Where(p => park || NearbySite.DressEdge(e.Id, p.RoadOffsetM, e.LengthM))
          .Select(p => new[] { p.E, p.N }).ToArray();
        district.Add(points, park ? 23 : 32);
        if (RoadDressings.For(e.RoadName) == RoadDressing.Street) districtStreets.Add(points, e.WidthM / 2 + 3);
      }
    bool Dressed(double e, double n) => district.Near(e, n, 0)
      || kit.Heritage.Contains("serpentine-south") && double.Hypot(e - 526761, n - 179994) < 56
      || kit.Heritage.Contains("serpentine-north") && double.Hypot(e - 527008, n - 180269) < 49;
    var frontages = kit.Frontages is { Available: true } fronts && chunk.Area == WorldLoader.NetworkArea
      ? new FrontageDressing.Chunk(fronts, fronts.Site(edges, chunk.Roads), hm, frontageHeight, kit.Quality) : null;
    var ground = Landcover(chunk, landcover);
    var avenues = new LineIndex(); // tree-lined: their trees are planes (TreeSite.Avenue)
    foreach (var e in edges.Where(e => e.BaseId is "the-mall" or "constitution-hill" or "park-lane" or "holland-park-avenue"))
      avenues.Add([.. e.Points.Select(q => new[] { q.E, q.N })], e.WidthM / 2 + AvenueM);
    var mainRoads = new LineIndex(); // the network's roads: a street tree further off them stands on a side street (TreeSite.SideStreet)
    foreach (var e in edges) mainRoads.Add([.. e.Points.Select(q => new[] { q.E, q.N })], e.WidthM / 2 + MainRoadM);
    Common(steps, chunk, kit, Inside, (e, n) => ground(e, n, ParkCover), landmarks: false, dressed: Dressed, frontages: frontages,
      ridden: Ridden(edges.Select(e => (e.Points.Select(q => new[] { q.E, q.N }).ToArray(), e.WidthM))), avenues: avenues, models: models,
      mainRoads: mainRoads);
    frontages?.Add(steps);
    // Ride-through arches: bright stone, cut from the footprint so the road runs under them (ArchGeometry), 6 m clear of its surface.
    foreach (var a in chunk.Arches ?? []) {
      if (NearbySite.Replaces(chunk.Area, a.Id, kit.Heritage)) continue;
      var edge = edges.MinBy(e => e.Points.Min(p => double.Hypot(p.E - a.E, p.N - a.N)))!; // the road through it
      var roadH = edge.Points.MinBy(p => double.Hypot(p.E - a.E, p.N - a.N))!.H + WorldLoader.RideableLift;
      var half = a.Piers is null ? ArchGeometry.OpeningHalfM(a, edge.Points.Select(p => (p.E, p.N)), edge.WidthM) : 0;
      LondonArchitecture? finish = a.Piers is null ? null : new LondonArchitecture(a.Id switch {
        "osm-154381337" => LondonMasonry.RedBrick, // City of London School
        "osm-468181455" or "osm-140208745" => LondonMasonry.Glass,
        _ => LondonMasonry.ModernStone
      }, LondonFrontages.AppearanceSeed(a.Id));
      var m = MeshBuilders.Merge(ArchGeometry.Blocks(a, roadH, SinkM, half).Select(b => MeshBuilders.Extrude(
        [.. b.Polygon.Select(p => { var v = WorldFrame.ToLocal(p[0], p[1], 0, oe, on); return new System.Numerics.Vector2(v.X, v.Z); })], (float)b.Bottom, (float)(b.Top - b.Bottom), b.Overhead, architecture: finish)));
      if (finish is null) {
        for (var i = 0; i < m.Colors.Length; i += 4) (m.Colors[i], m.Colors[i + 1], m.Colors[i + 2]) = (0.93f, 0.89f, 0.80f); // Portland stone
      }
      var arrays = MeshConvert.Arrays(m, out var centre); var name = "Arch_" + a.Id;
      steps.Add(p => WorldLoader.Instance(p, name, arrays, centre, finish is null ? KitMat : kit.LondonBuildings, BuildingRange, shadow: true));
    }
    // Barriers: across each closed side street, laid out as M1's; heading_rad runs along the street, so the barrier's length axis is across it.
    var bxf = new Dictionary<(int, int), List<Transform3D>>(); var gxf = new Dictionary<(int, int), List<Transform3D>>();
    var rxf = new Dictionary<(int, int), List<Transform3D>>();
    var sides = chunk.Roads.Where(r => !r.Rideable).Select(r => (IReadOnlyList<double[]>)r.Points).ToList();
    foreach (var b in barriers) {
      var pos = L(b.E, b.N, b.Z); var dir = new Vector3((float)Math.Sin(b.HeadingRad), 0, (float)-Math.Cos(b.HeadingRad));
      var w = MathF.Round((float)(b.WidthM > 0 ? b.WidthM : 6));
      var xf = new Transform3D(Basis.FromEuler(new Vector3(0, MathF.Atan2(-dir.Z, dir.X) + MathF.PI / 2, 0)), pos + new Vector3(0, 0.1f, 0));
      BarrierUnits(bxf, xf, w, kit, SideStreetClosure.Row(b.E, b.N, b.HeadingRad, w, SideStreetClosure.HeightNear(sides, b.E, b.N, 3) + WorldLoader.SideLift, hm.HeightAt));
      if (b.Gate) GatePiers(kit.Regents.InPark(b.E, b.N) ? rxf : gxf, xf, w); // the park's gates: Nash piers
    }
    AddBarriers(steps, bxf, kit);
    foreach (var (k, l) in gxf) steps.Add(p => Multi(p, $"Gate_{k.Item1}_{k.Item2}", kit.Pier, l, TileCentre(k), BarrierRange));
    foreach (var (k, l) in rxf) steps.Add(p => Multi(p, $"ParkGate_{k.Item1}_{k.Item2}", kit.ParkPier, l, TileCentre(k), BarrierRange));
    // Furniture by route (RoadDressings): kerb railings keep clear of OSM's (within a 4 m cell of one, or next to it)
    var osm = new HashSet<(int, int)>();
    foreach (var run in chunk.Railings)
      for (var i = 0; i + 1 < run.Length; i++)
        for (double t = 0, len = double.Hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]); t <= len; t += 2)
          osm.Add(((int)Math.Floor((run[i][0] + (run[i + 1][0] - run[i][0]) * t / Math.Max(len, 1e-9)) / 4), (int)Math.Floor((run[i][1] + (run[i + 1][1] - run[i][1]) * t / Math.Max(len, 1e-9)) / 4)));
    bool NearOsm(double e, double n) { int x = (int)Math.Floor(e / 4), y = (int)Math.Floor(n / 4); for (var dx = -1; dx <= 1; dx++) for (var dy = -1; dy <= 1; dy++) if (osm.Contains((x + dx, y + dy))) return true; return false; }
    var roads = edges.Select(e => (e.Points.Select(q => new[] { q.E, q.N, q.H }).ToArray(), e.WidthM, RoadDressings.For(e.RoadName), e.BaseOffsetM)).ToList();
    var carriageways = new LineIndex(); // the network's roads (tagged by their order in roads) and this chunk's side streets
    for (var i = 0; i < roads.Count; i++) carriageways.Add(roads[i].Item1, (roads[i].WidthM > 0 ? roads[i].WidthM : 7) / 2, i);
    foreach (var r in chunk.Roads) carriageways.Add(r.Points, (r.WidthM > 0 ? r.WidthM : 6) / 2);
    var paths = new LineIndex(); // the footpaths walkers follow (not the pavements beside the roads): kerb railings leave them a gap
    foreach (var f in footpaths.Where(f => f.Kind != "pavement")) paths.Add(f.Points, 0);
    var palace = kit.Palace && chunk.Area == "london_p1";
    var flights = HeritageDressing.Stairs(kit, chunk.Terrain).Select(s => s.Flight()).ToArray();
    var stairZones = new LineIndex();
    foreach (var flight in flights) stairZones.Add(flight, 1.65);
    var cuttings = new LineIndex();
    foreach (var wall in kit.RoadStructures.Walls) cuttings.Add(wall.Line, 2.8);
    bool Free(Vector3 p) => !cuttings.Near(p.X + oe, on - p.Z, 0) && (flights.Length == 0 || !stairZones.Near(p.X + oe, on - p.Z, .3)) && Inside(p.X + oe, on - p.Z) && !UrbanDressing.InMonument(kit, p.X + oe, on - p.Z) && !UnderCover(p.X + oe, on - p.Z);
    var lamps = new List<Vector3>();
    // Lamps, bins, benches and kerb railings keep out of the crossings' dropped-kerb mouths and blisters (a Mall lamp pair slides instead).
    var zones = new CrossingZones(kit.Markings); var mouthDrops = 0; var edgeIds = edges.Select(e => e.Id).ToArray();
    bool Clear(Vector3 p) => !(zones.InMouth(p.X + oe, on - p.Z, MouthClearM) && ++mouthDrops > 0);
    var kerbside = new LineIndex(); // the lamps, bins, benches and railings placed here (BNG): the street kit keeps off them
    foreach (var wall in kit.RoadStructures.Walls) kerbside.Add(wall.Line, 2.8);
    foreach (var flight in flights) kerbside.Add(flight, 1.65);
    var streetLamps = new List<Transform3D>();
    // the roads a piece may stand on the deck of (StreetRules.Ground), and nothing stands in the air beside a bridge's drawn deck (OverVoid)
    var decks = edges.Where(e => e.Points.Any(q => q.E >= c.E0 - 30 && q.E < c.E1 + 30 && q.N >= c.N0 - 30 && q.N < c.N1 + 30)).ToList();
    var bridges = kit.RoadStructures.Decks.Where(d => d.Line.Any(q => q[0] >= c.E0 - 30 && q[0] < c.E1 + 30 && q[1] >= c.N0 - 30 && q[1] < c.N1 + 30)).ToList();
    if (chunk.Area == WorldLoader.NetworkArea && BoundaryDressing.Available) {   // the typed boundaries, cut at the lanes and the models
      var guard = LaneGuard.For(edges as IReadOnlyCollection<GraphEdge> ?? [.. edges]);
      var onRoad = Ridden(edges.Select(e => (e.Points.Select(q => new[] { q.E, q.N }).ToArray(), e.WidthM)));
      var clearOf = StreetFurniture.ClearOfBuildings(models ?? Models(chunk, kit));
      BoundaryDressing.Quays(steps, kit, chunk.Origin, c, hm, guard, Inside, onRoad, kerbside);
      var runs = BoundaryDressing.Near(c, 10).Concat(StreetKit.GuardRails(edges as IReadOnlyCollection<GraphEdge> ?? [.. edges], kit)
        .Where(r => r.Pts.Any(q => q[0] >= c.E0 - 20 && q[0] < c.E1 + 20 && q[1] >= c.N0 - 20 && q[1] < c.N1 + 20)));
      var n = BoundaryDressing.Add(steps, runs, kit,
        ok: (e, n) => !cuttings.Near(e, n, 0) && !guard.Blocks(e, n, 0.15) && !onRoad(e, n) && clearOf(e, n, 0) && !(palace && PalaceSite.ReplaceFurniture(e, n))
          && !StreetRules.OverVoid(decks, bridges, hm.HeightAt, e, n, 0, WorldLoader.RideableLift),
        owns: Inside, L: (e, n, _) => L(e, n, StreetRules.Ground(decks, hm.HeightAt, e, n, WorldLoader.RideableLift)), name: "Bound", took: (a, b, r) => kerbside.Add([[a.E, a.N], [b.E, b.N]], r),
        monument: (e, n) => UrbanDressing.InMonument(kit, e, n));
      GD.Print($"[boundary] chunk {c.Id}: {n} sections");
    }
    var racks = StreetKit.Racks(chunk, hm, edges, c, kit, footpaths, ground);   // OSM's stand rows keep their nodes: the lamps keep their gap
    var (benches, bins) = Furniture(steps, roads, hm, ground, kit, L,
      p => Free(p) && !(palace && PalaceSite.ReplaceFurniture(p.X + oe, on - p.Z)) && Clear(p),
      banners, NearOsm, carriageways, paths, chunk.Area == "london_p1" ? Dressed : null,
      // The Mall lamp standards run on through the Palace's stretch of The Mall (palace.py has none there), clear of its forecourt and memorial.
      keepMallLamp: p => Free(p) && !(palace && (PalaceSite.InForecourt(p.X + oe, on - p.Z) || PalaceSite.InMemorial(p.X + oe, on - p.Z))) && Clear(p),
      mouth: zones.InMouth, streetLamp: i => edgeIds[i] == "baker-street" ? WestminsterLamp : null,
      took: (a, b, r) => kerbside.Add([[a.X + oe, on - a.Z], [b.X + oe, on - b.Z]], r), lamps: lamps, streetLamps: streetLamps,
      rowGap: racks.Count == 0 ? null : (e, n) => racks.Any(r => StreetFurniture.InRowGap(e, n, r.A, r.B)));
    if (mouthDrops > 0) GD.Print($"[street] chunk {c.Id}: {mouthDrops} lamps, bins, benches or railings kept out of crossing mouths");
    PropSteps(steps, benches, bins, kit, chunk.Area == "london_p1" ? Dressed : null, oe, on, districtStreets);
    if (chunk.Area == WorldLoader.NetworkArea) {   // the cheering crowds along the roads (1.5): on the pavement, off other roads and buildings
      var clearOfBuildings = StreetFurniture.ClearOfBuildings(models ?? Models(chunk, kit));
      RoadsideCrowd.Chunk(steps, edges as IReadOnlyCollection<GraphEdge> ?? [.. edges], c, hm, Inside,
        (e, n) => hm.Walkable(e, n) && !cuttings.Near(e, n, 0) && !UnderCover(e, n) && carriageways.Near(e, n, 0.4) is false && clearOfBuildings(e, n, 0.3) && !zones.InMouth(e, n, MouthClearM) && ground(e, n, [0, 1, 3, 4])
          && !StreetRules.OverVoid(decks, bridges, hm.HeightAt, e, n, 0.3, WorldLoader.RideableLift),
        lamps, oe, on, WorldDetailLevel.For(App.I.Settings.WorldDetail).Spectators / 4, banners);
    }
    var props = Planting.Props(oe, on, lamps, benches, bins);
    // OSM's post boxes, bus stops, cycle docks and signs first: the high streets' generated dressing and the planting keep off them
    var streetKit = new LineIndex();
    StreetKit.Chunk(steps, chunk, hm, edges, c, kit, footpaths, ground, kerbside,
      (a, b, r) => { streetKit.Add([[a.E, a.N], [b.E, b.N]], r); props.Add([[a.E, a.N], [b.E, b.N]], r); }, cuttings: cuttings);
    UrbanDressing.Chunk(steps, chunk, hm, edges, kit, Inside, carriageways, paths, ground, props, streetKit, [.. lamps.Select(p => (p.X + oe, on - p.Z))]);
    Planting.Add(steps, chunk, hm, kit, Inside, carriageways, footpaths, ground, props);
    ParkKitDressing.Chunk(steps, chunk, hm, edges, c, kit, carriageways, streetLamps);
    LevelsDressing.Chunk(steps, chunk, hm, c, kit, carriageways);
    CarParkDressing.Chunk(steps, chunk, hm, c, kit);
    RoadStructuresDressing.Chunk(steps, chunk, hm, c, kit);
    RailwayDressing.Chunk(steps, chunk, hm, c, kit);
  }

  static readonly byte[] ParkCover = [1, 3]; // landcover grass and wood
  const double AvenueM = 30, WatersideM = 25; // an avenue's trees stand within this of its kerb; a waterside tree within this of the water
  const double MainRoadM = 15; // a main road's street trees stand within this of its kerb

  /// <summary>Is BNG (e, n) on one of these carriageways, inside its kerbs? (The lane check is the safety net beyond them.)</summary>
  static Func<double, double, bool> Ridden(IEnumerable<(double[][] Points, double WidthM)> roads) {
    var index = new LineIndex();
    foreach (var (points, width) in roads) index.Add(points, (width > 0 ? width : 6) / 2);
    return (e, n) => index.Near(e, n, 0);
  }

  /// <summary>What an OSM railing keeps off where a landmark model stands on the world's footprints in their stead (a hero whose GLB is
  /// there, a Regent's model): StreetFurniture.RailOutlines.</summary>
  public static (double[][] Footprint, double FaceM)[] Models(WorldData world, WorldKit kit) =>
    [.. world.Buildings.SelectMany(b => StreetFurniture.RailOutlines(world.Area, b.Id, b.Footprint, kit.Heritage, kit.Regents))];

  /// <summary>Buildings, trees, railings and (with <paramref name="landmarks"/>) the dressed landmarks of a world.json, each kept where
  /// <paramref name="keep"/>(e, n) holds; without, a landmark's building is left out (the area places it). <paramref name="park"/>: is
  /// (e, n) park ground (grass or wood). <paramref name="ridden"/>: is (e, n) on a road the routes ride (Ridden), which no railing section
  /// touches. <paramref name="avenues"/>: the tree-lined roads, whose trees are planes. <paramref name="models"/>: the footprints a landmark
  /// model stands on (Models; default the world's), which no railing section touches. <paramref name="mainRoads"/>: the network's roads
  /// (a street tree off them is a side street's); null: every street tree is a main road's.</summary>
  static void Common(Steps steps, WorldData world, WorldKit kit, Func<double, double, bool> keep, Func<double, double, bool> park, bool landmarks = true,
      Func<double, double, bool>? dressed = null, FrontageDressing.Chunk? frontages = null, Func<double, double, bool>? ridden = null,
      LineIndex? avenues = null, IEnumerable<(double[][] Footprint, double FaceM)>? models = null, LineIndex? mainRoads = null) {
    double oe = world.Origin.E, on = world.Origin.N;
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }

    // London shares a facade material per tile, with per-building finishes stored in the mesh.
    var london = world.Area == WorldLoader.NetworkArea;
    var buckets = new Dictionary<((int, int), string), List<MeshData>>();
    foreach (var b in world.Buildings) {
      // the Palace's site, a hero, a park kiosk (ParkKitDressing) or a Nash terrace (RegentsDressing) stands in; the street kit hangs
      // nothing on such an outline (StreetFurniture.OnWall)
      if (StreetFurniture.ModelStandsIn(world.Area, b.Id, kit.Heritage, kit.Regents, kit.Palace, kit.ParkKit)) continue;
      if (b.Name == "London Central Mosque") { if (landmarks) steps.Add(p => Mosque(p, b, L, kit)); continue; }
      if (b.Name == "BT Tower") { if (landmarks) steps.Add(p => BtTower(p, b, L, kit)); continue; }
      var fp = b.Footprint.Select(p => { var v = WorldFrame.ToLocal(p[0], p[1], 0, oe, on); return new System.Numerics.Vector2(v.X, v.Z); }).ToList();
      if (fp.Count < 3) continue;
      var style = b.Id == "osm-120316250" && kit.Heritage.Contains("apsley-gate") ? "civic" : b.Style;
      var key = (Tile(fp.Average(p => p.X), fp.Average(p => p.Y)), london ? "london" : WorldKit.Styles.Contains(style) ? style : "brick");
      var finish = london ? LondonArchitecture.For(b, b.Footprint.Average(p => p[0]), b.Footprint.Average(p => p[1]), kit.Frontages?.Facades.Tags(b.Id))
        : (LondonArchitecture?)null;
      if (!buckets.TryGetValue(key, out var l)) buckets[key] = l = new();
      var replacement = frontages?.Fit(b, world);
      var top = london ? LondonFrontages.ShellHeight(b, kit.Frontages?.Facades.Tags(b.Id)) : b.HeightM;   // M12: Selfridges to its LiDAR eaves
      l.Add(MeshBuilders.Extrude(fp, (float)b.BaseH - SinkM, (float)top + SinkM, omitWalls: replacement, architecture: finish));
    }
    foreach (var (k, l) in buckets) {
      var a = MeshConvert.Arrays(MeshBuilders.Merge(l), out var centre); var name = $"B_{k.Item1.Item1}_{k.Item1.Item2}_{k.Item2}";
      steps.Add(p => {
        using var mesh = MeshConvert.Mesh(a, london ? kit.LondonBuildings : kit.Buildings[k.Item2]); a.Dispose(); // the node holds the mesh; the arrays are on the GPU
        p.AddChild(new MeshInstance3D { Name = name, Mesh = mesh, Position = centre, VisibilityRangeEnd = BuildingRange });
      });
    }

    // Trees, one style, eight species (TreeSpecies): OSM's genus where vegetation.json has one, else by place: planes on the main roads
    // and avenues, cherries in garden squares and for small canopies, poplars at the water's edge, limes, oaks and chestnuts in the
    // parks, oaks and birches in the woods, birches on scrub and heaths, a mix led by planes on the side streets, the odd copper beech
    // a scattered specimen. Streamed chunks agree on each tree's species, model, size and yaw (all from its position).
    var tb = new Dictionary<((int, int), string), List<Transform3D>>();
    var water = Banks(world);
    var shores = new LineIndex();
    foreach (var w in water) shores.Add([.. w.Ring, w.Ring[0]], 0);
    var veg = kit.Vegetation;
    TreeSite Site(double e, double n) => avenues?.Near(e, n, 0) == true ? TreeSite.Avenue : veg.InGarden(e, n) ? TreeSite.Garden
      : veg.InWood(e, n) ? TreeSite.Wood : veg.InScrub(e, n) || veg.InHeath(e, n) ? TreeSite.Heath
      : !park(e, n) ? (mainRoads?.Near(e, n, 0) != false ? TreeSite.Street : TreeSite.SideStreet)
      : shores.Near(e, n, WatersideM) ? TreeSite.Waterside : TreeSite.Park;
    foreach (var t in frontages is null ? world.Trees : world.Trees.Concat(frontages.GardenTrees)) {
      if (!keep(t[0], t[1])) continue;
      if (water.Any(w => t[0] >= w.MinE && t[0] <= w.MaxE && t[1] >= w.MinN && t[1] <= w.MaxN
          && InWater(w.Ring, t[0], t[1]))) continue;
      if (world.Area == "london_p1" && (UrbanDressing.InMonument(kit, t[0], t[1]) || UnderCover(t[0], t[1]))) continue;
      if (kit.Palace && world.Area == "london_p1" && PalaceSite.ReplaceVegetation(t[0], t[1])) continue;
      var p = L(t[0], t[1], t[2]);
      var seed = TreeSizing.Seed(t[0], t[1]);
      var species = TreeSpecies.Pick(veg.Genus(t[0], t[1]), Site(t[0], t[1]), t[3], t[0], t[1]);
      var sc = TreeSizing.Size(t[3], seed, species);
      Put(tb, (Tile(p.X, p.Z), TreeSizing.Model(species, seed)), new Transform3D(Basis.FromEuler(new Vector3(0, TreeSizing.YawRad(seed), 0)).Scaled(Vector3.One * sc), p));
    }
    foreach (var tile in tb.GroupBy(kv => kv.Key.Item1))
      steps.AddRange(TileTreeSteps($"Tr_{tile.Key.Item1}_{tile.Key.Item2}", kit, [.. tile.Select(kv => (kv.Key.Item2, kv.Value))], TileCentre(tile.Key), kit.Detail > 0));

    // Railings: a segment every ~2 m along each run, yawed to the run direction. Where OSM draws a run across a ridden road (a park gate
    // standing open, a crossing mapped as one line), the sections reaching onto the carriageway are left out: the lanes stay clear.
    bool OnRoad(Vector3 p) => ridden?.Invoke(p.X + oe, on - p.Z) == true;
    // A landmark model on OSM footprints the game leaves out (a hero, a Regent's model) stands proud of them, with its own area
    // railings: an OSM wall or fence there runs through its porticos and arches (Cumberland Terrace's, Apsley House's pier), so no
    // section stands in a replaced footprint or within the model's parts at railing height (StreetFurniture.RailOutlines)
    var clear = StreetFurniture.ClearOfBuildings(models ?? Models(world, kit));
    bool InModel(Vector3 p) => !clear(p.X + oe, on - p.Z, 0);
    var rb = new Dictionary<((int, int), string), List<Transform3D>>();
    var kept = new List<(((int, int), string) Key, Transform3D Xf)>();
    // a network area with boundaries.json draws its typed runs instead (BoundaryDressing, from Chunk)
    foreach (var run in world.Area == WorldLoader.NetworkArea && BoundaryDressing.Available ? [] : world.Railings) {
      var pts = run.Select(p => L(p[0], p[1], p[2])).ToList();
      var fence = pts.Count < 2 ? "iron-rail" : (Hash(pts[0].X + oe, on - pts[0].Z) & 7) switch {
        0 or 1 => "hoop-fence", 2 or 3 => "finial-fence", _ => "iron-rail",
      };
      if (!kit.Urban.ContainsKey(fence)) fence = "iron-rail";
      kept.Clear(); var inMonument = 0;
      for (var i = 0; i + 1 < pts.Count; i++) {
        var a = pts[i]; var d = pts[i + 1] - a; var len = new Vector3(d.X, 0, d.Z).Length();
        if (len < 0.1f) continue;
        var yaw = Basis.FromEuler(new Vector3(0, MathF.Atan2(-d.Z, d.X), 0));
        var count = Math.Max(1, (int)MathF.Round(len / 2f));
        var half = d * (0.5f / count); // a section's half, along the run
        for (var s = 0; s < count; s++) {
          var pos = a + d * ((s + 0.5f) / count);
          if (OnRoad(pos) || OnRoad(pos - half) || OnRoad(pos + half)) continue;
          if (InModel(pos) || InModel(pos - half) || InModel(pos + half)) continue;
          if (world.Area == "london_p1" && UrbanDressing.InMonument(kit, pos.X + oe, on - pos.Z)) { inMonument++; continue; }
          if (kit.Palace && world.Area == "london_p1" && PalaceSite.ReplaceFurniture(pos.X + oe, on - pos.Z)) continue;
          var model = dressed?.Invoke(pos.X + oe, on - pos.Z) == true && kit.Urban.ContainsKey(fence) ? fence : "";
          kept.Add(((Tile(pos.X, pos.Z), model), new Transform3D(yaw * Basis.FromScale(new Vector3(len / count / 2f, model.Length > 0 ? 1f : 1.3f, 1)), pos)));   // stretch along the run so it has no gaps
        }
      }
      // a run mostly inside a monument's clearing is the monument's own (the fences mapped round Nelson's podium): all of it goes, not
      // leaving its ends as orphan stubs
      if (inMonument > kept.Count) continue;
      foreach (var (key, xf) in kept) Put(rb, key, xf);
    }
    foreach (var ((tile, model), l) in rb)
      steps.Add(p => Multi(p, $"Rail_{tile.Item1}_{tile.Item2}_{model}", model.Length > 0 ? kit.Urban[model] : kit.Rail, l, TileCentre(tile), RailRange, model.Length > 0 && kit.Detail == 2));
  }

  // Close a road w wide: a row of black heritage bollards (SideStreetClosure) where the urban kit has them, each sunk 8 cm into the foot
  // its row gives it (none: the barrier's own height), else works barriers side by side.
  static void BarrierUnits(Dictionary<(int, int), List<Transform3D>> bxf, Transform3D xf, float w, WorldKit kit, (double Offset, double FootH)[]? row = null) {
    var key = Tile(xf.Origin.X, xf.Origin.Z);
    if (kit.Urban.ContainsKey(Bollard)) {
      foreach (var (o, foot) in row ?? [.. SideStreetClosure.Bollards(w).Select(o => (o, (double)xf.Origin.Y))])
        Put(bxf, key, xf * new Transform3D(Basis.Identity, new Vector3((float)o, (float)foot - xf.Origin.Y - 0.08f, 0)));
      return;
    }
    var barrierW = kit.BarrierW;
    var nb = Math.Max(1, (int)MathF.Ceiling(w / barrierW));
    for (var u = 0; u < nb; u++) Put(bxf, key, xf * new Transform3D(Basis.Identity, new Vector3((u + 0.5f) / nb * w - w / 2, 0, 0)) * new Transform3D(Basis.FromScale(new Vector3(w / nb / barrierW, 1, 1)), Vector3.Zero));
  }

  // The closures BarrierUnits laid out, one batch a tile: bollards, or works barriers without the urban kit.
  static void AddBarriers(Steps steps, Dictionary<(int, int), List<Transform3D>> bxf, WorldKit kit) {
    var mesh = kit.Urban.GetValueOrDefault(Bollard) ?? kit.Barrier;
    foreach (var (k, l) in bxf) steps.Add(p => Multi(p, $"Barrier_{k.Item1}_{k.Item2}", mesh, l, TileCentre(k), BarrierRange));
  }

  static bool InWater(double[][] ring, double e, double n) {
    var inside = false;
    for (int i = 0, j = ring.Length - 1; i < ring.Length; j = i++) {
      var a = ring[i];
      var b = ring[j];
      if ((a[1] > n) != (b[1] > n) && e < (b[0] - a[0]) * (n - a[1]) / (b[1] - a[1]) + a[0])
        inside = !inside;
    }
    return inside;
  }

  /// <summary>Single-loop world: non-rideable road ends within 10 m of the Outer Circle get a striped barrier set back across the side
  /// road, gates also stone piers. Returns the gates (road width, transform) for their benches.</summary>
  static List<(float W, Transform3D Xf)> LoopBarriers(Steps steps, WorldData world, WorldKit kit) {
    double oe = world.Origin.E, on = world.Origin.N;
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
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
    var bxf = new Dictionary<(int, int), List<Transform3D>>();   // per tile
    var gxf = new Dictionary<(int, int), List<Transform3D>>();   // gate piers, same keys
    var gates = new List<(float, Transform3D)>();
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
        BarrierUnits(bxf, xf, w, kit);
        if (isGate) { GatePiers(gxf, xf, w); gates.Add((w, xf)); }
      }
    }
    AddBarriers(steps, bxf, kit); // ponytail: the single-loop world has no urban kit, so works barriers, never bollards
    foreach (var (k, l) in gxf) steps.Add(p => Multi(p, $"Gate_{k.Item1}_{k.Item2}", kit.ParkPier, l, TileCentre(k), BarrierRange)); // the park's gates
    return gates;
  }

  /// <summary>Furniture beside each road, by its RoadDressing. Spacing runs from each road's start, so chunks agree where a road crosses
  /// them; "right" is the right of the road's point order (the park side of M1's clockwise Outer Circle). Loop (M1): on the right, street
  /// lights, bushes and bench + bin pairs on grass or wood, a banner on the post nearest each 120 m on straights. Park: the same on both
  /// sides, and railings along the kerb on the grass where OSM has none near (<paramref name="osmRail"/>), with a gap at every footpath
  /// (<paramref name="paths"/>; KerbRailings). Street: lamps on both pavements, a bin every 90 m. Mall: lamps both sides each flying a
  /// banner, railings on the grass beyond the pavements. A lamp or a street's bin never stands within half a metre of another
  /// carriageway (<paramref name="carriageways"/>, tagged by the roads' order: a network road's mouth, a side street's). The Mall's ship-topped
  /// lamps stand where <paramref name="keepMallLamp"/> holds, when given, instead of <paramref name="keep"/>. The town streets' kit lamps
  /// also go to <paramref name="streetLamps"/> (their baskets hang from them, ParkKitDressing).
  /// Lights, bushes, railings and banners (with <paramref name="banners"/>) are added as steps; the bench and bin transforms are returned
  /// (the single-loop world adds its gates' first).</summary>
  static (Dictionary<(int, int), List<Transform3D>> Benches, Dictionary<(int, int), List<Transform3D>> Bins) Furniture(Steps steps,
      IEnumerable<(double[][] Points, double WidthM, RoadDressing Style, double BaseOffsetM)> roads, Heightmap hm, Func<double, double, byte[], bool> isLand, WorldKit kit,
      Func<double, double, double, Vector3> L, Func<Vector3, bool> keep, bool banners, Func<double, double, bool>? osmRail = null,
      LineIndex? carriageways = null, LineIndex? paths = null, Func<double, double, bool>? dressed = null, Func<Vector3, bool>? keepMallLamp = null,
      Func<double, double, double, bool>? mouth = null, Func<int, string?>? streetLamp = null, Action<Vector3, Vector3, float>? took = null,
      List<Vector3>? lamps = null, List<Transform3D>? streetLamps = null, Func<double, double, bool>? rowGap = null) {
    var lights = new Dictionary<(int, int), List<Transform3D>>(); var benches = new Dictionary<(int, int), List<Transform3D>>(); var bins = new Dictionary<(int, int), List<Transform3D>>();
    var urbanLights = new Dictionary<((int, int), string), List<Transform3D>>();
    var urbanLooks = new Dictionary<((int, int), string), List<Color>>();   // each lamp's paint, wear and states (street_prop.gdshader)
    var flags = new Dictionary<(int, int), List<Transform3D>>(); var rails = new Dictionary<(int, int), List<Transform3D>>();
    // A banner hangs from brackets on the post below the lamp arm: pole edge at the post (light-local z: post centre + radius), free edge
    // toward the road (+Z), face to the traffic.
    var onPost = new Transform3D(new Basis(Vector3.Back, Vector3.Up, Vector3.Left), new Vector3(0, 3.3f, kit.LightBox.Position.Z + 0.2f + 0.15f + BannerW / 2));
    var bushes = new Dictionary<((int, int), int, string), List<Transform3D>>();
    var mallSlides = 0;
    // the kerb lamps (footprint centre and radius, local) and the street bins beside them: a bin goes in once every lamp stands, as one may
    // have slid onto it (RowSlideM, out of a stand row's gap)
    var kerbLamps = new List<(Vector3 P, float R)>(); var streetBins = new List<Transform3D>();
    // r > 0: the piece's footprint (r round its centre, half along its X either side) goes to took, for the street kit to keep off
    bool Keep<K>(Dictionary<K, List<Transform3D>> d, K key, Transform3D xf, float r = 0, float half = 0) where K : notnull {
      if (!keep(xf.Origin)) return false;
      Put(d, key, xf);
      if (r > 0) took?.Invoke(xf.Origin - xf.Basis.X * half, xf.Origin + xf.Basis.X * half, r);
      return true;
    }
    // Point beside the road: off m to side s of the centreline (right: EN tangent (te,tn) -> (tn,-te)); yaw so the model's -Z faces the road.
    (Vector3 pos, Basis face) Beside(double e, double n, double te, double tn, float off, float along = 0, int s = 1) {
      var e2 = e + s * tn * off + te * along; var n2 = n - s * te * off + tn * along;
      var pos = L(e2, n2, hm.HeightAt(e2, n2));
      var toRoad = new Vector3((float)-tn, 0, (float)-te) * s;   // local: x = east, z = -north; EN direction back to the centreline is s(-tn, te)
      return (pos, Basis.LookingAt(toRoad, Vector3.Up));
    }
    byte[] grassWood = [1, 3], dry = [0, 1, 3, 4]; // a lamp on a town street or The Mall stands anywhere but in water
    var tag = -1;
    foreach (var (pts, widthM, style, baseOffsetM) in roads) {
      tag++;
      var halfRoad = (float)(widthM > 0 ? widthM : 7) / 2; var line = new Polyline(pts);
      bool loop = style == RoadDressing.Loop, park = style is RoadDressing.Park or RoadDressing.Town, street = style == RoadDressing.Street, mall = style == RoadDressing.Mall;
      var wide = mall && kit.WideMall && dressed is not null;
      var lightOff = street ? halfRoad + 0.6f : halfRoad + 1.5f; var lightLand = street || mall ? dry : grassWood;
      var railOff = mall ? (wide ? 9f : halfRoad) + 3.1f : halfRoad + 1f;
      foreach (var s in loop ? [1] : new[] { 1, -1 }) {
        double dist = 0, nextLight = MallFlags.FirstLampM, nextBush = 3, nextBench = street ? 45 : 100;
        for (var i = 0; i + 1 < pts.Length; i++) {
          var a = pts[i]; var b = pts[i + 1];
          var seg = Math.Sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]));
          if (seg < 1e-4) continue;
          double te = (b[0] - a[0]) / seg, tn = (b[1] - a[1]) / seg;
          var mallLamp = mall && kit.Urban.ContainsKey(MallLamp);
          for (; nextLight < dist + seg; nextLight += street ? 30 : mallLamp ? MallLampM : 35) {
            if (wide) lightOff = (float)NearbySite.MallWidth(widthM, baseOffsetM + nextLight) / 2 + 1.5f;
            var f = nextLight - dist; var slid = false;
            // A Mall lamp pair slides along the kerb, both sides alike, out of a crossing's mouth (MallLampSlideM at most) rather than lose a lamp.
            if (mallLamp && mouth is not null && CrossingZones.Slide(t => !new[] { lightOff, -lightOff }.Any(o =>
                  mouth(a[0] + te * (f + t) + tn * o, a[1] + tn * (f + t) - te * o, MouthClearM)), MallLampSlideM) is { } slide && slide != 0) {
              f += slide; slid = true;
            }
            // A kerb lamp slides along the kerb out of an OSM stand row's gap (StreetFurniture.InRowGap; RowSlideM at most, else it is left
            // out): the rows keep their nodes. ponytail: per side, so a Mall pair could part at a rack (none on The Mall's kerbs)
            var clear = rowGap is null ? 0 : CrossingZones.Slide(t => !rowGap(a[0] + te * (f + t) + tn * (s * lightOff), a[1] + tn * (f + t) - te * (s * lightOff)), RowSlideM);
            if (clear is not { } along) continue;
            f += along;
            var (pos, face) = Beside(a[0] + te * f, a[1] + tn * f, te, tn, lightOff, 0, s);
            double le = a[0] + te * f + tn * (s * lightOff), ln = a[1] + tn * f - te * (s * lightOff);
            // a park lantern also stands on a paved area inside a park (paved_parks: Canada Gate's apron), never on other paving
            if (!(isLand(le, ln, lightLand) || lightLand == grassWood && isLand(le, ln, dry) && kit.Vegetation.InPavedPark(le, ln)) || carriageways?.Near(le, ln, 0.5, tag) == true) continue;
            var light = new Transform3D(face.Rotated(Vector3.Up, MathF.PI), pos);   // model's arm points +Z
            var model = mall ? mallLamp ? MallLamp : "ceremonial-lantern" : street ? "modern-lamp" : "park-lantern";
            var alternate = mall ? model : street ? "swan-neck-lamp" : "crown-lantern";
            if ((tag + (int)(nextLight / 105)) % 3 != 0 && kit.Urban.ContainsKey(alternate)) model = alternate;
            if (street && streetLamp?.Invoke(tag) is { } own && kit.Urban.ContainsKey(own)) model = own;   // Baker Street's Westminster columns
            if ((kit.Detail > 0 || dressed?.Invoke(le, ln) == true) && kit.Urban.ContainsKey(model)) {
              if (model == MallLamp && keepMallLamp is not null ? keepMallLamp(pos) : keep(pos)) {
                var lightKey = (Tile(pos.X, pos.Z, LightCellM(model)), model);
                Put(urbanLights, lightKey, new Transform3D(face, pos));
                if (!urbanLooks.TryGetValue(lightKey, out var looks)) urbanLooks[lightKey] = looks = [];
                looks.Add(StreetKit.Custom(PropVariation.For("lamp", le, ln, new PropContext(StreetKit.Palette.Value))));
                took?.Invoke(pos, pos, street ? BasketLampR : LampR); lamps?.Add(pos); kerbLamps.Add((pos, street ? BasketLampR : LampR));
                NightLights.Lamp(pos + Vector3.Up * (kit.Urban[model].GetAabb().End.Y - 0.5f) - face.Z * (street ? 0.8f : 0)); // its pool of light at night
                if (street) streetLamps?.Add(new Transform3D(face, pos));
                if (slid) mallSlides++;
              }
            } else if (Keep(lights, Tile(pos.X, pos.Z), light, LampR)) { lamps?.Add(pos); kerbLamps.Add((pos, LampR)); NightLights.Lamp(pos + Vector3.Up * (kit.LightBox.End.Y - 0.5f)); }
            // banners: The Mall's flags on every post; M1's on the post nearest each 120 m mark (posts are 35 m apart, so exactly one is
            // within 17.5 m), on straights only
            if (banners && (mall && (dressed is null || !kit.Urban.ContainsKey("flagpole")) || loop && Math.Abs(nextLight - Math.Round(nextLight / 120) * 120) < 17.5 && line.TurnRad(nextLight, 30) < 0.1)) Keep(flags, Tile(pos.X, pos.Z), light * onPost);
          }
          for (; (loop || park) && nextBush < dist + seg; nextBush += 8) { // the fixed High grid, thinned: every preset's bushes are a subset of High's, which the lane gate checks
            var f = nextBush - dist;
            if (!BushThinning.Keep(Hash(a[0] + te * f + 3.7, a[1] + tn * f - 1.3 + s), kit.BushDensity)) continue; var h = Hash(a[0] + te * f + (s < 0 ? 0.5 : 0), a[1] + tn * f); // the left side's bushes are not the right's mirrored
            var off = halfRoad + 2f + (h & 1023) / 1023f * 13f;
            var e2 = a[0] + te * f + tn * (s * off); var n2 = a[1] + tn * f - te * (s * off);
            if (!isLand(e2, n2, [1]) || carriageways?.Near(e2, n2, 1.8) == true) continue;
            var pos = L(e2, n2, hm.HeightAt(e2, n2)); var sc = 0.8f + 0.7f * ((h >> 10 & 255) / 255f);
            var type = h >> 18 & 1;
            var variant = UrbanDressing.Shrubs[Understorey.CellPick(UrbanDressing.Shrubs.Length, Tile(pos.X, pos.Z).Item1, Tile(pos.X, pos.Z).Item2, h >> 14 & 255)]; // two shrubs a tile: two batches
            var model = (kit.Detail > 0 || dressed?.Invoke(e2, n2) == true) && kit.Urban.ContainsKey(variant) ? variant : "";
            Keep(bushes, (Tile(pos.X, pos.Z), model.Length == 0 ? type : 0, model), new Transform3D(Basis.FromEuler(new Vector3(0, (h >> 19 & 1023) / 1024f * MathF.Tau, 0)).Scaled(Vector3.One * sc), pos));
          }
          for (; !mall && nextBench < dist + seg; nextBench += street ? 90 : 200) {
            var f = nextBench - dist; var e0 = a[0] + te * f; var n0 = a[1] + tn * f;
            if (street) { // a bin on the pavement beside a lamp
              if (!isLand(e0 + tn * (s * lightOff), n0 - te * (s * lightOff), dry) || carriageways?.Near(e0 + tn * (s * lightOff) + te * 2.2, n0 - te * (s * lightOff) + tn * 2.2, 0.5, tag) == true) continue;
              var (sp, sf) = Beside(e0, n0, te, tn, lightOff, 2.2f, s);
              streetBins.Add(new Transform3D(sf, sp));
              continue;
            }
            if (!isLand(e0 + tn * (s * (halfRoad + 2.5)), n0 - te * (s * (halfRoad + 2.5)), [1, 3])) continue;
            var (bp, bf) = Beside(e0, n0, te, tn, halfRoad + 2.5f, 0, s);
            Keep(benches, Tile(bp.X, bp.Z), new Transform3D(bf, bp), BinR, BenchHalfM);
            var (np, nf) = Beside(e0, n0, te, tn, halfRoad + 2.5f, 2.2f, s);
            Keep(bins, Tile(np.X, np.Z), new Transform3D(nf, np), BinR);
          }
          dist += seg;
        }
        // railings: 2 m sections along the kerb on grass or wood, clear of the road's junctions, any OSM railing and every footpath
        if (park || mall)
          foreach (var (re, rn, te, tn) in KerbRailings.Sections(pts, railOff, s, (e, n) => isLand(e, n, grassWood) && osmRail?.Invoke(e, n) != true, paths)) {
            var pos = L(re, rn, hm.HeightAt(re, rn));
            // Keep the whole section clear of adjacent roads and its centre clear of its own road on tight bends.
            if ((wide && UrbanDressing.InMonument(kit, re, rn)) || carriageways?.Near(re, rn, RailHalfM, tag) == true ||
                carriageways?.Near(re, rn, .30) == true) continue;
            Keep(rails, Tile(pos.X, pos.Z), new Transform3D(Basis.FromEuler(new Vector3(0, MathF.Atan2((float)tn, (float)te), 0)), pos), RailR, RailHalfM);
          }
      }
    }
    // ponytail: each bin against every lamp of the chunk (tens of each); a lamp just across a chunk seam is not seen
    foreach (var bin in streetBins)
      if (!kerbLamps.Any(l => new Vector2(l.P.X - bin.Origin.X, l.P.Z - bin.Origin.Z).Length() < l.R + BinR)) Keep(bins, Tile(bin.Origin.X, bin.Origin.Z), bin, BinR);
    if (mallSlides > 0) GD.Print($"[street] {mallSlides} Mall lamps slid along the kerb out of crossing mouths");
    foreach (var (k, l) in lights) steps.Add(p => Multi(p, $"Light_{k.Item1}_{k.Item2}", kit.Light, l, TileCentre(k), PropRange, shadow: kit.Detail == 2));
    foreach (var ((tile, model), l) in urbanLights) {
      var name = $"Light_{tile.Item1}_{tile.Item2}_{model}";
      var centre = TileCentre(tile, LightCellM(model));
      var looks = urbanLooks[(tile, model)];
      if (kit.Urban.TryGetValue(model + "-lod1", out var far)) steps.AddRange(LodPropSteps(name, kit.Urban[model], far, l, centre, kit.Detail == 2, custom: looks));
      else steps.Add(p => Multi(p, name, kit.Urban[model], l, centre, PropRange, shadow: kit.Detail == 2, custom: looks));
    }
    foreach (var ((tile, type, model), l) in bushes)
      steps.Add(p => Multi(p, $"Bush_{tile.Item1}_{tile.Item2}_{type}_{model}",
        model.Length > 0 ? kit.Urban[model] : kit.Bushes[type], l, TileCentre(tile), PropRange, shadow: kit.Detail == 2));
    var rail = kit.Detail == 2 && kit.Urban.TryGetValue("iron-rail", out var iron) ? iron : kit.Rail;
    foreach (var (k, l) in rails) steps.Add(p => Multi(p, $"Kerb_{k.Item1}_{k.Item2}", rail, l, TileCentre(k), RailRange, shadow: kit.Detail == 2));
    foreach (var (k, l) in flags) steps.Add(p => Multi(p, $"Banner_{k.Item1}_{k.Item2}", kit.Banner, l, TileCentre(k), PropRange));
    return (benches, bins);
  }

  static void PropSteps(Steps steps, Dictionary<(int, int), List<Transform3D>> benches, Dictionary<(int, int), List<Transform3D>> bins, WorldKit kit,
      Func<double, double, bool>? dressed = null, double oe = 0, double on = 0, LineIndex? streets = null) {
    string Model(Transform3D t, string model) {
      var (e, n) = (t.Origin.X + oe, on - t.Origin.Z);
      if (kit.Detail == 0 && dressed?.Invoke(e, n) != true) return "";
      if (model == "park-bin" && streets?.Near(e, n, 0) == true) model = "street-bin";
      return kit.Urban.ContainsKey(model) ? model : "";
    }
    foreach (var (batches, name, model, fallback) in new[] { (benches, "Bench", "park-bench", kit.Bench), (bins, "Bin", "park-bin", kit.Bin) })
      foreach (var (tile, transforms) in batches)
        foreach (var group in transforms.GroupBy(t => Model(t, model))) {
          var list = group.ToList();
          var mesh = group.Key.Length > 0 ? kit.Urban[group.Key] : fallback;
          steps.Add(p => Multi(p, $"{name}_{tile.Item1}_{tile.Item2}_{group.Key}", mesh, list, TileCentre(tile), PropRange, shadow: kit.Detail == 2));
        }
  }

  static Node3D LandmarkNode(Node parent, string name, double e, double n, double h, Func<double, double, double, Vector3> L) {
    var node = new Node3D { Name = name, Position = L(e, n, h) };
    node.SetMeta("bng_e", e); node.SetMeta("bng_n", n);
    parent.AddChild(node);
    return node;
  }

  /// <summary>A network area's landmarks (Landmarks.London), placed once whatever chunks are in (main thread); the caller shows each
  /// while it is in view.</summary>
  public static List<(Landmark Mark, Node3D Node)> AreaLandmarks(Node3D parent, ChunkIndex ix, WorldKit kit, Heightmap? far) =>
    Landmarks.London.Where(l => l.Name != "LondonCentralMosque" || !kit.Heritage.Contains("london-central-mosque")).Select(l => {
      var h = Landmarks.Base(l, ix.Chunks, far is null ? null : far.HeightAt); // where no chunk is, on the far ground
      var node = LandmarkNode(parent, l.Name, l.E, l.N, h, (e, n, z) => { var v = WorldFrame.ToLocal(e, n, z, ix.Origin.E, ix.Origin.N); return new Vector3(v.X, v.Y, v.Z); });
      node.AddChild(new MeshInstance3D { Name = "Mesh", Mesh = l.Name switch { "BTTower" => kit.Tower, "LondonCentralMosque" => kit.Mosque, _ => kit.Aviary },
        Rotation = new Vector3(0, (float)l.YawRad, 0) });
      return (l, node);
    }).ToList();

  // The landmark models are built once with the kit (main thread, at load: primitive meshes build there), then placed.
  // The London Central Mosque's GLB (tools/assets/mosque.py, its origin at SITE, heights OD), finished as HeritageDressing finishes it in
  // the network; the primitive only without it (or with --nearby-off).
  const string MosqueGlb = "res://assets/models/landmarks/london-central-mosque.glb";
  static void Mosque(Node parent, Building b, Func<double, double, double, Vector3> L, WorldKit kit) {
    if (!OS.GetCmdlineUserArgs().Contains("--nearby-off") && ResourceLoader.Exists(MosqueGlb)) {
      var scene = GD.Load<PackedScene>(MosqueGlb);
      var node = scene.Instantiate<Node3D>();
      var site = HeritageDressing.Site("london-central-mosque");
      node.Name = "LondonCentralMosque";
      node.Position = L(site.E, site.N, 0);
      parent.AddChild(node);
      foreach (var mesh in node.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>()) {
        mesh.VisibilityRangeEnd = 1500;
        mesh.VisibilityRangeEndMargin = 50;
        HeritageDressing.StoneFinish(mesh);
      }
      return;
    }
    var (e, n) = Centroid(b.Footprint);
    LandmarkNode(parent, "LondonCentralMosque", e, n, b.BaseH, L).AddChild(new MeshInstance3D { Name = "Mesh", Mesh = kit.Mosque, Rotation = new Vector3(0, FootprintYaw(b), 0) });
  }
  static void BtTower(Node parent, Building b, Func<double, double, double, Vector3> L, WorldKit kit) {
    var (e, n) = Centroid(b.Footprint);
    LandmarkNode(parent, "BTTower", e, n, b.BaseH, L).AddChild(new MeshInstance3D { Name = "Mesh", Mesh = kit.Tower });
  }
  static void Aviary(Node parent, Heightmap hm, Func<double, double, double, Vector3> L, WorldKit kit) {
    // ponytail: no Snowdon Aviary in OSM (Overpass nwr[name~Snowdon Aviary] checked once, empty); fixed BNG inside London Zoo, north bank of the canal.
    const double e = 527985, n = 183645;
    LandmarkNode(parent, "SnowdonAviary", e, n, hm.HeightAt(e, n), L).AddChild(new MeshInstance3D { Name = "Mesh", Mesh = kit.Aviary });
  }

  public static ArrayMesh MosqueMesh() {
    var cream = new Color("f1ead8"); var gold = new Color("e0b43c"); var white = new Color("f7f5ee");
    var k = new Kit()
      .Box(new(34, 11, 30), new(0, 5f, 0), cream).Box(new(36, 0.8f, 32), new(0, 11.2f, 0), white)
      .Cyl(8.5f, 9f, 3f, new(0, 13f, 0), cream, 16).Ball(9f, new(0, 14.2f, 0), gold, 0.9f).Cyl(0.3f, 0.3f, 4f, new(0, 24f, 0), gold, 6).Ball(0.7f, new(0, 26.3f, 0), gold)
      .Cyl(1.6f, 1.9f, 38f, new(22, 19f, -14), white, 12).Cyl(2.4f, 2.4f, 0.8f, new(22, 33f, -14), white, 12)   // minaret
      .Cyl(1.3f, 1.5f, 6f, new(22, 41f, -14), white, 12).Cyl(0.05f, 1.3f, 5f, new(22, 46.5f, -14), gold, 12);
    return k.Build(KitMat);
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

  public static ArrayMesh TowerMesh() {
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
    return k.Build(KitMatNoFog);
  }

  public static ArrayMesh AviaryMesh() {
    var grey = new Color("aab2bd"); var dark = new Color("6b737e");
    var k = new Kit()
      .Cyl(0.0f, 14f, 9f, new(-6, 4.5f, 0), grey, 8).Cyl(0.0f, 16f, 13f, new(6, 6.5f, 2), grey, 8).Cyl(0.0f, 11f, 7f, new(0, 3.5f, -9), grey, 8);
    foreach (var (x, z, h) in new[] { (-6f, 0f, 14f), (6f, 2f, 19f), (0f, -9f, 11f) }) k.Cyl(0.12f, 0.2f, h, new(x, h / 2, z), dark, 6);
    return k.Build(KitMat);
  }
}
