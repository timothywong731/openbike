using System.Text.Json;

namespace OpenBike.Core.World;

// W4: multi-level structures (levels.json, worldbuild/levels.py): raised decks, stairs and sunken squares, all BNG.

/// <summary>A raised walkway: its centreline, the deck-top height at each point (parallel to Line), its width and parapet kind.</summary>
public sealed record Deck(string Id, double[][] Line, double[] Top, double Width, string Parapet);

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

    LevelsData(File f)
    {
        Attribution = f.Attribution ?? [];
        Decks = (f.Decks ?? []).Where(d => d?.Line is { Length: >= 2 } && d.Top?.Length == d.Line.Length).ToArray();
        Stairs = (f.Stairs ?? []).Where(s => s?.Line is { Length: >= 2 }).ToArray();
        Sunken = (f.Sunken ?? []).Where(s => s?.Ring is { Length: >= 3 }).ToArray();
    }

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
    const double PierClearM = 2.5;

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
