using System.Text.Json;

namespace OpenBike.Core.World;

// Delivery plan D P2: the park and high-street kit. Where OSM puts it (park_kit.json, worldbuild/parkkit.py) and the rules for what OSM
// does not map: hanging baskets on the high streets' lamp columns, planters by the shopfronts, pay-and-display machines along the bays.
// Every rule answers from a position alone, so two chunks agree on anything near their seam.

/// <summary>One park_kit.json item: what it is, where (BNG), the way its front faces (unit fe, fn), its footprint (w across the front,
/// d deep; 0 for a point) and the world.json building it stands in for.</summary>
public sealed record ParkKitItem(string Kind, double E, double N, double Fe, double Fn, double W = 0, double D = 0, string? Replaces = null,
    string? Osm = null);

/// <summary>The area's park_kit.json; absent or unreadable: Empty (no park kit stands, every building keeps its extrusion).</summary>
public sealed class ParkKitData
{
    sealed record File(string[]? Attribution, ParkKitItem[]? Items);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly ParkKitData Empty = new(new File([], []));

    public IReadOnlyList<string> Attribution { get; }
    public IReadOnlyList<ParkKitItem> Items { get; }
    readonly HashSet<string> _replaced;

    ParkKitData(File f)
    {
        Attribution = f.Attribution ?? [];
        Items = (f.Items ?? []).Where(i => i?.Kind is not null && ParkKit.Model(i.Kind) is not null).ToArray();
        _replaced = [.. Items.Where(i => i.Replaces is not null).Select(i => i.Replaces!)];
    }

    public static ParkKitData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try { return JsonSerializer.Deserialize<File>(json, Options) is { } f ? new ParkKitData(f) : Empty; }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }

    /// <summary>Does a kit model stand in for this world.json building (so its extrusion is left out)?</summary>
    public bool Replaces(string buildingId) => _replaced.Contains(buildingId);
}

public static class ParkKit
{
    public static readonly string[] Kinds = ["kiosk", "pavilion", "hut", "cabmen", "k2", "k6", "bandstand", "drinking", "fountain"];
    /// <summary>How far a footprint stretches a model, each way (park_kit.json's MAX_W keeps longer footprints as buildings).</summary>
    public const double MinStretch = 0.7, MaxStretch = 2.0;

    /// <summary>The kit asset a kind is drawn with (tools/assets/park_kit.py; k6 is urban.py's), or null for no such kind.</summary>
    public static string? Model(string kind) => kind switch
    {
        "kiosk" => "park-kiosk", "pavilion" => "park-pavilion", "hut" => "park-hut", "cabmen" => "cabmen-shelter", "k2" => "k2-kiosk",
        "k6" => "k6-kiosk", "bandstand" => "bandstand", "drinking" => "drinking-fountain", "fountain" => "park-fountain", _ => null,
    };

    static bool Round(string kind) => kind is "bandstand" or "fountain";

    /// <summary>The scale (across the front, up, deep) that fits a model <paramref name="modelW"/> x <paramref name="modelD"/> m to the
    /// item's footprint: each way within MinStretch..MaxStretch, the height their geometric mean (0.85-1.25); a round model (bandstand,
    /// fountain) to the footprint's mean side, alike both ways. A point keeps the model's size.</summary>
    public static (double Sx, double Sy, double Sz) Fit(ParkKitItem item, double modelW, double modelD)
    {
        if (item.W <= 0 || item.D <= 0 || modelW <= 0 || modelD <= 0) return (1, 1, 1);
        if (Round(item.Kind))
        {
            var s = Math.Clamp((item.W + item.D) / 2 / modelW, 0.6, 1.4);
            return (s, Math.Clamp(s, 0.85, 1.15), s);
        }
        double sx = Math.Clamp(item.W / modelW, MinStretch, MaxStretch), sz = Math.Clamp(item.D / modelD, MinStretch, MaxStretch);
        return (sx, Math.Clamp(Math.Sqrt(sx * sz), 0.85, 1.25), sz);
    }

    /// <summary>How far from a ridden road an item is placed: street-sized kit (telephone kiosks, drinking fountains) only where a rider
    /// passes it, park fountains a little further, buildings (kiosks, pavilions, huts, shelters, bandstands) to the props' range.
    /// ponytail: a draw-call cap (one merged mesh per tile with any kit in it), not a look rule; widen when the budget allows.</summary>
    public static double ReachM(string kind) => kind switch
    {
        "k2" or "k6" or "drinking" => 60,
        "fountain" => 120,
        _ => 220,
    };

