namespace OpenBike.Core.World;

public enum LondonBay { BrickShop, StoneArch, DepartmentStore, BrickRetail, CurtainWall, Townhouse, OrielTerrace, BalconyRetail }

public readonly record struct LondonWall(int Index, LondonBay Bay, double East, double North,
    double OutEast, double OutNorth, double Width, int Count);

/// <summary>Fits sourced architectural bays to the road-facing walls of existing BNG building footprints.</summary>
public sealed class LondonFrontages
{
    readonly (string Id, double Width, double[][] Points)[] _roads;

    public LondonFrontages(IEnumerable<GraphEdge> edges, IEnumerable<Road>? sideStreets = null)
    {
        var main = edges.Where(e => IsRoad(e.Id))
            .Select(e => (e.Id, e.WidthM, e.Points.Select(p => new[] { p.E, p.N, p.H }).ToArray())).ToArray();
        var district = new LineIndex();
        foreach (var road in main) district.Add(road.Item3, 0);
        var side = (sideStreets ?? []).Where(r => r.WidthM >= 5 && !string.IsNullOrEmpty(r.Name));
        _roads = [.. main, .. side.Select(r => ("side-street", r.WidthM, r.Points
            .Where(p => district.Near(p[0], p[1], 58)).ToArray())).Where(r => r.Item3.Length > 0)];
    }

    public static bool IsRoad(string id) => id is "baker-street" or "orchard-street" or "oxford-street";

    public IEnumerable<LondonWall> Walls(Building building)
    {
        var ring = building.Footprint;
        if (ring.Length < 3 || building.HeightM is < 8 or > 42) yield break;
        // The large British National Grid offsets cancel out before computing the polygon winding.
        var e0 = ring[0][0];
        var n0 = ring[0][1];
        double area = 0;
        for (var i = 0; i < ring.Length; i++)
        {
            var a = ring[i];
            var b = ring[(i + 1) % ring.Length];
            area += (a[0] - e0) * (b[1] - n0) - (b[0] - e0) * (a[1] - n0);
        }
        if (Math.Abs(area) < 1) yield break;
        var winding = Math.Sign(area);
        for (var i = 0; i < ring.Length; i++)
        {
            var a = ring[i];
            var b = ring[(i + 1) % ring.Length];
            var de = b[0] - a[0];
            var dn = b[1] - a[1];
            var width = double.Hypot(de, dn);
            if (width < 2.85) continue;
            var east = (a[0] + b[0]) / 2;
            var north = (a[1] + b[1]) / 2;
            var outEast = winding * dn / width;
            var outNorth = -winding * de / width;
            var road = Facing(east, north, outEast, outNorth, building.BaseH, width);
            if (road is null) continue;
            var bay = Pick(building, road, north);
            var expectedWidth = bay switch
            {
                LondonBay.DepartmentStore => 6.6,
                LondonBay.BalconyRetail => 6.1,
                LondonBay.OrielTerrace => 4.9,
                LondonBay.StoneArch or LondonBay.BrickRetail => 5.2,
                LondonBay.CurtainWall => 5,
                _ => 4.5,
            };
            var count = Math.Clamp((int)Math.Round(width / expectedWidth), 1, 25);
            yield return new(i, bay, east, north, outEast, outNorth, width, count);
        }
    }

    string? Facing(double east, double north, double outEast, double outNorth, double baseH, double width)
    {
        string? nearest = null;
        const double maxDistance = 32;
        var best = maxDistance * maxDistance;
        foreach (var road in _roads)
        foreach (var p in road.Points)
        {
            if (Math.Abs(baseH - p[2]) > 3.5) continue;
            var de = p[0] - east;
            var dn = p[1] - north;
            var outward = de * outEast + dn * outNorth;
            // Keep the entire front out of the carriageway, and reject walls facing along a street.
            if (outward < Math.Max(road.Width, 4) / 2 + 1.65 || outward > maxDistance) continue;
            var along = Math.Abs(de * outNorth - dn * outEast);
            if (along > width * .44 + 2.5) continue;
            var score = outward * outward + along * along;
            if (score >= best) continue;
            nearest = road.Id;
            best = score;
        }
        return nearest;
    }

    static LondonBay Pick(Building b, string road, double north) => b.Id switch
    {
        "osm-39814415" or "osm-350425951" => LondonBay.DepartmentStore, // Selfridges and Orchard House
        "osm-148011237" => LondonBay.BrickShop, // the brick shop terrace opposite 55 Baker Street
        "osm-350425938" or "osm-350425942" => LondonBay.BrickRetail, // terracotta block west of Orchard House
        "osm-26996750" => LondonBay.CurtainWall, // Park House
        "osm-3115658" or "osm-157618056" => LondonBay.StoneArch, // northern Baker Street stone block
        _ when b.Style == "modern" && b.HeightM >= 14 => LondonBay.CurtainWall,
        _ when road is "orchard-street" or "side-street" && b.Style == "civic" && b.HeightM >= 17 => LondonBay.DepartmentStore,
        _ when road == "oxford-street" && b.Style == "civic" => LondonBay.DepartmentStore,
        _ when road == "oxford-street" && b.HeightM >= 16 && AppearanceSeed(b.Id) % 4 < 2 => LondonBay.BalconyRetail,
        _ when road == "oxford-street" => b.HeightM < 15 ? LondonBay.BrickShop : LondonBay.BrickRetail,
        _ when road == "baker-street" && north > 182085 && b.HeightM < 16 => LondonBay.Townhouse,
        _ when b.Style is "civic" or "nash_stucco" && b.HeightM >= 15 => LondonBay.StoneArch,
        _ when road == "side-street" || b.HeightM < 12.5 => LondonBay.Townhouse,
        _ when road == "baker-street" && b.HeightM >= 14 && AppearanceSeed(b.Id) % 3 == 0 => LondonBay.OrielTerrace,
        _ => LondonBay.BrickShop,
    };

    public static uint AppearanceSeed(string id)
    {
        uint hash = 2166136261;
        foreach (var c in id) hash = unchecked((hash ^ c) * 16777619);
        return hash;
    }
}
