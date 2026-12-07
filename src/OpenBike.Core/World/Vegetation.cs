using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>An area's vegetation.json (tools/worldbuild/worldbuild/vegetation.py): the OSM genus of the tagged trees, keyed by their
/// world.json position, and the hedges, flowerbeds and garden squares as BNG lines and rings. Read once per area; read-only after, so
/// chunk workers share it. A missing file is <see cref="Empty"/>: species by place alone, no OSM hedges or beds.</summary>
public sealed class VegetationData
{
    sealed record File(Dictionary<string, double[][]>? Genera, double[][][]? Hedges, double[][][]? Flowerbeds, double[][][]? Gardens);

    public static readonly VegetationData Empty = new(new File(null, null, null, null));

    readonly Dictionary<(long, long), string> _genus = [];
    readonly (double E0, double N0, double E1, double N1)[] _gardenBox;
    public IReadOnlyList<double[][]> Hedges { get; }
    public IReadOnlyList<double[][]> Flowerbeds { get; }
    public IReadOnlyList<double[][]> Gardens { get; }

    VegetationData(File f)
    {
        foreach (var (genus, points) in f.Genera ?? [])
            foreach (var p in points) _genus[Key(p[0], p[1])] = genus;
        Hedges = f.Hedges ?? []; Flowerbeds = f.Flowerbeds ?? []; Gardens = f.Gardens ?? [];
        _gardenBox = [.. Gardens.Select(Box)];
    }

    public static VegetationData Parse(string? json) => json is null ? Empty
        : new(JsonSerializer.Deserialize<File>(json, new JsonSerializerOptions { PropertyNameCaseInsensitive = true }) ?? new File(null, null, null, null));

    // world.json and vegetation.json both round a tree to the centimetre: the same position is the same key.
    static (long, long) Key(double e, double n) => ((long)Math.Round(e * 100), (long)Math.Round(n * 100));

    /// <summary>The OSM genus of the tree at exactly this world.json position, or null.</summary>
    public string? Genus(double e, double n) => _genus.GetValueOrDefault(Key(e, n));

    /// <summary>Is (e, n) inside a garden square?</summary>
    public bool InGarden(double e, double n)
    {
        for (var i = 0; i < Gardens.Count; i++)
        {
            var b = _gardenBox[i];
            if (e >= b.E0 && e <= b.E1 && n >= b.N0 && n <= b.N1 && Inside(Gardens[i], e, n)) return true;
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

    /// <summary>Each segment of the line cut into equal sections of SectionM or a little less (centre, direction, length), kept where
    /// <paramref name="ok"/> holds at its centre and both ends.</summary>
    public static IEnumerable<(double E, double N, double Te, double Tn, double LenM)> Sections(IReadOnlyList<double[]> line, Func<double, double, bool> ok)
    {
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
                double e = a[0] + te * piece * (k + 0.5), n = a[1] + tn * piece * (k + 0.5), h = piece / 2;
                if (ok(e, n) && ok(e - te * h, n - tn * h) && ok(e + te * h, n + tn * h)) yield return (e, n, te, tn, piece);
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

    /// <summary>TileM tiles filling the bed on a grid square to its longest side, each wholly inside; a bed too small for one gets one at
    /// its middle, scaled down to its size (at least half a tile).</summary>
    public static IEnumerable<(double E, double N, double YawRad, double Scale)> BedTiles(IReadOnlyList<double[]> ring)
    {
        var (yaw, best) = (0.0, 0.0);
        for (var i = 0; i + 1 < ring.Count; i++)
        {
            var len = double.Hypot(ring[i + 1][0] - ring[i][0], ring[i + 1][1] - ring[i][1]);
            if (len > best) (best, yaw) = (len, Math.Atan2(ring[i + 1][1] - ring[i][1], ring[i + 1][0] - ring[i][0]));
        }
        double c = Math.Cos(yaw), s = Math.Sin(yaw), o0 = ring[0][0], o1 = ring[0][1];
        (double, double) ToBng(double u, double v) => (o0 + u * c - v * s, o1 + u * s + v * c);
        var local = ring.Select(p => ((p[0] - o0) * c + (p[1] - o1) * s, -(p[0] - o0) * s + (p[1] - o1) * c)).ToList();
        double u0 = local.Min(p => p.Item1), u1 = local.Max(p => p.Item1), v0 = local.Min(p => p.Item2), v1 = local.Max(p => p.Item2);
        var found = false;
        const double half = TileM / 2 - 0.01;
        for (var u = u0 + TileM / 2; u <= u1 - TileM / 2 + 1e-6; u += TileM)
            for (var v = v0 + TileM / 2; v <= v1 - TileM / 2 + 1e-6; v += TileM)
            {
                if (!new[] { (0.0, 0.0), (-half, -half), (half, -half), (half, half), (-half, half) }
                        .All(d => ToBng(u + d.Item1, v + d.Item2) is var (e, n) && VegetationData.Inside(ring, e, n))) continue;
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
        if (Math.Abs(area) < 1e-9) yield break;
        yield return (ce / (3 * area), cn / (3 * area), yaw, Math.Clamp(Math.Sqrt(Math.Abs(area) / 2) / TileM, 0.5, 1));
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
