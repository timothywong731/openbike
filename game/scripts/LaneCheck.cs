using System.Diagnostics;
using System.Text.Json;
using Godot;
using OpenBike.Core.World;
using OpenBike.World;
using NVector3 = System.Numerics.Vector3;

namespace OpenBike;

/// <summary>Dev --lane-check &lt;report.json&gt; (Main), the release gate for the owner's lane rule: 0.15-2.3 m above the road, 1.9 m either
/// side of the centreline of every road a rider can take, no static scenery (LaneCorridor). Either side, because a rider rides 1.5 m left
/// of it both ways (a U-turn, a junction choice onto a road no preset route uses) and the bots ride on it. It builds the London network as
/// a ride does (every chunk along every graph edge, the hand-placed scenes, landmarks and each route's start gantry), then the single loop
/// (Regent's Park; with --legacy-world that alone). It walks every graph edge, every turn between two edges at a junction, and the loop
/// in 1 m boxes (fanned round sharp turns) and tests every MeshInstance3D and MultiMesh instance against them: bounds first, then
/// triangles. The ground is not scenery (terrain, road ribbons, water, the far ground), nor are the things that move (LaneCorridor.IsDynamic).
/// Writes {violations: [{route, metres, node, mesh, e, n, h}], tilted: [{area, node, mesh, e, n, upY}]} (route: area/path walked, an edge,
/// a junction turn or the loop; metres along it; h: how high above the road the intrusion starts). Exit 1: there are violations. Exit 2:
/// the check itself failed (a chunk that would not build, the canary: no triangles tested at all, or nothing near some route).
/// Tilted, a warning only: every placed prop (bench, bin, lamp, bollard, sign) whose up axis leans (up . Y &lt; 0.99), on or off a road.</summary>
public partial class LaneCheck : Node3D {
  const float CellM = 8;
  const double HalfM = 1.9, TurnM = 6; // the corridor either side of a centreline; how far into each road a junction turn is walked

  public sealed record Violation(string route, double metres, string node, string mesh, double e, double n, double h);
  public sealed record Tilt(string area, string node, string mesh, double e, double n, double upY);

  /// <summary>A centreline walked: game-frame (x, z), arc length and the road surface's height at each point.</summary>
  sealed record Path(string Name, List<(double x, double z)> Line, List<double> Cum, List<double> Hs) {
    public double H(double at) {
      var k = Cum.BinarySearch(at); var i = Math.Clamp(k < 0 ? ~k - 1 : k, 0, Cum.Count - 2);
      return double.Lerp(Hs[i], Hs[i + 1], Math.Clamp((at - Cum[i]) / Math.Max(Cum[i + 1] - Cum[i], 1e-9), 0, 1));
    }
  }

  /// <summary>A path through BNG points (E, N, track height): its surface is the road ribbon's, RideableLift over the track.</summary>
  static Path MakePath(string name, IEnumerable<(double E, double N, double H)> pts, Origin o) {
    var p = new Path(name, [], [], []);
    foreach (var (e, n, h) in pts) {
      var v = WorldFrame.ToLocal(e, n, 0, o.E, o.N);
      if (p.Line.Count > 0 && double.Hypot(v.X - p.Line[^1].x, v.Z - p.Line[^1].z) < 1e-3) continue;
      p.Cum.Add(p.Line.Count == 0 ? 0 : p.Cum[^1] + double.Hypot(v.X - p.Line[^1].x, v.Z - p.Line[^1].z));
      p.Line.Add((v.X, v.Z)); p.Hs.Add(h + WorldLoader.RideableLift);
    }
    return p;
  }

