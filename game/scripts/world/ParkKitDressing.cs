using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The park and high-street kit (delivery plan D P2, tools/assets/park_kit.py): park_kit.json's kiosks, pavilions, huts,
/// cabmen's shelters, telephone kiosks, bandstands and fountains (worldbuild.parkkit, from OSM); hanging baskets on the high streets'
/// lamps; planters by shopfronts; pay-and-display machines along markings.json's parking bays. A 250 m tile's are merged into one mesh
/// (and one of their LOD1s), so the whole kit costs a tile one draw call, two while they cross-fade. All from positions, so streamed
/// chunks agree; nothing stands on a carriageway or a crossing, and the lane check covers the rest.</summary>
internal static class ParkKitDressing {
  internal const string Baskets = "hanging-baskets", Planter = "shopfront-planter", Meter = "pay-and-display";
  const float TileM = 250, FadeM = 20, RangeM = 350;
  static readonly float LodM = BatchLod.SwitchM(TileM, FadeM);
  const double PlanterR = .42, CrossingClearM = 2.5;

  /// <summary>A model's triangles (positions, normals, linear colours, indices) and its size, copied once (AssetLibrary.Surfaces).</summary>
  internal sealed record Part(Vector3[] V, Vector3[] N, Color[] C, int[] I, Vector3 Size);

  /// <summary>The kit's models as plain data for chunk workers to merge, and the one finish material they share.</summary>
  internal sealed record Models(Dictionary<string, Part> Parts, Material? Finish);

  /// <summary>The kit's model names (without their -lod1s).</summary>
  internal static IEnumerable<string> Names => ParkKit.Kinds.Select(ParkKit.Model).OfType<string>().Concat([Baskets, Planter, Meter]).Distinct();

  /// <summary>The kit's models out of the loaded urban kit (main thread, at load). Every surface goes into one part: the K6's glazing
  /// takes the finish material too.</summary>
  internal static Models? Load(Dictionary<string, ArrayMesh> urban) {
    var parts = new Dictionary<string, Part>();
    Material? finish = null;
    foreach (var name in Names.SelectMany(n => new[] { n, n + "-lod1" })) {
      if (!urban.TryGetValue(name, out var mesh)) continue;
      List<Vector3> v = [], nm = []; List<Color> c = []; List<int> idx = [];
      var surfaces = AssetLibrary.Surfaces(mesh);
      for (var s = 0; s < surfaces.Count; s++) {
        var a = surfaces[s];
        var mat = mesh.SurfaceGetMaterial(s);
        finish ??= mat;
        var sv = a[(int)Mesh.ArrayType.Vertex].AsVector3Array();
        var sn = a[(int)Mesh.ArrayType.Normal].AsVector3Array();
        var sc = a[(int)Mesh.ArrayType.Color].VariantType == Variant.Type.Nil ? null : a[(int)Mesh.ArrayType.Color].AsColorArray();
        var si = a[(int)Mesh.ArrayType.Index].VariantType == Variant.Type.Nil ? [.. Enumerable.Range(0, sv.Length)] : a[(int)Mesh.ArrayType.Index].AsInt32Array();
        var plain = (mat as BaseMaterial3D)?.AlbedoColor.SrgbToLinear() ?? Colors.White; // a surface without vertex colours
        idx.AddRange(si.Select(i => i + v.Count));
        v.AddRange(sv); nm.AddRange(sn);
        c.AddRange(sc ?? Enumerable.Repeat(plain, sv.Length));
      }
      parts[name] = new([.. v], [.. nm], [.. c], [.. idx], mesh.GetAabb().Size);
    }
    return parts.Count > 0 ? new(parts, finish) : null;
  }

