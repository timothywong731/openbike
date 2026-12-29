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
/// been read back (main thread, the first chunk's steps); the steps upload.
/// Furniture 1.4: StreetRules' own items join OSM's along the town roads (lamps, bins, cabinets, hydrants, poles, the security
/// bollards, A-boards, eurobins), every piece is kept out of the ridden lanes (LaneGuard), and each is varied by Core PropVariation at
/// merge time, on the worker: its paint slots tinted from street-palettes.json, darkened by wear, its optional faces (stickers, bags,
/// sockets) shown by state, yaw, lean and scale jittered. A model a package has not built yet is skipped (StreetRules.Model).
/// Finishing: street-name plates are as long as their names and lettered with them, advance direction signs with their rows (Label3D in
/// the MSDF sign face, FiraSans); lamps on heritage streets and hydrant plates go on the building face behind them where there is one
/// (StreetFurniture.WallAhead); dolphin standards line the Embankments' river wall; a bus stop's shelter is the palette's pick for its
/// road, the cantilever where the footway takes no other; a supplementary plate hangs under its sign by its manifest's stack.</summary>
internal static class StreetKit {
  const float TileM = 250, FadeM = 20, FarM = 350;
  const int PieceVerts = 12000;   // a merged mesh's upload (a main-thread step) stays a few ms: a dense tile's items split into pieces
  const string File = "res://world_data/london_p1/street_furniture.json";
  static readonly Lazy<StreetFurnitureData> Data = new(() =>
    StreetFurnitureData.Parse(Godot.FileAccess.FileExists(File) ? Godot.FileAccess.GetFileAsString(File) : null));
  const string PaletteFile = "res://assets/manifest/street-palettes.json";
  internal static readonly Lazy<StreetPalette> Palette = new(() =>
    StreetPalette.Parse(Godot.FileAccess.FileExists(PaletteFile) ? Godot.FileAccess.GetFileAsString(PaletteFile) : null));

  /// <summary>Which StreetRules an edge takes by its dressing: a town road all of them, the Street and Mall styles (their own lamps
  /// and bins) the kit, a park drive or the Outer Circle none.</summary>
  internal static StreetRules.Rules RulesFor(GraphEdge e) => e.Id == "exhibition-road" ? StreetRules.Rules.None : RoadDressings.For(e.RoadName) switch {
    RoadDressing.Town => StreetRules.Rules.All, RoadDressing.Street or RoadDressing.Mall => StreetRules.Rules.Kit, _ => StreetRules.Rules.None,
  };

  // per edge, made once (from the edge and the area's layers alone, so every chunk agrees): its stretches and its rules' candidates
  static readonly ConditionalWeakTable<GraphEdge, IReadOnlyList<StreetStretch>> Contexts = new();
  static readonly ConditionalWeakTable<GraphEdge, List<StreetItem>> RuleItems = new();
  internal static IReadOnlyList<StreetStretch> Context(GraphEdge e, WorldKit kit) =>
    Contexts.GetValue(e, x => StreetRules.Context(x, Data.Value, kit.Markings));
  static List<StreetItem> Rules(GraphEdge e, WorldKit kit) => RuleItems.GetValue(e, x => StreetRules.Edge(x, Context(x, kit), RulesFor(x)));

  /// <summary>R-PGR's guard-rail runs at the network's signalised junctions (BoundaryDressing draws them), made once per network.</summary>
  static readonly ConditionalWeakTable<object, List<BoundaryRun>> Rails = new();
  internal static List<BoundaryRun> GuardRails(IReadOnlyCollection<GraphEdge> edges, WorldKit kit) => Rails.GetValue(edges,
    _ => StreetRules.GuardRails(edges, Data.Value.Items.Where(i => i.K == "signal"), e => Context(e, kit)));

