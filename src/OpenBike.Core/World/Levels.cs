using System.Text.Json;

namespace OpenBike.Core.World;

// W4: multi-level structures (levels.json, worldbuild/levels.py): raised decks, stairs and sunken squares, all BNG.

/// <summary>A raised walkway, or (Kind "road", 1.4) a flyover nobody rides: its centreline, the deck-top height at each point (parallel
/// to Line), its width and parapet kind, and a road deck's lanes.</summary>
public sealed record Deck(string Id, double[][] Line, double[] Top, double Width, string Parapet, string? Kind = null, int Lanes = 0)
{
    public bool IsRoad => Kind == "road";
}

/// <summary>A flight of steps; points are [e, n, h].</summary>
public sealed record Stair(string Id, double[][] Line, double Width);

/// <summary>A sunken square: its ring, floor and street heights, and the edge treatment ("balustrade" or "wall").</summary>
public sealed record Sunken(string Id, double[][] Ring, double Floor, double Street, string Edge);

/// <summary>The area's levels.json; absent or unreadable: Empty.</summary>
public sealed class LevelsData
{
    sealed record File(string[]? Attribution, Deck[]? Decks, Stair[]? Stairs, Sunken[]? Sunken);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly LevelsData Empty = new(new File([], [], [], []));

    public IReadOnlyList<string> Attribution { get; }
    public IReadOnlyList<Deck> Decks { get; }
    public IReadOnlyList<Stair> Stairs { get; }
    public IReadOnlyList<Sunken> Sunken { get; }
    /// <summary>The OSM ways ("osm-123") the road decks carry: the chunks' ground ribbons of the same ways are left out.</summary>
    public IReadOnlySet<string> RoadDeckWays { get; }

    LevelsData(File f)
    {
        Attribution = f.Attribution ?? [];
        Decks = (f.Decks ?? []).Where(d => d?.Line is { Length: >= 2 } && d.Top?.Length == d.Line.Length).ToArray();
        Stairs = (f.Stairs ?? []).Where(s => s?.Line is { Length: >= 2 }).ToArray();
        Sunken = (f.Sunken ?? []).Where(s => s?.Ring is { Length: >= 3 }).ToArray();
        RoadDeckWays = Decks.Where(d => d.IsRoad).Select(d => d.Id).ToHashSet();
    }

    /// <summary>These levels less the decks <paramref name="drop"/> names (a model draws them: a heritage bridge's own footways).</summary>
    public LevelsData Without(Func<string, bool> drop) => new(new File([.. Attribution], [.. Decks.Where(d => !drop(d.Id))], [.. Stairs], [.. Sunken]));

    public static LevelsData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try { return JsonSerializer.Deserialize<File>(json, Options) is { } f ? new LevelsData(f) : Empty; }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }
}

public static class Levels
{
    public const double DeckDepthM = 0.6, ParapetM = 1.1, PierEveryM = 13, ClearanceM = 3.0;
    /// <summary>A road deck's slab with its edge beams (worldbuild levels.ROAD_DECK_DEPTH_M), its piers' spacing, how far a pier may
    /// move along to clear a street, a column's half side, and the deck width over which a pier stands on two columns.</summary>
    public const double RoadDeckDepthM = 1.5, RoadPierEveryM = 30, RoadPierNudgeM = 9, ColumnHalfM = 0.7, TwinColumnsM = 11;
    const double PierClearM = 2.5;

    public static double DepthM(Deck d) => d.IsRoad ? RoadDeckDepthM : DeckDepthM;

    /// <summary>The point-index ranges (From, To) of maximal runs of consecutive segments whose midpoints fall in [e0,e1) x [n0,n1);
    /// segment i joins points i and i+1. Each segment belongs to exactly one chunk.</summary>
    public static IEnumerable<(int From, int To)> Segments(double[][] line, double e0, double n0, double e1, double n1)
    {
        var start = -1;
        for (var i = 0; i + 1 < line.Length; i++)
        {
            double me = (line[i][0] + line[i + 1][0]) / 2, mn = (line[i][1] + line[i + 1][1]) / 2;
            if (me >= e0 && me < e1 && mn >= n0 && mn < n1) { if (start < 0) start = i; }
            else if (start >= 0) { yield return (start, i); start = -1; }
        }
        if (start >= 0) yield return (start, line.Length - 1);
    }

