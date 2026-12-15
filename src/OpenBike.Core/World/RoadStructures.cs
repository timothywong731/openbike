using System.Text.Json;

namespace OpenBike.Core.World;

// 1.4: what carries, crosses and lines the ridden roads (road_structures.json, worldbuild/road_structures.py), all BNG [e, n, h].

/// <summary>A ridden road's own deck (a bridge, a viaduct, a podium): its centreline at road height, the half width to its parapets,
/// the ground under each point (null where the LiDAR has none), the slab's depth, its parapet (concrete, brick or steel), what it spans
/// (water, railway, road, ground), whether each end is an abutment (false: the deck runs on into the next edge's), pier positions
/// (indices into Line) and per point whether the parapets stand there (false where the lane rule or a junction cuts them).</summary>
public sealed record RoadDeck(string Id, string Edge, double[][] Line, double Half, double?[] Ground, double Depth, string Parapet,
    string Over, bool[] Ends, int[] Piers, bool[] Rails);

/// <summary>A railway's or another road's bridge over a ridden road: its line along the road (at road height), the structure's top and
/// soffit, the half width at which its abutment (portal) walls stand, how far its deck reaches either side, what it carries, its parapet.</summary>
public sealed record RoadSpan(string Id, string Edge, double[][] Line, double Top, double Soffit, double Walls, double Reach, string Over,
    string Parapet);

/// <summary>A barrier along a ridden road: W-beam (wbeam) at a verge, or a concrete step barrier (step) on a central reservation.
/// Line: its traffic face, at road height. Side: which side of the edge (left, right: of its point order). Road: which way its traffic
/// face looks (left, right of the line's direction; both for a step barrier).</summary>
public sealed record RoadBarrier(string Id, string Edge, string Kind, string Side, double[][] Line, string Road);

/// <summary>A cutting's retaining wall: its foot along the kerb side (at road height) and its top height per point.</summary>
public sealed record RoadWall(string Id, string Edge, string Side, double[][] Line, double[] Top, string Kind);

/// <summary>An embankment's toe (at ground height): the shrub fringe's line.</summary>
public sealed record RoadBank(string Id, string Edge, string Side, double[][] Toe);

/// <summary>The area's road_structures.json; absent or unreadable: Empty.</summary>
public sealed class RoadStructuresData
{
    sealed record File(string[]? Attribution, RoadDeck[]? Decks, RoadSpan[]? Spans, RoadBarrier[]? Barriers, RoadWall[]? Walls, RoadBank[]? Banks);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly RoadStructuresData Empty = new(new File([], [], [], [], [], []));

    public IReadOnlyList<string> Attribution { get; }
    public IReadOnlyList<RoadDeck> Decks { get; }
    public IReadOnlyList<RoadSpan> Spans { get; }
    public IReadOnlyList<RoadBarrier> Barriers { get; }
    public IReadOnlyList<RoadWall> Walls { get; }
    public IReadOnlyList<RoadBank> Banks { get; }
    public bool Any => Decks.Count + Spans.Count + Barriers.Count + Walls.Count + Banks.Count > 0;

    RoadStructuresData(File f)
    {
        static bool Line(double[][]? l) => l is { Length: >= 2 } && l.All(p => p is { Length: >= 3 });
        Attribution = f.Attribution ?? [];
        Decks = [.. (f.Decks ?? []).Where(d => Line(d?.Line) && d!.Ground?.Length == d.Line.Length && d.Rails?.Length == d.Line.Length && d.Ends is { Length: 2 })
            .Select(d => d with { Piers = [.. (d.Piers ?? []).Where(i => i > 0 && i < d.Line.Length - 1)] })];
        Spans = [.. (f.Spans ?? []).Where(s => Line(s?.Line) && s!.Soffit < s.Top)];
        Barriers = [.. (f.Barriers ?? []).Where(b => Line(b?.Line) && b!.Kind is "wbeam" or "step")];
        Walls = [.. (f.Walls ?? []).Where(w => Line(w?.Line) && w!.Top?.Length == w.Line.Length)];
        Banks = [.. (f.Banks ?? []).Where(b => Line(b?.Toe))];
    }

    public static RoadStructuresData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try { return JsonSerializer.Deserialize<File>(json, Options) is { } f ? new RoadStructuresData(f) : Empty; }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }

    /// <summary>Whose midpoint lies in [e0, e1) x [n0, n1): each piece is built by one chunk, never twice.</summary>
    public static bool Holds(double[][] line, double e0, double n0, double e1, double n1)
    {
        var m = line[line.Length / 2];
        return m[0] >= e0 && m[0] < e1 && m[1] >= n0 && m[1] < n1;
    }

    /// <summary>The pieces of a run along <paramref name="line"/>: each its start and end [e, n, h], units <paramref name="pieceM"/>
    /// long end to end (the last one shortened), or, given <paramref name="endM"/> and room for both, an end piece that long first and
    /// last with the units between.</summary>
    public static List<(double[] A, double[] B)> Pieces(double[][] line, double pieceM, double endM = 0)
    {
        var s = new double[line.Length];
        for (var i = 1; i < line.Length; i++) s[i] = s[i - 1] + Math.Sqrt(Sq(line[i][0] - line[i - 1][0]) + Sq(line[i][1] - line[i - 1][1]));
        var total = s[^1];
        var ends = endM > 0 && total >= 2 * endM + pieceM;
        double from = ends ? endM : 0, to = ends ? total - endM : total;
        var out_ = new List<(double[], double[])>();
        if (ends) out_.Add((At(line, s, 0), At(line, s, endM)));
        for (var at = from; at < to - 0.05; at += pieceM)
            out_.Add((At(line, s, at), At(line, s, Math.Min(at + pieceM, to))));
        if (ends) out_.Add((At(line, s, to), At(line, s, total)));
        return out_;
    }

    static double Sq(double v) => v * v;

    static double[] At(double[][] line, double[] s, double at)
    {
        var i = Array.BinarySearch(s, at);
        if (i >= 0) return line[i];
        i = ~i;
        if (i <= 0) return line[0];
        if (i >= s.Length) return line[^1];
        var t = (at - s[i - 1]) / Math.Max(1e-9, s[i] - s[i - 1]);
        return [.. Enumerable.Range(0, 3).Select(k => line[i - 1][k] + (line[i][k] - line[i - 1][k]) * t)];
    }
}