  /// <summary>Every graph edge, and at every node each turn between two of its roads: TurnM in on one, TurnM out on the other.</summary>
  static List<Path> NetworkPaths(RoadGraph g, Origin o) {
    static (double, double, double) P(TrackSample s) => (s.E, s.N, s.H);
    var paths = g.Edges.Values.Select(e => MakePath("edge:" + e.Id, e.Points.Select(P), o)).ToList();
    // the points within TurnM of an edge's end, ordered towards it
    static IEnumerable<TrackSample> Into(GraphEdge e, bool atTo) {
      IReadOnlyList<TrackSample> pts = atTo ? e.Points : [.. e.Points.Reverse()];
      var from = pts.Count - 1;
      for (var d = 0.0; from > 0 && d < TurnM; from--) d += double.Hypot(pts[from].E - pts[from - 1].E, pts[from].N - pts[from - 1].N);
      return pts.Skip(from);
    }
    foreach (var node in g.Nodes.Keys) {
      var ends = g.Edges.Values.SelectMany(e => new[] { (e, atTo: false), (e, atTo: true) }).Where(x => (x.atTo ? x.e.To : x.e.From) == node).ToList();
      for (var i = 0; i < ends.Count; i++)
        for (var j = i + 1; j < ends.Count; j++)
          paths.Add(MakePath($"turn:{node}:{ends[i].e.Id}>{ends[j].e.Id}", Into(ends[i].e, ends[i].atTo).Concat(Into(ends[j].e, ends[j].atTo).Reverse()).Select(P), o));
    }
    return paths;
  }

