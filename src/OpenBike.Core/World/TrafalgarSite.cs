namespace OpenBike.Core.World;

/// <summary>Trafalgar Square's solids, in the square's frame (tools/assets/trafalgar.py: x along bearing 73.3, y along 343.3, metres from
/// the column's axis, OSM 583919299), and the cuts that keep the walkers off them (FootpathNet.Roads), as PalaceSite.MemorialWalkClearing
/// does for the Victoria Memorial. Several OSM footways lie on the square's walls or cross its plinths, lamp columns, basins and the
/// column's steps; the walkers follow the heightmap, so without these cuts they walk through them. trafalgar.py builds the solids: its
/// outlines and lamp nodes are mirrored here.</summary>
public static class TrafalgarSite
{
    public const double E = 530018.74, N = 180419.57;
    const double AngleRad = 16.7 * Math.PI / 180;   // the frame's +x, anticlockwise from east
    static readonly double C = Math.Cos(AngleRad), S = Math.Sin(AngleRad);
    public static (double E, double N) Bng(double x, double y) => (E + x * C - y * S, N + x * S + y * C);
    public static (double X, double Y) Local(double e, double n) => ((e - E) * C + (n - N) * S, -(e - E) * S + (n - N) * C);

    /// <summary>A solid's footprint in the frame: a filled outline (Area) or a wall's line, a single point for a post; ReachM: how far the
    /// solid stands out beyond it (a wall's half width with its piers, a column's radius, a basin's coping).</summary>
    public sealed record Solid((double X, double Y)[] Points, bool Area, double ReachM);

    /// <summary>The solids of the models standing (HeritageDressing's names): the column's podium for nelson-column, the rest for
    /// trafalgar-square.</summary>
    public static IEnumerable<Solid> Solids(IReadOnlySet<string> models)
    {
        if (models.Contains("nelson-column")) yield return new(Podium(8.4, 1.8, 16.9), true, 1.6);   // the lowest of its four steps 1.6 m out
        if (!models.Contains("trafalgar-square")) yield break;
        foreach (var basin in Basins) yield return new(basin, true, .38);                          // the coping
        foreach (var (x, y, hx, hy) in Plinths)                                                      // the bottom course 0.4 m out
            yield return new([(x - hx, y - hy), (x + hx, y - hy), (x + hx, y + hy), (x - hx, y + hy)], true, .4);
        foreach (var wall in TerraceWalls) yield return new(wall, false, .5);                       // the piers
        foreach (var wall in SideWalls) yield return new(wall, false, .45);                         // the coping
        foreach (var (x, y, r) in Posts) yield return new([(x, y)], false, r);
    }

    /// <summary>FootpathNet.Roads entries (BNG) that cut every footpath within ReachM + FootpathNet.PadM of a solid, as a road's half
    /// width + PadM: no walker (a pair's side step off the path) comes within 0.5 m of one. An area is its outline and a hatch across
    /// it at that spacing, so a point inside is within reach of a hatch line or of the outline.</summary>
    public static IEnumerable<(double[][] Points, bool Closed, float ClearM)> WalkClearings(IReadOnlySet<string> models)
    {
        double[] B((double X, double Y) p) { var (e, n) = Bng(p.X, p.Y); return [e, n]; }
        foreach (var s in Solids(models)) {
            var clear = (float)s.ReachM + FootpathNet.PadM;
            var p = s.Points;
            yield return ([.. (p.Length == 1 ? [p[0], p[0]] : p).Select(B)], s.Area, clear);   // a post: a segment of no length
            if (!s.Area) continue;
            for (var y = p.Min(q => q.Y) + clear / 2; y < p.Max(q => q.Y); y += clear) {
                var xs = p.Select((a, i) => (a, b: p[(i + 1) % p.Length])).Where(e => e.a.Y <= y != e.b.Y <= y)
                    .Select(e => e.a.X + (y - e.a.Y) / (e.b.Y - e.a.Y) * (e.b.X - e.a.X)).Order().ToArray();
                for (var i = 0; i + 1 < xs.Length; i += 2) yield return ([B((xs[i], y)), B((xs[i + 1], y))], false, clear);
            }
        }
    }

    /// <summary>The podium's outline with its four lion plinths on the diagonals (trafalgar.py podium_outline, OSM 150920358).</summary>
    static (double X, double Y)[] Podium(double half, double arm, double end)
    {
        double a2 = arm * Math.Sqrt(2), e = end / Math.Sqrt(2), d = arm / Math.Sqrt(2);
        (double, double)[] quadrant = [(half, -(half - a2)), (half, half - a2), (e + d, e - d), (e - d, e + d)];
        return [.. Enumerable.Range(0, 4).SelectMany(k => quadrant.Select(q => k switch {
            0 => q, 1 => (-q.Item2, q.Item1), 2 => (-q.Item1, -q.Item2), _ => (q.Item2, -q.Item1) }))];
    }

