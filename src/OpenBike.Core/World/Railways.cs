using System.Text.Json;

namespace OpenBike.Core.World;

// 1.4: the open-air railways (railways.json, worldbuild/railways.py), all BNG [e, n, h]; h on a line is the rail head.

/// <summary>A run of one OSM railway way of one kind (surface, embankment, cutting, viaduct-brick, viaduct-concrete, girder): its
/// centreline at rail-head height, the ground under each point, its track count, gauge and spacing, its electrification (ole, 4th, 3rd,
/// ole+3rd, none), whether a lineside fence stands left and right, the ridden road's span carrying it (null: none) and its level
/// crossings (metres along Line).</summary>
public sealed record RailLine(string Id, long Way, string Kind, string Rail, int Tracks, double Gauge, double Spacing, string Elec,
    bool[] Fence, double[][] Line, double[] Ground, string? Span = null, double[]? Level = null)
{
    public bool Elevated => Kind is "viaduct-brick" or "viaduct-concrete" or "girder";
    /// <summary>The centrelines of its tracks across it (offsets left of Line, metres).</summary>
    public double[] TrackOffsets => [.. Enumerable.Range(0, Math.Max(1, Tracks)).Select(k => (k - (Math.Max(1, Tracks) - 1) / 2.0) * Spacing)];
}

/// <summary>A platform: its outline, its top's height and the runs of its outline facing a track (the coping goes there).</summary>
public sealed record RailPlatform(string Id, double[][] Ring, double H, double[][][] Edges);

/// <summary>A station: where its node is and the building=train_station footprints (the buildings layer's ids) round it.</summary>
public sealed record RailStation(string Id, double E, double N, string[] Buildings);

/// <summary>A rail-kit model placed at (E, N, H), its along-track axis on the compass bearing Yaw (radians). W: the width it spans
/// across (scaled to it); Top and Ground: a structure's deck top and the ground under it (scaled between them).</summary>
public sealed record RailItem(string Model, double E, double N, double H, double Yaw, double? W = null, double? Top = null, double? Ground = null);

/// <summary>A slab carrying the track where no kit piece does (a low bridge): its line at rail-head height, half width, depth, ground.</summary>
public sealed record RailDeck(string Id, double[][] Line, double Half, double Depth, double[] Ground);

/// <summary>A procedural pier under a girder: W across, L along, from Ground to Top; brick or concrete.</summary>
public sealed record RailPier(double E, double N, double Top, double Ground, double Yaw, double W, double L, string Kind);

/// <summary>A cutting's retaining wall: its foot (at the formation) and its top per point.</summary>
public sealed record RailWall(string Id, string Side, double[][] Line, double[] Top, string Kind);

/// <summary>A lineside fence (palisade or mesh) on the ground.</summary>
public sealed record RailFence(string Id, string Kind, double[][] Line);

/// <summary>The area's railways.json; absent or unreadable: Empty.</summary>
public sealed class RailwaysData
{
    /// <summary>The rail head over the ballast's top, and the ballast's top over its foot on the ground (worldbuild HEAD_M, FORMATION_M).</summary>
    public const double HeadM = 0.17, FormationM = 0.5;
    /// <summary>The sleepers' pitch along a track.</summary>
    public const double SleeperM = 0.65;

    sealed record File(string[]? Attribution, RailLine[]? Lines, RailPlatform[]? Platforms, RailStation[]? Stations, RailItem[]? Items,
        RailDeck[]? Decks, RailPier[]? Piers, RailWall[]? Walls, RailFence[]? Fences);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly RailwaysData Empty = new(new File([], [], [], [], [], [], [], [], []));

    public IReadOnlyList<string> Attribution { get; }
    public IReadOnlyList<RailLine> Lines { get; }
    public IReadOnlyList<RailPlatform> Platforms { get; }
    public IReadOnlyList<RailStation> Stations { get; }
    public IReadOnlyList<RailItem> Items { get; }
    public IReadOnlyList<RailDeck> Decks { get; }
    public IReadOnlyList<RailPier> Piers { get; }
    public IReadOnlyList<RailWall> Walls { get; }
    public IReadOnlyList<RailFence> Fences { get; }
    public bool Any => Lines.Count + Platforms.Count + Items.Count > 0;

