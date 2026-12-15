using System.Text.Json;
using System.Text.Json.Serialization;

namespace OpenBike.Core.World;

/// <summary>An area's vegetation.json (tools/worldbuild/worldbuild/vegetation.py): the OSM genus of the tagged trees, keyed by their
/// world.json position, and the hedges, flowerbeds, garden squares, paved park areas, woods, scrubs and heaths as BNG lines and rings
/// (each ring's inner rings beside it: HolesOf).
/// Read once per area; read-only after, so chunk workers share it. A missing file is <see cref="Empty"/>: species by place alone, no OSM
/// hedges or beds.</summary>
public sealed class VegetationData
{
    sealed record File(Dictionary<string, double[][]>? Genera, double[][][]? Hedges, double[][][]? Flowerbeds, double[][][]? Gardens,
        [property: JsonPropertyName("flowerbed_holes")] double[][][][]? FlowerbedHoles = null,
        [property: JsonPropertyName("garden_holes")] double[][][][]? GardenHoles = null,
        [property: JsonPropertyName("paved_parks")] double[][][]? PavedParks = null,
        double[][][]? Woods = null, double[][][]? Scrubs = null, double[][][]? Heaths = null,
        [property: JsonPropertyName("wood_holes")] double[][][][]? WoodHoles = null,
        [property: JsonPropertyName("scrub_holes")] double[][][][]? ScrubHoles = null,
        [property: JsonPropertyName("heath_holes")] double[][][][]? HeathHoles = null);

    public static readonly VegetationData Empty = new(new File(null, null, null, null));
    readonly Dictionary<double[][], double[][][]> _holes = new(ReferenceEqualityComparer.Instance);

    readonly Dictionary<(long, long), string> _genus = [];
    readonly (double E0, double N0, double E1, double N1)[] _gardenBox, _pavedBox, _woodBox, _scrubBox, _heathBox;
    public IReadOnlyList<double[][]> Hedges { get; }
    public IReadOnlyList<double[][]> Flowerbeds { get; }
    public IReadOnlyList<double[][]> Gardens { get; }
    public IReadOnlyList<double[][]> PavedParks { get; }
    /// <summary>The woods (natural=wood, landuse=forest), scrub and open ground (heath, grassland, meadow), each kind's union cut to
    /// the chunks: the understorey (Planting), woodland species (TreeSite.Wood) and a heath's ground.</summary>
    public IReadOnlyList<double[][]> Woods { get; }
    public IReadOnlyList<double[][]> Scrubs { get; }
    public IReadOnlyList<double[][]> Heaths { get; }

    VegetationData(File f)
    {
        foreach (var (genus, points) in f.Genera ?? [])
            foreach (var p in points) _genus[Key(p[0], p[1])] = genus;
        Hedges = f.Hedges ?? []; Flowerbeds = f.Flowerbeds ?? []; Gardens = f.Gardens ?? [];
        _gardenBox = [.. Gardens.Select(Box)];
        PavedParks = f.PavedParks ?? []; _pavedBox = [.. PavedParks.Select(Box)];
        Woods = f.Woods ?? []; _woodBox = [.. Woods.Select(Box)];
        Scrubs = f.Scrubs ?? []; _scrubBox = [.. Scrubs.Select(Box)];
        Heaths = f.Heaths ?? []; _heathBox = [.. Heaths.Select(Box)];
        foreach (var (rings, holes) in new[] { (Flowerbeds, f.FlowerbedHoles), (Gardens, f.GardenHoles), (Woods, f.WoodHoles),
                     (Scrubs, f.ScrubHoles), (Heaths, f.HeathHoles) })
            for (var i = 0; i < Math.Min(rings.Count, holes?.Length ?? 0); i++)
                if (holes![i].Length > 0) _holes[rings[i]] = holes[i];
    }

    /// <summary>The inner rings of a flowerbed or garden ring (this data's own array, as Meeting gives it); none for an older file.</summary>
    public IReadOnlyList<double[][]> HolesOf(double[][] ring) => _holes.GetValueOrDefault(ring) ?? [];

    /// <summary>Is (e, n) in one of the ring's inner rings?</summary>
    public bool InHole(double[][] ring, double e, double n) => HolesOf(ring).Any(h => Inside(h, e, n));

    public static VegetationData Parse(string? json) => json is null ? Empty
        : new(JsonSerializer.Deserialize<File>(json, new JsonSerializerOptions { PropertyNameCaseInsensitive = true }) ?? new File(null, null, null, null));

    // world.json and vegetation.json both round a tree to the centimetre: the same position is the same key.
    static (long, long) Key(double e, double n) => ((long)Math.Round(e * 100), (long)Math.Round(n * 100));