    /// <summary>The fountains' lobed basins, west and east (OSM ways 95782138 and 150915494).</summary>
    static readonly (double X, double Y)[][] Basins = [
        [(-38.46, 34.69), (-38.34, 35.85), (-37.41, 37.47), (-36.22, 39.0), (-34.75, 39.66), (-33.61, 39.84), (-33.55, 43.82), (-29.63, 43.75),
         (-29.32, 45.51), (-28.27, 47.0), (-26.6, 48.22), (-24.6, 48.81), (-22.41, 48.61), (-20.3, 47.37), (-18.87, 45.62), (-18.37, 43.54),
         (-14.85, 43.48), (-14.98, 39.31), (-12.94, 38.74), (-11.27, 37.44), (-10.41, 35.63), (-10.15, 34.27), (-10.44, 32.49), (-11.63, 30.78),
         (-13.31, 29.54), (-15.16, 29.23), (-15.22, 25.58), (-19.03, 25.65), (-19.27, 23.6), (-20.21, 22.12), (-21.82, 20.98), (-23.81, 20.39),
         (-26.03, 20.68), (-28.07, 21.69), (-29.05, 23.07), (-29.56, 24.57), (-29.58, 25.85), (-33.86, 25.93), (-33.81, 28.96), (-35.36, 29.59),
         (-36.75, 30.49), (-37.87, 31.92), (-38.32, 33.56)],
        [(12.07, 34.45), (12.24, 35.48), (13.17, 37.1), (14.39, 38.54), (15.83, 39.28), (16.98, 39.46), (17.02, 43.38), (20.87, 43.31),
         (21.28, 45.14), (22.32, 46.63), (23.99, 47.84), (25.98, 48.43), (26.71, 48.37), (28.17, 48.24), (30.29, 46.99), (31.72, 45.25),
         (32.28, 43.09), (35.68, 43.03), (35.62, 38.94), (37.65, 38.36), (39.32, 37.06), (40.13, 35.48), (40.33, 34.06), (40.14, 32.35),
         (38.96, 30.41), (37.27, 29.16), (35.42, 28.87), (35.37, 25.15), (31.59, 25.22), (31.31, 23.22), (30.38, 21.75), (28.76, 20.6),
         (26.78, 20.02), (24.55, 20.3), (22.51, 21.31), (21.54, 22.68), (21.03, 24.19), (20.95, 25.41), (16.72, 25.48), (16.77, 28.58),
         (15.23, 29.22), (13.7, 30.25), (12.62, 31.95), (12.14, 33.48)],
    ];

    /// <summary>Centre and half sizes: Napier and Havelock (OSM 153342464, 153342457), the Fourth Plinth (153342477) and George IV's.</summary>
    static readonly (double X, double Y, double Hx, double Hy)[] Plinths =
        [(-40.11, 10.97, 1.25, 1.25), (40.48, 10.38, 1.25, 1.25), (-39.88, 59.5, 1.4, 2.35), (41.2, 59.5, 1.4, 2.35)];

    /// <summary>The terrace's retaining walls (OSM 267205319, 267212515) and the central stair's side walls.</summary>
    static readonly (double X, double Y)[][] TerraceWalls = [
        [(-38.48, 61.52), (-12.42, 61.3)], [(13.82, 61.17), (40.38, 61.24)], [(-12.42, 61.3), (-12.31, 71.26)], [(13.82, 61.17), (13.94, 71.03)]];

    static readonly (double X, double Y)[][] SideWalls = [
        [(-51.16, 10.93), (-51.06, 28.23), (-51.06, 45.19), (-51.01, 57.26), (-50.99, 61.88), (-50.83, 63.11), (-49.83, 65.61), (-48.5, 67.48),
         (-46.8, 69.02), (-45.25, 70.01), (-43.55, 70.71), (-41.39, 70.99), (-38.46, 71.15)],                      // OSM 221671316
        [(40.37, 70.85), (43.07, 70.63), (45.7, 70.38), (47.89, 69.58), (49.84, 68.4), (51.52, 66.69), (52.71, 64.42), (53.2, 62.59),
         (53.33, 61.38), (53.12, 55.9), (52.68, 44.64), (51.98, 27.69), (51.32, 10.55)],                           // OSM 221671318
    ];

    /// <summary>The lamps (OSM highway=street_lamp nodes): the Bude lights' granite columns, one the police box, their masts, the two
    /// standards, and the wall lamps' piers (0.5 m square).</summary>
    static readonly (double X, double Y, double R)[] Posts = [
        (-51.2, 10.9, .95), (51.3, 10.6, .95), (-38.5, 71.1, .42), (40.4, 70.9, .42), (-16.1, 16.3, .32), (17.4, 16.1, .32),
        (-12.4, 61.3, .71), (-21.3, 61.4, .71), (-30.2, 61.4, .71), (13.8, 61.2, .71), (23.0, 61.2, .71), (32.0, 61.2, .71),
        (-12.3, 71.3, .71), (13.9, 71.0, .71), (-51.1, 28.2, .71), (-51.1, 45.2, .71), (-51.0, 61.9, .71), (52.0, 27.7, .71),
        (52.7, 44.6, .71), (53.3, 61.4, .71)];
}