  /// <summary>A placed item's look: PropVariation by its family at its mapped spot, with the rules' forced states (R-EV's socket, a
  /// district's plate); null for an item with no family (a post box keeps its own colours).</summary>
  internal static PropVariant? VariantOf(StreetItem? i, string? model = null) {
    if (i?.K is "lift_gate" or "ads") return new PropVariant(null, [null, null, null], 0, StreetRules.States(i, 0, Palette.Value), 0, 1, 0, 0);
    if (i is null || (StreetRules.Family(i.K) ?? (model is null ? null : StreetRules.ModelFamily(model))) is not { } family) return null;
    var context = new PropContext(Palette.Value, i.B, i.Rc, i.Cons);
    var v = PropVariation.For(family, i.E, i.N, context);
    if (i.K == "wall_lamp") v = v with { Model = PropVariation.For("wall-lamp", i.E, i.N, context).Model };   // painted as a lamp, its own models
    return v with { States = StreetRules.States(i, v.States, Palette.Value) };
  }

  /// <summary>The borough code (street_furniture.json's b) round (e, n): the commonest among the items in its 100 m cell, else in the
  /// nearest cells round it; null where none are near. For what has no street_context (a side street's kerbs).</summary>
  internal static string? BoroughAt(double e, double n) {
    int x = (int)Math.Floor(e / 100), y = (int)Math.Floor(n / 100);
    for (var r = 0; r <= 3; r++)
      for (var dx = -r; dx <= r; dx++)
        for (var dy = -r; dy <= r; dy++)
          if ((Math.Abs(dx) == r || Math.Abs(dy) == r) && Boroughs.Value.TryGetValue((x + dx, y + dy), out var b)) return b;
    return null;
  }
  static readonly Lazy<Dictionary<(int, int), string>> Boroughs = new(() => Data.Value.Items.Where(i => i.B is not null)
    .GroupBy(i => ((int)Math.Floor(i.E / 100), (int)Math.Floor(i.N / 100)))
    .ToDictionary(g => g.Key, g => g.GroupBy(i => i.B!).OrderByDescending(b => b.Count()).ThenBy(b => b.Key, StringComparer.Ordinal).First().Key));