    /// <summary>The OSM genus of the tree at exactly this world.json position, or null.</summary>
    public string? Genus(double e, double n) => _genus.GetValueOrDefault(Key(e, n));

    /// <summary>Is (e, n) inside a garden square?</summary>
    public bool InGarden(double e, double n) => In(Gardens, _gardenBox, e, n);

    /// <summary>Is (e, n) in a wood (or a forest)?</summary>
    public bool InWood(double e, double n) => In(Woods, _woodBox, e, n);

    /// <summary>Is (e, n) in scrub?</summary>
    public bool InScrub(double e, double n) => In(Scrubs, _scrubBox, e, n);

    /// <summary>Is (e, n) on a heath, grassland or meadow?</summary>
    public bool InHeath(double e, double n) => In(Heaths, _heathBox, e, n);

    bool In(IReadOnlyList<double[][]> rings, (double E0, double N0, double E1, double N1)[] boxes, double e, double n)
    {
        for (var i = 0; i < rings.Count; i++)
        {
            var b = boxes[i];
            if (e >= b.E0 && e <= b.E1 && n >= b.N0 && n <= b.N1 && Inside(rings[i], e, n) && !InHole(rings[i], e, n)) return true;
        }
        return false;
    }

    /// <summary>Is (e, n) on a paved highway area inside a park (paved_parks: landcover paints it paving, yet a park lantern stands there)?</summary>
    public bool InPavedPark(double e, double n)
    {
        for (var i = 0; i < PavedParks.Count; i++)
        {
            var b = _pavedBox[i];
            if (e >= b.E0 && e <= b.E1 && n >= b.N0 && n <= b.N1 && Inside(PavedParks[i], e, n)) return true;
        }
        return false;
    }

    /// <summary>The shapes whose bounds meet the box (a chunk's, so each shape's own placements decide which chunk builds them).</summary>
    public IEnumerable<double[][]> Meeting(IReadOnlyList<double[][]> shapes, double e0, double n0, double e1, double n1) =>
        shapes.Where(s => Box(s) is var b && b.E1 >= e0 && b.E0 <= e1 && b.N1 >= n0 && b.N0 <= n1);

    static (double E0, double N0, double E1, double N1) Box(double[][] s) => (s.Min(p => p[0]), s.Min(p => p[1]), s.Max(p => p[0]), s.Max(p => p[1]));

    /// <summary>Even-odd point in a ring (closed or not).</summary>
    public static bool Inside(IReadOnlyList<double[]> ring, double e, double n)
    {
        var inside = false;
        for (int i = 0, j = ring.Count - 1; i < ring.Count; j = i++)
            if (ring[i][1] > n != ring[j][1] > n && e < (ring[j][0] - ring[i][0]) * (n - ring[i][1]) / (ring[j][1] - ring[i][1]) + ring[i][0]) inside = !inside;
        return inside;
    }
}

/// <summary>Where the understorey goes (delivery plan C3; the game's Understorey places the meshes): clipped hedge sections along a line,
/// a garden ring's edges inset, flower bed tiles filling a bed, grass tufts beside a footpath. Pure geometry in BNG metres; the caller's
/// <c>ok</c> keeps every piece off carriageways, footpaths and water. Each shape is laid out from its own start, so a chunk keeps the
/// pieces whose centre is inside it and neighbouring chunks agree.</summary>
public static class Understorey
{
    public const double SectionM = 2, TileM = 2, TuftNearM = 0.3, TuftFarM = 1.0; // a fringe along the path edge, not weeds across the lawn
    public const double HedgeReachM = 0.5; // a hedge section's half depth (0.46 m), rounded up

    /// <summary>How far the centre of a piece reaching <paramref name="reachM"/> keeps from a line walkers follow (a footpath or a
    /// pavement's walker line): the furniture's 0.45 m beyond a walking pair's side step, so the outer walker of a pair never brushes it.</summary>
    public static double WalkClearM(double reachM) => reachM + 0.45 + Pedestrians.PairSideM;

    /// <summary>Which of a group's <paramref name="count"/> models a piece in batch cell (x, z) takes, by its hash <paramref name="h"/>
    /// (non-negative): a cell plants <paramref name="keep"/> neighbouring models of the group, chosen by the cell, and h picks among them.
    /// A cell draws one batch per model it holds, so keep 2 of six shrubs is two batches, not six; across cells every model is used.</summary>
    public static int CellPick(int count, int x, int z, int h, int keep = 2) =>
        count <= keep ? h % count : (TreeSizing.Seed(x * 97.0, z * 89.0) % count + h % keep) % count;

