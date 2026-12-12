using System.Runtime.CompilerServices;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>D P1's street kit in a streamed London chunk: OSM's post boxes, bus stops and shelters, cycle stands and hire docks and the
/// TSRGD signs (street_furniture.json, worldbuild/street_furniture.py), placed by Core <see cref="StreetFurniture"/>: snapped to the
/// footway side of the nearest carriageway's kerb (one with no room there, mapped on a pedestrian street, on its paving by its node), out
/// of crossing mouths and zig-zags (<see cref="CrossingZones"/>), off every road, building (never inside one; BuildingClearM off a
/// landmark's measured face), monument (the whole piece), footpath and OSM tree, the lamps, bins, benches and railings already beside
/// the roads, and each other; no no-entry sign bars a ridden road (riders ride it both ways). It stands before the high
/// streets' dressing (UrbanDressing keeps off its pieces: OSM's mapped kit wins over the generated filler). Drawn as one merged mesh
/// per 250 m tile (a draw call per material, whatever the mix of models) to the medium props' LOD switch, and one of the medium models'
/// LOD1 beyond it (art bible section 5). Safe off the main thread: the merging runs there once the models' surfaces have
/// been read back (main thread, the first chunk's steps); the steps upload.</summary>
internal static class StreetKit {
  const float TileM = 250, FadeM = 20, FarM = 350;
  const int PieceVerts = 12000;   // a merged mesh's upload (a main-thread step) stays a few ms: a dense tile's items split into pieces
  const string File = "res://world_data/london_p1/street_furniture.json";
  static readonly Lazy<StreetFurnitureData> Data = new(() =>
    StreetFurnitureData.Parse(Godot.FileAccess.FileExists(File) ? Godot.FileAccess.GetFileAsString(File) : null));

  // ponytail: Racks plans with no kerbside and without the bins and benches (it only needs the rows' ends), and the row-gap checks are
  // per chunk: a lamp in the next chunk is not seen across the seam. Pass the neighbours' racks if a seam lamp ever stands in a row
  /// <summary>Where OSM's cycle stands and hire docks will stand, planned before the lamps (each module's ends along the kerb, BNG): a kerb
  /// lamp keeps out of a row's gap (StreetFurniture.InRowGap), so the rows keep their nodes.</summary>
  public static List<((double E, double N) A, (double E, double N) B)> Racks(WorldData chunk, Heightmap hm, IEnumerable<GraphEdge> edges,
      ChunkInfo c, WorldKit kit, Footpath[] footpaths, Func<double, double, byte[], bool> isLand) {
    var racks = new List<((double E, double N) A, (double E, double N) B)>();
    Chunk(null, chunk, hm, edges, c, kit, footpaths, isLand, null, (a, b, _) => racks.Add((a, b)), i => i.K is "bicycle_parking" or "bicycle_rental");
    return racks;
  }