  /// <summary>A stop's shelters in order: the palette's pick for its road (family shelter), then the cantilever for a narrow footway.</summary>
  static IEnumerable<string> Shelters(StreetItem i, WorldKit kit) =>
    new[] { PropVariation.For("shelter", i.E, i.N, new PropContext(Palette.Value, i.B, i.Rc, i.Cons)).Model ?? "bus-shelter", "bus-shelter-cantilever" }
      .Distinct().Where(kit.Urban.ContainsKey);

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
      Func<StreetItem, bool>? only = null, LineIndex? cuttings = null) {   // steps null: plan these items only (Racks)
    if (chunk.Area != WorldLoader.NetworkArea || kit.Urban.Count == 0) return;
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    bool Near(double e, double n, double m) => e >= c.E0 - m && e < c.E1 + m && n >= c.N0 - m && n < c.N1 + m;
    var stairs = HeritageDressing.Stairs(kit, chunk.Terrain).ToArray();
    var osm = StreetRules.Expand(Data.Value.Items.Where(i => Near(i.E, i.N, 50)
      && !stairs.Any(s => double.Hypot(i.E - s.E, i.N - s.N) < (i.K == "newsstand" ? 7 : 3)))).ToList();
    var decks = edges.Where(e => e.Points.Any(p => Near(p.E, p.N, 30))).ToList();   // the roads a piece may stand on the deck of
    var bridges = kit.RoadStructures.Decks.Where(d => d.Line.Any(p => Near(p[0], p[1], 30))).ToList();   // their drawn decks (OverVoid)
    var items = osm.Where(i => Inside(i.E, i.N) && only?.Invoke(i) != false).ToList();
    if (only is null) {   // the rules' candidates (StreetRules) after OSM's, which win; none on the grass a park's own kit has
      var close = decks;
      var rule = close.SelectMany(e => Rules(e, kit)).Where(i => Inside(i.E, i.N))
        .Concat(StreetRules.Eurobins(chunk.Roads.Where(r => !r.Rideable && r.Points.Length >= 2).Select(r => (r.Points, (r.WidthM > 0 ? r.WidthM : 6) / 2)),
          close, e => Context(e, kit)).Where(i => Inside(i.E, i.N)))
        .Where(i => i.K is "hvm_bollard" or "hvm_planter" || !isLand(i.E, i.N, [1, 3]));
      items.AddRange(StreetRules.OsmWins(rule, osm));
      // the dolphin standards on the Embankments' river wall (R-DOLPHIN, from the boundaries' stone parapets)
      if (kit.Urban.ContainsKey("embankment-dolphin-lamp"))
        items.AddRange(StreetRules.Dolphins(BoundaryDressing.Near(c, 0), decks)
          .Where(i => Inside(i.E, i.N) && cuttings?.Near(i.E, i.N, 0) != true));
    }
    if (items.Count == 0) return;
    // the kerbs to snap to: the network's carriageways (The Mall at its modelled width, as RoadMarks) and the chunk's motor roads
    var carriageways = new LineIndex(); var all = new LineIndex(); var ridden = new LineIndex(); var paved = new LineIndex();
    foreach (var e in edges) {
      var half = (e.BaseId == "the-mall" && kit.WideMall ? NearbySite.MallWidth(e.WidthM, 400) : e.WidthM) / 2;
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
      && isLand(e, n, [0, 1, 3, 4]) && !StreetRules.OverVoid(decks, bridges, hm.HeightAt, e, n, r, WorldLoader.RideableLift);
    // a piece at its own point (a bollard across a side way, a stall in a square) may stand on a way, never in a building
    bool AtNode(double e, double n, double r) => Inside(e, n) && buildings(e, n, r) && !trees.Near(e, n, r) && kerbside?.Near(e, n, r) != true
      && !Monument(e, n, r) && !(kit.Palace && (PalaceSite.ReplaceFurniture(e, n) || PalaceSite.InForecourt(e, n) || PalaceSite.InMemorial(e, n)))
      && isLand(e, n, [0, 1, 3, 4]) && !StreetRules.OverVoid(decks, bridges, hm.HeightAt, e, n, r, WorldLoader.RideableLift);
    // R-LAMP-WALL, the hydrant plates and the wall name plates go on the face behind them where a wall the game draws from its outline
    // stands near enough (StreetFurniture.OnWall: never a landmark's or a replaced building's), facing the road; else a column, a marker, posts
    var walls = StreetFurniture.DrawnWalls(chunk.Buildings
      .Where(b => !StreetFurniture.ModelStandsIn(chunk.Area, b.Id, kit.Heritage, kit.Regents, kit.Palace, kit.ParkKit)));
    items = [.. items.Select(i => StreetFurniture.OnWall(i, carriageways, buildings, walls))];
    string? Model(StreetItem i) => StreetRules.Model(i, VariantOf(i), kit.Urban.ContainsKey) ?? StreetFurniture.DefaultModel(i);
    var guard = LaneGuard.For(edges as IReadOnlyCollection<GraphEdge> ?? [.. edges]);
    var placed = StreetFurniture.Place(items, carriageways, new CrossingZones(kit.Markings), Free, ridden, took, paved, Model, guard, AtNode,
      m => AssetLibrary.Manifest.Find(m)?.LaneRadiusM, i => Shelters(i, kit));
    if (steps is null) return;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    var tiles = new Dictionary<(int, int), List<(string Model, Transform3D Xf, Look? Look, Vector2 Cell)>>();
    var letters = new List<SignText.Line>();
    foreach (var p in placed) {
      if (!kit.Urban.ContainsKey(p.Model)) continue;
      var v = WorldFrame.ToLocal(p.E, p.N, p.Item?.H ?? StreetRules.Ground(decks, hm.HeightAt, p.E, p.N, WorldLoader.RideableLift), oe, on);
      var pos = new Vector3(v.X, v.Y, v.Z);
      var face = Basis.LookingAt(new Vector3((float)p.FaceE, 0, (float)-p.FaceN), Vector3.Up);   // the model's front (-Z) to the face
      var variant = VariantOf(p.Item, p.Model);
      if (variant is not null && p.Item is not ({ K: "name_plate" } or { V: "wall" })) face = Jitter(face, variant);
      var upright = face;   // the lettering's: the plate's stretch would stretch the letters too
      if (p.Item is { K: "name_plate" } plate) face *= Basis.FromScale(new Vector3((float)StreetRules.PlateScale(plate.Txt), 1, 1));
      var key = ((int)MathF.Floor(pos.X / TileM), (int)MathF.Floor(pos.Z / TileM));
      if (!tiles.TryGetValue(key, out var l)) tiles[key] = l = [];
      var look = variant is null ? null : Look.Of(variant);
      var (cu, cv) = AssetLibrary.Manifest.Find(p.Model)?.PosterOffset(PropVariation.Pcg(PropVariation.Seed("poster", p.E, p.N))) ?? (0, 0);
      l.Add((p.Model, new Transform3D(face, pos), look, new Vector2((float)cu, (float)cv)));
      if (p.Model.StartsWith("signal-pole") || p.Model.StartsWith("signal-mast")) NightLights.Signal(kit.Urban[p.Model], new Transform3D(face, pos)); // its lenses glow at night
      if (p.Item?.K is "lamp" or "wall_lamp") NightLights.Lamp(pos + Vector3.Up * (kit.Urban[p.Model].GetAabb().End.Y - 0.5f)); // its pool of light at night
      foreach (var m in StreetRules.Extras(p.Model).Where(kit.Urban.ContainsKey))   // hung under the sign, its stack below its plate
        l.Add((m, new Transform3D(face, pos + Vector3.Down * (float)(AssetLibrary.Manifest.Find(m)?.Stack ?? 0)), look, default));
      if (p.Item is { Txt: { } txt } && !string.IsNullOrWhiteSpace(txt))
        letters.AddRange(p.Item.K == "ads" ? SignText.Ads(p.Model, txt, new Transform3D(upright, pos))
          : p.Item.K == "name_plate" ? SignText.Plate(p.Model, txt, new Transform3D(face, pos), upright) : []);
    }
    if (letters.Count > 0) {   // the lettering, a few dozen Label3Ds a chunk, in steps of a tile's worth
      for (var k = 0; k < letters.Count; k += 48) {
        var batch = letters.GetRange(k, Math.Min(48, letters.Count - k));
        steps.Add(p => SignText.Add(p, batch));
      }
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

  /// <summary>A placement's variation as the merge applies it: the paint slots' tints (linear; null: the face keeps its colour), the
  /// wear's shade on painted faces, and the variant (its states).</summary>
  internal sealed record Look(Color?[] Paint, float Shade, PropVariant V) {
    /// <summary>A variant's look; a slot with no palette colour (lamp.2 outside rpk, signal.2) takes slot 1's.</summary>
    internal static Look Of(PropVariant v) {
      Color? Lin(Rgb? p) => p is { } c ? new Color(c.R, c.G, c.B).SrgbToLinear() : null;
      return new([.. v.Paint.Select(p => Lin(p) ?? Lin(v.Paint[0]))], 1 - 0.25f * v.Wear, v);
    }
  }

  static readonly System.Collections.Concurrent.ConcurrentDictionary<string, Look> Defaults = new();

  /// <summary>A kit model's look where nothing varies it (a placement with no variant, every MultiMesh outside street_prop.gdshader):
  /// its family's first default palette colour per paint slot, every state 0, no wear; null for a model with no family or no paint. A
  /// masked model is authored white on its painted faces (art bible section 3), so this is what it looks like untinted; one with no
  /// family keeps its colours and still shows only its state-0 faces (a lift gate's arm down).</summary>
  internal static Look DefaultLook(string model) => Defaults.GetOrAdd(model, m => {
    var family = StreetRules.ModelFamily(m);
    Rgb?[] paint = [.. Enumerable.Range(1, 3).Select(k => family is not null && Palette.Value.Paint(family, k, null, null) is { Count: > 0 } l ? l[0] : (Rgb?)null)];
    return Look.Of(new PropVariant(null, paint, 0, 0, 0, 1, 0, 0));
  })!;

  /// <summary>A surface's arrays under a look: painted vertex colours and only the faces its states show (a copy; the input is kept).
  /// AssetLibrary bakes each masked model's DefaultLook into the mesh it draws.</summary>
  internal static Godot.Collections.Array Baked(Godot.Collections.Array a, Look look) {
    if (a[(int)Mesh.ArrayType.TexUV2].VariantType == Variant.Type.Nil || a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil) return a;
    var uv2 = a[(int)Mesh.ArrayType.TexUV2].AsVector2Array(); var c = a[(int)Mesh.ArrayType.Color].AsColorArray();
    var o = a.Duplicate();
    o[(int)Mesh.ArrayType.Color] = c.Select((x, k) => Painted(x, uv2[k], look)).ToArray();
    if (a[(int)Mesh.ArrayType.Index].VariantType != Variant.Type.Nil) {
      var i = a[(int)Mesh.ArrayType.Index].AsInt32Array(); var kept = new List<int>(i.Length);
      for (var t = 0; t + 2 < i.Length; t += 3)
        if (look.V.Shows(Code(uv2[i[t]]))) { kept.Add(i[t]); kept.Add(i[t + 1]); kept.Add(i[t + 2]); }
      o[(int)Mesh.ArrayType.Index] = kept.ToArray();
    }
    return o;
  }

  /// <summary>Whether a surface carries paint or state codes (UV2 off the fixed, always-shown corner).</summary>
  internal static bool Masked(Godot.Collections.Array a) => a[(int)Mesh.ArrayType.TexUV2].VariantType != Variant.Type.Nil
    && a[(int)Mesh.ArrayType.TexUV2].AsVector2Array().Any(u => u.X > 0.1f || u.Y is > 0 and < 0.25f);

  /// <summary>A face's state code from its UV2 (tools/assets/_variation.py): 0 for always shown.</summary>
  static int Code(Vector2 uv2) => uv2.Y < 0.25f ? (int)MathF.Round(uv2.Y * 256) : 0;

  /// <summary>A vertex colour (linear) under its paint slot's tint and the wear (UV2.x 0.25, 0.5, 0.75: slots 1-3; 0 fixed).</summary>
  static Color Painted(Color c, Vector2 uv2, Look look) {
    var slot = (int)MathF.Round(uv2.X * 4);
    if (slot is < 1 or > 3) return c;
    var t = look.Paint[slot - 1] ?? Colors.White;
    return new Color(c.R * t.R * look.Shade, c.G * t.G * look.Shade, c.B * t.B * look.Shade, c.A);
  }

  /// <summary>The variant's yaw jitter, lean and scale on a placement's basis (lean about a level axis at its azimuth).</summary>
  internal static Basis Jitter(Basis face, PropVariant v) {
    var b = face * new Basis(Vector3.Up, v.YawRad);
    if (v.LeanRad > 0) b = new Basis(new Vector3(MathF.Cos(v.LeanAzimuthRad), 0, MathF.Sin(v.LeanAzimuthRad)), v.LeanRad) * b;
    return b.Scaled(Vector3.One * v.Scale);
  }

  sealed record Part(string Key, Material? Mat, Vector3[] V, Vector3[] N, Color[] C, int[] I, Vector2[]? Uv2, Vector2[]? Uv);

  /// <summary>A MultiMesh instance's INSTANCE_CUSTOM for street_prop.gdshader: rgb the slot-1 paint (linear, white for none), a the
  /// states of state slots 0-3, the wear in 16 steps and the slot-2 paint as sRGB 4:4:4 (0 none), packed below 2^24 so a float holds it.
  /// ponytail: slot 2 quantised to 4 bits a channel instead of the plan's 16-colour palette uniform: no table to keep in step.</summary>
  internal static Color Custom(PropVariant? v) {
    if (v is null) return new Color(1, 1, 1, 0);
    var t = v.Paint[0] is { } p ? new Color(p.R, p.G, p.B).SrgbToLinear() : Colors.White;
    var a = v.States & 255 | (int)MathF.Round(v.Wear / PropVariation.MaxWear * 15) << 8;
    if (v.Paint[1] is { } q) {
      static int Q(float x) => Math.Clamp((int)MathF.Round(x * 15), 0, 15);
      a |= Math.Max(1, Q(q.R) | Q(q.G) << 4 | Q(q.B) << 8) << 12;
    }
    return new Color(t.R, t.G, t.B, a);
  }

  static readonly ConditionalWeakTable<ArrayMesh, ArrayMesh> TintedMeshes = new();
  static readonly Dictionary<string, Material> TintedMats = [];
  static Shader? _propShader;

  /// <summary>A kit model for the MultiMesh path with per-instance variation: a copy whose surfaces use street_prop.gdshader, one shared
  /// ShaderMaterial per surface kind (the kit material's constants; a cut-out or blended surface keeps its own). Main thread (a step);
  /// the copy is made once per model, from the arrays the kit keeps (AssetLibrary.Surfaces).</summary>
  internal static ArrayMesh Tinted(ArrayMesh mesh) => TintedMeshes.GetValue(mesh, m => {
    var copy = new ArrayMesh { ResourceName = m.ResourceName };   // the lane check reports kit meshes by name
    var surfaces = AssetLibrary.Surfaces(m);
    for (var s = 0; s < surfaces.Count; s++) {
      copy.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, surfaces[s]);
      copy.SurfaceSetMaterial(s, TintedMat(m.SurfaceGetMaterial(s)));
    }
    return copy;
  });

  internal static Material? TintedMat(Material? m, bool timber = false) {
    if (m is not BaseMaterial3D b || b.AlbedoTexture is not null || b.Transparency != BaseMaterial3D.TransparencyEnum.Disabled) return m;
    var emit = b.EmissionEnabled ? b.EmissionEnergyMultiplier : 0;
    var key = FormattableString.Invariant($"{timber} {b.ResourceName} {b.AlbedoColor} {b.Roughness} {b.Metallic} {b.MetallicSpecular} {b.Emission} {emit}");
    if (TintedMats.TryGetValue(key, out var made)) return made;
    _propShader ??= GD.Load<Shader>("res://style/shaders/street_prop.gdshader");
    var mat = new ShaderMaterial { Shader = _propShader, ResourceName = b.ResourceName };
    mat.SetShaderParameter("timber", timber);
    mat.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
    mat.SetShaderParameter("albedo", b.AlbedoColor); mat.SetShaderParameter("roughness", b.Roughness);
    mat.SetShaderParameter("metallic", b.Metallic); mat.SetShaderParameter("specular", b.MetallicSpecular);
    mat.SetShaderParameter("emission", b.Emission); mat.SetShaderParameter("emission_energy", emit);
    NightLights.Glow(mat, b); // brighter at night
    return TintedMats[key] = mat;
  }
  static readonly ConditionalWeakTable<ArrayMesh, Part[]> Parts = new();   // a model's surfaces, copied once (AssetLibrary.Surfaces)

  /// <summary>Copies the street models' surfaces now (off the main thread, as the menu flyover makes its kit), so no chunk's first step
  /// copies them on the main thread.</summary>
  public static void Warm(WorldKit kit) {
    foreach (var m in StreetFurniture.Models.SelectMany(m => new[] { m, m + "-lod1" }))
      if (kit.Urban.TryGetValue(m, out var mesh)) Read(mesh);
    SignText.Warm();
  }

  static Part[] Read(ArrayMesh mesh) => Parts.GetValue(mesh, m => [.. AssetLibrary.Surfaces(m).Select((a, s) => {
    var mat = m.SurfaceGetMaterial(s);
    var v = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
    var c = a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil ? [.. v.Select(_ => Colors.White)] : a[(int)Mesh.ArrayType.Color].AsColorArray();
    var i = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [.. Enumerable.Range(0, v.Length)] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
    var uv2 = a[(int)Mesh.ArrayType.TexUV2].VariantType == Variant.Type.Nil ? null : a[(int)Mesh.ArrayType.TexUV2].AsVector2Array();
    // texture UVs only where the material samples a texture (the poster atlas): the rest are vertex colour alone
    var uv = mat is BaseMaterial3D { AlbedoTexture: not null } && a[(int)Mesh.ArrayType.TexUV].VariantType != Variant.Type.Nil
      ? a[(int)Mesh.ArrayType.TexUV].AsVector2Array() : null;
    return new Part(mat?.ResourceName is { Length: > 0 } k ? k : $"#{s}", mat, v, a[(int)Mesh.ArrayType.Normal].AsVector3Array(), c, i, uv2, uv);
  })]);

  /// <summary>A tile's street items merged (their LOD1 when <paramref name="far"/>, medium models only), one surface per material, in
  /// pieces of about <see cref="PieceVerts"/> vertices; null when <paramref name="parts"/> has not read a model yet.</summary>
  static List<List<(Material? Mat, Godot.Collections.Array Arrays)>>? Pieces(List<(string Model, Transform3D Xf, Look? Look, Vector2 Cell)> items, Vector3 centre,
      WorldKit kit, bool far, Func<ArrayMesh, Part[]?> parts) {
    var pieces = new List<List<(Material?, Godot.Collections.Array)>>(); var verts = 0;
    var surfaces = new Dictionary<string, (Material? Mat, List<Vector3> V, List<Vector3> N, List<Color> C, List<int> I, List<Vector2> U)>();
    void Flush() {
      if (surfaces.Count > 0) pieces.Add([.. surfaces.Values.Select(o => {
        var a = new Godot.Collections.Array(); a.Resize((int)Mesh.ArrayType.Max);
        a[(int)Mesh.ArrayType.Vertex] = o.V.ToArray(); a[(int)Mesh.ArrayType.Normal] = o.N.ToArray();
        a[(int)Mesh.ArrayType.Color] = o.C.ToArray(); a[(int)Mesh.ArrayType.Index] = o.I.ToArray();
        if (o.U.Count > 0) a[(int)Mesh.ArrayType.TexUV] = o.U.ToArray();
        return (o.Mat, a);
      })]);
      surfaces.Clear(); verts = 0;
    }
    foreach (var (model, xf, varied, cell) in items) {
      var look = varied ?? DefaultLook(model);   // a masked model is white where it is painted until tinted
      if (!kit.Urban.TryGetValue(far ? model + "-lod1" : model, out var mesh)) continue;
      if (parts(mesh) is not { } read) return null;
      if (verts > 0 && verts + read.Sum(p => p.V.Length) > PieceVerts) Flush();   // a piece never overshoots by a heavy model (cycle stands: 5.7k)
      var normals = xf.Basis.Inverse().Transposed();   // a scaled basis (the variant's) keeps normals true
      foreach (var part in read) {
        verts += part.V.Length;
        if (!surfaces.TryGetValue(part.Key, out var o)) surfaces[part.Key] = o = (part.Mat, [], [], [], [], []);
        var b = o.V.Count;
        if (part.Uv is { } uv) {   // a textured surface (a poster on the atlas: its cell per placement) keeps its UVs
          while (o.U.Count < b) o.U.Add(default);
          foreach (var u in uv) o.U.Add(u + cell);
        } else if (o.U.Count > 0) for (var k = 0; k < part.V.Length; k++) o.U.Add(default);
        foreach (var v in part.V) o.V.Add(xf * v - centre);
        foreach (var n in part.N) o.N.Add((normals * n).Normalized());
        if (look is null || part.Uv2 is not { } uv2) {
          o.C.AddRange(part.C);
          foreach (var i in part.I) o.I.Add(b + i);
          continue;
        }
        for (var k = 0; k < part.C.Length; k++) o.C.Add(Painted(part.C[k], uv2[k], look));
        for (var t = 0; t + 2 < part.I.Length; t += 3)   // a face whose state is off is left out of the merge
          if (look.V.Shows(Code(uv2[part.I[t]]))) { o.I.Add(b + part.I[t]); o.I.Add(b + part.I[t + 1]); o.I.Add(b + part.I[t + 2]); }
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
      merged.SurfaceSetMaterial(merged.GetSurfaceCount() - 1, TintedMat(mat));
    }
    var fade = RenderingServer.GetCurrentRenderingMethod() == "forward_plus";
    parent.AddChild(new MeshInstance3D { Name = name, Mesh = merged, Position = centre,
      VisibilityRangeBegin = begin, VisibilityRangeBeginMargin = begin > 0 ? FadeM : 0, VisibilityRangeEnd = end, VisibilityRangeEndMargin = FadeM,
      VisibilityRangeFadeMode = fade ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off });
  }
}
