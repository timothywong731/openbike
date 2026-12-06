using System.Diagnostics;
using System.Text.Json;
using Godot;
using OpenBike.Core.World;
using OpenBike.World;
using NVector3 = System.Numerics.Vector3;

namespace OpenBike;

/// <summary>Dev --lane-check &lt;report.json&gt; (Main), the release gate for the owner's lane rule: from 0.4 m right of each route's centreline
/// to 1.9 m left of it, 0.15-2.3 m above the road, no static scenery (LaneCorridor). It builds the London network as a ride does (every
/// chunk along every route, the hand-placed scenes, landmarks and each route's start gantry), then the single loop (Regent's Park; with
/// --legacy-world that alone), walks each route in 1 m boxes and tests every MeshInstance3D and MultiMesh instance against them: bounds
/// first, then triangles. The ground is not scenery (terrain, road ribbons, water, the far ground), nor are the things that move
/// (LaneCorridor.IsDynamic). Writes {violations: [{route, metres, node, mesh, e, n, h}], tilted: [{area, node, mesh, e, n, upY}]} (route:
/// area/id; h: how high above the road the intrusion starts) and quits with 1 when there are violations, 2 when the check itself failed.
/// Tilted, a warning only: every placed prop (bench, bin, lamp, bollard, sign) whose up axis leans (up . Y &lt; 0.99), on or off a route.</summary>
public partial class LaneCheck : Node3D {
  const float CellM = 8;

  public sealed record Violation(string route, double metres, string node, string mesh, double e, double n, double h);
  public sealed record Tilt(string area, string node, string mesh, double e, double n, double upY);