  public static void Chunk(Steps? steps, WorldData chunk, Heightmap hm, IEnumerable<GraphEdge> edges, ChunkInfo c, WorldKit kit,
      Footpath[] footpaths, Func<double, double, byte[], bool> isLand, LineIndex? kerbside = null,
      Action<(double E, double N), (double E, double N), double>? took = null,   // took: each placed piece's capsule (BNG)
      Func<StreetItem, bool>? only = null) {   // steps null: plan these items only (Racks)
    if (chunk.Area != WorldLoader.NetworkArea || kit.Urban.Count == 0) return;
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    var items = Data.Value.Items.Where(i => Inside(i.E, i.N) && only?.Invoke(i) != false).ToList();
    if (items.Count == 0) return;
    // the kerbs to snap to: the network's carriageways (The Mall at its modelled width, as RoadMarks) and the chunk's motor roads
    var carriageways = new LineIndex(); var all = new LineIndex(); var ridden = new LineIndex(); var paved = new LineIndex();
    foreach (var e in edges) {
      var half = (e.Id == "the-mall" && kit.WideMall ? NearbySite.MallWidth(e.WidthM, 400) : e.WidthM) / 2;
      double[][] pts = [.. e.Points.Select(p => new[] { p.E, p.N })];
      carriageways.Add(pts, half); all.Add(pts, half); ridden.Add(pts, half);
    }
    foreach (var r in chunk.Roads.Where(r => !r.Rideable && r.Points.Length >= 2)) {
      var half = (r.WidthM > 0 ? r.WidthM : 6) / 2;
      // cycle tracks, pedestrian streets and the rest: kept off, not snapped to (a piece with no room by its kerb, mapped on a pedestrian
      // street, stands on its paving)
      var way = kit.Markings.Way(RoadMarks.WayId(r.Id));
      (way.Hw == "pedestrian" ? paved : all).Add(r.Points, half);
      if (!kit.Markings.Any || RoadMarkings.Carriageway(way)) carriageways.Add(r.Points, half);
    }
    // the buildings: never inside one, and off a landmark's face (a hero or a Regent's model on OSM footprints, standing proud of them)
    var buildings = StreetFurniture.ClearOfBuildings(chunk.Buildings.Select(b => (b.Footprint, StreetFurniture.FaceM(chunk.Area, b.Id, kit.Heritage, kit.Regents))));
    // Walkers' paths across the footway keep it clear; OSM's sidewalks running along the kerb don't block it, as the pavements don't.
    var across = new LineIndex();
    foreach (var f in footpaths.Where(f => f.Kind != "pavement"))
      for (var i = 0; i + 1 < f.Points.Length; i++) {
        double[] a = f.Points[i], b = f.Points[i + 1]; double de = b[0] - a[0], dn = b[1] - a[1], len = double.Hypot(de, dn);
        if (len < 1e-6 || carriageways.Nearest((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 20) is { } k && Math.Abs(de * k.Te + dn * k.Tn) > .9 * len) continue;
        across.Add([a, b], 0);
      }
    var trees = new LineIndex();   // OSM's trees: a trunk and its pit (UrbanDressing keeps the same reach)
    foreach (var t in chunk.Trees) trees.Add([t, t], .55);
    // a monument's keep-out (a point test) keeps the piece off: its centre and the four points r out (between them a sliver up to
    // r(1 - 1/sqrt 2) of the disc can still overlap an outline's corner); Apsley Gate's piers and lodges stand south of its band (no
    // OSM outline to keep off), for the street kit only
    bool Monument(double e, double n, double r) => UrbanDressing.InMonument(kit, e, n) || UrbanDressing.InMonument(kit, e + r, n)
      || UrbanDressing.InMonument(kit, e - r, n) || UrbanDressing.InMonument(kit, e, n + r) || UrbanDressing.InMonument(kit, e, n - r)
      || kit.Heritage.Contains("apsley-gate") && StreetFurniture.ByApsleyGate(e, n, r);
    bool Free(double e, double n, double r) => Inside(e, n) && !all.Near(e, n, r) && buildings(e, n, r)
      && !across.Near(e, n, r + .45) && !trees.Near(e, n, r) && kerbside?.Near(e, n, r) != true && !Monument(e, n, r)
      && !(kit.Palace && (PalaceSite.ReplaceFurniture(e, n) || PalaceSite.InForecourt(e, n) || PalaceSite.InMemorial(e, n)))
      && isLand(e, n, [0, 1, 3, 4]);
    var placed = StreetFurniture.Place(items, carriageways, new CrossingZones(kit.Markings), Free, ridden, took, paved);
    if (steps is null) return;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    var tiles = new Dictionary<(int, int), List<(string Model, Transform3D Xf)>>();
    foreach (var p in placed) {
      if (!kit.Urban.ContainsKey(p.Model)) continue;
      var v = WorldFrame.ToLocal(p.E, p.N, hm.HeightAt(p.E, p.N), oe, on);
      var pos = new Vector3(v.X, v.Y, v.Z);
      var face = Basis.LookingAt(new Vector3((float)p.FaceE, 0, (float)-p.FaceN), Vector3.Up);   // the model's front (-Z) to the face
      var key = ((int)MathF.Floor(pos.X / TileM), (int)MathF.Floor(pos.Z / TileM));
      if (!tiles.TryGetValue(key, out var l)) tiles[key] = l = [];
      l.Add((p.Model, new Transform3D(face, pos)));
    }
    GD.Print($"[street] chunk {c.Id}: {items.Count} OSM street items placed as {placed.Count} pieces ("
      + string.Join(", ", placed.GroupBy(p => p.Model).OrderBy(g => g.Key).Select(g => $"{g.Key} {g.Count()}")) + ")");
    var near = BatchLod.SwitchM(TileM, FadeM); var shadow = kit.Detail == 2;
    foreach (var ((tx, tz), list) in tiles) {
      var centre = new Vector3((tx + .5f) * TileM, 0, (tz + .5f) * TileM);
      var name = $"Street_{c.Id}_{tx}_{tz}";
      foreach (var far in list.Any(i => kit.Urban.ContainsKey(i.Model + "-lod1")) ? [false, true] : new[] { false }) {
        string Name(int k) => (far ? name + "_far" : name) + (k > 0 ? $"_{k}" : "");
        void Add(Node p, int k, List<(Material?, Godot.Collections.Array)> piece) =>
          Instance(p, Name(k), piece, centre, far ? near : 0, far ? FarM : near, shadow && !far);
        // merged here, off the main thread, once the models' surfaces are read (the first chunk's step reads them and merges)
        if (Pieces(list, centre, kit, far, m => Parts.TryGetValue(m, out var parts) ? parts : null) is { } built)
          for (var k = 0; k < built.Count; k++) { var (i, piece) = (k, built[k]); steps.Add(p => Add(p, i, piece)); }
        else steps.Add(p => { var all = Pieces(list, centre, kit, far, Read)!; for (var k = 0; k < all.Count; k++) Add(p, k, all[k]); });
      }
    }
  }

  /// <summary>Belisha beacons on a chunk's beacon points (RoadMarks), one MultiMesh per chunk: a small prop's range, no shadow.</summary>
  public static void Beacons(Steps steps, List<System.Numerics.Vector3> at, string chunkId, WorldKit kit) {
    if (at.Count == 0 || !kit.Urban.TryGetValue("belisha-beacon", out var beacon)) return;
    var centre = new Vector3(at.Average(v => v.X), 0, at.Average(v => v.Z));
    var xf = at.Select(v => new Transform3D(Basis.Identity, new Vector3(v.X, v.Y, v.Z))).ToList();
    steps.Add(p => SceneryBuilder.Multi(p, $"Beacons_{chunkId}", beacon, xf, centre, 290, shadow: false));
  }

  sealed record Part(string Key, Material? Mat, Vector3[] V, Vector3[] N, Color[] C, int[] I);
  static readonly ConditionalWeakTable<ArrayMesh, Part[]> Parts = new();   // a model's surfaces, read back once (on the main thread)

  /// <summary>Reads the street models' surfaces now (off the main thread, as the menu flyover makes its kit), so no chunk's first step
  /// stalls on reading them back.</summary>
  public static void Warm(WorldKit kit) {
    foreach (var m in StreetFurniture.Models.SelectMany(m => new[] { m, m + "-lod1" }))
      if (kit.Urban.TryGetValue(m, out var mesh)) Read(mesh);
  }

  static Part[] Read(ArrayMesh mesh) => Parts.GetValue(mesh, m => [.. Enumerable.Range(0, m.GetSurfaceCount()).Select(s => {
    var a = m.SurfaceGetArrays(s); var mat = m.SurfaceGetMaterial(s);
    var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
    var c = a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil ? [.. v.Select(_ => Colors.White)] : a[(int)Mesh.ArrayType.Color].AsColorArray();
    var i = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [.. Enumerable.Range(0, v.Length)] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
    return new Part(mat?.ResourceName is { Length: > 0 } k ? k : $"#{s}", mat, v, a[(int)Mesh.ArrayType.Normal].AsVector3Array(), c, i);
  })]);

  /// <summary>A tile's street items merged (their LOD1 when <paramref name="far"/>, medium models only), one surface per material, in
  /// pieces of about <see cref="PieceVerts"/> vertices; null when <paramref name="parts"/> has not read a model yet.</summary>
  static List<List<(Material? Mat, Godot.Collections.Array Arrays)>>? Pieces(List<(string Model, Transform3D Xf)> items, Vector3 centre,
      WorldKit kit, bool far, Func<ArrayMesh, Part[]?> parts) {
    var pieces = new List<List<(Material?, Godot.Collections.Array)>>(); var verts = 0;
    var surfaces = new Dictionary<string, (Material? Mat, List<Vector3> V, List<Vector3> N, List<Color> C, List<int> I)>();
    void Flush() {
      if (surfaces.Count > 0) pieces.Add([.. surfaces.Values.Select(o => {
        var a = new Godot.Collections.Array(); a.Resize((int)Mesh.ArrayType.Max);
        a[(int)Mesh.ArrayType.Vertex] = o.V.ToArray(); a[(int)Mesh.ArrayType.Normal] = o.N.ToArray();
        a[(int)Mesh.ArrayType.Color] = o.C.ToArray(); a[(int)Mesh.ArrayType.Index] = o.I.ToArray();
        return (o.Mat, a);
      })]);
      surfaces.Clear(); verts = 0;
    }
    foreach (var (model, xf) in items) {
      if (!kit.Urban.TryGetValue(far ? model + "-lod1" : model, out var mesh)) continue;
      if (parts(mesh) is not { } read) return null;
      if (verts > PieceVerts) Flush();
      foreach (var part in read) {
        verts += part.V.Length;
        if (!surfaces.TryGetValue(part.Key, out var o)) surfaces[part.Key] = o = (part.Mat, [], [], [], []);
        var b = o.V.Count;
        foreach (var v in part.V) o.V.Add(xf * v - centre);
        foreach (var n in part.N) o.N.Add(xf.Basis * n);
        o.C.AddRange(part.C);
        foreach (var i in part.I) o.I.Add(b + i);
      }
    }
    Flush();
    return pieces;
  }

  static void Instance(Node parent, string name, List<(Material? Mat, Godot.Collections.Array Arrays)> surfaces, Vector3 centre,
      float begin, float end, bool shadow) {
    if (surfaces.Count == 0) return;
    using var merged = new ArrayMesh { ResourceName = name };   // the node holds it: freed with the node, not by the GC
    foreach (var (mat, a) in surfaces) {
      merged.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, a);
      merged.SurfaceSetMaterial(merged.GetSurfaceCount() - 1, mat);
    }
    var fade = RenderingServer.GetCurrentRenderingMethod() == "forward_plus";
    parent.AddChild(new MeshInstance3D { Name = name, Mesh = merged, Position = centre,
      VisibilityRangeBegin = begin, VisibilityRangeBeginMargin = begin > 0 ? FadeM : 0, VisibilityRangeEnd = end, VisibilityRangeEndMargin = FadeM,
      VisibilityRangeFadeMode = fade ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off });
  }
}