  public static async Task Run(Node host, string reportPath) {
    var sw = Stopwatch.StartNew(); var code = 2;
    try {
      var check = new LaneCheck { Name = "LaneCheck" }; host.AddChild(check);
      var found = new List<Violation>(); var tilted = new List<Tilt>();
      var rw = App.I.World;
      if (rw.Chunks is { } ix) { // the London network, every chunk along every road
        var root = new Node3D { Name = "World" }; check.AddChild(root);
        var kit = new WorldKit(rw.Area); var g = rw.Routes[0].Graph;
        var streamer = new ChunkStreamer(ix, g, kit); root.AddChild(streamer);
        foreach (var e in g.Edges.Values) { // every 400 m along each road: LoadAround builds what is within 1.2 km
          var last = (E: double.NaN, N: 0.0);
          foreach (var p in e.Points) if (!(double.Hypot(p.E - last.E, p.N - last.N) < 400)) { streamer.LoadAround(p.E, p.N); last = (p.E, p.N); }
        }
        if (streamer.Failures > 0) throw new InvalidOperationException($"{streamer.Failures} chunk build attempt(s) failed: the lanes there can't be checked");
        if (ResourceLoader.Exists("res://world/regents_park/Dressing.tscn")) root.AddChild(GD.Load<PackedScene>("res://world/regents_park/Dressing.tscn").Instantiate());
        foreach (var t in rw.Routes)
          if (GantryPlacement.For(t) is { } arch) { var gantry = Gantry.Build(arch, rw.World); gantry.Name = "Gantry_" + t.RouteId; root.AddChild(gantry); }
        await check.Frames(2);
        GD.Print($"[lane-check] {rw.Area}: {streamer.Loads} chunks built, {sw.Elapsed.TotalSeconds:0.0} s");
        var paths = NetworkPaths(g, rw.World.Origin);
        var routes = rw.Routes.Select(t => (t.RouteId, t.Plan.Segments.Select(s => paths.FindIndex(p => p.Name == "edge:" + s.Item1)).ToArray())).ToList();
        found.AddRange(Check(root, rw.Area, paths, routes, rw.World.Origin, tilted));
        root.QueueFree(); await check.Frames(2);
      }
      { // the single loop: the --legacy-world ride, and the shot views'
        var root = new Node3D { Name = "Legacy" }; check.AddChild(root);
        var (world, _, _) = WorldLoader.Load(root, WorldLoader.LegacyArea, banners: true);
        if (Gantry.Build(WorldLoader.ReadLife(WorldLoader.LegacyArea), world) is { } g) root.AddChild(g);
        await check.Frames(2);
        var t = WorldLoader.RideRoute(world);
        var loop = MakePath("loop:" + t.RouteId, Enumerable.Range(0, (int)Math.Ceiling(t.LengthM) + 1).Select(d => t.Sample(Math.Min(d, t.LengthM))).Select(s => (s.E, s.N, s.H)), world.Origin);
        found.AddRange(Check(root, WorldLoader.LegacyArea, [loop], [(t.RouteId, [0])], world.Origin, tilted));
        root.QueueFree();
      }
      var path = System.IO.Path.GetFullPath(reportPath);
      System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path)!);
      System.IO.File.WriteAllText(path, JsonSerializer.Serialize(new { violations = found, tilted }, new JsonSerializerOptions { WriteIndented = true }));
      foreach (var t in tilted) GD.PushWarning($"[lane-check] tilted prop {t.area}/{t.node} ({t.mesh}): up.Y {t.upY}");
      GD.Print($"[lane-check] {found.Count} violation{(found.Count == 1 ? "" : "s")}, {tilted.Count} tilted prop{(tilted.Count == 1 ? "" : "s")} in {sw.Elapsed.TotalSeconds:0.0} s -> {path}");
      code = found.Count > 0 ? 1 : 0;
    } catch (Exception e) { GD.PushError($"[lane-check] failed: {e}"); }
    App.QuitQuietly(host.GetTree(), code);
  }

  async Task Frames(int n) { for (var i = 0; i < n; i++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame); }

  /// <summary>The ground the routes ride on, not scenery standing on it: terrain tiles, road ribbons (the network's, side streets, the
  /// Admiralty approach), water and the far ground. Not the road marks: their meshes carry the granite kerbs, which stand like any prop
  /// (paint lies flat under the corridor's floor, so it never counts).</summary>
  static bool Ground(string name) => name.StartsWith("Road_") && !name.StartsWith("Road_Marks_") || name.StartsWith("Side_") || name.StartsWith("Water") || name is "FarGround" or "Beyond" or "AdmiraltySouthApproach"
    || name.Length > 4 && name[0] == 'T' && char.IsAsciiDigit(name[1]) && name[^3..] is "_L0" or "_L1";

  sealed record Item(string Node, Transform3D Xf, Mesh Mesh);

  /// <summary>Mesh names of the street props that must stand upright: benches, bins, lamps, bollards, signs (and their cabinets).</summary>
  static bool Prop(string mesh) => mesh is "bench" or "bin" or "streetlight" || mesh.Contains("bench") || mesh.Contains("-bin") || mesh.Contains("lamp")
    || mesh.Contains("lantern") || mesh.Contains("bollard") || mesh.Contains("signal") || mesh.Contains("sign-") || mesh.Contains("kiosk");

  static string MeshName(Mesh m) => m.ResourceName is { Length: > 0 } rn ? rn : m.ResourcePath is { Length: > 0 } rp ? rp : m.GetType().Name;

  /// <summary>Every path's corridor against every static mesh under <paramref name="root"/>: the first box each item reaches into, per path.
  /// Props that lean go to <paramref name="tilted"/>. The canary: some triangle must be tested, and something must stand near each of
  /// <paramref name="routes"/> (the paths they ride), or the world around them never loaded.</summary>
  static List<Violation> Check(Node root, string area, List<Path> paths, List<(string Id, int[] Paths)> routes, Origin o, List<Tilt> tilted) {
    var sw = Stopwatch.StartNew();
    // Boxes: 1 m steps along each path, HalfM either side, floored on the road surface and following its grade.
    var boxes = new List<(int Path, OrientedBox Box)>();
    for (var r = 0; r < paths.Count; r++) {
      var p = paths[r];
      if (p.Line.Count < 2) continue;
      foreach (var b in LaneCorridor.Boxes(p.Line, -HalfM, HalfM)) boxes.Add((r, b with { Y = p.H(b.AtM), Grade = p.H(b.AtM + 0.5) - p.H(b.AtM - 0.5) }));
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
    var hits = new Dictionary<(int Path, int Item), (OrientedBox Box, double H)>();
    var lastTri = new long[boxes.Count]; Array.Fill(lastTri, -1);
    // the canary's count: items standing within two grid cells (16-24 m) of each path, lane or not
    var cellPaths = grid.ToDictionary(c => c.Key, c => c.Value.Select(i => boxes[i].Path).Distinct().ToArray());
    var nearItems = new int[paths.Count]; var lastItem = new int[paths.Count]; Array.Fill(lastItem, -1);
    long tri = 0, tested = 0, near = 0;
    var t3 = new NVector3[3];
    for (var it = 0; it < items.Count; it++) {
      var item = items[it];
      if (!aabbs.TryGetValue(item.Mesh, out var local)) aabbs[item.Mesh] = local = item.Mesh.GetAabb();
      var wb = item.Xf * local;
      for (var cx = Cell(wb.Position.X) - 2; cx <= Cell(wb.End.X) + 2; cx++)
        for (var cz = Cell(wb.Position.Z) - 2; cz <= Cell(wb.End.Z) + 2; cz++)
          if (cellPaths.TryGetValue((cx, cz), out var ps))
            foreach (var pi in ps) if (lastItem[pi] != it) { lastItem[pi] = it; nearItems[pi]++; }
      if (!Overlaps(wb.Position, wb.End, grid, bounds)) continue; // nowhere near a lane: its triangles are never read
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
              var (pi, box) = boxes[bi]; var (blo, bhi) = bounds[bi];
              if (hi.X < blo.X || lo.X > bhi.X || hi.Y < blo.Y || lo.Y > bhi.Y || hi.Z < blo.Z || lo.Z > bhi.Z) continue;
              if (hits.TryGetValue((pi, it), out var prev) && prev.Box.AtM <= box.AtM) continue;
              tested++;
              (t3[0], t3[1], t3[2]) = (new(a.X, a.Y, a.Z), new(b.X, b.Y, b.Z), new(c.X, c.Y, c.Z));
              if (!LaneCorridor.Hits(box, t3)) continue;
              var low = Math.Min(box.Local(t3[0]).Z, Math.Min(box.Local(t3[1]).Z, box.Local(t3[2]).Z));
              hits[(pi, it)] = (box, Math.Max(LaneCorridor.MinH, low));
            }
          }
      }
    }
    var found = hits.Select(h => {
      var (box, height) = h.Value; var item = items[h.Key.Item];
      return new Violation($"{area}/{paths[h.Key.Path].Name}", Math.Round(box.AtM, 1), item.Node.Replace(root.GetPath() + "/", ""), MeshName(item.Mesh),
        Math.Round(box.X + o.E, 2), Math.Round(o.N - box.Z, 2), Math.Round(height, 2)); // e, n: the centreline point
    }).OrderBy(v => v.route).ThenBy(v => v.metres).ToList();
    var km = paths.Sum(p => p.Cum.Count > 0 ? p.Cum[^1] : 0) / 1000;
    GD.Print($"[lane-check] {area}: {paths.Count} paths ({km:0.0} km: edges, junction turns, loops), {boxes.Count} boxes, {items.Count} items ({near} near a road, "
      + $"{faces.Count} meshes read), {tri} triangles, {tested} triangle-box tests, {found.Count} violations, {sw.Elapsed.TotalSeconds:0.0} s");
    foreach (var (id, rp) in routes) GD.Print($"[lane-check] {area}/{id}: {rp.Sum(i => i < 0 ? 0 : nearItems[i])} items within ~20 m of its roads");
    // the canary: a world that never loaded (or a check that reads nothing) must not pass as clear
    if (tested == 0) throw new InvalidOperationException($"canary: {area} tested no triangle against any lane");
    if (routes.FirstOrDefault(r => r.Paths.Sum(i => i < 0 ? 0 : nearItems[i]) == 0) is { Id: { } bare })
      throw new InvalidOperationException($"canary: nothing at all stands near route {area}/{bare}: its world can't have loaded");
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
