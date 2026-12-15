namespace OpenBike.Core.World;

/// <summary>Cheering spectators along the network's roads (1.5): clusters behind barriers on the pavement, at a selection of points along
/// every rideable road, more on the high streets and round the landmarks, most at junctions. Each road is walked from its start in
/// StepM stations, a station kept by a stable hash of (road, station) against its Chance and at least MinGapM after the last kept one,
/// so every chunk picks the same sites and a site belongs to the chunk it stands in. Lay sets a site out: a barrier line on the
/// pavement just outside the kerb, people in one or two rows behind it facing the road, every placement kept clear of the lane rule
/// (blocked: LaneGuard) and of other roads and buildings (standable). Pure.</summary>
public static class RoadsideCrowds
{
    public const double StepM = 25, MinGapM = 60, JunctionM = 35, LandmarkM = 220;
    /// <summary>Across from the kerb: the barrier line, the front row and the gap between rows; along: a person's room and a barrier unit.</summary>
    public const double BarrierM = 0.6, FrontM = 1.25, RowM = 0.75, PersonM = 0.8, UnitM = 2.3;
    /// <summary>The handheld signs' board: its half width and its bottom and top above the ground.</summary>
    public const double SignHalfM = 0.38, SignLowM = 1.95, SignTopM = 2.45;
    /// <summary>An overhead banner's underside above the road (it must stay wholly over LaneCorridor.MaxH) and its posts' offset outside the kerb.</summary>
    public const double OverheadM = 4.6, PostM = 0.5;

    /// <summary>A cluster: the road and metres along it, the point on its centreline (BNG) and the heading there (radians, as RouteTrack:
    /// 0 north, clockwise), the kerb's offset from the centreline, the side (+1 left of travel From-To, -1 right), whether it is at a
    /// junction or on a busy street (high street or landmark), and a seed for everything random about it.</summary>
    public sealed record Site(string EdgeId, double AtM, double E, double N, double HeadingRad, double KerbM, int Side, bool Junction, bool Busy, int Seed);

    /// <summary>A placed thing: BNG (e, n) and the way it faces (or, for a barrier, runs along), radians as Site's heading.</summary>
    public readonly record struct Spot(double E, double N, double YawRad);

    /// <summary>A site laid out. Signs: the front-row people (indices into People) who hold one up. Overhead: a banner's two posts, or null.</summary>
    public sealed record Layout(List<Spot> People, List<int> Signs, List<Spot> Barriers, (Spot A, Spot B)? Overhead);

    /// <summary>How likely a station is kept: by the road's dressing, raised near a landmark and at a junction.</summary>
    public static double Chance(RoadDressing style, bool nearLandmark, bool junction)
    {
        var c = style switch { RoadDressing.Street => 0.2, RoadDressing.Mall => 0.25, RoadDressing.Park => 0.03, _ => 0.05 };
        if (nearLandmark) c = Math.Max(c, 0.4);
        return junction ? Math.Min(1, c + 0.35) : c;
    }

    /// <summary>The sites of every edge, those that <paramref name="owns"/> keeps (a chunk: the ones standing in it).</summary>
    /// <param name="landmarks">Crowd magnets (BNG centre, radius): Pedestrians.London.</param>
    public static List<Site> Sites(IReadOnlyCollection<GraphEdge> edges, Func<string, RoadDressing> style, IReadOnlyList<(double E, double N, double R)> landmarks,
        Func<double, double, bool> owns)
    {
        var degree = new Dictionary<string, int>();
        foreach (var e in edges) foreach (var node in new[] { e.From, e.To }) degree[node] = degree.GetValueOrDefault(node) + 1;
        var sites = new List<Site>();
        foreach (var e in edges)
        {
            if (e.Points.Count < 2) continue;
            var dressing = style(e.RoadName);
            var kerb = (e.WidthM > 0 ? e.WidthM : 7) / 2;
            double last = double.NegativeInfinity;
            var k = 0;
            foreach (var (at, pe, pn, heading) in Stations(e.Points, StepM))
            {
                k++;
                if (at - last < MinGapM) continue;
                var junction = at < JunctionM && degree[e.From] >= 3 || e.LengthM - at < JunctionM && degree[e.To] >= 3;
                var near = landmarks.Any(l => double.Hypot(l.E - pe, l.N - pn) < l.R + LandmarkM);
                var h = Hash(e.Id, k);
                if (Unit(h) >= Chance(dressing, near, junction)) continue;
                last = at;
                if (!owns(pe, pn)) continue;
                sites.Add(new Site(e.Id, at, pe, pn, heading, kerb, (h >> 8 & 1) == 0 ? 1 : -1, junction,
                    near || dressing is RoadDressing.Street or RoadDressing.Mall, h));
            }
        }
        return sites;
    }