    /// <summary>Each segment of the line cut into equal sections of SectionM or a little less (centre, direction, length), kept where
    /// <paramref name="ok"/> holds at its centre and both ends. Where the line turns, the sections either side of the corner reach past it
    /// by <paramref name="halfDepthM"/> x tan(half the turn), so a hedge that thick closes the corner's outside instead of leaving a notch.</summary>
    public static IEnumerable<(double E, double N, double Te, double Tn, double LenM)> Sections(IReadOnlyList<double[]> line, Func<double, double, bool> ok,
        double halfDepthM = 0)
    {
        double Reach(int at) // the extension at vertex `at` (0 at the line's ends and where it runs straight on)
        {
            if (halfDepthM <= 0 || at <= 0 || at >= line.Count - 1) return 0;
            double ax = line[at][0] - line[at - 1][0], ay = line[at][1] - line[at - 1][1], bx = line[at + 1][0] - line[at][0], by = line[at + 1][1] - line[at][1];
            var turn = Math.Abs(Math.Atan2(ax * by - ay * bx, ax * bx + ay * by));
            return turn < 0.02 ? 0 : halfDepthM * Math.Tan(Math.Min(turn, Math.PI / 2) / 2); // a right angle at most: sharper turns would reach far
        }
        for (var i = 0; i + 1 < line.Count; i++)
        {
            double[] a = line[i], b = line[i + 1];
            var len = double.Hypot(b[0] - a[0], b[1] - a[1]);
            if (len < 0.5) continue;
            double te = (b[0] - a[0]) / len, tn = (b[1] - a[1]) / len;
            var count = Math.Max(1, (int)Math.Ceiling(len / SectionM - 1e-9)); // never stretched past SectionM
            var piece = len / count;
            for (var k = 0; k < count; k++)
            {
                double back = k == 0 ? Reach(i) : 0, ahead = k == count - 1 ? Reach(i + 1) : 0, mid = piece * (k + 0.5) + (ahead - back) / 2;
                double e = a[0] + te * mid, n = a[1] + tn * mid, h = (piece + back + ahead) / 2;
                if (ok(e, n) && ok(e - te * h, n - tn * h) && ok(e + te * h, n + tn * h)) yield return (e, n, te, tn, piece + back + ahead);
            }
        }
    }

    /// <summary>The ring's edges moved <paramref name="insetM"/> inwards (whichever way round it runs) and shortened as much at each end,
    /// so a rectangle gives the inset rectangle's sides; edges too short for that are left out.</summary>
    public static IEnumerable<double[][]> InsetEdges(IReadOnlyList<double[]> ring, double insetM)
    {
        double area = 0;
        for (var i = 0; i + 1 < ring.Count; i++) area += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
        var inward = area > 0 ? 1 : -1; // counter-clockwise: the inside is on the left
        for (var i = 0; i + 1 < ring.Count; i++)
        {
            double[] a = ring[i], b = ring[i + 1];
            var len = double.Hypot(b[0] - a[0], b[1] - a[1]);
            if (len <= 2 * insetM + 0.5) continue;
            double te = (b[0] - a[0]) / len, tn = (b[1] - a[1]) / len, ne = -tn * inward * insetM, nn = te * inward * insetM;
            yield return [[a[0] + ne + te * insetM, a[1] + nn + tn * insetM], [b[0] + ne - te * insetM, b[1] + nn - tn * insetM]];
        }
    }

