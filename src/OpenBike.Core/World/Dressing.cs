namespace OpenBike.Core.World;

/// <summary>A building a network road runs through (a chunk world.json's <c>arches</c>): its footprint, base and building height
/// (not the opening's), and where and along which heading the road passes through it (TrackSample convention: clockwise from north).</summary>
public sealed record Arch(string Id, string Name, double[][] Footprint, double BaseH, double HeightM, double E, double N, double HeadingRad,
    double ClearOpeningWidthM, double[][][]? Piers = null);

/// <summary>One piece of an arch: a footprint polygon (BNG e, n) extruded from Bottom to Top (m). Capped below when it hangs over the opening.</summary>
public sealed record ArchBlock(double[][] Polygon, double Bottom, double Top, bool Overhead);

/// <summary>An arch cut from its footprint: a straight passage at (e, n) along the heading, the opening's width wide and clear for
/// ClearanceM above the road, then a stepped round head where the building is tall enough, and a lintel over it.</summary>
public static class ArchGeometry
{
    public const double ClearanceM = 6, LintelM = 1.2;
    const int HeadSteps = 3;

    /// <param name="roadH">The road's height at the passage.</param>
    /// <param name="sinkM">How far below the base the piers start (as buildings do, so a sloping street never shows a gap).</param>
    /// <param name="halfM">The opening's half width when wider than the arch's own (OpeningHalfM).</param>
    public static List<ArchBlock> Blocks(Arch a, double roadH, double sinkM, double halfM = 0)
    {
        if (a.Piers is { } piers)
        {
            // A flat occupied floor across a curved passage. The two sides follow the actual kerb lines.
            double underside = roadH + 5;
            var wings = piers.Select(p => new ArchBlock(p, Math.Min(a.BaseH, roadH) - sinkM, underside, false));
            return [.. wings, new(a.Footprint, underside, Math.Max(a.BaseH + a.HeightM, underside + LintelM), true)];
        }
        var fp = a.Footprint.Select(p => (p[0], p[1])).ToList();
        (double, double) c = (a.E, a.N), left = (-Math.Cos(a.HeadingRad), Math.Sin(a.HeadingRad));
        double half = Math.Max(a.ClearOpeningWidthM / 2, halfM), bottom = a.BaseH - sinkM, spring = roadH + ClearanceM;
        double top = Math.Max(a.BaseH + a.HeightM, spring + LintelM);
        var crown = Math.Min(spring + half, top - LintelM); // a round head where there is room for one (a metre or more)
        if (crown < spring + 1) crown = spring;
        var blocks = new List<ArchBlock>();
        void Add(IEnumerable<List<(double, double)>> polys, double b, double t, bool over) =>
            blocks.AddRange(polys.Select(p => new ArchBlock([.. p.Select(q => new[] { q.Item1, q.Item2 })], b, t, over)));
        // Beside the passage: full height. The passage runs straight through the whole footprint, open below the head.
        Add(Clip(fp, c, left, half), bottom, top, false);
        Add(Clip(fp, c, (-left.Item1, -left.Item2), half), bottom, top, false);
        var passage = Clip(fp, c, left, -half).SelectMany(p => Clip(p, c, (-left.Item1, -left.Item2), -half)).ToList();
        Add(passage, crown, top, true);
        for (var k = 0; k < HeadSteps && crown > spring; k++)
        {   // the head: each step's band is filled outside the (elliptical) arc at the band's middle height
            double b0 = spring + (crown - spring) * k / HeadSteps, b1 = spring + (crown - spring) * (k + 1) / HeadSteps;
            var y = ((b0 + b1) / 2 - spring) / (crown - spring);
            var hw = half * Math.Sqrt(1 - y * y);
            foreach (var p in passage)
            {
                Add(Clip(p, c, left, hw), b0, b1, true);
                Add(Clip(p, c, (-left.Item1, -left.Item2), hw), b0, b1, true);
            }
        }
        return blocks;
    }

    /// <summary>The opening's half width for a road <paramref name="roadWidthM"/> wide along <paramref name="road"/>: the arch's own, or
    /// wider where the centreline strays off the passage's axis inside the footprint (or within half the road's width of it), so the road's
    /// whole width, and 0.1 m, runs through.</summary>
    public static double OpeningHalfM(Arch a, IEnumerable<(double E, double N)> road, double roadWidthM)
    {
        var fp = a.Footprint.Select(p => (p[0], p[1])).ToList();
        double le = -Math.Cos(a.HeadingRad), ln = Math.Sin(a.HeadingRad), half = a.ClearOpeningWidthM / 2;
        foreach (var (e, n) in road)
            if (Inside(fp, e, n) || Enumerable.Range(0, fp.Count).Min(i => SegDist(fp[i], fp[(i + 1) % fp.Count], e, n)) < roadWidthM / 2)
                half = Math.Max(half, Math.Abs((e - a.E) * le + (n - a.N) * ln) + roadWidthM / 2 + 0.1);
        return half;
    }

