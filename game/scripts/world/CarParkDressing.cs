using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>1.4's surface car parks (car_parks.json, worldbuild/car_parks.py), as scenery nobody rides. The asphalt is the terrain's own
/// (WorldLoader.Ground paints the car parks' cells as road); here each chunk adds what stands on it within its bounds: the bays' white
/// side lines (draped 5 cm over the ground, a metre at a time), the islands' 0.12 m kerbs (under the lane rule's 0.15 m floor) with a
/// tree or an 8 m lighting column each, and a parked car in most bays (a hash of the bay's position picks whether, which model and which
/// way round). A bay or island under one of the chunk's buildings (a footprint OSM's car park outline did not cut out) is left empty,
/// and an island tree where the chunk already has a tree within 3 m. A chunk's lines and kerbs are one mesh per car park; its cars a
/// MultiMesh per model, its trees TreeSteps', its columns one MultiMesh. Built on the chunk's worker; no per-frame work.</summary>
internal static class CarParkDressing {
  const float LineLiftM = .05f, KerbM = .12f, IslandInsetM = .1f, LampScale = 1.45f, MarkRangeM = 300, CarRangeM = 300, LampRangeM = 600;
  const double TreeClearM = 3, TreeHeightM = 7;
  const int Occupied = 72; // per cent of bays with a car

  static readonly Color Line = Color.FromHtml("e9e7e1"), Kerb = Color.FromHtml("b9b3a8"), Grass = Color.FromHtml("5d7f32");

  internal static void Chunk(Steps steps, WorldData chunk, Heightmap hm, ChunkInfo c, WorldKit kit) {
    if (kit.CarParks.CarParks.Count == 0 || chunk.Area != WorldLoader.NetworkArea) return;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    Vector3 At(double e, double n, double lift = 0) { var v = WorldFrame.ToLocal(e, n, hm.HeightAt(e, n) + lift, oe, on); return new(v.X, v.Y, v.Z); }
    var footprints = chunk.Buildings.Select(b => b.Footprint).ToArray();
    var cars = new Dictionary<int, List<Transform3D>>();
    var trees = new Dictionary<string, List<Transform3D>>();
    var lamps = new List<Transform3D>();
    var shadow = kit.Detail == 2;
    int parks = 0, bays = 0, parked = 0;
    foreach (var cp in kit.CarParks.Meeting(c.E0, c.N0, c.E1, c.N1)) {
      var mesh = new Acc();
      foreach (var bay in cp.Bays.Where(b => Inside(b[0], b[1]))) {
        if (CarParks.UnderBuilding(bay, footprints)) continue;
        bays++;
        foreach (var (a, b) in CarParks.Lines(bay)) {
          var pieces = Math.Max(1, (int)Math.Round(CarParks.BayD)); // a metre a piece: the line follows the ground
          var side = new Vector3((float)-(b.N - a.N), 0, (float)-(b.E - a.E)).Normalized() * (float)(CarParks.LineW / 2); // across, game frame
          for (var k = 0; k < pieces; k++) {
            double t0 = (double)k / pieces, t1 = (double)(k + 1) / pieces;
            var p0 = At(a.E + (b.E - a.E) * t0, a.N + (b.N - a.N) * t0, LineLiftM);
            var p1 = At(a.E + (b.E - a.E) * t1, a.N + (b.N - a.N) * t1, LineLiftM);
            mesh.Quad(p0 - side, p1 - side, p1 + side, p0 + side, Vector3.Up, Line);
          }
        }
        var seed = TreeSizing.Seed(bay[0], bay[1]);
        if ((uint)seed % 100 >= Occupied) continue;
        var model = (int)((uint)seed / 100 % (uint)kit.ParkedCars.Length);
        var yaw = bay[2] + ((uint)seed / 7 % 5 == 0 ? Math.PI : 0); // most park nose in
        var fwd = new Vector3((float)Math.Cos(yaw), 0, (float)-Math.Sin(yaw));
        var xf = new Transform3D(Basis.FromEuler(new Vector3(0, MathF.Atan2(fwd.X, fwd.Z), 0)).Scaled(Vector3.One * Traffic.ParkedScale), At(bay[0], bay[1]));
        if (!cars.TryGetValue(model, out var l)) cars[model] = l = [];
        l.Add(xf);
        parked++;
      }
      foreach (var (spot, tree) in cp.Trees.Select(t => (t, true)).Concat(cp.Lamps.Select(l => (l, false)))) {
        if (!Inside(spot[0], spot[1]) || CarParks.UnderBuilding(spot, footprints)) continue;
        Island(mesh, spot, At);
        var top = At(spot[0], spot[1]); top.Y = Corners(spot).Max(k => At(k.E, k.N).Y) + KerbM;
        if (!tree) {
          lamps.Add(new Transform3D(Basis.FromEuler(new Vector3(0, (float)spot[2], 0)).Scaled(Vector3.One * LampScale), top));
          continue;
        }
        if (chunk.Trees.Any(t => double.Hypot(t[0] - spot[0], t[1] - spot[1]) < TreeClearM)) continue;
        var seed = TreeSizing.Seed(spot[0], spot[1]);
        var species = (uint)seed % 3 == 0 ? "lime" : "cherry";
        var name = TreeSizing.Model(species, seed);
        if (!kit.Trees.ContainsKey(name)) continue;
        var sc = TreeSizing.Size(TreeHeightM, seed, species);
        if (!trees.TryGetValue(name, out var tl)) trees[name] = tl = [];
        tl.Add(new Transform3D(Basis.FromEuler(new Vector3(0, TreeSizing.YawRad(seed), 0)).Scaled(Vector3.One * sc), top));
      }
      if (mesh.I.Count == 0) continue;
      parks++;
      var centre = mesh.V.Aggregate(Vector3.Zero, (s, v) => s + v) / mesh.V.Count;
      var arrays = mesh.Arrays(centre);
      var meshName = $"CarPark_{c.Id}_{cp.Id}";
      steps.Add(p => WorldLoader.Instance(p, meshName, arrays, centre, SceneryBuilder.KitMat, MarkRangeM, fade: true));
    }
    foreach (var (model, xf) in cars) {
      var centre = xf.Aggregate(Vector3.Zero, (s, t) => s + t.Origin) / xf.Count;
      var buffer = SceneryBuilder.Packed(xf, centre);
      var mesh = kit.ParkedCars[model];
      steps.Add(p => SceneryBuilder.Multi(p, $"CarParkCars_{c.Id}_{model}", mesh, buffer, centre, CarRangeM, shadow));
    }
    foreach (var (model, xf) in trees)
      steps.AddRange(SceneryBuilder.TreeSteps($"CarParkTrees_{c.Id}_{model}", kit.Trees[model], xf, xf.Aggregate(Vector3.Zero, (s, t) => s + t.Origin) / xf.Count, kit.Detail > 0));
    if (lamps.Count > 0) {
      var centre = lamps.Aggregate(Vector3.Zero, (s, t) => s + t.Origin) / lamps.Count;
      steps.Add(p => SceneryBuilder.Multi(p, $"CarParkLamps_{c.Id}", kit.Light, lamps, centre, LampRangeM, shadow));
    }
    if (parks > 0) steps.Add(_ => ChunkStreamer.Log.Post($"[carparks] chunk {c.Id}: {parks} car parks, {bays} bays, {parked} cars, {lamps.Count} columns, {trees.Values.Sum(t => t.Count)} trees"));
  }