    /// <summary>TileM tiles filling the bed on a grid square to its longest side, each wholly inside and clear of its
    /// <paramref name="holes"/>; a bed too small for one gets one at its middle, scaled down to its size (at least half a tile).</summary>
    public static IEnumerable<(double E, double N, double YawRad, double Scale)> BedTiles(IReadOnlyList<double[]> ring, IReadOnlyList<double[][]>? holes = null)
    {
        var (yaw, best) = (0.0, 0.0);
        for (var i = 0; i + 1 < ring.Count; i++)
        {
            var len = double.Hypot(ring[i + 1][0] - ring[i][0], ring[i + 1][1] - ring[i][1]);
            if (len > best) (best, yaw) = (len, Math.Atan2(ring[i + 1][1] - ring[i][1], ring[i + 1][0] - ring[i][0]));
        }
        double c = Math.Cos(yaw), s = Math.Sin(yaw), o0 = ring[0][0], o1 = ring[0][1];
        (double, double) ToBng(double u, double v) => (o0 + u * c - v * s, o1 + u * s + v * c);
        (double U, double V) Local(double[] p) => ((p[0] - o0) * c + (p[1] - o1) * s, -(p[0] - o0) * s + (p[1] - o1) * c);
        var local = ring.Select(Local).ToList();
        var holeCorners = (holes ?? []).SelectMany(h => h).Select(Local).ToList();   // a hole smaller than a tile sits between its test points
        double u0 = local.Min(p => p.Item1), u1 = local.Max(p => p.Item1), v0 = local.Min(p => p.Item2), v1 = local.Max(p => p.Item2);
        var found = false;
        const double half = TileM / 2 - 0.01;
        for (var u = u0 + TileM / 2; u <= u1 - TileM / 2 + 1e-6; u += TileM)
            for (var v = v0 + TileM / 2; v <= v1 - TileM / 2 + 1e-6; v += TileM)
            {
                if (!new[] { (0.0, 0.0), (-half, -half), (half, -half), (half, half), (-half, half) }
                        .All(d => ToBng(u + d.Item1, v + d.Item2) is var (e, n) && VegetationData.Inside(ring, e, n)
                            && holes?.Any(h => VegetationData.Inside(h, e, n)) != true)
                    || holeCorners.Any(q => Math.Abs(q.U - u) < half && Math.Abs(q.V - v) < half)) continue;
                found = true;
                var (te, tn) = ToBng(u, v);
                yield return (te, tn, yaw, 1);
            }
        if (found) yield break;
        double area = 0, ce = 0, cn = 0;
        for (var i = 0; i + 1 < ring.Count; i++)
        {
            var cross = ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
            area += cross; ce += (ring[i][0] + ring[i + 1][0]) * cross; cn += (ring[i][1] + ring[i + 1][1]) * cross;
        }
        if (Math.Abs(area) < 1e-9 || holes?.Any(h => VegetationData.Inside(h, ce / (3 * area), cn / (3 * area))) == true) yield break;
        yield return (ce / (3 * area), cn / (3 * area), yaw, Math.Clamp(Math.Sqrt(Math.Abs(area) / 2) / TileM, 0.5, 1));
    }

    /// <summary>A jittered grid over the ring, out of its <paramref name="holes"/>, within the box (a chunk's, with its margin): one
    /// point in each <paramref name="stepM"/> square of the BNG lattice, placed in its square by the square's hash, so neighbouring chunks
    /// agree on every point and each keeps the ones inside it. Hash: the point's own position seed (TreeSizing.Seed).</summary>
    public static IEnumerable<(double E, double N, int Hash)> Fill(IReadOnlyList<double[]> ring, IReadOnlyList<double[][]>? holes, double stepM,
        double e0, double n0, double e1, double n1)
    {
        double ra = Math.Max(e0, ring.Min(p => p[0])), rb = Math.Min(e1, ring.Max(p => p[0]));
        double sa = Math.Max(n0, ring.Min(p => p[1])), sb = Math.Min(n1, ring.Max(p => p[1]));
        for (var i = (long)Math.Floor(ra / stepM); i * stepM <= rb; i++)
            for (var j = (long)Math.Floor(sa / stepM); j * stepM <= sb; j++)
            {
                var h = TreeSizing.Seed(i * stepM + 0.37, j * stepM + 0.71);
                double e = (i + (h & 1023) / 1024.0) * stepM, n = (j + (h >> 10 & 1023) / 1024.0) * stepM;
                if (e < e0 || e > e1 || n < n0 || n > n1 || !VegetationData.Inside(ring, e, n)
                    || holes?.Any(q => VegetationData.Inside(q, e, n)) == true) continue;
                yield return (e, n, TreeSizing.Seed(e, n));
            }
    }

    /// <summary>Grass tufts beside a footpath: at every <paramref name="stepM"/> along it, one each side between TuftNearM and TuftFarM out
    /// and jittered along, where <paramref name="ok"/> holds. Hash: the tuft's own position seed (size, yaw, variant).</summary>
    public static IEnumerable<(double E, double N, int Hash)> Tufts(IReadOnlyList<double[]> path, double stepM, Func<double, double, bool> ok)
    {
        double next = stepM / 2;
        double run = 0;
        for (var i = 0; i + 1 < path.Count; i++)
        {
            double[] a = path[i], b = path[i + 1];
            var len = double.Hypot(b[0] - a[0], b[1] - a[1]);
            if (len < 1e-6) continue;
            double te = (b[0] - a[0]) / len, tn = (b[1] - a[1]) / len;
            for (; next < run + len; next += stepM)
            {
                double e0 = a[0] + te * (next - run), n0 = a[1] + tn * (next - run);
                foreach (var side in new[] { 1, -1 })
                {
                    var h = TreeSizing.Seed(e0 + side * 0.31, n0 - side * 0.17);
                    double off = side * (TuftNearM + (h & 1023) / 1023.0 * (TuftFarM - TuftNearM)), along = ((h >> 10 & 255) / 255.0 - 0.5) * stepM * 0.8;
                    double e = e0 + tn * off + te * along, n = n0 - te * off + tn * along;
                    if (ok(e, n)) yield return (e, n, h);
                }
            }
            run += len;
        }
    }
}