    static bool Inside(List<(double E, double N)> poly, double e, double n)
    {
        var inside = false;
        for (int i = 0, j = poly.Count - 1; i < poly.Count; j = i++)
            if (poly[i].N > n != poly[j].N > n && e < (poly[j].E - poly[i].E) * (n - poly[i].N) / (poly[j].N - poly[i].N) + poly[i].E) inside = !inside;
        return inside;
    }

    internal static double SegDist((double E, double N) a, (double E, double N) b, double e, double n)
    {
        double de = b.E - a.E, dn = b.N - a.N, len2 = de * de + dn * dn;
        var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - a.E) * de + (n - a.N) * dn) / len2, 0, 1);
        return double.Hypot(e - a.E - de * t, n - a.N - dn * t);
    }

    /// <summary>The parts of a simple polygon on the far side of the line <paramref name="off"/> m from <paramref name="c"/> along the
    /// unit normal <paramref name="nrm"/> (where (p - c)·nrm &gt; off): one polygon per part, as a cut through a non-convex shape can give several.</summary>
    public static List<List<(double, double)>> Clip(IReadOnlyList<(double E, double N)> poly, (double E, double N) c, (double E, double N) nrm, double off)
    {
        double S(int i) => (poly[i].E - c.E) * nrm.E + (poly[i].N - c.N) * nrm.N - off;
        var n = poly.Count;
        var s = Enumerable.Range(0, n).Select(S).ToArray();
        if (s.Any(v => v == 0)) { off += 1e-9; s = Enumerable.Range(0, n).Select(S).ToArray(); } // no vertex exactly on the line
        if (s.All(v => v > 0)) return [[.. poly]];
        if (s.All(v => v < 0)) return [];
        // The boundary of the kept part, with the crossings marked: +1 = the boundary enters the kept side, -1 = it leaves.
        var ring = new List<((double E, double N) P, int Cross)>();
        for (var i = 0; i < n; i++)
        {
            int j = (i + 1) % n;
            if (s[i] > 0) ring.Add((poly[i], 0));
            if (s[i] > 0 != s[j] > 0)
            {
                var t = s[i] / (s[i] - s[j]);
                ring.Add(((poly[i].E + (poly[j].E - poly[i].E) * t, poly[i].N + (poly[j].N - poly[i].N) * t), s[i] > 0 ? -1 : 1));
            }
        }
        // Along the line the crossings pair up into the stretches inside the polygon: each leaves the kept side at one end and comes
        // back at the other, so a part's outline runs from a leaving crossing along the line to its partner.
        var along = ring.Select((r, i) => (i, r)).Where(x => x.r.Cross != 0).OrderBy(x => x.r.P.E * -nrm.N + x.r.P.N * nrm.E).Select(x => x.i).ToList();
        var next = new Dictionary<int, int>();
        for (var k = 0; k + 1 < along.Count; k += 2)
            if (ring[along[k]].Cross < 0) next[along[k]] = along[k + 1]; else next[along[k + 1]] = along[k];
        var done = new bool[ring.Count];
        var parts = new List<List<(double, double)>>();
        for (var start = 0; start < ring.Count; start++)
        {
            if (done[start] || ring[start].Cross != 1) continue;
            var part = new List<(double, double)>();
            for (var i = start; !done[i];)
            {
                done[i] = true; part.Add(ring[i].P);
                i = ring[i].Cross < 0 ? next[i] : (i + 1) % ring.Count;
            }
            parts.Add(part);
        }
        return parts;
    }
}

/// <summary>A landmark placed by the area, not by a chunk, so it shows from anywhere within RangeM of it (BNG e, n; base H; yaw in
/// Godot's frame).</summary>
public sealed record Landmark(string Name, double E, double N, double H, double YawRad, double RangeM);

public static class Landmarks
{
    /// <summary>London's: the M1 dressing, where the regents_park build puts it (OSM ways 5022282 and 5983916, footprint centre and
    /// long-edge yaw; the aviary at its fixed point, on the DTM). The BT Tower is a skyline mark (no fog): seen to the camera's far plane.</summary>
    // ponytail: phase 1's three, measured once from the regents_park build; a pipeline landmarks file when more areas need them.
    public static readonly Landmark[] London =
    [
        new("BTTower", 529225.5484210526, 181922.27105263158, 25.991, 0, 6000),
        new("LondonCentralMosque", 527370.9015789474, 182716.6952631579, 30.382, -1.0894168824134192, 1500),
        new("SnowdonAviary", 527985, 183645, 35.12981414794922, 0, 1500),
    ];

