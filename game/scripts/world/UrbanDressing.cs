using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Reusable street meshes and fitted details on the four London approaches.</summary>
internal static class UrbanDressing {
  internal const string Dir = "res://assets/models/urban/";
  internal static readonly string[] Names = [
    "plane-tree-1", "plane-tree-2", "plane-tree-3", "park-lantern", "ceremonial-lantern", "modern-lamp", "flagpole",
    "iron-rail", "rail-end", "rail-corner", "iron-gate", "black-bollard", "keep-left-bollard", "park-bench", "park-bin", "street-bin",
    "road-signal", "pedestrian-signal", "signal-button", "signal-cabinet", "k6-kiosk", "hydrant-cover", "hydrant-marker",
    "kerb-straight", "kerb-return", "kerb-dropped", "paving-slab", "drain-grate", "tactile-patch", "utility-cover"
  ];

  internal static Dictionary<string, ArrayMesh> Load(bool all = false) {
    var meshes = new Dictionary<string, ArrayMesh>();
    if (OS.GetCmdlineUserArgs().Contains("--nearby-off")) return meshes;
    foreach (var name in Names) {
      if (!all && name is "rail-end" or "rail-corner" or "iron-gate" or "keep-left-bollard" or "signal-button"
          or "pedestrian-signal" or "signal-cabinet" or "k6-kiosk" or "kerb-return" or "paving-slab" or "utility-cover") continue;
      if (ResourceLoader.Exists(Dir + name + ".glb"))
        meshes[name] = AssetLibrary.Load(name, height: name.StartsWith("plane-tree-") && !all ? 1f : 0f, centreXZ: false, urban: true);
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
      ["plane-tree-1", "plane-tree-2", "plane-tree-3"]
    ];
    var assets = Load(all: true);
    row = Math.Clamp(row, 0, groups.Length - 1);
    var spacing = row switch { 4 => 15f, 1 => 4f, 3 => 1.65f, _ => 2.45f };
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
      4 => (new Vector3(4, 8, -31), new Vector3(0, 6, 0)),
      1 => (new Vector3(2, 5, -12), new Vector3(0, 4.1f, 0)),
      3 => (new Vector3(1, 5, -7.5f), new Vector3(0, 0, 0)),
      _ => (new Vector3(1, 3.5f, -11.5f), new Vector3(0, 1, 0))
    };
  }

  internal static bool Lane(string id) => id is "the-mall" or "constitution-hill" or "marble-arch" or "wellington-arch" or "charing-cross" or "oxford-street" or "baker-street" or "orchard-street";

  // Keep the carriage passages and stone bases free of generated lamps, railings and young trees.
  internal static bool InMonument(WorldKit kit, double e, double n) =>
    kit.Heritage.Contains("admiralty-arch") && e is >= 529930 and <= 530022 && n is >= 180265 and <= 180346
    || kit.Heritage.Contains("apsley-gate") && e is >= 528308 and <= 528370 && n >= 179861 + (e - 528310) * .364 && n <= 179870 + (e - 528310) * .364
    || kit.Heritage.Contains("marble-arch") && e is >= 527841 and <= 527866 && n is >= 180959 and <= 180978
    || kit.Heritage.Contains("wellington-arch") && e is >= 528435 and <= 528455 && n is >= 179786 and <= 179812;

  internal static void Chunk(Steps steps, WorldData world, Heightmap hm, IEnumerable<GraphEdge> edges,
      WorldKit kit, Func<double, double, bool> inside, LineIndex roads, LineIndex paths, Func<double, double, byte[], bool> isLand) {
    if (world.Area != "london_p1" || kit.Urban.Count == 0) return;
    var origin = world.Origin;
    var placements = new Dictionary<(string Name, int X, int Z), List<Transform3D>>();
    var trees = new LineIndex();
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
      double Half(double d) => (mall && kit.WideMall ? NearbySite.MallWidth(edge.WidthM, d) : edge.WidthM) / 2;
      (double E, double N) KerbPoint(int index, int side) {
        var here = edge.Points[index];
        var before = edge.Points[Math.Max(0, index - 1)];
        var after = edge.Points[Math.Min(edge.Points.Count - 1, index + 1)];
        var (e, n) = (after.E - before.E, after.N - before.N);
        var offset = side * (Half(here.RoadOffsetM) + .18) / Math.Max(.001, double.Hypot(e, n));
        return (here.E + n * offset, here.N - e * offset);
      }
      double nextFlag = 72, nextDrain = 25, nextBollard = 27;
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
            if (Legal(e, n, .75)) Add("black-bollard", At(e, n, hm.HeightAt(e, n)), face);
          }
        }
        if (flag) nextFlag += 43;
        if (drain) nextDrain += 68;
        if (bollard) nextBollard += 14;
      }
    }
    // Fit the crossing furniture to the game's road edges after locating the island in Street View.
    if (kit.Heritage.Contains("apsley-gate"))
      foreach (var (e, n, yaw) in new[] { (528338d, 179845d, -0.75f), (528326d, 179841d, 2.4f) })
        if (Legal(e, n, .7)) {
          Add("road-signal", At(e, n, hm.HeightAt(e, n)), new Basis(Vector3.Up, yaw));
          var tactileE = e + Math.Sin(yaw) * .85;
          var tactileN = n + Math.Cos(yaw) * .85;
          if (Legal(tactileE, tactileN, .58))
            Add("tactile-patch", At(tactileE, tactileN, hm.HeightAt(tactileE, tactileN) + .015), new Basis(Vector3.Up, yaw));
        }
    foreach (var (key, transforms) in placements) {
      var (name, x, z) = key;
      var mesh = name == "UnionFlag" ? (Mesh)kit.UnionFlag! : kit.Urban[name];
      var centre = new Vector3((x + .5f) * 150, 0, (z + .5f) * 150);
      var shadow = kit.Detail == 2 && name is "flagpole" or "UnionFlag";
      steps.Add(p => SceneryBuilder.Multi(p, $"Urban_{name}_{x}_{z}", mesh, transforms, centre, name is "flagpole" or "UnionFlag" ? 420 : 290, shadow));
    }
  }
}