    /// <summary>Does the soffit (deck top less its depth) stand ClearanceM above the road?</summary>
    public static bool ClearsRoad(double deckTop, double roadH) => deckTop - DeckDepthM - roadH >= ClearanceM;

    /// <summary>Pier feet every PierEveryM of arc length from the start (none added at the end), each with its interpolated deck top,
    /// skipping any whose point or 2.5 m ring (8 probes) touches a carriageway.</summary>
    public static IEnumerable<(double E, double N, double Top)> Piers(Deck d, Func<double, double, bool> onCarriageway)
    {
        var line = d.Line;
        double next = 0, run = 0;
        for (var i = 0; i + 1 < line.Length; i++)
        {
            double de = line[i + 1][0] - line[i][0], dn = line[i + 1][1] - line[i][1], len = Math.Sqrt(de * de + dn * dn);
            while (next <= run + len + 1e-9)
            {
                var t = len < 1e-9 ? 0 : Math.Clamp((next - run) / len, 0, 1);
                double e = line[i][0] + de * t, n = line[i][1] + dn * t;
                if (!Blocked(e, n, onCarriageway)) yield return (e, n, d.Top[i] + (d.Top[i + 1] - d.Top[i]) * t);
                next += PierEveryM;
            }
            run += len;
        }
    }

    /// <summary>A road deck's piers: one every RoadPierEveryM from half that in, each moved up to RoadPierNudgeM along (3 m steps,
    /// nearest first) to where at least one of its columns clears every carriageway (Blocked: the column's 2.5 m ring), else left out.
    /// A deck wider than TwinColumnsM stands on two columns 2.5 m in from its edges, a narrower one on one in the middle (a hammerhead);
    /// only the clear columns are kept. Along: the deck's unit direction there (e, n).</summary>
    public static IEnumerable<(double E, double N, double Top, double AlongE, double AlongN, (double E, double N)[] Columns)> RoadPiers(
        Deck d, Func<double, double, bool> onCarriageway)
    {
        var line = d.Line;
        var cum = new double[line.Length];
        for (var i = 1; i < line.Length; i++) cum[i] = cum[i - 1] + double.Hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]);
        var length = cum[^1];
        double[] across = d.Width > TwinColumnsM ? [-(d.Width / 2 - 2.5), d.Width / 2 - 2.5] : [0];
        for (var s = RoadPierEveryM / 2; s < length - RoadPierEveryM / 4; s += RoadPierEveryM)
            foreach (var nudge in new double[] { 0, 3, -3, 6, -6, 9, -9 })
            {
                var at = Math.Clamp(s + nudge, 0, length);
                var i = Math.Clamp(Array.BinarySearch(cum, at) is var k && k < 0 ? ~k - 1 : k, 0, line.Length - 2);
                double de = line[i + 1][0] - line[i][0], dn = line[i + 1][1] - line[i][1], len = Math.Max(double.Hypot(de, dn), 1e-9);
                var t = Math.Clamp((at - cum[i]) / len, 0, 1);
                double e = line[i][0] + de * t, n = line[i][1] + dn * t, ue = de / len, un = dn / len;
                var cols = across.Select(o => (E: e - un * o, N: n + ue * o)).Where(c => !Blocked(c.E, c.N, onCarriageway)).ToArray();
                if (cols.Length == 0) continue;
                yield return (e, n, d.Top[i] + (d.Top[i + 1] - d.Top[i]) * t, ue, un, cols);
                break;
            }
    }

    static bool Blocked(double e, double n, Func<double, double, bool> on)
    {
        if (on(e, n)) return true;
        for (var k = 0; k < 8; k++)
        {
            var a = k * Math.PI / 4;
            if (on(e + PierClearM * Math.Cos(a), n + PierClearM * Math.Sin(a))) return true;
        }
        return false;
    }
}