    /// <summary>Is it within its view range of a rider at (e, n)?</summary>
    public static bool InView(Landmark l, double e, double n) => double.Hypot(l.E - e, l.N - n) <= l.RangeM;

    /// <summary>The height a landmark stands at: its own base where a chunk covers it (that chunk's ground is there when it is near), else
    /// on the far ground (<paramref name="farHeight"/>): the lowest of it under the landmark's middle and 6 m round, so it never floats.</summary>
    public static double Base(Landmark l, IEnumerable<ChunkInfo> chunks, Func<double, double, double>? farHeight) =>
        farHeight is null || chunks.Any(c => c.DistanceM(l.E, l.N) == 0) ? l.H
            : new[] { (0, 0), (6, 0), (-6, 0), (0, 6), (0, -6) }.Min(d => farHeight(l.E + d.Item1, l.N + d.Item2));
}

/// <summary>How the street beside a network road is dressed (SceneryBuilder): Loop = M1's Outer Circle (park side only, as in M1);
/// Park = a park drive (furniture and kerb railings on the grass both sides); Street = a town street (lamps and bins on both
/// pavements); Mall = The Mall (lamps with flags both sides, railings on the grass); Town = any other town road: the park's kit on its
/// grass verges, as Park, and on its pavements the street rules' lamps, bins and kit (StreetRules, furniture 1.4).</summary>
public enum RoadDressing { Loop, Park, Street, Mall, Town }

public static class RoadDressings
{
    // ponytail: phase 1's roads by graph road name; a per-road key in the area's TOML (graph.json) when areas multiply.
    public static RoadDressing For(string roadName) => roadName switch
    {
        "Outer Circle" => RoadDressing.Loop,
        "Baker Street" or "Orchard Street" or "Oxford Street" or "Marble Arch" or "Charing Cross"
            or "Ealing Broadway" or "Uxbridge Road" or "Acton High Street" or "The Vale" or "Holland Park Roundabout"
            or "Holland Park Avenue" or "Notting Hill Gate" or "Bayswater Road"
            or "Regent Street" or "Pall Mall" or "Portland Place" => RoadDressing.Street,
        "The Mall" => RoadDressing.Mall,
        // the park drives and tracks: Hyde Park's and Kensington Gardens', Regent's Inner Circle, Battersea Park's, Richmond Park's
        "West Carriage Drive" or "North Carriage Drive" or "South Carriage Drive" or "Serpentine Road" or "Rotten Row" or "The Broad Walk"
            or "The Broadwalk" or "Mount Walk" or "Cumberland Gate" or "Constitution Hill" or "Wellington Arch" or "Inner Circle"
            or "Carriage Drive North" or "Queen's Ride" or "The Tamsin Trail" or "Sawyer's Hill" or "Broomfield Hill" => RoadDressing.Park,
        _ => RoadDressing.Town, // furniture 1.4: a town road was "Park" by default and stayed bare off the grass (plan §1)
    };
}

/// <summary>Polylines (BNG e, n) each with a reach (a carriageway's half width; a footpath's 0), hashed in 10 m cells: is a point within a
/// line's reach plus a margin? Lines carry a tag, so a road's own furniture can skip its own road. Built off the main thread, read after.</summary>
public sealed class LineIndex
{
    const double Cell = 10;
    readonly List<(double Ae, double An, double Be, double Bn, double Reach, int Tag)> _segs = [];
    readonly Dictionary<(int, int), List<int>> _cells = [];
    double _maxReach;

    static int Key(double v) => (int)Math.Floor(v / Cell);

    public LineIndex Add(IReadOnlyList<double[]> pts, double reachM, int tag = -1)
    {
        for (var i = 0; i + 1 < pts.Count; i++)
        {
            double[] a = pts[i], b = pts[i + 1];
            var k = _segs.Count; _segs.Add((a[0], a[1], b[0], b[1], reachM, tag));
            for (var x = Key(Math.Min(a[0], b[0])); x <= Key(Math.Max(a[0], b[0])); x++)
                for (var y = Key(Math.Min(a[1], b[1])); y <= Key(Math.Max(a[1], b[1])); y++)
                {
                    if (!_cells.TryGetValue((x, y), out var l)) _cells[(x, y)] = l = [];
                    l.Add(k);
                }
        }
        _maxReach = Math.Max(_maxReach, reachM);
        return this;
    }

