using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Reusable street meshes and fitted details on the four London approaches.</summary>
internal static class UrbanDressing {
  internal const string Dir = "res://assets/models/urban/";
  internal static readonly string[] Shrubs = [
    "laurel-shrub", "hawthorn-shrub", "rose-shrub", "lavender-shrub", "yew-shrub", "hydrangea-shrub"
  ];
  static readonly string[] Groundcover = [
    "fern-clump", "bluebell-clump", "daisy-clump", "poppy-clump", "ornamental-grass"
  ];
  internal static readonly string[] Names = [
    .. Shrubs, .. Groundcover, "park-lantern", "ceremonial-lantern", "modern-lamp", "flagpole",
    "iron-rail", "rail-end", "rail-corner", "iron-gate", "black-bollard", "keep-left-bollard", "park-bench", "park-bin", "street-bin",
    "road-signal", "pedestrian-signal", "signal-button", "signal-cabinet", "k6-kiosk", "hydrant-cover", "hydrant-marker",
    "kerb-straight", "kerb-return", "kerb-dropped", "paving-slab", "drain-grate", "tactile-patch", "utility-cover",
    "cycle-stands", "street-planter", "cafe-table", "flag-span", "park-meadow", "park-wildflowers", "mall-garden-wall",
    "swan-neck-lamp", "crown-lantern", "compact-road-signal", "cycle-road-signal", "stone-bollard", "banded-bollard",
    "round-manhole", "split-manhole", "hoop-fence", "finial-fence", "crowd-barrier", "works-barrier"
  ];

  internal static Dictionary<string, ArrayMesh> Load(bool all = false) {
    var meshes = new Dictionary<string, ArrayMesh>();
    if (OS.GetCmdlineUserArgs().Contains("--nearby-off")) return meshes;
    foreach (var name in Names) {
      if (!all && name is "rail-end" or "rail-corner" or "iron-gate" or "keep-left-bollard" or "signal-button"
          or "pedestrian-signal" or "signal-cabinet" or "k6-kiosk" or "kerb-return" or "paving-slab" or "utility-cover") continue;
      if (ResourceLoader.Exists(Dir + name + ".glb"))
        meshes[name] = AssetLibrary.Load(name, centreXZ: false, urban: true);
    }
    return meshes;
  }

  internal static QuadMesh FlagCloth() {
    using var material = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/union_flag.gdshader") };
    return new QuadMesh { Size = new Vector2(1.48f, 2.96f), SubdivideWidth = 4, SubdivideDepth = 11, Material = material };
  }