  /// <summary>One chunk's kit. <paramref name="lamps"/>: the high streets' lamp columns Furniture stood (their feet); <paramref name="carriageways"/>:
  /// the network's roads and the chunk's side streets, inside their kerbs.</summary>
  internal static void Chunk(Steps steps, WorldData chunk, Heightmap hm, IEnumerable<GraphEdge> edges, ChunkInfo c, WorldKit kit,
      LineIndex carriageways, IEnumerable<Transform3D> lamps) {
    if (kit.ParkModels is not { } models || chunk.Area != WorldLoader.NetworkArea) return;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    Vector3 At(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, oe, on); return new Vector3(v.X, v.Y, v.Z); }
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    var crossings = kit.Markings.CrossingsNear(c.E0 - 10, c.N0 - 10, c.E1 + 10, c.N1 + 10).ToList();
    bool Clear(double e, double n, double r, double crossingM) => !carriageways.Near(e, n, r) && ParkKit.ClearOfCrossings(crossings, e, n, crossingM)
      && !UrbanDressing.InMonument(kit, e, n);
    var placed = new List<(string Model, Transform3D Xf)>();
    void Put(string model, Basis basis, Vector3 pos) { if (models.Parts.ContainsKey(model)) placed.Add((model, new Transform3D(basis, pos))); }
    static Basis Facing(double fe, double fn) => double.Hypot(fe, fn) < 1e-6 ? Basis.Identity : Basis.LookingAt(new Vector3((float)fe, 0, (float)-fn), Vector3.Up);

    // park_kit.json: a building's stand-in always (Common left the building out); a point within its reach of a ridden road, clear of
    // the carriageways and crossings.
    var network = new LineIndex();
    foreach (var e in edges) network.Add([.. e.Points.Select(p => new[] { p.E, p.N })], 0);
    foreach (var item in kit.ParkKit.Items) {
      if (!Inside(item.E, item.N) || ParkKit.Model(item.Kind) is not { } model || !models.Parts.TryGetValue(model, out var part)) continue;
      var (sx, sy, sz) = ParkKit.Fit(item, part.Size.X, part.Size.Z);
      double h;
      if (item.Replaces is { } id) {
        if (NearbySite.Replaces(chunk.Area, id, kit.Heritage) || PalaceSite.ReplacesBuilding(chunk.Area, id, kit.Palace)) continue; // dressed already
        // the footprint's lowest corner, so no side floats on a slope
        double ae = item.Fn, an = -item.Fe, hw = item.W / 2, hd = item.D / 2;   // along the front, as parkkit squares it
        h = new[] { (-1, -1), (-1, 1), (1, -1), (1, 1) }.Min(k => hm.HeightAt(item.E + k.Item1 * hw * ae + k.Item2 * hd * item.Fe,
          item.N + k.Item1 * hw * an + k.Item2 * hd * item.Fn));
      } else {
        if (!network.Near(item.E, item.N, ParkKit.ReachM(item.Kind))
          || !Clear(item.E, item.N, Math.Max(part.Size.X * sx, part.Size.Z * sz) / 2, CrossingClearM)) continue;
        h = hm.HeightAt(item.E, item.N);
      }
      Put(model, Facing(item.Fe, item.Fn) * Basis.FromScale(new Vector3((float)sx, (float)sy, (float)sz)), At(item.E, item.N, h));
    }

    // Hanging baskets: three columns in four, on the column at HangingBaskets.MountM, the pair along the kerb (the lamp's x).
    foreach (var lamp in lamps) {
      var (e, n) = (lamp.Origin.X + oe, on - lamp.Origin.Z);
      if (HangingBaskets.Hangs(e, n)) Put(Baskets, lamp.Basis, lamp.Origin + Vector3.Up * (float)HangingBaskets.MountM);
    }

    // Planters by the shopfronts FrontageDressing fits (the same walls), on the pavement, off the carriageway and crossings; with their
    // building (each is in one chunk), wherever the pair falls.
    if (kit.Frontages is { Available: true }) {
      var site = kit.Frontages.Site(edges, chunk.Roads);
      foreach (var b in chunk.Buildings) {
        if (PalaceSite.ReplacesBuilding(chunk.Area, b.Id, kit.Palace) || NearbySite.Replaces(chunk.Area, b.Id, kit.Heritage) || kit.ParkKit.Replaces(b.Id)
          || kit.Regents.Replaces(chunk.Area, b.Id)) continue; // a Nash terrace stands in: its walls are not the OSM block's
        foreach (var wall in site.Walls(b))
          foreach (var (e, n, fe, fn) in ShopfrontPlanters.For(wall))
            if (Clear(e, n, PlanterR, CrossingClearM)) Put(Planter, Facing(fe, fn), At(e, n, hm.HeightAt(e, n)));
      }
    }