  public static async Task Run(Node host, string reportPath) {
    var sw = Stopwatch.StartNew(); var code = 2;
    try {
      var check = new LaneCheck { Name = "LaneCheck" }; host.AddChild(check);
      var found = new List<Violation>(); var tilted = new List<Tilt>();
      var rw = App.I.World;
      if (rw.Chunks is { } ix) { // the London network, every chunk the routes run through
        var root = new Node3D { Name = "World" }; check.AddChild(root);
        var kit = new WorldKit(rw.Area);
        var streamer = new ChunkStreamer(ix, rw.Routes[0].Graph, kit); root.AddChild(streamer);
        foreach (var t in rw.Routes)
          for (double d = 0; d < t.LengthM; d += 500) { var s = t.Sample(d); streamer.LoadAround(s.E, s.N); }
        if (ResourceLoader.Exists("res://world/regents_park/Dressing.tscn")) root.AddChild(GD.Load<PackedScene>("res://world/regents_park/Dressing.tscn").Instantiate());
        foreach (var t in rw.Routes)
          if (GantryPlacement.For(t) is { } arch) { var g = Gantry.Build(arch, rw.World); g.Name = "Gantry_" + t.RouteId; root.AddChild(g); }
        await check.Frames(2);
        GD.Print($"[lane-check] {rw.Area}: {streamer.Loads} chunks built, {sw.Elapsed.TotalSeconds:0.0} s");
        found.AddRange(Check(root, rw.Area, rw.Routes, rw.World.Origin, tilted));
        root.QueueFree(); await check.Frames(2);
      }
      { // the single loop: the --legacy-world ride, and the shot views'
        var root = new Node3D { Name = "Legacy" }; check.AddChild(root);
        var (world, _, _) = WorldLoader.Load(root, WorldLoader.LegacyArea, banners: true);
        if (Gantry.Build(WorldLoader.ReadLife(WorldLoader.LegacyArea), world) is { } g) root.AddChild(g);
        await check.Frames(2);
        found.AddRange(Check(root, WorldLoader.LegacyArea, [WorldLoader.RideRoute(world)], world.Origin, tilted));
        root.QueueFree();
      }
      var path = System.IO.Path.GetFullPath(reportPath);
      System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path)!);
      System.IO.File.WriteAllText(path, JsonSerializer.Serialize(new { violations = found, tilted }, new JsonSerializerOptions { WriteIndented = true }));
      foreach (var t in tilted) GD.PushWarning($"[lane-check] tilted prop {t.area}/{t.node} ({t.mesh}): up.Y {t.upY}");
      GD.Print($"[lane-check] {found.Count} violation{(found.Count == 1 ? "" : "s")}, {tilted.Count} tilted prop{(tilted.Count == 1 ? "" : "s")} in {sw.Elapsed.TotalSeconds:0.0} s -> {path}");
      code = found.Count > 0 ? 1 : 0;
    } catch (Exception e) { GD.PushError($"[lane-check] failed: {e}"); }
    host.GetTree().Quit(code);
  }

  async Task Frames(int n) { for (var i = 0; i < n; i++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); }

  /// <summary>The ground the routes ride on, not scenery standing on it: terrain tiles, road ribbons (the network's, side streets, the
  /// Admiralty approach), water and the far ground.</summary>
  static bool Ground(string name) => name.StartsWith("Road_") || name.StartsWith("Side_") || name.StartsWith("Water") || name is "FarGround" or "Beyond" or "AdmiraltySouthApproach"
    || name.Length > 4 && name[0] == 'T' && char.IsAsciiDigit(name[1]) && name[^3..] is "_L0" or "_L1";

  sealed record Item(string Node, Transform3D Xf, Mesh Mesh);

  /// <summary>Mesh names of the street props that must stand upright: benches, bins, lamps, bollards, signs (and their cabinets).</summary>
  static bool Prop(string mesh) => mesh is "bench" or "bin" or "streetlight" || mesh.Contains("bench") || mesh.Contains("-bin") || mesh.Contains("lamp")
    || mesh.Contains("lantern") || mesh.Contains("bollard") || mesh.Contains("signal") || mesh.Contains("sign-") || mesh.Contains("kiosk");

  static string MeshName(Mesh m) => m.ResourceName is { Length: > 0 } rn ? rn : m.ResourcePath is { Length: > 0 } rp ? rp : m.GetType().Name;

  /// <summary>Every route's corridor against every static mesh under <paramref name="root"/>: the first box each item reaches into, per route.
  /// Props that lean go to <paramref name="tilted"/>.</summary>
  static List<Violation> Check(Node root, string area, IReadOnlyList<RouteTrack> routes, Origin o, List<Tilt> tilted) {
    var sw = Stopwatch.StartNew();
    // Boxes: 1 m steps along each route's centreline, floored on the road surface (the ribbon's height, RideableLift over the track).
    var boxes = new List<(int Route, OrientedBox Box)>();
    foreach (var (t, r) in routes.Select((t, r) => (t, r))) {
      var line = new List<(double x, double z)>(); var cum = new List<double>(); var hs = new List<double>();
      for (double d = 0; ; d = Math.Min(d + 1, t.LengthM)) {
        var s = t.Sample(d); var p = WorldFrame.ToLocal(s.E, s.N, 0, o.E, o.N);
        cum.Add(line.Count == 0 ? 0 : cum[^1] + double.Hypot(p.X - line[^1].x, p.Z - line[^1].z));
        line.Add((p.X, p.Z)); hs.Add(s.H + WorldLoader.RideableLift);
        if (d >= t.LengthM) break;
      }
      double H(double at) { // the road's height at arc length at along the line, as Boxes measures it
        var k = cum.BinarySearch(at); var i = Math.Clamp(k < 0 ? ~k - 1 : k, 0, cum.Count - 2);
        return double.Lerp(hs[i], hs[i + 1], Math.Clamp((at - cum[i]) / Math.Max(cum[i + 1] - cum[i], 1e-9), 0, 1));
      }
      foreach (var b in LaneCorridor.Boxes(line)) boxes.Add((r, b with { Y = H(b.AtM), Grade = H(b.AtM + 0.5) - H(b.AtM - 0.5) }));
    }
    // A grid over the boxes' footprints, and each box's bounds (x, y, z).
    var grid = new Dictionary<(int, int), List<int>>();
    var bounds = new (Vector3 Lo, Vector3 Hi)[boxes.Count];
    for (var i = 0; i < boxes.Count; i++) {
      var b = boxes[i].Box; Vector3 lo = new(float.MaxValue, 0, float.MaxValue), hi = -lo;
      foreach (var (u, v) in new[] { (-1, b.FromRightM), (1, b.FromRightM), (-1, b.ToLeftM), (1, b.ToLeftM) }) {
        var x = (float)(b.X + u * b.HalfLengthM * b.DirX + v * b.DirZ); var z = (float)(b.Z + u * b.HalfLengthM * b.DirZ - v * b.DirX);
        lo = new(Math.Min(lo.X, x), 0, Math.Min(lo.Z, z)); hi = new(Math.Max(hi.X, x), 0, Math.Max(hi.Z, z));
      }
      var dy = (float)(Math.Abs(b.Grade) * b.HalfLengthM);
      bounds[i] = (lo with { Y = (float)(b.Y + LaneCorridor.MinH) - dy }, hi with { Y = (float)(b.Y + LaneCorridor.MaxH) + dy });
      for (var cx = Cell(lo.X); cx <= Cell(hi.X); cx++)
        for (var cz = Cell(lo.Z); cz <= Cell(hi.Z); cz++) { if (!grid.TryGetValue((cx, cz), out var l)) grid[(cx, cz)] = l = []; l.Add(i); }
    }
    // Items: every static mesh and MultiMesh instance.
    var items = new List<Item>();
    void Walk(Node n) {
      var path = n.GetPath().ToString();
      if (LaneCorridor.IsDynamic(path)) return;
      if (n is MeshInstance3D { Mesh: { } m } mi && !Ground(mi.Name)) items.Add(new(path, mi.GlobalTransform, m));
      if (n is MultiMeshInstance3D { Multimesh: { Mesh: { } mm } multi } mmi) {
        var count = multi.VisibleInstanceCount < 0 ? multi.InstanceCount : multi.VisibleInstanceCount;
        for (var k = 0; k < count; k++) items.Add(new($"{path}#{k}", mmi.GlobalTransform * multi.GetInstanceTransform(k), mm));
      }
      foreach (var c in n.GetChildren()) Walk(c);
    }
    Walk(root);
    foreach (var item in items) {
      var upY = item.Xf.Basis.Y.Normalized().Dot(Vector3.Up);
      if (upY < 0.99f && MeshName(item.Mesh) is var name && Prop(name))
        tilted.Add(new(area, item.Node.Replace(root.GetPath() + "/", ""), name, Math.Round(item.Xf.Origin.X + o.E, 2), Math.Round(o.N - item.Xf.Origin.Z, 2), Math.Round(upY, 3)));
    }
    var faces = new Dictionary<Mesh, Vector3[]>(); var aabbs = new Dictionary<Mesh, Aabb>();
    var hits = new Dictionary<(int Route, int Item), (OrientedBox Box, double H)>();
    var lastTri = new long[boxes.Count]; Array.Fill(lastTri, -1);
    long tri = 0, tested = 0, near = 0;
    var t3 = new NVector3[3];
    for (var it = 0; it < items.Count; it++) {
      var item = items[it];
      if (!aabbs.TryGetValue(item.Mesh, out var local)) aabbs[item.Mesh] = local = item.Mesh.GetAabb();
      var wb = item.Xf * local;
      if (!Overlaps(wb.Position, wb.End, grid, bounds)) continue; // nowhere near a route: its triangles are never read
      near++;
      if (!faces.TryGetValue(item.Mesh, out var f)) faces[item.Mesh] = f = item.Mesh.GetFaces();
      for (var k = 0; k + 2 < f.Length; k += 3, tri++) {
        Vector3 a = item.Xf * f[k], b = item.Xf * f[k + 1], c = item.Xf * f[k + 2];
        Vector3 lo = a.Min(b).Min(c), hi = a.Max(b).Max(c);
        for (var cx = Cell(lo.X); cx <= Cell(hi.X); cx++)
          for (var cz = Cell(lo.Z); cz <= Cell(hi.Z); cz++) {
            if (!grid.TryGetValue((cx, cz), out var cell)) continue;
            foreach (var bi in cell) {
              if (lastTri[bi] == tri) continue; // already tested from another cell
              lastTri[bi] = tri;
              var (route, box) = boxes[bi]; var (blo, bhi) = bounds[bi];
              if (hi.X < blo.X || lo.X > bhi.X || hi.Y < blo.Y || lo.Y > bhi.Y || hi.Z < blo.Z || lo.Z > bhi.Z) continue;
              if (hits.TryGetValue((route, it), out var prev) && prev.Box.AtM <= box.AtM) continue;
              tested++;
              (t3[0], t3[1], t3[2]) = (new(a.X, a.Y, a.Z), new(b.X, b.Y, b.Z), new(c.X, c.Y, c.Z));
              if (!LaneCorridor.Hits(box, t3)) continue;
              var low = Math.Min(box.Local(t3[0]).Z, Math.Min(box.Local(t3[1]).Z, box.Local(t3[2]).Z));
              hits[(route, it)] = (box, Math.Max(LaneCorridor.MinH, low));
            }
          }
      }
    }
    var found = hits.Select(h => {
      var (box, height) = h.Value; var item = items[h.Key.Item];
      var mesh = MeshName(item.Mesh);
      // where on the road: the corridor's middle (0.75 m left of the centreline)
      var mid = (box.FromRightM + box.ToLeftM) / 2; double x = box.X + mid * box.DirZ, z = box.Z - mid * box.DirX;
      return new Violation($"{area}/{routes[h.Key.Route].RouteId}", Math.Round(box.AtM, 1), item.Node.Replace(root.GetPath() + "/", ""), mesh,
        Math.Round(x + o.E, 2), Math.Round(o.N - z, 2), Math.Round(height, 2));
    }).OrderBy(v => v.route).ThenBy(v => v.metres).ToList();
    GD.Print($"[lane-check] {area}: {string.Join(", ", routes.Select(t => $"{t.RouteId} {t.LengthM / 1000:0.0} km"))}: {boxes.Count} boxes, {items.Count} items ({near} near a route, "
      + $"{faces.Count} meshes read), {tri} triangles, {tested} triangle-box tests, {found.Count} violations, {sw.Elapsed.TotalSeconds:0.0} s");
    return found;
  }

  static int Cell(float v) => (int)MathF.Floor(v / CellM);

  static bool Overlaps(Vector3 lo, Vector3 hi, Dictionary<(int, int), List<int>> grid, (Vector3 Lo, Vector3 Hi)[] bounds) {
    for (var cx = Cell(lo.X); cx <= Cell(hi.X); cx++)
      for (var cz = Cell(lo.Z); cz <= Cell(hi.Z); cz++)
        if (grid.TryGetValue((cx, cz), out var cell))
          foreach (var i in cell) {
            var (blo, bhi) = bounds[i];
            if (hi.X >= blo.X && lo.X <= bhi.X && hi.Y >= blo.Y && lo.Y <= bhi.Y && hi.Z >= blo.Z && lo.Z <= bhi.Z) return true;
          }
    return false;
  }
}
