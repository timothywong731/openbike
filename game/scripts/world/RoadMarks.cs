using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>A chunk's road markings and kerbs (B4/B5): its side streets and the network's edges where they cross it, placed by
/// RoadMarkings from markings.json and built into one mesh (RoadMarkingMesh) with the markings material. Named Road_Marks_*: flat paint
/// and kerbs under 0.15 m are ground to the lane check. Safe off the main thread (a streamed chunk's worker).</summary>
internal static class RoadMarks {
  public const float NetworkLift = WorldLoader.RideableLift + 0.02f, SideLift = WorldLoader.SideLift + 0.012f;
  const float RangeM = 700;

  /// <summary>The OSM way a world.json side street comes from: "osm-123" or a piece of it, "osm-123-2".</summary>
  public static string WayId(string roadId) {
    var dash = roadId.LastIndexOf('-');
    return dash > 4 && roadId.StartsWith("osm-") && roadId.IndexOf('-', 4) == dash ? roadId[..dash] : roadId;
  }

  public static bool Red(string roadName) => RoadMarkings.RedRoad(roadName);

  public static void Chunk(Steps steps, WorldData chunk, Heightmap hm, IReadOnlyList<GraphEdge> edges, ChunkInfo c, WorldKit kit) {
    var data = kit.Markings;
    if (!data.Any || chunk.Area != WorldLoader.NetworkArea) return;
    double oe = chunk.Origin.E, on = chunk.Origin.N;
    bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
    bool Near(double e, double n, double m) => e >= c.E0 - m && e < c.E1 + m && n >= c.N0 - m && n < c.N1 + m;
    var index = new Carriageways();
    for (var i = 0; i < edges.Count; i++) {
      var e = edges[i];
      var rank = data.Edges.TryGetValue(e.Id, out var er) && er.Length > 0 ? er.Max(run => RoadMarkings.RankOf(data.Way(run.Way))) : -1;
      var half = (e.Id == "the-mall" && kit.WideMall ? NearbySite.MallWidth(e.WidthM, 400) : e.WidthM) / 2;
      index.Add(i, [.. e.Points.Select(p => new[] { p.E, p.N })], half, rank);
    }
    var sides = chunk.Roads.Where(r => !r.Rideable && r.Points.Length >= 2).ToList();
    for (var j = 0; j < sides.Count; j++)
      index.Add(1000 + j, sides[j].Points, (sides[j].WidthM > 0 ? sides[j].WidthM : 6) / 2, RoadMarkings.RankOf(data.Way(WayId(sides[j].Id))));
    bool Authored(double e, double n) => UrbanDressing.InMonument(kit, e, n)
      || kit.Palace && (PalaceSite.ReplaceFurniture(e, n) || PalaceSite.InForecourt(e, n) || PalaceSite.InMemorial(e, n));
    var square = kit.Heritage.Contains("trafalgar-square");
    var parts = new List<MeshData>();
    void Add(MarkRoad road, Func<double, double, bool> kerbOk, float lift) {
      if (road.Points.Select(p => (p[0], p[1])).Distinct().Count() < 2) return; // a degenerate piece clipped at the chunk's edge
      var (marks, kerbs) = RoadMarkings.Place(road, data, index, kerbOk);
      parts.Add(RoadMarkingMesh.Build(road, marks, kerbs, oe, on, lift, hm.HeightAt, (x, y) => Inside(x, y) && !Authored(x, y)));
    }

    for (var i = 0; i < edges.Count; i++) {
      var e = edges[i];
      if (!e.Points.Any(p => Near(p.E, p.N, 20))) continue;
      var mall = e.Id == "the-mall" && kit.WideMall;
      var runs = data.Edges.TryGetValue(e.Id, out var r) ? r : [];
      // The town streets' kerbs carry double yellow lines where OSM says nothing (as the 0.11 road shader drew them): central London's
      // untagged kerbs are almost all restricted. Elsewhere an untagged kerb stays bare.
      var town = LondonFrontages.IsRoad(e.Id);
      WayTags Kerbed(WayTags t) => town && RoadMarkings.Carriageway(t) ? t with { KerbL = t.KerbL ?? "dy", KerbR = t.KerbR ?? "dy" } : t;
      var spans = runs.Select((run, k) => new MarkSpan(k == 0 ? 0 : run.From, Kerbed(data.Way(run.Way)), run.Rev == 1)).ToList();
      var road = new MarkRoad(e.Id, [.. e.Points.Select(p => new[] { p.E, p.N, p.H })], e.WidthM, spans, i,
        mall ? s => NearbySite.MallWidth(e.WidthM, s) : null);
      // The Palace kit's authored kerbs own the Mall's first 300 m and the end of Constitution Hill (NearbySite.PalaceRoadEdge).
      var palaceEnd = kit.Palace && e.Id is "the-mall" or "constitution-hill" ? new Track(road.Points) : null;
      bool KerbOk(double x, double y) => !Authored(x, y) && (palaceEnd is null || !NearbySite.PalaceRoadEdge(e.Id, palaceEnd.Nearest(x, y).S, true));
      Add(road, KerbOk, NetworkLift);
    }
    for (var j = 0; j < sides.Count; j++) {
      var s = sides[j];
      if (square && s.WidthM <= 4 && s.Name == "Trafalgar Square" && s.Points.Any(p => NearbySite.TrafalgarPrecinct(p[0], p[1]))) continue;
      var tags = data.Way(WayId(s.Id));
      if (!RoadMarkings.Carriageway(tags)) continue; // footways, cycle tracks, plazas: no lines, no kerbs
      var road = new MarkRoad(s.Id, s.Points, s.WidthM > 0 ? s.WidthM : 6, [new MarkSpan(0, tags)], 1000 + j);
      Add(road, (x, y) => !Authored(x, y), SideLift);
    }
    var mesh = MeshBuilders.Merge(parts.Where(p => p.Indices.Length > 0));
    if (mesh.Indices.Length == 0) return;
    var arrays = MeshConvert.Arrays(mesh, out var centre);
    var name = "Road_Marks_" + c.Id;
    steps.Add(p => WorldLoader.Instance(p, name, arrays, centre, kit.Marks, RangeM, fade: true));
  }
}