  static (double E, double N)[] Corners(double[] spot) => CarParks.Corners(spot, CarParks.BayW - 2 * IslandInsetM, CarParks.BayD - 2 * IslandInsetM);

  /// <summary>A kerbed island on a bay's footprint (inset IslandInsetM): kerb faces from under the ground to KerbM over its highest
  /// corner, a grass top.</summary>
  static void Island(Acc mesh, double[] spot, Func<double, double, double, Vector3> at) {
    var k = Corners(spot).Select(q => at(q.E, q.N, 0)).ToArray();
    float top = k.Max(v => v.Y) + KerbM, foot = k.Min(v => v.Y) - .1f;
    var up = k.Select(v => v with { Y = top }).ToArray(); var down = k.Select(v => v with { Y = foot }).ToArray();
    var centre = up.Aggregate(Vector3.Zero, (s, v) => s + v) / 4;
    mesh.Quad(up[0], up[1], up[2], up[3], Vector3.Up, Grass);
    for (var i = 0; i < 4; i++) {
      var j = (i + 1) % 4;
      var outward = (up[i] + up[j]) / 2 - centre; outward.Y = 0;
      mesh.Quad(up[i], up[j], down[j], down[i], outward, Kerb);
    }
  }

  /// <summary>Flat quads gathered into one surface (vertex colour, sRGB: SceneryBuilder.KitMat).</summary>
  sealed class Acc {
    public readonly List<Vector3> V = [], N = []; public readonly List<Color> C = []; public readonly List<int> I = [];
    public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 want, Color col) {
      var n = (b - a).Cross(d - a);
      if (n.LengthSquared() < 1e-12f) n = (c - b).Cross(a - b);
      n = n.Normalized(); if (n.Dot(want) < 0) n = -n;
      var k = V.Count;
      V.AddRange([a, b, c, d]); N.AddRange([n, n, n, n]); C.AddRange([col, col, col, col]);
      var flip = (c - a).Cross(b - a).Dot(n) < 0; // Godot's front face is clockwise
      I.AddRange(flip ? [k, k + 2, k + 1, k, k + 3, k + 2] : [k, k + 1, k + 2, k, k + 2, k + 3]);
    }
    public Godot.Collections.Array Arrays(Vector3 centre) {
      var a = new Godot.Collections.Array();
      a.Resize((int)Mesh.ArrayType.Max);
      a[(int)Mesh.ArrayType.Vertex] = V.Select(p => p - centre).ToArray();
      a[(int)Mesh.ArrayType.Normal] = N.ToArray();
      a[(int)Mesh.ArrayType.Color] = C.ToArray();
      a[(int)Mesh.ArrayType.Index] = I.ToArray();
      return a;
    }
  }
}