  internal static (Vector3 From, Vector3 At) KitView(Node3D root, int row) {
    string[][] groups = [
      ["k6-kiosk", "road-signal", "pedestrian-signal", "signal-button", "signal-cabinet", "street-bin", "hydrant-marker", "hydrant-cover"],
      ["park-lantern", "ceremonial-lantern", "modern-lamp", "flagpole"],
      ["iron-rail", "rail-end", "rail-corner", "iron-gate", "black-bollard", "keep-left-bollard", "park-bench", "park-bin"],
      ["kerb-straight", "kerb-return", "kerb-dropped", "paving-slab", "drain-grate", "tactile-patch", "utility-cover"],
      [.. TreeSizing.Models.Take(3)],
      ["swan-neck-lamp", "crown-lantern", "compact-road-signal", "cycle-road-signal"],
      ["stone-bollard", "banded-bollard", "round-manhole", "split-manhole", "hoop-fence", "finial-fence", "crowd-barrier", "works-barrier"],
      [.. TreeSizing.Models.Skip(3).Take(3)],
      [.. Shrubs, .. Groundcover],
      [.. TreeSizing.Models.Take(6).Select(m => m + "-lod1")],
      .. TreeSizing.Models.Skip(6).Chunk(3), // rows 10-14: the other species, three variants each
      Planting.Names // row 15: the understorey
    ];
    var assets = Load(all: true);
    row = Math.Clamp(row, 0, groups.Length - 1);
    var trees = row is 4 or 7 or 9 or (>= 10 and <= 14);
    if (row == 15) foreach (var n in Planting.Names) assets[n] = AssetLibrary.Load(n, centreXZ: false, urban: true);
    if (trees) // the unit-height trees, at a mature 16 m
      foreach (var tree in groups[row]) assets[tree] = AssetLibrary.Load(tree, height: 16, centreXZ: false, urban: true);
    var spacing = trees ? 15f : row switch { 1 or 5 => 4f, 3 => 1.65f, 8 => 2.15f, 15 => 2.6f, _ => 2.45f };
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
      15 => (new Vector3(1, 4.6f, -12.5f), new Vector3(0, .3f, 0)),
      9 => (new Vector3(2, 8, -110), new Vector3(0, 6, 0)), // the far LOD, from its distance
      1 or 5 => (new Vector3(2, 5, -12), new Vector3(0, 3.05f, 0)),
      8 => (new Vector3(1, 4.2f, -13), new Vector3(0, .4f, 0)),
      3 => (new Vector3(1, 5, -7.5f), new Vector3(0, 0, 0)),
      _ => (new Vector3(1, 3.5f, -11.5f), new Vector3(0, 1, 0))
    };
  }

  internal static bool Lane(string id) => id is "the-mall" or "constitution-hill" or "marble-arch" or "wellington-arch" or "charing-cross" or "oxford-street" or "baker-street" or "orchard-street";

  internal static bool ParkEdge(string id) =>
    id is "outer-circle-1" or "outer-circle-2" or "cumberland-gate" or "north-carriage-drive"
      or "west-carriage-drive" or "south-carriage-drive-1" or "south-carriage-drive-2" or "serpentine-road" or "the-broadwalk";

  // Keep the carriage passages and stone bases free of generated lamps, railings and young trees.
  internal static bool InMonument(WorldKit kit, double e, double n) =>
    kit.Heritage.Contains("admiralty-arch") && e is >= 529930 and <= 530022 && n is >= 180265 and <= 180346
    || kit.Heritage.Contains("apsley-gate") && e is >= 528308 and <= 528370 && n >= 179861 + (e - 528310) * .364 && n <= 179870 + (e - 528310) * .364
    || kit.Heritage.Contains("marble-arch") && e is >= 527841 and <= 527866 && n is >= 180959 and <= 180978
    || kit.Heritage.Contains("wellington-arch") && e is >= 528435 and <= 528455 && n is >= 179786 and <= 179812
    || kit.Heritage.Contains("apsley-house") && Math.Abs(e - 528381) < 20 && Math.Abs(n - 179900) < 20
    || kit.Heritage.Contains("serpentine-south") && Math.Abs(e - 526761) < 16 && Math.Abs(n - 179994) < 17
    || kit.Heritage.Contains("serpentine-north") && e is > 526976 and < 527026 && n is > 180251 and < 180289
    || kit.Heritage.Contains("nelson-column") && double.Hypot(e - 530018.74, n - 180419.57) < 10
    || kit.Heritage.Contains("duke-of-york-column") && double.Hypot(e - 529758.75, n - 180251.88) < 4
    || kit.Heritage.Contains("mall-artillery-memorial") && double.Hypot(e - 529809.61, n - 180158.84) < 6.5
    || kit.Heritage.Contains("trafalgar-square") && e is > 529938 and < 530065 && n is > 180471 and < 180546
    || kit.Heritage.Contains("horse-guards") && e is > 530076 and < 530103 && n is > 180047 and < 180134
    || kit.Heritage.Contains("st-martin-in-the-fields") && e is > 530079 and < 530127 && n is > 180529 and < 180554
    || kit.Heritage.Contains("london-central-mosque") && double.Hypot(e - 527382, n - 182715.23) < 18;

  internal static void Chunk(Steps steps, WorldData world, Heightmap hm, IEnumerable<GraphEdge> edges,
      WorldKit kit, Func<double, double, bool> inside, LineIndex roads, LineIndex paths, Func<double, double, byte[], bool> isLand) {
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
    bool Legal(double e, double n, double radius, bool avoidTrees = true) => inside(e, n)
      && !InMonument(kit, e, n) && !roads.Near(e, n, radius)
      && !paths.Near(e, n, radius + .45) && (!avoidTrees || !trees.Near(e, n, radius))
      && isLand(e, n, [0, 1, 3, 4]);
    void Add(string name, Vector3 pos, Basis basis) {
      if (name != "UnionFlag" && !kit.Urban.ContainsKey(name)) return;
      var key = (name, (int)MathF.Floor(pos.X / 150), (int)MathF.Floor(pos.Z / 150));
      if (!placements.TryGetValue(key, out var group)) placements[key] = group = [];
      group.Add(new Transform3D(basis, pos));
    }
    foreach (var edge in edges.Where(e => Lane(e.Id))) {
      var mall = edge.Id == "the-mall";
      var street = LondonFrontages.IsRoad(edge.Id);
      var oxford = edge.Id == "oxford-street";
      var pavementWidth = oxford ? 5.55f : 4.65f;
      double Half(double d) => (mall && kit.WideMall ? NearbySite.MallWidth(edge.WidthM, d) : edge.WidthM) / 2;
      (double E, double N) KerbPoint(int index, int side, double extra = 0) {
        var here = edge.Points[index];
        var before = edge.Points[Math.Max(0, index - 1)];
        var after = edge.Points[Math.Min(edge.Points.Count - 1, index + 1)];
        var (e, n) = (after.E - before.E, after.N - before.N);
        var offset = side * (Half(here.RoadOffsetM) + .18 + extra) / Math.Max(.001, double.Hypot(e, n));
        return (here.E + n * offset, here.N - e * offset);
      }
      double nextFlag = 72, nextDrain = 25, nextBollard = 27, nextFurniture = 18, nextSpan = 64;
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
        var edgeDressed = NearbySite.DressEdge(edge.Id, mid, edge.LengthM) && !NearbySite.PalaceRoadEdge(edge.Id, mid, kit.Palace);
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
          if (edgeDressed && !PalaceOwns(ke, kn) && Legal(ke, kn, .125, avoidTrees: false)) {
            if (!roads.Near(ae, an, .10) && !roads.Near(be, bn, .10)
                && !paths.Near(ae, an, .55) && !paths.Near(be, bn, .55)) {
              // Tie the top to the road edge and sink enough skirt to meet the terrain.
              double start = Math.Min(a.H + WorldLoader.RideableLift + .02, hm.HeightAt(ae, an));
              double end = Math.Min(b.H + WorldLoader.RideableLift + .02, hm.HeightAt(be, bn));
              if (a.H - start < .27 && b.H - end < .27) {
                var span = new Vector3((float)(be - ae), (float)(end - start), (float)(an - bn));
                var dropAtEnd = paths.Near(be, bn, 1.65) && !paths.Near(ae, an, 1.65);
                var dropAtStart = paths.Near(ae, an, 1.65) && !paths.Near(be, bn, 1.65);
                var lowered = (dropAtEnd || dropAtStart) && kit.Urban.ContainsKey("kerb-dropped");
                var axis = span.Normalized() * (lowered ? (dropAtEnd ? 1 : -1) : side);
                var lateral = axis.Cross(Vector3.Up).Normalized();
                var kerb = new Basis(axis * span.Length(), Vector3.Up, lateral);
                Add(lowered ? "kerb-dropped" : "kerb-straight", At(ke, kn, (start + end) / 2), kerb);
              }
            }
          }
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
                  && !buildings.Near(pe + de * 1.13, pn + dn * 1.13, .52))
                Add(model, At(pe, pn, hm.HeightAt(pe, pn) + .042), face);
            }
          }
          if (flag && kit.Urban.ContainsKey("flagpole")) {
            // Separate ceremonial poles sit behind the pavement edge. Their arms point toward the road.
            var (e, n) = EN((nextFlag - a.RoadOffsetM) / segment, Half(nextFlag) + 4.2);
            if (Legal(e, n, .48)) {
              var pole = face.Rotated(Vector3.Up, MathF.PI / 2);
              var pos = At(e, n, hm.HeightAt(e, n));
              Add("flagpole", pos, pole);
              if (kit.Detail > 0) Add("UnionFlag", pos + pole * new Vector3(.86f, 7.24f, 0), pole);
            }
          }
          if (edgeDressed && drain) {
            var (e, n) = EN((nextDrain - a.RoadOffsetM) / segment, Half(nextDrain) + .55);
            if (!PalaceOwns(e, n) && Legal(e, n, .36)) Add("drain-grate", At(e, n, hm.HeightAt(e, n) + .022), face);
          }
          if (edgeDressed && bollard && edge.Id is "marble-arch" or "wellington-arch" or "charing-cross") {
            var (e, n) = EN((nextBollard - a.RoadOffsetM) / segment, Half(nextBollard) + 1.15);
            if (Legal(e, n, .75)) Add(edge.Id == "charing-cross" ? "stone-bollard" : "banded-bollard", At(e, n, hm.HeightAt(e, n)), face);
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
            && !trees.Near(x, y, .5) && !buildings.Near(x, y, .52) && isLand(x, y, [0, 4]);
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
          }
        }
        if (furnish) { nextFurniture += 19.5; furnitureRow++; }
        if (festoon) nextSpan += 92;
        if (flag) nextFlag += 43;
        if (drain) nextDrain += 68;
        if (bollard) nextBollard += 14;
      }
    }
    foreach (var edge in edges.Where(e => ParkEdge(e.Id) || e.Id is "constitution-hill" or "marble-arch" or "wellington-arch" or "charing-cross")) {
      var outer = edge.Id.StartsWith("outer-circle-");
      var green = edge.Id == "constitution-hill";
      var civic = edge.Id is "marble-arch" or "wellington-arch" or "charing-cross";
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
    // Fit the crossing furniture to the game's road edges after locating the island in Street View.
    if (kit.Heritage.Contains("apsley-gate"))
      foreach (var (e, n, yaw, signal) in new[] {
        (528338d, 179845d, -0.75f, "compact-road-signal"), (528326d, 179841d, 2.4f, "road-signal")
      })
        if (Legal(e, n, .7)) {
          Add(kit.Urban.ContainsKey(signal) ? signal : "road-signal", At(e, n, hm.HeightAt(e, n)), new Basis(Vector3.Up, yaw));
          var tactileE = e + Math.Sin(yaw) * .85;
          var tactileN = n + Math.Cos(yaw) * .85;
          if (Legal(tactileE, tactileN, .58))
            Add("tactile-patch", At(tactileE, tactileN, hm.HeightAt(tactileE, tactileN) + .015), new Basis(Vector3.Up, yaw));
        }
    // A compact signal faces the park-side cycle approach to the Cumberland Gate crossing.
    if (edges.Any(edge => edge.Id == "cumberland-gate") && kit.Urban.ContainsKey("cycle-road-signal"))
      foreach (var (e, n) in new[] { (527854d, 180894.6d), (527851d, 180895.3d), (527849d, 180896.4d) })
        if (Legal(e, n, .34) && !buildings.Near(e, n, .64)) {
          Add("cycle-road-signal", At(e, n, hm.HeightAt(e, n)), new Basis(Vector3.Up, MathF.PI / 2));
          break;
        }
    if (kit.Heritage.Contains("trafalgar-square"))
      foreach (var (e, n) in new[] { (529961d, 180483d), (529975d, 180486d), (530009d, 180496d), (530029d, 180502d) })
        if (Legal(e, n, .7))
          Add("ceremonial-lantern", At(e, n, hm.HeightAt(e, n)), Basis.Identity);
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
    foreach (var (key, transforms) in placements) {
      var (name, x, z) = key;
      var mesh = name == "UnionFlag" ? (Mesh)kit.UnionFlag! : kit.Urban[name];
      var centre = new Vector3((x + .5f) * 150, 0, (z + .5f) * 150);
      var shadow = kit.Detail > 0 && name is "flagpole" or "UnionFlag" or "cycle-stands" or "street-planter" or "cafe-table" or "park-bench" or "mall-garden-wall" or "crowd-barrier" or "works-barrier" or "stone-bollard" or "banded-bollard";
      steps.Add(p => SceneryBuilder.Multi(p, $"Urban_{name}_{x}_{z}", mesh, transforms, centre, name is "flagpole" or "UnionFlag" ? 420 : 290, shadow));
    }
  }
}
