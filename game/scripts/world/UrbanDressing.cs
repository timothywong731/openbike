using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Reusable street meshes and fitted details on the four London approaches.</summary>
internal static class UrbanDressing {
  internal const string Dir = "res://assets/models/urban/";
  /// <summary>The shrubs and groundcover placements pick from by index: the manifests' groups (game/assets/manifest).</summary>
  internal static readonly string[] Shrubs = AssetLibrary.Manifest.RequiredGroup("shrub");
  static readonly string[] Groundcover = AssetLibrary.Manifest.RequiredGroup("groundcover", 4); // flower rows index [1..3]

  /// <summary>The kit the manifests list (none with --nearby-off), but the trees and understorey (AssetLibrary.OwnLoader);
  /// <paramref name="all"/> adds the kit-view-only pieces.</summary>
  internal static Dictionary<string, ArrayMesh> Load(bool all = false) =>
    OS.GetCmdlineUserArgs().Contains("--nearby-off") ? [] : AssetLibrary.LoadKit(all, f => !AssetLibrary.OwnLoader(f));

  internal static QuadMesh FlagCloth(bool barrier = false, bool flying = false) {
    using var material = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/union_flag.gdshader") };
    material.SetShaderParameter("barrier", barrier);
    if (flying) {
      material.SetShaderParameter("flying", true);
      return new QuadMesh { Size = new Vector2(2.8f, 1.4f), SubdivideWidth = 23, SubdivideDepth = 11, Material = material };
    }
    if (barrier) return new QuadMesh { Size = new Vector2(1.68f, .84f), SubdivideWidth = 19, SubdivideDepth = 8, Material = material };
    return new QuadMesh { Size = new Vector2(1.48f, 2.96f), SubdivideWidth = 12, SubdivideDepth = 23, Material = material };
  }

  internal static (Vector3 From, Vector3 At) KitView(Node3D root, int row) {
    // The manifests' kit_row, in manifest order (trees: 4, 7, 10-14; understorey: 15; street kit: 16, 17; park kit: 18-20; traffic: 21; pedestrians: 22); row 9 is the trees' far LODs.
    var groups = Enumerable.Range(0, 23).Select(r => r == 9
      ? [.. AssetLibrary.Manifest.Assets.Where(a => a.Family == "trees" && a.Lod1).Select(a => a.Name + "-lod1")]
      : AssetLibrary.Manifest.KitRow(r)).ToArray();
    row = Math.Clamp(row, 0, groups.Length - 1);
    var trees = row is 4 or 7 or 9 or (>= 10 and <= 14);
    var assets = new Dictionary<string, ArrayMesh>(); // the row's own models only (not every kit-only GLB: the heroes, the Regent's set)
    foreach (var n in groups[row])
      if (AssetLibrary.Manifest.Find(n) is { } a && !AssetLibrary.OwnLoader(a.Family)) {
        if (ResourceLoader.Exists(a.Dir + n + ".glb")) assets[n] = AssetLibrary.Load(n, centreXZ: false, urban: true, dir: a.Dir);
      } else assets[n] = AssetLibrary.Load(n, height: trees ? 16 : 0, centreXZ: false, urban: true); // the trees and understorey: the unit-height trees at a mature 16 m
    var spacing = trees ? 15f : row switch { 1 or 5 => 4f, 3 => 1.65f, 8 => 2.15f, 15 => 2.6f, 17 => 7f, 18 => 2.1f, 19 => 6.6f, 20 => 13f, 21 => 4.5f, 22 => .9f, _ => 2.45f };
    for (var i = 0; i < groups[row].Length; i++) {
      var name = groups[row][i];
      if (!assets.TryGetValue(name, out var mesh)) continue;
      var pos = new Vector3((i - (groups[row].Length - 1) / 2f) * spacing, 0, 0);
      root.AddChild(new MeshInstance3D { Name = name, Position = pos, Mesh = mesh });
      if (name == "flagpole") {
        using var flag = FlagCloth();
        root.AddChild(new MeshInstance3D { Position = pos + new Vector3(.86f, 7.24f, 0), Mesh = flag });
      }
    }
    foreach (var mesh in assets.Values) mesh.Dispose();
    using var mat = new StandardMaterial3D { AlbedoColor = new Color("a99d87"), Roughness = 1 };
    using var floor = new PlaneMesh { Size = new Vector2(220, 220), Material = mat };
    root.AddChild(new MeshInstance3D { Position = new Vector3(0, -.008f, 0), Mesh = floor });
    return row switch {
      4 or 7 or (>= 10 and <= 14) => (new Vector3(2, 8, -44), new Vector3(0, 6, 0)),
      15 => (new Vector3(1, 3.2f, -8.5f), new Vector3(0, .3f, 0)),
      9 => (new Vector3(2, 8, -110), new Vector3(0, 6, 0)), // the far LOD, from its distance
      1 or 5 => (new Vector3(2, 5, -12), new Vector3(0, 3.05f, 0)),
      8 => (new Vector3(1, 4.2f, -13), new Vector3(0, .4f, 0)),
      3 => (new Vector3(1, 5, -7.5f), new Vector3(0, 0, 0)),
      18 => (new Vector3(1, 2.6f, -7.6f), new Vector3(0, .85f, 0)),
      19 => (new Vector3(3, 7, -22), new Vector3(0, 1.6f, 0)),
      20 => (new Vector3(4, 10, -27), new Vector3(0, 3, 0)),
      21 => (new Vector3(-8, 3.2f, -13), new Vector3(0, 1.8f, -1)), // the vehicles' fronts and kerb sides
      22 => (new Vector3(-1.5f, 1.7f, -7.5f), new Vector3(0, 1, 0)),
      _ => (new Vector3(1, 3.5f, -11.5f), new Vector3(0, 1, 0))
    };
  }

