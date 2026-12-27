namespace OpenBike.Core.World;

/// <summary>What the walkers keep clear of on the network (FootpathNet.Roads): every network road by its half-width + PadM, The Mall by
/// the width it is drawn (NearbySite.MallWidth, up to 18 m on its 9 m ride width) where the Palace kit widens it, so no walker strolls
/// down its carriageway.</summary>
public static class WalkerClearance {
  // Pavements inferred from a cycle track can fall in a parallel carriageway.
  public static LineIndex SideRoads(IEnumerable<Road> roads) {
    var index = new LineIndex();
    foreach (var road in roads)
      if (!road.Rideable && road.WidthM >= 3.5) index.Add(road.Points, road.WidthM / 2 + FootpathNet.PadM);
    return index;
  }

  public static IEnumerable<(double[][] Points, bool Closed, float ClearM)> Cuts(IEnumerable<GraphEdge> edges, bool wideMall) {
    foreach (var e in edges) {
      if (e.BaseId == "the-mall" && wideMall) { // segment by segment, each by its wider end
        for (var i = 0; i + 1 < e.Points.Count; i++) {
          TrackSample a = e.Points[i], b = e.Points[i + 1];
          var half = Math.Max(NearbySite.MallWidth(e.WidthM, e.BaseOffsetM + a.RoadOffsetM), NearbySite.MallWidth(e.WidthM, e.BaseOffsetM + b.RoadOffsetM)) / 2;
          yield return ([[a.E, a.N], [b.E, b.N]], false, (float)half + FootpathNet.PadM);
        }
        continue;
      }
      yield return ([.. e.Points.Select(p => new[] { p.E, p.N })], false, (float)(e.WidthM / 2) + FootpathNet.PadM);
    }
  }
}