    /// <summary>Points every <paramref name="stepM"/> along a polyline from half a step in: metres along, BNG (e, n), heading.</summary>
    public static IEnumerable<(double At, double E, double N, double HeadingRad)> Stations(IReadOnlyList<TrackSample> pts, double stepM)
    {
        double at = 0, next = stepM / 2;
        for (var i = 0; i + 1 < pts.Count; i++)
        {
            var (a, b) = (pts[i], pts[i + 1]);
            var len = double.Hypot(b.E - a.E, b.N - a.N);
            if (len < 1e-6) continue;
            var heading = Math.Atan2(b.E - a.E, b.N - a.N);
            for (; next <= at + len; next += stepM)
            {
                var t = (next - at) / len;
                yield return (next, a.E + (b.E - a.E) * t, a.N + (b.N - a.N) * t, heading);
            }
            at += len;
        }
    }

    /// <summary>Lays a site out for <paramref name="people"/> spectators. <paramref name="blocked"/>(e, n, r, z0, z1): would a thing r in radius
    /// standing from z0 to z1 above the road reach into a lane (LaneGuard.Blocks); <paramref name="standable"/>(e, n): off every other road
    /// and building. Whatever fails either is left out.</summary>
    public static Layout Lay(Site s, int people, Func<double, double, double, double, double, bool> blocked, Func<double, double, bool> standable)
    {
        var rng = new Random(s.Seed);
        // along (sin h, cos h); left of travel (-cos h, sin h)
        double ae = Math.Sin(s.HeadingRad), an = Math.Cos(s.HeadingRad), le = -an, ln = ae;
        (double E, double N) At(double along, double lat, int side) => (s.E + ae * along + le * lat * side, s.N + an * along + ln * lat * side);
        var rows = people > 6 ? 2 : 1;
        var perRow = Math.Max(1, (people + rows - 1) / rows);
        var half = perRow * PersonM / 2;
        var units = Math.Max(2, (int)Math.Ceiling((2 * half + 1) / UnitM));
        var face = s.HeadingRad + (s.Side > 0 ? Math.PI / 2 : -Math.PI / 2);   // toward the road from its left side: the heading turned right
        var layout = new Layout([], [], [], null);
        for (var u = 0; u < units; u++)
        {
            var (e, n) = At(-units * UnitM / 2 + (u + 0.5) * UnitM, s.KerbM + BarrierM, s.Side);
            if (!blocked(e, n, UnitM / 2, 0, 1.2) && standable(e, n)) layout.Barriers.Add(new Spot(e, n, s.HeadingRad));
        }
        if (layout.Barriers.Count == 0) return layout;   // no barrier, no crowd: nothing stands loose at a kerb
        for (var k = 0; k < people; k++)
        {
            int row = k / perRow, j = k % perRow;
            var along = -half + (j + 0.5 + 0.5 * row) * PersonM + (rng.NextDouble() - 0.5) * 0.25;
            var (e, n) = At(along, s.KerbM + FrontM + row * RowM + (rng.NextDouble() - 0.5) * 0.15, s.Side);
            var sign = row == 0 && rng.NextDouble() < 0.35;
            if (blocked(e, n, sign ? SignHalfM : 0.3, 0, sign ? SignTopM : 1.9) || !standable(e, n)) continue;
            if (sign) layout.Signs.Add(layout.People.Count);
            layout.People.Add(new Spot(e, n, face + (rng.NextDouble() - 0.5) * 0.7));
        }
        if (s.Busy && s.Seed % 5 == 0)
        {
            var (ea, na) = At(0, s.KerbM + PostM, 1); var (eb, nb) = At(0, s.KerbM + PostM, -1);
            if (!blocked(ea, na, 0.15, 0, OverheadM) && !blocked(eb, nb, 0.15, 0, OverheadM) && standable(ea, na) && standable(eb, nb))
                layout = layout with { Overhead = (new Spot(ea, na, s.HeadingRad), new Spot(eb, nb, s.HeadingRad)) };
        }
        return layout;
    }

    /// <summary>FNV-1a of the road's id and the station's number, non-negative: the same on every run and thread.</summary>
    public static int Hash(string id, int k)
    {
        var h = 2166136261u;
        foreach (var ch in id) h = (h ^ ch) * 16777619u;
        h = (h ^ (uint)k) * 16777619u;
        h ^= h >> 15; h *= 2246822519u; h ^= h >> 13;
        return (int)(h & 0x7fffffff);
    }

    static double Unit(int h) => (h & 0xffffff) / (double)0x1000000;
}