  internal static bool Lane(string id) => RoadGraph.BaseId(id) is "the-mall" or "constitution-hill" or "marble-arch" or "wellington-arch" or "charing-cross"
    || LondonFrontages.IsRoad(id);

  internal static bool ParkEdge(string id) =>
    RoadGraph.BaseId(id) is "outer-circle-1" or "outer-circle-2" or "outer-circle-3" or "cumberland-gate" or "north-carriage-drive"
      or "broad-walk" or "mount-walk" or "west-carriage-drive-1" or "west-carriage-drive-2" or "west-carriage-drive-3"
      or "serpentine-lakeside" or "rotten-row"
      or "south-carriage-drive-1" or "south-carriage-drive-2" or "serpentine-road" or "the-broadwalk";

  static readonly HeritageSite MosqueSite = HeritageDressing.Site("london-central-mosque");

  // Keep the carriage passages and stone bases free of generated lamps, railings and young trees.
  internal static bool InMonument(WorldKit kit, double e, double n) =>
    kit.Heritage.Contains("admiralty-arch") && e is >= 529930 and <= 530022 && n is >= 180265 and <= 180346
    || kit.Heritage.Contains("apsley-gate") && e is >= 528308 and <= 528370 && n >= 179861 + (e - 528310) * .364 && n <= 179870 + (e - 528310) * .364
    || kit.Heritage.Contains("marble-arch") && e is >= 527841 and <= 527866 && n is >= 180959 and <= 180978
    || kit.Heritage.Contains("wellington-arch") && e is >= 528435 and <= 528455 && n is >= 179786 and <= 179812
    || kit.Heritage.Contains("apsley-house") && Math.Abs(e - 528381) < 20 && Math.Abs(n - 179900) < 20
    || kit.Heritage.Contains("serpentine-south") && Math.Abs(e - 526761) < 16 && Math.Abs(n - 179994) < 17
    || kit.Heritage.Contains("serpentine-north") && e is > 526976 and < 527026 && n is > 180251 and < 180289
    // the column's podium (trafalgar.py): its lion plinths reach 16.9 m out on the diagonals, the lowest step 1.6 m beyond
    || kit.Heritage.Contains("nelson-column") && double.Hypot(e - 530018.74, n - 180419.57) < 19
    || kit.Heritage.Contains("duke-of-york-column") && double.Hypot(e - 529758.75, n - 180251.88) < 4
    || kit.Heritage.Contains("mall-artillery-memorial") && double.Hypot(e - 529809.61, n - 180158.84) < 6.5
    || kit.Heritage.Contains("trafalgar-square") && (e is > 529938 and < 530065 && n is > 180471 and < 180546
      // the square inside its side walls, north of the south carriageway (fountains, corner plinths, terrace), in trafalgar.py's frame
      || TrafalgarSite.Local(e, n) is var (x, y) && x is > -52 and < 54 && y is > 8 and < 72)
    // Horse Guards on its OSM footprint, in horse_guards.py's frame (x along the Parade front, y toward Whitehall)
    || kit.Heritage.Contains("horse-guards") && Math.Abs((e - 530088.6) * .2198 - (n - 180090) * .9755 + 2.5) < 48
      && (e - 530088.6) * .9755 + (n - 180090) * .2198 is > -28.5 and < 26
    || kit.Heritage.Contains("st-martin-in-the-fields") && e is > 530079 and < 530127 && n is > 180529 and < 180554
    || kit.Heritage.Contains("london-central-mosque") && double.Hypot(e - MosqueSite.E, n - MosqueSite.N) < 18
    // the Serpentine Bridge's masonry and walled approaches in route_landmarks' frame (x along the deck, y across, west +), but the
    // carriageway's ribbon, which keeps West Carriage Drive's paint: 4.1 m round the road as laid (the footway kerb's 3.79 m plus the
    // kerb mesh), since the drive bends up to 1.5 m east of the deck's axis over the approaches
    || kit.Heritage.Contains("serpentine-bridge") && (e - 526919.5) * BridgeC + (n - 180172.8) * BridgeS is > -63.2 and < 57.2
      && (n - 180172.8) * BridgeC - (e - 526919.5) * BridgeS is > -12.3 and < 6.0 && LineDistance(BridgeDrive, e, n) > 4.1
    // Hyde Park Barracks' boundary wall (hyde_west.wall_line: South Carriage Drive's centreline 10 m south) and the gate's apron
    || kit.Heritage.Contains("hyde-park-barracks") && e is > 527230 and < 527573.5 && n is > 179715 and < 179760
      && LineDistance(BarracksLine, e, n) is var wall && (wall < .9 || Math.Abs(e - 527456.9) < 9 && wall < 5.5);