    // Pay-and-display machines along the parking bays, behind the kerb, their screens to the footway.
    foreach (var edge in edges) {
      List<(double S0, double S1, int Side)> bays = [.. ParkingMeters.Bays(kit.Markings, edge.Id)];
      if (bays.Count == 0) continue;
      var track = new Track([.. edge.Points.Select(p => new[] { p.E, p.N, p.H })]);
      foreach (var (s0, s1, side) in bays)
        foreach (var s in ParkingMeters.Spots(s0, s1)) {
          var (e, n) = track.Offset(s, side * (edge.WidthM / 2 + ParkingMeters.BackM));
          if (!Inside(e, n) || !Clear(e, n, .3, ParkingMeters.CrossingClearM)) continue;
          var (_, _, _, te, tn) = track.At(s);
          Put(Meter, Facing(side * tn, -side * te), At(e, n, hm.HeightAt(e, n)));
        }
    }

    // One merged mesh a tile: LOD0 to LodM, cross-fading to the LOD1 there, out to RangeM.
    var shadow = kit.Detail == 2;
    foreach (var tile in placed.GroupBy(p => ((int)MathF.Floor(p.Xf.Origin.X / TileM), (int)MathF.Floor(p.Xf.Origin.Z / TileM)))) {
      var centre = new Vector3((tile.Key.Item1 + .5f) * TileM, 0, (tile.Key.Item2 + .5f) * TileM);
      var near = Merge(models, tile, centre, "");
      var far = Merge(models, tile, centre, "-lod1");
      var name = $"ParkKit_{c.Id}_{tile.Key.Item1}_{tile.Key.Item2}";
      steps.Add(p => Node(p, name, near, centre, models.Finish, 0, LodM, 0, FadeM, shadow));
      steps.Add(p => Node(p, name + "_far", far, centre, models.Finish, LodM, RangeM, FadeM, 0, shadow));
    }
  }

  /// <summary>The placed models' surface arrays round <paramref name="centre"/>, each model's <paramref name="lod"/> where it has one.</summary>
  static Godot.Collections.Array Merge(Models models, IEnumerable<(string Model, Transform3D Xf)> placed, Vector3 centre, string lod) {
    List<Vector3> v = [], n = []; List<Color> c = []; List<int> idx = [];
    foreach (var (model, xf) in placed) {
      var part = models.Parts.GetValueOrDefault(model + lod) ?? models.Parts[model];
      var normal = xf.Basis.Inverse().Transposed();
      idx.AddRange(part.I.Select(i => i + v.Count));
      v.AddRange(part.V.Select(p => xf * p - centre));
      n.AddRange(part.N.Select(q => (normal * q).Normalized()));
      c.AddRange(part.C);
    }
    var arrays = new Godot.Collections.Array();
    arrays.Resize((int)Mesh.ArrayType.Max);
    arrays[(int)Mesh.ArrayType.Vertex] = v.ToArray();
    arrays[(int)Mesh.ArrayType.Normal] = n.ToArray();
    arrays[(int)Mesh.ArrayType.Color] = c.ToArray();
    arrays[(int)Mesh.ArrayType.Index] = idx.ToArray();
    return arrays;
  }

  /// <summary>A merged tile as a node, seen from <paramref name="begin"/> to <paramref name="end"/> m (Self fade is Forward+ only; on
  /// Mobile the margins are one switch's hysteresis, as SceneryBuilder.Multi).</summary>
  static void Node(Node parent, string name, Godot.Collections.Array arrays, Vector3 centre, Material? mat, float begin, float end,
      float beginFade, float endFade, bool shadow) {
    using var mesh = MeshConvert.Mesh(arrays, mat); // the node holds the mesh
    mesh.ResourceName = "park-kit";                  // the lane check names it
    arrays.Dispose();
    parent.AddChild(new MeshInstance3D { Name = name, Mesh = mesh, Position = centre, VisibilityRangeBegin = begin, VisibilityRangeEnd = end,
      VisibilityRangeBeginMargin = beginFade, VisibilityRangeEndMargin = endFade,
      VisibilityRangeFadeMode = RenderingServer.GetCurrentRenderingMethod() == "forward_plus" ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
      CastShadow = shadow ? GeometryInstance3D.ShadowCastingSetting.On : GeometryInstance3D.ShadowCastingSetting.Off });
  }
}
