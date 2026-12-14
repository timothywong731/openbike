using System.Text.Json;

namespace OpenBike.Core.World;

// 1.4: the network's surface car parks (car_parks.json, worldbuild/car_parks.py), all BNG.

/// <summary>A surface car park: its asphalt (polygons, each an outer ring then its holes, [e, n]), its bays, and the kerbed islands that
/// hold a tree or a lighting column, each [e, n, yaw] (yaw: the bearing atan2(dn, de) from the aisle into the bay).</summary>
public sealed record CarPark(string Id, double[][][][] Surface, double[][] Bays, double[][] Trees, double[][] Lamps)
{
    /// <summary>The surface's box (e0, n0, e1, n1).</summary>
    public (double E0, double N0, double E1, double N1) Box { get; } = Bounds(Surface);

    static (double, double, double, double) Bounds(double[][][][] surface)
    {
        var pts = surface.SelectMany(p => p.Take(1)).SelectMany(r => r).ToArray();
        return pts.Length == 0 ? (0, 0, 0, 0) : (pts.Min(p => p[0]), pts.Min(p => p[1]), pts.Max(p => p[0]), pts.Max(p => p[1]));
    }

    /// <summary>Is (e, n) on the asphalt: inside an outer ring and none of its holes?</summary>
    public bool OnSurface(double e, double n) =>
        e >= Box.E0 && e <= Box.E1 && n >= Box.N0 && n <= Box.N1 && Surface.Any(p => CarParks.Inside(p[0], e, n) && !p.Skip(1).Any(h => CarParks.Inside(h, e, n)));
}

/// <summary>The area's car_parks.json; absent or unreadable: Empty.</summary>
public sealed class CarParksData
{
    sealed record File(string[]? Attribution, CarPark[]? CarParks);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly CarParksData Empty = new(new File([], []));

    public IReadOnlyList<string> Attribution { get; }
    public IReadOnlyList<CarPark> CarParks { get; }

    CarParksData(File f)
    {
        Attribution = f.Attribution ?? [];
        static double[][] Spots(double[][]? s) => [.. (s ?? []).Where(p => p is { Length: >= 3 })];
        CarParks = [.. (f.CarParks ?? []).Where(c => c?.Surface is { Length: > 0 } && c.Surface.All(p => p is { Length: > 0 } && p.All(r => r is { Length: >= 3 })))
            .Select(c => c with { Bays = Spots(c.Bays), Trees = Spots(c.Trees), Lamps = Spots(c.Lamps) })];
    }

    public static CarParksData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try { return JsonSerializer.Deserialize<File>(json, Options) is { } f ? new CarParksData(f) : Empty; }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }

    /// <summary>The car parks whose surface box meets [e0, e1) x [n0, n1).</summary>
    public IEnumerable<CarPark> Meeting(double e0, double n0, double e1, double n1) =>
        CarParks.Where(c => c.Box.E0 < e1 && c.Box.E1 >= e0 && c.Box.N0 < n1 && c.Box.N1 >= n0);
}

public static class CarParks
{
    /// <summary>A bay's size (worldbuild car_parks.BAY_W, BAY_D) and its painted lines' width.</summary>
    public const double BayW = 2.5, BayD = 4.8, LineW = 0.1;

    /// <summary>Even-odd point in ring ([e, n], not closed).</summary>
    public static bool Inside(double[][] ring, double e, double n)
    {
        var inside = false;
        for (int i = 0, j = ring.Length - 1; i < ring.Length; j = i++)
            if ((ring[i][1] > n) != (ring[j][1] > n) && e < (ring[j][0] - ring[i][0]) * (n - ring[i][1]) / (ring[j][1] - ring[i][1]) + ring[i][0])
                inside = !inside;
        return inside;
    }

    /// <summary>A bay's (or island's) corners, counter-clockwise from the aisle's left: [e, n] x 4, <paramref name="w"/> across and
    /// <paramref name="d"/> deep.</summary>
    public static (double E, double N)[] Corners(double[] bay, double w = BayW, double d = BayD)
    {
        double c = Math.Cos(bay[2]), s = Math.Sin(bay[2]);
        (double, double) P(double a, double b) => (bay[0] + c * a * d / 2 - s * b * w / 2, bay[1] + s * a * d / 2 + c * b * w / 2);
        return [P(-1, -1), P(1, -1), P(1, 1), P(-1, 1)];
    }

    /// <summary>A bay's two painted side lines, each (from the aisle, to the bay's back), [e, n]: UK bays are open at the aisle end.</summary>
    public static ((double E, double N) A, (double E, double N) B)[] Lines(double[] bay)
    {
        var k = Corners(bay);
        return [(k[0], k[1]), (k[3], k[2])];
    }

    /// <summary>Does a bay (or island) at <paramref name="bay"/> reach any of these footprints ([e, n] rings)? Its centre or a corner inside one.</summary>
    public static bool UnderBuilding(double[] bay, IEnumerable<double[][]> footprints) =>
        footprints.Any(f => Inside(f, bay[0], bay[1]) || Corners(bay).Any(c => Inside(f, c.E, c.N)));
}