  static readonly double BridgeC = Math.Cos(64.9 * Math.PI / 180), BridgeS = Math.Sin(64.9 * Math.PI / 180);

  // hyde_west.wall_line() simplified to 0.15 m (BNG).
  static readonly (double E, double N)[] BarracksLine = [(527231.01, 179722.43), (527374.72, 179728.85), (527392.82, 179729.83),
    (527408.95, 179731.04), (527446.91, 179734.44), (527480.87, 179738.26), (527504.78, 179741.31), (527572.1, 179750.64)];

  // graph.json's west-carriage-drive across the bridge and its approaches (bridge x -69 to 63) simplified to 0.15 m (BNG).
  static readonly (double E, double N)[] BridgeDrive = [(526948.79, 180228.39), (526944.97, 180223.77), (526941.68, 180218.76),
    (526937.85, 180211.74), (526934.35, 180204.55), (526899.64, 180130.27), (526895.25, 180119.11), (526892.52, 180109.5)];

  static double LineDistance((double E, double N)[] line, double e, double n) {
    var best = double.MaxValue;
    for (var i = 0; i + 1 < line.Length; i++) {
      var (a, b) = (line[i], line[i + 1]);
      double de = b.E - a.E, dn = b.N - a.N;
      var t = Math.Clamp(((e - a.E) * de + (n - a.N) * dn) / (de * de + dn * dn), 0, 1);
      best = Math.Min(best, double.Hypot(e - a.E - t * de, n - a.N - t * dn));
    }
    return best;
  }