    RailwaysData(File f)
    {
        static bool Line(double[][]? l) => l is { Length: >= 2 } && l.All(p => p is { Length: >= 3 });
        Attribution = f.Attribution ?? [];
        Lines = [.. (f.Lines ?? []).Where(l => Line(l?.Line) && l!.Ground?.Length == l.Line.Length && l.Fence is { Length: 2 })];
        Platforms = [.. (f.Platforms ?? []).Where(p => p?.Ring is { Length: >= 3 } && p.Ring.All(q => q is { Length: >= 2 }))
            .Select(p => p with { Edges = [.. (p.Edges ?? []).Where(e => e is { Length: >= 2 })] })];
        Stations = [.. (f.Stations ?? []).Where(s => s is not null).Select(s => s with { Buildings = s.Buildings ?? [] })];
        Items = [.. (f.Items ?? []).Where(i => i?.Model is { Length: > 0 })];
        Decks = [.. (f.Decks ?? []).Where(d => Line(d?.Line) && d!.Ground?.Length == d.Line.Length)];
        Piers = [.. (f.Piers ?? []).Where(p => p is not null && p.Top > p.Ground)];
        Walls = [.. (f.Walls ?? []).Where(w => Line(w?.Line) && w!.Top?.Length == w.Line.Length)];
        Fences = [.. (f.Fences ?? []).Where(x => Line(x?.Line))];
    }

    public static RailwaysData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try { return JsonSerializer.Deserialize<File>(json, Options) is { } f ? new RailwaysData(f) : Empty; }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }

    /// <summary>Is (e, n) in [e0, e1) x [n0, n1)? Each segment, item and outline is built by the chunk holding its midpoint.</summary>
    public static bool In(double e, double n, double e0, double n0, double e1, double n1) => e >= e0 && e < e1 && n >= n0 && n < n1;

    /// <summary>The points of <paramref name="line"/> kept for a mesh: its ends, and each point where the line through the kept
    /// points so far would miss the next one by more than <paramref name="tolM"/> (in plan or height), or <paramref name="maxM"/> on.</summary>
    public static int[] Simplify(double[][] line, double tolM = 0.03, double maxM = 12)
    {
        var keep = new List<int> { 0 };
        for (var i = 1; i < line.Length - 1; i++) {
            var a = line[keep[^1]]; var c = line[i + 1];
            double de = c[0] - a[0], dn = c[1] - a[1], len = Math.Sqrt(de * de + dn * dn);
            if (len > maxM) { keep.Add(i); continue; }
            for (var j = keep[^1] + 1; j <= i; j++) {
                var p = line[j];
                var t = len < 1e-9 ? 0 : ((p[0] - a[0]) * de + (p[1] - a[1]) * dn) / (len * len);
                double ex = a[0] + de * t - p[0], ey = a[1] + dn * t - p[1], ez = a[2] + (c[2] - a[2]) * t - p[2];
                if (Math.Sqrt(ex * ex + ey * ey) > tolM || Math.Abs(ez) > tolM) { keep.Add(i); break; }
            }
        }
        keep.Add(line.Length - 1);
        return [.. keep];
    }

    /// <summary>Stations every <paramref name="pitchM"/> along <paramref name="line"/> from its start (arc length <paramref name="from"/>
    /// on): each the point [e, n, h], its arc length and its compass bearing (radians).</summary>
    public static IEnumerable<(double[] P, double S, double Bearing)> Every(double[][] line, double pitchM, double from = 0)
    {
        double s0 = 0, next = from;
        for (var i = 0; i + 1 < line.Length; i++) {
            double[] a = line[i], b = line[i + 1];
            double de = b[0] - a[0], dn = b[1] - a[1], len = Math.Sqrt(de * de + dn * dn);
            if (len < 1e-9) continue;
            var bearing = Math.Atan2(de, dn);
            while (next <= s0 + len) {
                var t = (next - s0) / len;
                yield return ([a[0] + de * t, a[1] + dn * t, a[2] + (b[2] - a[2]) * t], next, bearing);
                next += pitchM;
            }
            s0 += len;
        }
    }

    /// <summary>The line offset <paramref name="d"/> to its left (each point by its neighbours' chord), heights kept.</summary>
    public static double[][] Offset(double[][] line, double d) => [.. line.Select((p, i) => {
        double[] a = line[Math.Max(0, i - 1)], b = line[Math.Min(line.Length - 1, i + 1)];
        double de = b[0] - a[0], dn = b[1] - a[1], l = Math.Max(1e-9, Math.Sqrt(de * de + dn * dn));
        return new[] { p[0] - dn / l * d, p[1] + de / l * d, p[2] };
    })];

    /// <summary>The conductor rails' offsets from a track's centreline and their tops under its rail head, by electrification:
    /// London Underground's fourth rail (the positive 0.41 m outside a running rail, the negative between them), the 750 V third rail
    /// (outside, on the left), none under the 25 kV contact line alone.</summary>
    public static (double Offset, double Drop)[] Conductors(string elec, double gauge) => elec switch {
        "4th" => [(gauge / 2 + .41, -.05), (0, -.12)],
        "3rd" or "ole+3rd" => [(gauge / 2 + .41, -.05)],
        _ => [],
    };
}
