using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>A chunk's road markings and kerbs (B4/B5): its side streets and the network's edges where they cross it, placed by
/// RoadMarkings from markings.json and built into one mesh (RoadMarkingMesh) with the markings material. Named Road_Marks_*: flat paint
/// and kerbs under 0.15 m are ground to the lane check. The zebras' Belisha beacon points are Marker3D nodes (Belisha_*, group
/// <see cref="BeaconGroup"/>) on the footway, for street dressing to stand a beacon on. Safe off the main thread (a streamed chunk's worker).</summary>
internal static class RoadMarks {
  public const string BeaconGroup = "belisha_beacon";
  public const float NetworkLift = WorldLoader.RideableLift + 0.02f, SideLift = WorldLoader.SideLift + 0.012f;
  const float RangeM = 700;
  const double TileM = 250;

  /// <summary>The OSM way a world.json side street comes from: "osm-123" or a piece of it, "osm-123-2".</summary>
  public static string WayId(string roadId) {
    var dash = roadId.LastIndexOf('-');
    return dash > 4 && roadId.StartsWith("osm-") && roadId.IndexOf('-', 4) == dash ? roadId[..dash] : roadId;
  }

  public static bool Red(string roadName) => RoadMarkings.RedRoad(roadName);

  public static void Chunk(Steps steps, WorldData chunk, Heightmap hm, byte[] lc, IReadOnlyList<GraphEdge> edges, ChunkInfo c, WorldKit kit) {
    var data = kit.Markings;
    if (!data.Any || chunk.Area != WorldLoader.NetworkArea) return;
    // The ground behind a kerb (RoadMarkings.Place's ground) as the terrain shader shows it (it filters the 2 m landcover bilinearly): asphalt
    // where that is at least three quarters of the mix (plain tarmac), else the heaviest other class; null off this chunk's grid.
    var g = chunk.Terrain;
    byte? Ground(double e, double n) {
      double fx = (e - g.E0) / g.CellM, fy = (n - g.N0) / g.CellM;
      int x0 = (int)Math.Floor(fx), y0 = (int)Math.Floor(fy);
      if (x0 < 0 || y0 < 0 || x0 + 1 >= g.Cols || y0 + 1 >= g.Rows) return null;
      double tx = fx - x0, ty = fy - y0;
      Span<double> w = stackalloc double[256];
      w[lc[y0 * g.Cols + x0]] += (1 - tx) * (1 - ty); w[lc[y0 * g.Cols + x0 + 1]] += tx * (1 - ty);
      w[lc[(y0 + 1) * g.Cols + x0]] += (1 - tx) * ty; w[lc[(y0 + 1) * g.Cols + x0 + 1]] += tx * ty;
      if (w[RoadMarkings.Asphalt] >= 0.75) return RoadMarkings.Asphalt;
      byte best = 0;
      for (var k = 1; k < RoadMarkings.Asphalt; k++) if (w[k] > w[best]) best = (byte)k;
      return best;
    }
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    bool Near(double e, double n, double m) => e >= c.E0 - m && e < c.E1 + m && n >= c.N0 - m && n < c.N1 + m;
    var index = new Carriageways();
    for (var i = 0; i < edges.Count; i++) {
      var e = edges[i];
      var rank = data.Edges.TryGetValue(e.Id, out var er) && er.Length > 0 ? er.Max(run => RoadMarkings.RankOf(data.Way(run.Way))) : -1;
      var half = (e.BaseId == "the-mall" && kit.WideMall ? NearbySite.MallWidth(e.WidthM, 400) : e.WidthM) / 2;
      index.Add(i, [.. e.Points.Select(p => new[] { p.E, p.N })], half, rank);
    }
    var sides = chunk.Roads.Where(r => !r.Rideable && r.Points.Length >= 2).ToList();
    for (var j = 0; j < sides.Count; j++)
      index.Add(1000 + j, sides[j].Points, (sides[j].WidthM > 0 ? sides[j].WidthM : 6) / 2, RoadMarkings.RankOf(data.Way(WayId(sides[j].Id))));
    // The authored ground: paint stays off the Palace forecourt, the Memorial's disc and the monuments' bases; kerbs also off the stretches
    // where the Palace kit laid its own (the avenue, PalaceSite.ReplaceFurniture).
    bool Unpainted(double e, double n) => UrbanDressing.InMonument(kit, e, n) || kit.Palace && (PalaceSite.InForecourt(e, n) || PalaceSite.InMemorial(e, n));
    bool Authored(double e, double n) => Unpainted(e, n) || kit.Palace && PalaceSite.ReplaceFurniture(e, n);
    var square = kit.Heritage.Contains("trafalgar-square");
    // One mesh per 250 m tile of the chunk: each uploads in a short step on the main thread (a whole chunk's took ~8 ms).
    var tiles = new Dictionary<(int, int), List<MeshData>>();
    var drains = new List<Transform3D>();
    var beaconAt = new List<System.Numerics.Vector3>();
    static (int, int) Tile(double e, double n) => ((int)Math.Floor(e / TileM), (int)Math.Floor(n / TileM));
    // Furniture plan §3.6 (P3): the kerb stone by borough and heritage (street-palettes.json kerb, kerb.2): a network edge's by its
    // street_context stretch, a side street's by its borough (StreetKit.BoroughAt)
    var palette = StreetKit.Palette.Value;
    void Add(MarkRoad road, Func<double, double, bool> kerbOk, bool sideStreet, Func<double, int, System.Numerics.Vector3?>? kerb) {
      if (road.Points.Select(p => (p[0], p[1])).Distinct().Count() < 2) return; // a degenerate piece clipped at the chunk's edge
      var (marks, kerbs, beacons) = RoadMarkings.Place(road, data, index, kerbOk, Ground);
      var lift = sideStreet ? SideLift : NetworkLift;
      if (sideStreet && kerbs.Count > 0 && RoadMarkings.Carriageway(road.Spans[0].Tags)) {
        var t = new Track(road.Points);
        foreach (var (s, side) in RoadMarkings.Gullies(kerbs)) {
          var (e, n) = t.Offset(s, side * (road.WidthM / 2 - .19));
          if (!Inside(e, n)) continue;
          var (_, _, h, de, dn) = t.At(s);
          var grade = t.At(s + .5).H - t.At(s - .5).H;
          var p = WorldFrame.ToLocal(e, n, h + lift, oe, on);
          var axis = new Vector3((float)de, (float)grade, (float)-dn).Normalized();
          var across = axis.Cross(Vector3.Up).Normalized();
          drains.Add(new Transform3D(new Basis(axis, across.Cross(axis), across), new Vector3(p.X, p.Y, p.Z)));
        }
      }
      if (beacons.Count > 0) {
        var t = new Track(road.Points);
        foreach (var (bs, bo) in beacons) {
          var (be, bn) = t.Offset(bs, bo);
          if (Inside(be, bn)) beaconAt.Add(WorldFrame.ToLocal(be, bn, hm.HeightAt(be, bn), oe, on));   // the footway behind the kerb: the bare ground
        }
      }
      var touched = road.Points.Where(p => Near(p[0], p[1], 20)).SelectMany(p => new[] { Tile(p[0] - 20, p[1] - 20), Tile(p[0] + 20, p[1] + 20),
        Tile(p[0] - 20, p[1] + 20), Tile(p[0] + 20, p[1] - 20) }).ToHashSet();
      foreach (var tile in touched) {
        var m = RoadMarkingMesh.Build(road, marks, kerbs, oe, on, lift, hm.HeightAt, (x, y) => Inside(x, y) && Tile(x, y) == tile && !Unpainted(x, y), kerb);
        if (m.Indices.Length == 0) continue;
        if (!tiles.TryGetValue(tile, out var l)) tiles[tile] = l = [];
        l.Add(m);
      }
    }

    for (var i = 0; i < edges.Count; i++) {
      var e = edges[i];
      if (e.Id == "exhibition-road") continue; // flush granite with inset drains, no raised kerb or painted lanes
      if (!e.Points.Any(p => Near(p.E, p.N, 20))) continue;
      var mall = e.BaseId == "the-mall" && kit.WideMall;
      var runs = data.Edges.TryGetValue(e.Id, out var r) ? r : [];
      // The town streets' kerbs carry double yellow lines where OSM says nothing (as the 0.11 road shader drew them): central London's
      // untagged kerbs are almost all restricted. Elsewhere an untagged kerb stays bare.
      var town = LondonFrontages.IsRoad(e.Id);
      WayTags Kerbed(WayTags t) => town && RoadMarkings.Carriageway(t) ? t with { KerbL = t.KerbL ?? "dy", KerbR = t.KerbR ?? "dy" } : t;
      var spans = runs.Select((run, k) => new MarkSpan(k == 0 ? 0 : run.From, Kerbed(data.Way(run.Way)), run.Rev == 1)).ToList();
      var road = new MarkRoad(e.Id, [.. e.Points.Select(p => new[] { p.E, p.N, p.H })], e.WidthM, spans, i,
        mall ? s => NearbySite.MallWidth(e.WidthM, e.BaseOffsetM + s) : null, RoadMarkings.ParkRoad(e.RoadName) || e.RoundaboutDir != 0, e.Cars, e.RoundaboutDir);
      // The Palace kit's authored kerbs own the Mall's first 300 m and the end of Constitution Hill (NearbySite.PalaceRoadEdge).
      var palaceEnd = kit.Palace && e.BaseId is "the-mall" or "constitution-hill" ? new Track(road.Points) : null;
      bool KerbOk(double x, double y) => !Authored(x, y) && (palaceEnd is null || !NearbySite.PalaceRoadEdge(e.Id, e.BaseOffsetM + palaceEnd.Nearest(x, y).S, true));
      var ctx = StreetKit.Context(e, kit);
      Add(road, KerbOk, sideStreet: false, (s, side) => StreetRules.At(ctx, s, side < 0 ? "l" : "r") is { } st ? StreetRules.KerbColour(palette, st.B, st.Cons) : null);
    }
    for (var j = 0; j < sides.Count; j++) {
      var s = sides[j];
      if (square && s.WidthM <= 4 && s.Name == "Trafalgar Square" && s.Points.Any(p => NearbySite.TrafalgarPrecinct(p[0], p[1]))) continue;
      var tags = data.Way(WayId(s.Id));
      if (!RoadMarkings.Carriageway(tags) && !(tags.Hw == "cycleway" && tags.Surf is null && tags.Red == 0)) continue;
      var major = RoadMarkings.RankOf(tags) >= RoadMarkings.MajorRank;
      var road = new MarkRoad(s.Id, s.Points, s.WidthM > 0 ? s.WidthM : 6, [new MarkSpan(0, tags)], 1000 + j,
        EdgeLines: RoadMarkings.ParkRoad(s.Name) || major && tags.Nolines == 0 && s.WidthM >= 3, Cars: major);
      var mid = s.Points[s.Points.Length / 2];
      var stone = StreetRules.KerbColour(palette, StreetKit.BoroughAt(mid[0], mid[1]), false);
      Add(road, (x, y) => !Authored(x, y), sideStreet: true, (_, _) => stone);
    }
    if (drains.Count > 0 && kit.Urban.TryGetValue("drain-grate", out var grate)) {
      var centre = WorldFrame.ToLocal((c.E0 + c.E1) / 2, (c.N0 + c.N1) / 2, 0, oe, on);
      steps.Add(p => SceneryBuilder.Multi(p, $"Road_Gullies_{c.Id}", grate, drains, new Vector3(centre.X, 0, centre.Z), 570));
    }
    foreach (var ((tx, tz), parts) in tiles) {
      var arrays = MeshConvert.Arrays(MeshBuilders.Merge(parts), out var centre);
      var name = $"Road_Marks_{c.Id}_{tx}_{tz}";
      steps.Add(p => WorldLoader.Instance(p, name, arrays, centre, kit.Marks, RangeM, fade: true));
    }
    if (beaconAt.Count > 0)
      steps.Add(p => {
        for (var k = 0; k < beaconAt.Count; k++) {
          var m = new Marker3D { Name = $"Belisha_{c.Id}_{k}", Position = new Vector3(beaconAt[k].X, beaconAt[k].Y, beaconAt[k].Z) };
          m.AddToGroup(BeaconGroup);
          p.AddChild(m);
        }
      });
    StreetKit.Beacons(steps, beaconAt, c.Id, kit); // the beacons themselves (street kit)
  }
}