  internal static void Chunk(Steps steps, WorldData world, Heightmap hm, IEnumerable<GraphEdge> edges,
      WorldKit kit, Func<double, double, bool> inside, LineIndex roads, LineIndex paths, Func<double, double, byte[], bool> isLand,
      LineIndex? props = null, // props: the roadside lamps, benches and bins (Furniture) and the street kit, which nothing here stands on;
                               // it gets the benches and lamps placed here too (Planting keeps off them)
      LineIndex? streetKit = null, // the street kit's pieces (StreetKit, BNG): OSM's mapped kit, which nothing here stands in
      IReadOnlyList<(double E, double N)>? lamps = null) { // the kerb lamps (BNG): a stand row keeps clear of them (StreetFurniture.InRowGap)
    if (world.Area != "london_p1" || kit.Urban.Count == 0) return;
    var origin = world.Origin;
    var placements = new Dictionary<(string Name, int X, int Z), List<Transform3D>>();
    var trees = new LineIndex();
    var paving = new HighStreetPaving(hm, origin, roads, paths);
    var buildings = new LineIndex();
    foreach (var b in world.Buildings)
      if (b.Footprint.Length > 2) buildings.Add([.. b.Footprint, b.Footprint[0]], 0);
    foreach (var t in world.Trees) trees.Add([t, [t[0] + .01, t[1]]], .55);
    Vector3 At(double e, double n, double h) {
      var p = WorldFrame.ToLocal(e, n, h, origin.E, origin.N);
      return new Vector3(p.X, p.Y, p.Z);
    }
    // Props keep out of the crossings' dropped-kerb mouths and blisters (CrossingZones); drains and the crossing's own signals may stand there.
    var zones = new CrossingZones(kit.Markings); var mouthDrops = 0;
    bool Legal(double e, double n, double radius, bool avoidTrees = true, bool mouth = true) => inside(e, n)
      && !InMonument(kit, e, n) && !roads.Near(e, n, radius)
      && !paths.Near(e, n, radius + .45) && (!avoidTrees || !trees.Near(e, n, radius))
      && isLand(e, n, [0, 1, 3, 4]) && streetKit?.Near(e, n, radius) != true && props?.Near(e, n, radius) != true
      && !(mouth && zones.InMouth(e, n, radius) && ++mouthDrops > 0);
    void Add(string name, Vector3 pos, Basis basis) {
      if (name != "UnionFlag" && !kit.Urban.ContainsKey(name)) return;
      if (Planting.Reach(name) is { } r) props?.Add([[pos.X + origin.E, origin.N - pos.Z], [pos.X + origin.E + .01, origin.N - pos.Z]], r);
      var key = (name, (int)MathF.Floor(pos.X / 150), (int)MathF.Floor(pos.Z / 150));
      if (!placements.TryGetValue(key, out var group)) placements[key] = group = [];
      group.Add(new Transform3D(basis, pos));
    }
    foreach (var edge in edges.Where(e => Lane(e.Id))) {
      var mall = edge.BaseId == "the-mall";
      var street = LondonFrontages.IsRoad(edge.Id);
      var oxford = edge.RoadName == "Oxford Street";
      var pavementWidth = oxford ? 5.55f : 4.65f;
      double Half(double d) => (mall && kit.WideMall ? NearbySite.MallWidth(edge.WidthM, edge.BaseOffsetM + d) : edge.WidthM) / 2;
      (double E, double N) KerbPoint(int index, int side, double extra = 0) {
        var here = edge.Points[index];
        var before = edge.Points[Math.Max(0, index - 1)];
        var after = edge.Points[Math.Min(edge.Points.Count - 1, index + 1)];
        var (e, n) = (after.E - before.E, after.N - before.N);
        var offset = side * (Half(here.RoadOffsetM) + .18 + extra) / Math.Max(.001, double.Hypot(e, n));
        return (here.E + n * offset, here.N - e * offset);
      }
      double nextFlag = MallFlags.Next(0, edge.LengthM), nextDrain = 25, nextBollard = 27, nextFurniture = 18, nextSpan = 20;
      var furnitureRow = 0;
      for (var i = 0; i + 1 < edge.Points.Count; i++) {
        var a = edge.Points[i];
        var b = edge.Points[i + 1];
        var de = b.E - a.E;
        var dn = b.N - a.N;
        var segment = double.Hypot(de, dn);
        if (segment < .01) continue;
        de /= segment;
        dn /= segment;
        var mid = (a.RoadOffsetM + b.RoadOffsetM) / 2;
        var edgeDressed = NearbySite.DressEdge(edge.Id, mid, edge.LengthM) && !NearbySite.PalaceRoadEdge(edge.Id, edge.BaseOffsetM + mid, kit.Palace);
        var flag = mall && nextFlag < b.RoadOffsetM;
        var drain = nextDrain < b.RoadOffsetM;
        var bollard = nextBollard < b.RoadOffsetM;
        var furnish = street && nextFurniture < b.RoadOffsetM;
        var festoon = oxford && kit.Detail > 0 && nextSpan < b.RoadOffsetM;
        if (drain && street && edgeDressed) {
          var t = (nextDrain - a.RoadOffsetM) / segment;
          var side = (furnitureRow % 2 == 0 ? 1 : -1) * (Half(nextDrain) - .8);
          var e = double.Lerp(a.E, b.E, t) + dn * side;
          var n = double.Lerp(a.N, b.N, t) - de * side;
          if (inside(e, n))
            Add(furnitureRow % 3 == 0 ? "split-manhole" : "round-manhole",
              At(e, n, double.Lerp(a.H, b.H, t) + WorldLoader.RideableLift + .014),
              Basis.LookingAt(new Vector3((float)de, (float)((b.H - a.H) / segment), (float)-dn), Vector3.Up)
                * Basis.FromScale(new Vector3(1, .37f, 1)));
        }
        foreach (var side in new[] { -1, 1 }) {
          var ne = dn * side;
          var nn = -de * side;
          var face = Basis.LookingAt(new Vector3((float)-ne, 0, (float)nn), Vector3.Up);
          (double E, double N) EN(double t, double inset) => (a.E + t * (b.E - a.E) + inset * ne, a.N + t * (b.N - a.N) + inset * nn);
          bool PalaceOwns(double e, double n) => kit.Palace && PalaceSite.ReplaceFurniture(e, n);
          var (ae, an) = KerbPoint(i, side);
          var (be, bn) = KerbPoint(i + 1, side);
          var (ke, kn) = ((ae + be) / 2, (an + bn) / 2);
          // The kerbs are RoadMarks' (swept along the edge from markings.json); kerb-straight and kerb-dropped are kit-view pieces.
          if (street && edgeDressed && inside(ke, kn))
            paving.Add((ae, an), (be, bn), KerbPoint(i, side, pavementWidth),
              KerbPoint(i + 1, side, pavementWidth), a.H, b.H, pavementWidth, (float)a.RoadOffsetM, (float)b.RoadOffsetM);
          if (furnish && edgeDressed) {
            var choice = (furnitureRow + (side < 0 ? 4 : 0)) % 13;
            var model = choice switch {
              0 or 8 => "cycle-stands", 1 or 6 or 11 => "street-planter",
              2 or 9 when !oxford => "cafe-table", 3 => "crowd-barrier", 10 => "works-barrier",
              4 or 12 => "banded-bollard", 7 => "stone-bollard", _ => "black-bollard",
            };
            var wideProp = model is "cycle-stands" or "crowd-barrier" or "works-barrier";
            var distance = (nextFurniture - a.RoadOffsetM) / segment;
            var offset = Half(nextFurniture) + (model == "cafe-table" || wideProp ? 2.16 : 1.08);
            var (pe, pn) = EN(distance, offset);
            var radius = wideProp ? .74 : .58;
            if (Legal(pe, pn, radius) && !buildings.Near(pe, pn, radius + .22)) {
              // Check the ends of wider racks along the street as well as their centre.
              if (!wideProp ||
                  Legal(pe - de * 1.55, pn - dn * 1.55, .52) && Legal(pe + de * 1.08, pn + dn * 1.08, .52)
                  && !buildings.Near(pe - de * 1.13, pn - dn * 1.13, .52)
                  && !buildings.Near(pe + de * 1.13, pn + dn * 1.13, .52)
                  && !(model == "cycle-stands" && lamps?.Any(l => StreetFurniture.InRowGap(l.E, l.N, (pe - de * 1.55, pn - dn * 1.55), (pe + de * 1.08, pn + dn * 1.08))) == true))
                Add(model, At(pe, pn, hm.HeightAt(pe, pn) + .042), face);
            }
          }
          if (flag && kit.Urban.ContainsKey("flagpole")) {
            // Ceremonial poles in the kerb line, two between each pair of Mall lamp standards (MallFlags). Their arms point toward the road.
            var (e, n) = EN((nextFlag - a.RoadOffsetM) / segment, MallFlags.PoleOffsetM(Half(nextFlag)));
            if (Legal(e, n, .48)) {
              var pole = face.Rotated(Vector3.Up, MathF.PI / 2);
              var pos = At(e, n, hm.HeightAt(e, n));
              Add("flagpole", pos, pole);
              if (kit.Detail > 0) Add("UnionFlag", pos + pole * new Vector3(.86f, 7.24f, 0), pole);
            }
          }
          if (edgeDressed && drain) {
            var (e, n) = EN((nextDrain - a.RoadOffsetM) / segment, Half(nextDrain) + .55);
            if (!PalaceOwns(e, n) && Legal(e, n, .36, mouth: false)) Add("drain-grate", At(e, n, hm.HeightAt(e, n) + .022), face);
          }
          if (edgeDressed && bollard && edge.BaseId is "marble-arch" or "wellington-arch" or "charing-cross") {
            var (e, n) = EN((nextBollard - a.RoadOffsetM) / segment, Half(nextBollard) + 1.15);
            if (Legal(e, n, .75)) Add(edge.BaseId == "charing-cross" ? "stone-bollard" : "banded-bollard", At(e, n, hm.HeightAt(e, n)), face);
          }
        }
        if (festoon && edgeDressed && kit.UnionFlag is not null && kit.Urban.ContainsKey("flag-span")) {
          var f = (nextSpan - a.RoadOffsetM) / segment;
          var e = a.E + (b.E - a.E) * f;
          var n = a.N + (b.N - a.N) * f;
          var off = Half(nextSpan) + 2.0;
          var le = e - dn * off; var ln = n + de * off;
          var re = e + dn * off; var rn = n - de * off;
          // Cross-street spans need both supports clear. The centre owns the cable even at a chunk seam.
          bool Clear(double x, double y) => !roads.Near(x, y, .49) && !paths.Near(x, y, .8)
            && !trees.Near(x, y, .5) && !buildings.Near(x, y, .52) && streetKit?.Near(x, y, .3) != true && isLand(x, y, [0, 4]);
          if (inside(e, n) && inside(le, ln) && inside(re, rn) && Clear(le, ln) && Clear(re, rn)) {
            var axis = new Vector3((float)dn, 0, (float)de);
            var toward = new Vector3((float)de, 0, (float)-dn);
            var basis = Basis.LookingAt(toward, Vector3.Up);
            Add("flagpole", At(le, ln, hm.HeightAt(le, ln)), basis.Rotated(Vector3.Up, MathF.PI / 2));
            Add("flagpole", At(re, rn, hm.HeightAt(re, rn)), basis.Rotated(Vector3.Up, -MathF.PI / 2));
            var h = (hm.HeightAt(le, ln) + hm.HeightAt(re, rn)) / 2 + 7.60;
            Add("flag-span", At(e, n, h), new Basis(axis * (float)(off * 2), Vector3.Up, -toward));
            for (var k = -2; k <= 2; k++) {
              var x = k * 1.77;
              var y = h - .95 + .18 * Math.Pow(x / off, 2);
              Add("UnionFlag", At(e + dn * x, n - de * x, y), basis.Scaled(new Vector3(.84f, .65f, .7f)));
            }
            nextSpan += 24;
          }
        }
        if (furnish) { nextFurniture += 19.5; furnitureRow++; }
        if (festoon) nextSpan += 6; // Retry along the pavement until both supports fit.
        if (flag) nextFlag = MallFlags.Next(nextFlag, edge.LengthM);
        if (drain) nextDrain += 68;
        if (bollard) nextBollard += 14;
      }
    }
    foreach (var edge in edges.Where(e => ParkEdge(e.Id) || e.BaseId is "constitution-hill" or "marble-arch" or "wellington-arch" or "charing-cross")) {
      var outer = edge.BaseId.StartsWith("outer-circle-");
      var green = edge.BaseId == "constitution-hill";
      var civic = edge.BaseId is "marble-arch" or "wellington-arch" or "charing-cross";
      var spacing = civic ? 24 : 14;
      for (var i = 2; i + 2 < edge.Points.Count; i++) {
        var p = edge.Points[i];
        var previous = edge.Points[i - 1];
        var row = (int)(p.RoadOffsetM / spacing);
        if (row == (int)(previous.RoadOffsetM / spacing) || p.RoadOffsetM > edge.LengthM - 12) continue;
        var next = edge.Points[i + 1];
        var de = next.E - previous.E;
        var dn = next.N - previous.N;
        var len = double.Hypot(de, dn);
        if (len < .01) continue;
        de /= len;
        dn /= len;
        foreach (var side in new[] { -1, 1 }) {
          // Green Park's open meadow sits on the north side of the ceremonial route.
          if (green && side > 0) continue;
          var normalE = dn * side;
          var normalN = -de * side;
          var facing = Basis.LookingAt(new Vector3((float)-normalE, 0, (float)normalN), Vector3.Up);
          var offset = edge.WidthM * .5 + (civic ? 2.4 : 4.65);
          var e = p.E + normalE * offset;
          var n = p.N + normalN * offset;
          if (!civic && kit.Detail > 0) {
            for (var patch = 0; patch < 3; patch++) {
              var shift = (patch - 1) * 2.4;
              var spread = .66 * ((row * 5 + patch * 3) % 4);
              var pe = e + de * shift + normalE * spread;
              var pn = n + dn * shift + normalN * spread;
              if (!Legal(pe, pn, .95, avoidTrees: false) || !isLand(pe, pn, [1]) ||
                  buildings.Near(pe, pn, 1.5)) continue;
              var flower = !green && (outer ? row % 5 == 2 : row % 8 == 3);
              var size = .78f + .13f * ((row + patch * 3) % 4);
              var rotation = new Basis(Vector3.Up, .73f * (row + patch)).Scaled(new Vector3(size, size, size));
              var planting = flower ? ((row + patch) % 4 == 0 ? "park-wildflowers" : Groundcover[1 + (row + patch) % 3]) :
                ((row + patch) % 6) switch {
                  0 => "fern-clump", 1 => "ornamental-grass", 2 => "daisy-clump",
                  3 when green => "fern-clump", _ => "park-meadow",
                };
              if (kit.Urban.ContainsKey(planting))
                Add(planting, At(pe, pn, hm.HeightAt(pe, pn) - .025), rotation);
            }
          }
          if (row % (civic ? 2 : 5) != 0 || !Legal(e, n, 1.13) || buildings.Near(e, n, 1.45)) continue;
          if (civic && isLand(e, n, [0, 4])) Add("street-planter", At(e, n, hm.HeightAt(e, n)), facing);
          if (!civic && isLand(e, n, [1]) && row % 2 == 0) {
            if (Legal(e - de * .92, n - dn * .92, .8) && Legal(e + de * .92, n + dn * .92, .8))
              Add("park-bench", At(e, n, hm.HeightAt(e, n)), facing);
          }
        }
      }
    }
    // The Apsley Gate crossing's signals on the island (OSM crossing node and island, fitted to the game's road edges).
    if (kit.Heritage.Contains("apsley-gate"))
      foreach (var (e, n, yaw, signal) in new[] {
        (528338d, 179845d, -0.75f, "compact-road-signal"), (528326d, 179841d, 2.4f, "road-signal")
      })
        if (Legal(e, n, .7, mouth: false)) {
          Add(kit.Urban.ContainsKey(signal) ? signal : "road-signal", At(e, n, hm.HeightAt(e, n)), new Basis(Vector3.Up, yaw));
          var tactileE = e + Math.Sin(yaw) * .85;
          var tactileN = n + Math.Cos(yaw) * .85;
          if (Legal(tactileE, tactileN, .58, mouth: false) && isLand(tactileE, tactileN, [0])) // blister on footway paving only, never the road raster's asphalt
            Add("tactile-patch", At(tactileE, tactileN, hm.HeightAt(tactileE, tactileN) + .015), new Basis(Vector3.Up, yaw));
        }
    // A compact signal faces the park-side cycle approach to the Cumberland Gate crossing.
    if (edges.Any(edge => edge.BaseId == "cumberland-gate") && kit.Urban.ContainsKey("cycle-road-signal"))
      foreach (var (e, n) in new[] { (527854d, 180894.6d), (527851d, 180895.3d), (527849d, 180896.4d) })
        if (Legal(e, n, .34, mouth: false) && !buildings.Near(e, n, .64)) {
          Add("cycle-road-signal", At(e, n, hm.HeightAt(e, n)), new Basis(Vector3.Up, MathF.PI / 2));
          break;
        }
    if (kit.Urban.ContainsKey("mall-garden-wall")) {
      // The two garden boundaries are mapped separately from the pedestrian railings along The Mall.
      (double Height, (double E, double N)[] Points)[] gardenWalls = [
        (2.12, [(529343.80, 179911.78), (529443.01, 179980.22), (529432.01, 179998.77),
                (529420.06, 180018.98), (529412.01, 180032.14)]),
        (2.50, [(529588.89, 180094.49), (529581.49, 180089.62), (529455.66, 180001.57),
                (529427.61, 180043.58), (529405.37, 180080.68)]),
      ];
      foreach (var (height, line) in gardenWalls)
        for (var j = 0; j + 1 < line.Length; j++) {
          var a = line[j];
          var b = line[j + 1];
          var sections = (int)Math.Ceiling(double.Hypot(b.E - a.E, b.N - a.N) / 4);
          for (var i = 0; i < sections; i++) {
            var t = (double)i / sections;
            var u = (double)(i + 1) / sections;
            var e0 = double.Lerp(a.E, b.E, t); var n0 = double.Lerp(a.N, b.N, t);
            var e1 = double.Lerp(a.E, b.E, u); var n1 = double.Lerp(a.N, b.N, u);
            var (e, n) = ((e0 + e1) * .5, (n0 + n1) * .5);
            if (!inside(e, n) || roads.Near(e, n, 2) || paths.Near(e, n, .9)) continue;
            var p = At(e0, n0, hm.HeightAt(e0, n0) - .08);
            var q = At(e1, n1, hm.HeightAt(e1, n1) - .08);
            var axis = (q - p).Normalized();
            Add("mall-garden-wall", (p + q) * .5f,
              new Basis((q - p) * .25f, Vector3.Up * (float)(height / 2.5), axis.Cross(Vector3.Up).Normalized()));
          }
        }
    }
    paving.Emit(steps, kit.StreetPaving);
    if (mouthDrops > 0) GD.Print($"[street] urban dressing: {mouthDrops} placements kept out of crossing mouths");
    foreach (var (key, transforms) in placements) {
      var (name, x, z) = key;
      var mesh = name == "UnionFlag" ? (Mesh)kit.UnionFlag! : kit.Urban[name];
      var centre = new Vector3((x + .5f) * 150, 0, (z + .5f) * 150);
      var shadow = kit.Detail > 0 && name is "flagpole" or "UnionFlag" or "cycle-stands" or "street-planter" or "cafe-table" or "park-bench" or "mall-garden-wall" or "crowd-barrier" or "works-barrier" or "stone-bollard" or "banded-bollard";
      steps.Add(p => SceneryBuilder.Multi(p, $"Urban_{name}_{x}_{z}", mesh, transforms, centre, name is "flagpole" or "UnionFlag" ? 420 : 290, shadow));
    }
  }
}
