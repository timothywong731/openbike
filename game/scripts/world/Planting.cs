using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The understorey under the trees (delivery plan C3), from the area's vegetation.json and footpaths: clipped hedges where OSM
/// maps them and just inside every garden square's edge, a border of flower beds and shrubs inside that, the OSM flowerbeds filled with
/// bed tiles (one colour a bed, mostly the Memorial Gardens' red), grass tufts beside the park footpaths, and (1.4) the wild ground's
/// shrubs: laurel, hawthorn and yew under the woods' canopy, thickets in scrub, a heath's scattered hawthorn and lavender (for gorse and
/// heather). Meshes from
/// tools/assets/understorey.py, swaying like the trees (foliage_sway); everything is a MultiMesh with a visibility range. Nothing
/// stands within a carriageway's reach plus RoadMarginM, within a walking pair's reach of any footpath or pavement walker line
/// (Understorey.WalkClearM), in water, or where the Palace site or a monument owns the ground; no hedge or bed stands on a tree's trunk,
/// a lamp, a bench or a bin, or in a garden's or bed's inner ring, and a garden square's inset hedge gives way where OSM maps a hedge
/// along its edge. Core's Understorey lays each shape out from its own start; a chunk keeps the pieces whose centre is inside it.</summary>
internal static class Planting {
  // game/assets/manifest/understorey.json's groups, picked from by index: the yew hedge (the second) one time in four or eight, a bed
  // colour per bed with the first (the Memorial Gardens' red) three times as likely as each other, a tuft variant per tuft.
  static readonly string[] Hedges = AssetLibrary.Manifest.Group("hedge"), Tufts = AssetLibrary.Manifest.Group("grass-tuft");
  static readonly string[] Beds = Weighted(AssetLibrary.Manifest.Group("flowerbed"));
  static string[] Weighted(string[] beds) => beds.Length == 0 ? beds : [beds[0], beds[0], .. beds];
  const float CellM = 250, TuftCellM = 50, HedgeRange = 320, BedRange = 260, TuftRange = 45, Fade = 15;
  const double HedgeHalfDepthM = 0.46, RoadMarginM = 1.0, TuftPathM = 0.5, GardenHedgeM = 1.0, GardenBorderM = 2.6, TuftStepM = 0.8;
  // what the beds and hedges keep off (each a disc this wide around its centre): a trunk (as UrbanDressing's furniture), a lamp post, a
  // bench (half its length), a bin; and an OSM hedge this near a garden's edge is its hedge (no second one inset beside it)
  const double TrunkM = 0.55, LampM = 0.3, BenchM = 1.0, BinM = 0.4, OsmHedgeM = 1.5;
  // the wild ground (vegetation.json woods, scrubs, heaths): a shrub every StepM square (Understorey.Fill) kept one time in Keep, of
  // these urban-kit shrubs, scaled within Scale; each keeps WildReachM off roads, paths, trunks and furniture, as a border's shrub
  static readonly (string[] Models, double StepM, double Keep, float Lo, float Hi)[] Wild = [
    (["laurel-shrub", "hawthorn-shrub", "yew-shrub"], 5.0, 0.55, 0.9f, 1.5f),      // woods: an understorey under the canopy
    (["hawthorn-shrub", "laurel-shrub"], 3.0, 0.9, 1.1f, 1.9f),                       // scrub: thickets
    (["lavender-shrub", "hawthorn-shrub"], 7.0, 0.3, 0.7f, 1.3f)];                   // heath, grassland, meadow: scattered bushes
  const double WildReachM = 1.2;
  const float WildRange = 320;

  /// <summary>How far the beds and hedges keep from a placed model's centre, if it is one they keep off (a bench, a bin, a lamp).</summary>
  internal static double? Reach(string model) => model.Contains("bench") ? BenchM : model.EndsWith("-bin") ? BinM
    : model.Contains("lamp") || model.Contains("lantern") ? LampM : null;

  /// <summary>The lamps, benches and bins placed beside the roads (local positions) as discs for <see cref="Add"/>'s props.</summary>
  internal static LineIndex Props(double oe, double on, IEnumerable<Vector3> lamps, Dictionary<(int, int), List<Transform3D>> benches,
      Dictionary<(int, int), List<Transform3D>> bins) {
    var ix = new LineIndex();
    void Disc(Vector3 p, double r) => ix.Add([[p.X + oe, on - p.Z], [p.X + oe + .01, on - p.Z]], r);
    foreach (var p in lamps) Disc(p, LampM);
    foreach (var xf in benches.Values.SelectMany(l => l)) Disc(xf.Origin, BenchM);
    foreach (var xf in bins.Values.SelectMany(l => l)) Disc(xf.Origin, BinM);
    return ix;
  }
  // understorey.py sinks each base a little under the ground; AssetLibrary lifts a mesh's lowest point to y = 0, so it goes back down here
  static float Sink(string name) => name.StartsWith("flowerbed") ? 0.08f : 0.045f;

