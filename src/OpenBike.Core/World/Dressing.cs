namespace OpenBike.Core.World;

/// <summary>A building a network road runs through (a chunk world.json's <c>arches</c>): its footprint, base and building height
/// (not the opening's), and where and along which heading the road passes through it (TrackSample convention: clockwise from north).</summary>
public sealed record Arch(string Id, string Name, double[][] Footprint, double BaseH, double HeightM, double E, double N, double HeadingRad,
    double ClearOpeningWidthM);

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
    public static List<ArchBlock> Blocks(Arch a, double roadH, double sinkM)
    {
        var fp = a.Footprint.Select(p => (p[0], p[1])).ToList();
        (double, double) c = (a.E, a.N), left = (-Math.Cos(a.HeadingRad), Math.Sin(a.HeadingRad));
        double half = a.ClearOpeningWidthM / 2, bottom = a.BaseH - sinkM, spring = roadH + ClearanceM;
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
}

/// <summary>How the street beside a network road is dressed (SceneryBuilder): Loop = M1's Outer Circle (park side only, as in M1);
/// Park = a park drive (furniture and kerb railings on the grass both sides); Street = a town street (lamps and bins on both
/// pavements); Mall = The Mall (lamps with flags both sides, railings on the grass).</summary>
public enum RoadDressing { Loop, Park, Street, Mall }

public static class RoadDressings
{
    // ponytail: phase 1's roads by graph road name; a per-road key in the area's TOML (graph.json) when areas multiply.
    public static RoadDressing For(string roadName) => roadName switch
    {
        "Outer Circle" => RoadDressing.Loop,
        "Baker Street" or "Orchard Street" or "Oxford Street" or "Marble Arch" or "Charing Cross" => RoadDressing.Street,
        "The Mall" => RoadDressing.Mall,
        _ => RoadDressing.Park, // the Hyde Park drives and tracks, Wellington Arch, Constitution Hill: grass only, so a town road stays bare
    };
}