    /// <summary>Is (e, n) within some line's reach plus <paramref name="marginM"/>, other than the lines tagged <paramref name="except"/>?</summary>
    public bool Near(double e, double n, double marginM, int except = int.MinValue) => Near(e, n, marginM, t => t != except);

    /// <summary>Is (e, n) within the reach plus <paramref name="marginM"/> of some line whose tag passes <paramref name="include"/>?</summary>
    public bool Near(double e, double n, double marginM, Func<int, bool> include)
    {
        var r = (int)Math.Ceiling((_maxReach + marginM) / Cell);
        int cx = Key(e), cy = Key(n);
        for (var dx = -r; dx <= r; dx++)
            for (var dy = -r; dy <= r; dy++)
                if (_cells.TryGetValue((cx + dx, cy + dy), out var l))
                    foreach (var k in l)
                    {
                        var (ae, an, be, bn, reach, tag) = _segs[k];
                        if (!include(tag)) continue;
                        double de = be - ae, dn = bn - an, len2 = de * de + dn * dn;
                        var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - ae) * de + (n - an) * dn) / len2, 0, 1);
                        if (double.Hypot(e - ae - de * t, n - an - dn * t) <= reach + marginM) return true;
                    }
        return false;
    }

    /// <summary>The line nearest (e, n) within <paramref name="maxM"/> of its centre: the closest point on it, the segment's unit
    /// direction, the distance, its reach and tag; null when none is that near.</summary>
    public (double Pe, double Pn, double Te, double Tn, double D, double Reach, int Tag)? Nearest(double e, double n, double maxM)
    {
        (double, double, double, double, double, double, int)? best = null;
        var r = (int)Math.Ceiling(maxM / Cell);
        int cx = Key(e), cy = Key(n);
        var seen = new HashSet<int>();
        for (var dx = -r; dx <= r; dx++)
            for (var dy = -r; dy <= r; dy++)
                if (_cells.TryGetValue((cx + dx, cy + dy), out var l))
                    foreach (var k in l)
                    {
                        if (!seen.Add(k)) continue;
                        var (ae, an, be, bn, reach, tag) = _segs[k];
                        double de = be - ae, dn = bn - an, len = Math.Sqrt(de * de + dn * dn);
                        if (len < 1e-9) continue;
                        var t = Math.Clamp(((e - ae) * de + (n - an) * dn) / (len * len), 0, 1);
                        double pe = ae + de * t, pn = an + dn * t, d = double.Hypot(e - pe, n - pn);
                        if (d <= maxM && (best is null || d < best.Value.Item5)) best = (pe, pn, de / len, dn / len, d, reach, tag);
                    }
        return best;
    }
}

/// <summary>Railings along a park road's kerb, in SectionM sections, clear of the road's ends (its junctions) by EndM, and with a gap of
/// GapM or more either side of every footpath that meets or crosses the kerb line, so walkers on the paths never walk through one.</summary>
public static class KerbRailings
{
    public const double SectionM = 2, EndM = 15, GapM = 1.5;

    /// <summary>The section centres (and the road's direction there) of a railing <paramref name="offM"/> to side <paramref name="side"/>
    /// (1 = right of the points' order) of a road, where <paramref name="ok"/>(e, n) holds (grass, no OSM railing near...) and no
    /// <paramref name="paths"/> line comes within GapM of the section.</summary>
    public static IEnumerable<(double E, double N, double Te, double Tn)> Sections(double[][] pts, double offM, int side, Func<double, double, bool> ok, LineIndex? paths)
    {
        double len = 0;
        for (var i = 0; i + 1 < pts.Length; i++) len += double.Hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
        double dist = 0, next = EndM;
        for (var i = 0; i + 1 < pts.Length; i++)
        {
            double[] a = pts[i], b = pts[i + 1];
            var seg = double.Hypot(b[0] - a[0], b[1] - a[1]);
            if (seg < 1e-4) continue;
            double te = (b[0] - a[0]) / seg, tn = (b[1] - a[1]) / seg;
            for (; next < Math.Min(dist + seg, len - EndM); next += SectionM)
            {
                var f = next - dist;
                double e = a[0] + te * f + tn * (side * offM), n = a[1] + tn * f - te * (side * offM);
                if (ok(e, n) && paths?.Near(e, n, GapM + SectionM / 2) != true) yield return (e, n, te, tn); // a section reaches 1 m each way
            }
            dist += seg;
        }
    }
}