    /// <summary>Is (e, n) at least <paramref name="clearM"/> from every crossing line (its segments, ends included)?</summary>
    public static bool ClearOfCrossings(IEnumerable<CrossingLine> crossings, double e, double n, double clearM)
    {
        foreach (var c in crossings)
            for (var i = 0; i + 1 < c.Points.Length; i++)
            {
                double ae = c.Points[i][0], an = c.Points[i][1], de = c.Points[i + 1][0] - ae, dn = c.Points[i + 1][1] - an;
                var len2 = de * de + dn * dn;
                var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - ae) * de + (n - an) * dn) / len2, 0, 1);
                if (double.Hypot(e - ae - de * t, n - an - dn * t) < clearM) return false;
            }
        return true;
    }
}

/// <summary>Hanging baskets (tools/assets/park_kit.py "hanging-baskets": a collar and two brackets, a basket either side along the kerb)
/// on the high streets' lamp columns, as Marylebone's and Baker Street's are hung in summer.</summary>
public static class HangingBaskets
{
    /// <summary>Lift from the column's foot to the asset's base (its draped planting's lowest point, 0.12 m below the bowls, which so
    /// hang at 2.75 m): clear above the lane corridor.</summary>
    public const double MountM = 2.63;

    /// <summary>Does the column at (e, n) carry a pair? Three in four, from its position (every chunk agrees).</summary>
    public static bool Hangs(double e, double n) => (TreeSizing.Seed(e + 0.37, n - 0.91) >> 7 & 3) != 0;
}

/// <summary>Planters flanking shop doors (tools/assets/park_kit.py "shopfront-planter"), as the concepts stand them by Baker Street's and
/// Regent Street's shopfronts.</summary>
public static class ShopfrontPlanters
{
    /// <summary>The planter's centre stands OutM out from the facade, EdgeM in from its bay's end.</summary>
    public const double OutM = 0.5, EdgeM = 0.55;

    public static bool Shop(LondonBay bay) => bay is LondonBay.BrickShop or LondonBay.StockGrocer or LondonBay.OrielTerrace or LondonBay.StoneArch
        or LondonBay.DepartmentStore or LondonBay.BrickRetail or LondonBay.BalconyRetail or LondonBay.TerracottaRetail;

    /// <summary>A pair at the two ends of about one shop bay in three of a fitted wall (FrontageDressing's bays: the wall split into Count
    /// equal bays), each facing out from the facade. The caller keeps them off carriageways and crossings.</summary>
    public static IEnumerable<(double E, double N, double Fe, double Fn)> For(LondonWall wall)
    {
        if (!Shop(wall.Bay) || wall.Count < 1) yield break;
        double ae = wall.OutNorth, an = -wall.OutEast, bay = wall.Width / wall.Count;   // along the wall, as FrontageDressing lays its bays
        for (var i = 0; i < wall.Count; i++)
        {
            var c = (i + 0.5 - wall.Count / 2.0) * bay;
            if ((TreeSizing.Seed(wall.East + ae * c, wall.North + an * c) >> 5 & 0xffff) % 3 != 0) continue;
            foreach (var s in new[] { -1, 1 })
            {
                var o = c + s * (bay / 2 - EdgeM);
                yield return (wall.East + ae * o + wall.OutEast * OutM, wall.North + an * o + wall.OutNorth * OutM, wall.OutEast, wall.OutNorth);
            }
        }
    }
}

/// <summary>Pay-and-display machines (tools/assets/park_kit.py "pay-and-display") along markings.json's parking bays.</summary>
public static class ParkingMeters
{
    /// <summary>A machine about every EveryM along a bay run; its centre BackM behind the kerb line, on the footway; none within
    /// CrossingClearM of a crossing.</summary>
    public const double EveryM = 40, BackM = 0.65, CrossingClearM = 4, MinRunM = 6;

    /// <summary>The stretches (metres along the edge) and sides (-1 left, 1 right of the edge's point order) whose kerb is a bay, as
    /// RoadMarkings paints them: a carriageway's runs, its kerb_l / kerb_r swapped where the way runs against the edge.</summary>
    public static IEnumerable<(double S0, double S1, int Side)> Bays(MarkingsData data, string edgeId)
    {
        if (!data.Edges.TryGetValue(edgeId, out var runs)) yield break;
        foreach (var run in runs)
        {
            var tags = data.Way(run.Way);
            if (!RoadMarkings.Carriageway(tags) || run.To - run.From < MinRunM) continue;
            foreach (var side in new[] { -1, 1 })
                if ((run.Rev != 0 ? (side < 0 ? tags.KerbR : tags.KerbL) : (side < 0 ? tags.KerbL : tags.KerbR)) == "bay")
                    yield return (run.From, run.To, side);
        }
    }

    /// <summary>Where along a bay run its machines stand: round(length / EveryM) of them (one at least), evenly, each in the middle of its
    /// share. From the run alone, so every chunk agrees.</summary>
    public static IEnumerable<double> Spots(double s0, double s1)
    {
        var len = s1 - s0;
        var count = Math.Max(1, (int)Math.Round(len / EveryM));
        for (var k = 0; k < count; k++) yield return s0 + (k + 0.5) * len / count;
    }
}
