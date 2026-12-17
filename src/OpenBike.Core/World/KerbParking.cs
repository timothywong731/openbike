namespace OpenBike.Core.World;

/// <summary>Where the network's traffic may stop and run by the kerbside markings (markings.json, as RoadMarks paints them): a parked car
/// stands only at a kerb that is a bay or untagged, never on double or single yellow or a red route, in a bus or cycle lane or within
/// CrossingClearM of a crossing; buses run on bus roads. Each way's tags hold from its run's start to the next run's (RoadMarks' spans),
/// and the town streets' untagged kerbs are double yellow there (LondonFrontages.IsRoad, as RoadMarks paints them). Without markings (the
/// legacy world, an older pipeline run) there is no rule: null.</summary>
public static class KerbParking {
  /// <summary>A crossing's half width and its zig-zags (TSRGD 1001.3: 8 x 2 m) either side.</summary>
  public const double CrossingClearM = RoadMarkings.CrossingHalfM + RoadMarkings.Zigs * RoadMarkings.ZigM;
  /// <summary>Secondary roads and up carry buses where OSM maps no bus lane (RoadMarkings.RankOf: secondary 6).</summary>
  public const int BusRank = 6;

  /// <summary>(edge, s0, s1, side): may a car stand at that kerb from s0 to s1 metres along the edge (from its From); side -1 is the kerb
  /// left of From to To, +1 the right. Null without markings.</summary>
  public static Func<string, double, double, int, bool>? For(MarkingsData data, IEnumerable<GraphEdge> edges) {
    if (!data.Any) return null;
    var crossings = edges.ToDictionary(e => e.Id, e => Crossings(data, e));
    return (edge, s0, s1, side) => {
      if (crossings.TryGetValue(edge, out var xs))
        foreach (var x in xs) if (s1 > x - CrossingClearM && s0 < x + CrossingClearM) return false;
      if (!data.Edges.TryGetValue(edge, out var runs) || runs.Length == 0) return true;
      for (var k = SpanAt(runs, s0); k < runs.Length && (k == 0 || runs[k].From < s1); k++) {
        var t = data.Way(runs[k].Way);
        bool rev = runs[k].Rev == 1, town = LondonFrontages.IsRoad(edge) && RoadMarkings.Carriageway(t); // RoadMarks.Kerbed
        var kerb = (rev ? (side < 0 ? t.KerbR : t.KerbL) : (side < 0 ? t.KerbL : t.KerbR)) ?? (town ? "dy" : null);
        if (t.Hw == "cycleway" || RoadMarkings.Side(t.Track, side, rev) is not null || kerb is not (null or "bay") || RoadMarkings.Side(t.Bus, side, rev) is not null || RoadMarkings.Side(t.Cycle, side, rev) is not null) return false;
      }
      return true;
    };
  }

  /// <summary>(edge, s): is the road there a bus road (a bus lane on either side, or secondary and up)? Null without markings.</summary>
  public static Func<string, double, bool>? BusRoad(MarkingsData data) => !data.Any ? null : (edge, s) =>
    data.Edges.TryGetValue(edge, out var runs) && runs.Length > 0 && data.Way(runs[SpanAt(runs, s)].Way) is var t
      && (t.Bus is not null || RoadMarkings.RankOf(t) >= BusRank);

  // The run whose span holds s: the last that starts at or before it (the first holds everything before its start).
  static int SpanAt(EdgeRun[] runs, double s) {
    var k = 0;
    while (k + 1 < runs.Length && runs[k + 1].From <= s) k++;
    return k;
  }

  // Where crossings cross the edge's centreline, in metres along it (as RoadMarkings.Place finds them).
  static double[] Crossings(MarkingsData data, GraphEdge e) {
    if (e.Points.Count < 2) return [];
    var points = e.Points.Select(p => new[] { p.E, p.N }).ToArray();
    var t = new Track(points);
    var approach = new LineIndex().Add(points, e.WidthM / 2 + CrossingClearM);
    double e0 = e.Points.Min(p => p.E), n0 = e.Points.Min(p => p.N), e1 = e.Points.Max(p => p.E), n1 = e.Points.Max(p => p.N);
    var found = new List<double>();
    foreach (var c in data.CrossingsNear(e0 - 20, n0 - 20, e1 + 20, n1 + 20))
    {
      // A crossing at a junction can end just short of the centreline or lie across the next
      // edge. Reserve the approaches on both sides of the split, including skew crossings.
      foreach (var p in c.Points)
        if (approach.Near(p[0], p[1], 0)) found.Add(t.Nearest(p[0], p[1]).S);
      for (var i = 0; i + 1 < c.Points.Length; i++)
        if (t.Cross(c.Points[i], c.Points[i + 1]) is { } s) { found.Add(s); break; }
    }
    return [.. found];
  }
}
