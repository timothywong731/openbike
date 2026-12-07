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