  /// <summary>The manifest's understorey meshes that exist (the kit loads them once, swaying).</summary>
  internal static Dictionary<string, ArrayMesh> Load() {
    var meshes = AssetLibrary.LoadKit(all: false, f => f == "understorey");
    SceneryBuilder.Sway([.. meshes.Values]);
    return meshes;
  }

  /// <param name="inside">Is (e, n) this chunk's (or the single loop's) to place?</param>
  /// <param name="roads">Every carriageway, with its half width as reach.</param>
  /// <param name="footpaths">Every line walkers follow, pavements included: the planting keeps off them all; tufts fringe the non-pavement ones.</param>
  /// <param name="props">The furniture the hedges and beds keep off (<see cref="Props"/>); this world's trunks are added to it.</param>
  internal static void Add(Steps steps, WorldData world, Heightmap hm, WorldKit kit, Func<double, double, bool> inside, LineIndex roads,
      IReadOnlyList<Footpath> footpaths, Func<double, double, byte[], bool> isLand, LineIndex props) {
    if (kit.Planting.Count == 0) return;
    var veg = kit.Vegetation; var t = world.Terrain;
    double e0 = t.E0, n0 = t.N0, e1 = t.E0 + (t.Cols - 1) * t.CellM, n1 = t.N0 + (t.Rows - 1) * t.CellM, oe = world.Origin.E, on = world.Origin.N;
    var palace = kit.Palace && world.Area == WorldLoader.NetworkArea;
    var dressed = world.Area == WorldLoader.NetworkArea;
    byte[] land = [0, 1, 3], grass = [1];
    var walks = new LineIndex();
    foreach (var f in footpaths) walks.Add(f.Points, 0);
    bool Free(double e, double n, double r) => isLand(e, n, land) && !roads.Near(e, n, RoadMarginM + r)
      && !(palace && PalaceSite.ReplaceVegetation(e, n)) && !(dressed && UrbanDressing.InMonument(kit, e, n));
    // ponytail: this world's trunks only; a chunk's world.json holds its own trees, so a trunk just over a chunk edge can meet a hedge
    foreach (var tr in world.Trees) props.Add([tr, [tr[0] + .01, tr[1]]], TrunkM);
    bool Clear(double e, double n, double r) => Free(e, n, r) && !walks.Near(e, n, Understorey.WalkClearM(r)) && !props.Near(e, n, r);
    var osmHedges = new LineIndex();
    var groups = new Dictionary<(string Model, int X, int Z), List<Transform3D>>();
    // batch cells on the BNG grid (WorldFrame.Grid): a 500 m chunk holds whole cells, not parts of up to nine
    (float X, float Z) grid = WorldFrame.Grid(oe, on, CellM), tuftGrid = WorldFrame.Grid(oe, on, TuftCellM);
    (int X, int Z) CellOf(float x, float z, float cell) { var g = cell == CellM ? grid : tuftGrid; return ((int)MathF.Floor((x - g.X) / cell), (int)MathF.Floor((z - g.Z) / cell)); }
    (int X, int Z) Cell(double e, double n, float cell) { var v = WorldFrame.ToLocal(e, n, 0, oe, on); return CellOf(v.X, v.Z, cell); }
    void Put(string model, double e, double n, Basis basis, float cell, double? ground = null) {
      if (!kit.Planting.ContainsKey(model) && !kit.Urban.ContainsKey(model)) return;
      var v = WorldFrame.ToLocal(e, n, ground ?? hm.HeightAt(e, n), oe, on);
      var pos = new Vector3(v.X, v.Y - (kit.Planting.ContainsKey(model) ? Sink(model) : 0.02f), v.Z);
      var (cx, cz) = CellOf(pos.X, pos.Z, cell);
      var key = (model, cx, cz);
      if (!groups.TryGetValue(key, out var l)) groups[key] = l = [];
      l.Add(new Transform3D(basis, pos));
    }
    // a section along (te, tn): the hedge's x along it (stretched to the section and sheared from the ground at one end to the ground at
    // the other, its middle halfway between, so sections meet end to end with no step and their walls upright), y up (its height), z across
    void Hedge(IReadOnlyList<double[]> line, string model, float height, double[][]? garden = null) {
      bool Ok(double e, double n) => Clear(e, n, Understorey.HedgeReachM) && !(garden is not null && (osmHedges.Near(e, n, OsmHedgeM) || veg.InHole(garden, e, n)));
      foreach (var (e, n, te, tn, len) in Understorey.Sections(line, Ok, HedgeHalfDepthM)) {
        if (!inside(e, n)) continue;
        double ha = hm.HeightAt(e - te * len / 2, n - tn * len / 2), hb = hm.HeightAt(e + te * len / 2, n + tn * len / 2);
        var x = new Vector3((float)te, (float)((hb - ha) / len), (float)-tn) * (float)(len / Understorey.SectionM);
        Put(model, e, n, new Basis(x, Vector3.Up * height, new Vector3((float)tn, 0, (float)te)), CellM, (ha + hb) / 2);
      }
    }

    if (dressed && e0 < 519335 && e1 > 519320 && n0 < 178555 && n1 > 178470)
      foreach (var edge in WestElevation.Forecourt) {
        Hedge(edge.Select(p => new[] { p[0]-1.1, p[1] }).ToArray(), Hedges[1], 1.38f);
        if (kit.Quality > 0)
          foreach (var p in edge) {
            double e = p[0]-2.3, n = p[1];
            if (inside(e,n) && Clear(e,n,1.1)) Put(UrbanDressing.Shrubs[0],e,n,Basis.Identity,CellM);
          }
      }
    foreach (var line in veg.Meeting(veg.Hedges, e0, n0, e1, n1)) osmHedges.Add(line, 0);
    foreach (var line in veg.Meeting(veg.Hedges, e0, n0, e1, n1)) {
      var h = TreeSizing.Seed(line[0][0], line[0][1]);
      Hedge(line, Hedges[(h & 3) == 0 ? 1 : 0], 0.85f + (h >> 4 & 255) / 255f * 0.4f);
    }
    foreach (var ring in veg.Meeting(veg.Gardens, e0, n0, e1, n1)) {
      var h = TreeSizing.Seed(ring[0][0], ring[0][1]);
      foreach (var edge in Understorey.InsetEdges(ring, GardenHedgeM)) Hedge(edge, Hedges[(h & 7) == 0 ? 1 : 0], 1.0f + (h >> 4 & 255) / 255f * 0.25f, ring);
      // inside the hedge, a border: two bed tiles, a shrub, a gap of 4 m, round and round (thinned like the verge bushes on low presets)
      var bed = Beds[(h >> 12 & 255) % Beds.Length];
      var k = 0;
      foreach (var edge in Understorey.InsetEdges(ring, GardenBorderM))
        foreach (var (e, n, te, tn, _) in Understorey.Sections(edge, (_, _) => true)) { // the pattern counts every slot, so chunks agree on it
          var slot = k++ % 5;
          if (slot > 2 || !inside(e, n) || !Clear(e, n, 1.5) || veg.InHole(ring, e, n) || !BushThinning.Keep(TreeSizing.Seed(e, n), kit.BushDensity)) continue; // a tile's corners are 1.41 m out
          if (slot < 2) Put(bed, e, n, new Basis(Vector3.Up, MathF.Atan2((float)tn, (float)te)), CellM);
          else if (kit.Urban.Count > 0) {
            var s = TreeSizing.Seed(e + 0.5, n); var (cx, cz) = Cell(e, n, CellM); // two shrubs a cell: two batches, not six
            Put(UrbanDressing.Shrubs[Understorey.CellPick(UrbanDressing.Shrubs.Length, cx, cz, s >> 8 & 255)], e, n,
              new Basis(Vector3.Up, (s & 1023) / 1024f * MathF.Tau).Scaled(Vector3.One * (0.8f + (s >> 16 & 255) / 255f * 0.35f)), CellM);
          }
        }
    }
    foreach (var ring in veg.Meeting(veg.Flowerbeds, e0, n0, e1, n1)) {
      var bed = Beds[(TreeSizing.Seed(ring[0][0], ring[0][1]) >> 12 & 255) % Beds.Length];
      foreach (var (e, n, yaw, scale) in Understorey.BedTiles(ring, veg.HolesOf(ring)))
        if (inside(e, n) && Clear(e, n, 1.5 * scale)) Put(bed, e, n, new Basis(Vector3.Up, (float)yaw).Scaled(new Vector3((float)scale, 1, (float)scale)), CellM);
    }
    foreach (var f in footpaths.Where(f => f.Kind != "pavement"))
      foreach (var (e, n, h) in Understorey.Tufts(f.Points, TuftStepM, (e, n) => inside(e, n) && isLand(e, n, grass) && Free(e, n, 0.2) && !walks.Near(e, n, TuftPathM))) // ankle-high: a fringe walkers may brush
        if (BushThinning.Keep(h >> 7, kit.BushDensity) && Cell(e, n, TuftCellM) is var (tx, tz)) // one tuft variant a cell: one batch
          Put(Tufts[Understorey.CellPick(Tufts.Length, tx, tz, h >> 18 & 255, keep: 1)], e, n, new Basis(Vector3.Up, (h >> 3 & 1023) / 1024f * MathF.Tau).Scaled(Vector3.One * (0.5f + (h >> 26 & 31) / 31f * 0.35f)), TuftCellM);

    // Anchor meadow patches to the national grid so streaming a neighbour never reseeds the verge.
    if (kit.Quality > 0 && Tufts.Length > 0) {
      int spacing = kit.Quality > WorldDetailLevel.High ? 3 : kit.Quality == WorldDetailLevel.High ? 5 : 8;
      for (double x = Math.Floor(e0 / spacing) * spacing; x <= e1; x += spacing)
        for (double z = Math.Floor(n0 / spacing) * spacing; z <= n1; z += spacing) {
          var seed = TreeSizing.Seed(x, z);
          double cx = x + (seed & 255) / 256.0 * spacing, cz = z + (seed >> 8 & 255) / 256.0 * spacing;
          if (!isLand(cx, cz, grass) || !(roads.Near(cx, cz, 18) || walks.Near(cx, cz, 8))) continue;
          for (int j = 0; j <= kit.Quality; j++) {
            var h = TreeSizing.Seed(cx + j, cz);
            double e = cx + (h & 255) / 190.0 - .67, n = cz + (h >> 8 & 255) / 190.0 - .67;
            if (!inside(e, n) || !isLand(e, n, grass) || !Free(e, n, .24) || walks.Near(e, n, TuftPathM)) continue;
            var (tx, tz) = Cell(e, n, TuftCellM);
            var shape = new Vector3(.9f, .34f + (h >> 26 & 31) * .012f, .9f);
            Put(Tufts[Understorey.CellPick(Tufts.Length, tx, tz, 0, keep: 1)], e, n,
              new Basis(Vector3.Up, (h >> 16 & 1023) / 1024f * MathF.Tau).Scaled(shape), TuftCellM);
          }
        }
    }

    foreach (var (kind, rings) in new[] { veg.Woods, veg.Scrubs, veg.Heaths }.Select((r, k) => (Wild[k], r)))
      if (kit.Urban.Count > 0)
        foreach (var ring in veg.Meeting(rings, e0, n0, e1, n1))
          foreach (var (e, n, h) in Understorey.Fill(ring, veg.HolesOf(ring), kind.StepM, e0, n0, e1, n1)) {
            if (!inside(e, n) || (h & 0xFFFF) / 65535.0 > kind.Keep || !BushThinning.Keep(TreeSizing.Seed(e + 0.5, n), kit.BushDensity) || !Clear(e, n, WildReachM)) continue;
            var (cx, cz) = Cell(e, n, CellM); // two shrubs a cell: two batches
            Put(kind.Models[Understorey.CellPick(kind.Models.Length, cx, cz, h >> 16 & 255)], e, n,
              new Basis(Vector3.Up, (h >> 3 & 1023) / 1024f * MathF.Tau).Scaled(Vector3.One * (kind.Lo + (h >> 24 & 127) / 127f * (kind.Hi - kind.Lo))), CellM);
          }

    foreach (var ((model, x, z), list) in groups) {
      var tuft = model.StartsWith("grass-tuft");
      var cell = tuft ? TuftCellM : CellM;
      var g = tuft ? tuftGrid : grid;
      var centre = new Vector3(g.X + (x + 0.5f) * cell, 0, g.Z + (z + 0.5f) * cell);
      var buffer = SceneryBuilder.Packed(list, centre);
      var mesh = kit.Planting.TryGetValue(model, out var m) ? m : kit.Urban[model];
      var range = tuft ? TuftRange : model.StartsWith("hedge") ? HedgeRange : model.EndsWith("-shrub") ? WildRange : BedRange;
      var shadow = kit.Detail > 0 && (model.StartsWith("hedge") || kit.Detail == 2 && model.EndsWith("-shrub"));
      steps.Add(p => SceneryBuilder.Multi(p, $"Plant_{model}_{x}_{z}", mesh, buffer, centre, range, shadow, endFade: Fade));
    }
  }
}
