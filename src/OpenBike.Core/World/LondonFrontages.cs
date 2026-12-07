namespace OpenBike.Core.World;

public enum LondonBay { BrickShop, StoneArch, DepartmentStore, BrickRetail, CurtainWall, Townhouse, OrielTerrace, BalconyRetail, NashTerrace, ParkMansion, CarltonTerrace, CarltonPavilion, AdmiraltyOffice, Mews, TudorCourt, StockGrocer, EdwardianBay, TerracottaRetail }

/// <summary>A fitted wall; Roof: its building's roofline when facades.json knows the building (F2), else null. Backdrop: a wall on
/// one of F2's streets beyond the ridden district, which keeps to its roofline's first elevation (fewer batches off the route).</summary>
public readonly record struct LondonWall(int Index, LondonBay Bay, double East, double North,
    double OutEast, double OutNorth, double Width, int Count, LondonRoof? Roof = null, bool Backdrop = false);

/// <summary>Fits sourced architectural bays to the road-facing walls of existing BNG building footprints.</summary>
public sealed class LondonFrontages
{
    readonly (string Id, double Width, double[][] Points)[] _roads;
    readonly LineIndex _routeViews = new();
    readonly LondonFacadeData? _facades;

    /// <summary>facades: the area's facades.json (F2). With it, the streets LondonFacades styles get frontages along their whole
    /// length and their buildings' bays follow the building's own tags.</summary>
    public LondonFrontages(IEnumerable<GraphEdge> edges, IEnumerable<Road>? sideStreets = null, LondonFacadeData? facades = null)
    {
        _facades = facades;
        var all = edges.ToArray();
        foreach (var e in all)
            _routeViews.Add(e.Points.Select(p => new[] { p.E, p.N, p.H }).ToArray(), Math.Max(4, e.WidthM) / 2);
        var main = all.Where(e => IsRoad(e.Id))
            .Select(e => (e.Id, e.WidthM, e.Points.Select(p => new[] { p.E, p.N, p.H }).ToArray())).ToArray();
        var district = new LineIndex();
        foreach (var road in main) district.Add(road.Item3, 0);
        var side = (sideStreets ?? []).Where(r => r.WidthM >= 5 && !string.IsNullOrEmpty(r.Name));
        var park = all.Where(e => IsParkFrontage(e.Id) || e.Id == "the-mall")
            .Select(e => (e.Id, e.WidthM, e.Points.Where((_, i) => i % 4 == 0)
                .Select(p => new[] { p.E, p.N, p.H }).ToArray()));
        // With facades.json, F2's streets beyond the district are a backdrop: only their own buildings get frontages there.
        var backdrop = facades is null ? [] : side.Where(r => LondonFacades.IsFittedStreet(r.Name))
            .Select(r => (Backdrop, r.WidthM, r.Points.Where(p => !district.Near(p[0], p[1], 58)).ToArray()));
        _roads = [.. main, .. park, .. side.Select(r => ("side-street", r.WidthM, r.Points
            .Where(p => district.Near(p[0], p[1], 58)).ToArray())), .. backdrop];
        _roads = [.. _roads.Where(r => r.Points.Length > 0)];
    }

    const string Backdrop = "backdrop";

    public static bool IsRoad(string id) => id is "baker-street" or "orchard-street" or "oxford-street";

    static bool IsParkFrontage(string id) =>
        id is "outer-circle-1" or "outer-circle-2" or "park-lane" or "marble-arch" or "charing-cross";

    public IEnumerable<LondonWall> Walls(Building building)
    {
        var ring = building.Footprint;
        if (ring.Length < 3 || building.HeightM is < 4.7 or > 42) yield break;
        var centreE = ring.Average(p => p[0]);
        var centreN = ring.Average(p => p[1]);
        var primaryWall = Enumerable.Range(0, ring.Length).MaxBy(i =>
            double.Hypot(ring[i][0] - ring[(i + 1) % ring.Length][0], ring[i][1] - ring[(i + 1) % ring.Length][1]));
        var tags = _facades?.Tags(building.Id);
        var masonry = LondonArchitecture.For(building, centreE, centreN, tags).Masonry;
        var styled = LondonFacades.IsStyledStreet(tags?.Street);
        var seed = AppearanceSeed(building.Id);
        var shop = LondonFacades.Shopfront(tags, seed);
        LondonRoof? roof = tags is null ? null : LondonFacades.Roof(tags, masonry, seed);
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
            var road = Facing(east, north, outEast, outNorth, building.BaseH, building.HeightM, width, building.Style == "nash_stucco");
            if (road == Backdrop && !LondonFacades.IsFittedStreet(tags?.Street)) continue;
            var bay = NamedBay(building, outNorth, width);
            if (bay is null && road == "the-mall" && masonry != LondonMasonry.Service &&
                building.HeightM >= 8 && (width >= 8 || i == primaryWall))
                bay = ResidentialBay(masonry, building);
            if (bay is null && building.HeightM >= 8 && road != "the-mall")
                bay = road is null ? DistrictWall(building, east, north, width) is { } district
                        ? styled ? LondonFacades.Bay(tags, masonry, shop, building.HeightM, seed) : district : null
                    : Sourced(building.Id) ?? (styled ? LondonFacades.Bay(tags, masonry, shop, building.HeightM, seed) : Pick(building, road, north));
            if (bay is null && masonry == LondonMasonry.Mews && width >= 3.8 && road == "side-street")
                bay = LondonBay.Mews;
            if (bay is null && i == primaryWall && !_routeViews.Near(east, north, 1.65) &&
                _routeViews.Near(east + outEast * 13, north + outNorth * 13, 27) &&
                (building.HeightM >= 8 || masonry == LondonMasonry.Mews && width >= 3.8))
                bay = ResidentialBay(masonry, building);
            if (bay is not { } style) continue;
            var expectedWidth = style switch
            {
                LondonBay.DepartmentStore => 6.6,
                LondonBay.NashTerrace => 4.65,
                LondonBay.ParkMansion => 5.3,
                LondonBay.BalconyRetail => 6.1,
                LondonBay.OrielTerrace => 4.9,
                LondonBay.StoneArch or LondonBay.BrickRetail => 5.2,
                LondonBay.CurtainWall => 5,
                LondonBay.CarltonTerrace => 4.2,
                LondonBay.AdmiraltyOffice => 6,
                LondonBay.Mews => 4.35,
                LondonBay.TudorCourt => 4.6,
                LondonBay.StockGrocer => 5.15,
                LondonBay.EdwardianBay => 5.32,
                LondonBay.TerracottaRetail => 6.48,
                _ => 4.5,
            };
            var count = Math.Clamp((int)Math.Round(width / expectedWidth), 1, 25);
            yield return new(i, style, east, north, outEast, outNorth, width, count, LondonFacades.HasRoofline(style) ? roof : null,
                road == Backdrop);
        }
    }

    string? Facing(double east, double north, double outEast, double outNorth, double baseH, double heightM, double width, bool nash)
    {
        string? nearest = null;
        var best = double.PositiveInfinity;
        foreach (var road in _roads)
        foreach (var p in road.Points)
        {
            var outerCircle = road.Id is "outer-circle-1" or "outer-circle-2";
            if (outerCircle && !nash) continue;
            var mall = road.Id == "the-mall";
            var maxDistance = mall ? 129 : outerCircle ? 78 : IsParkFrontage(road.Id) ? 48 : 32;
            var tolerance = mall ? 13 : outerCircle ? 7 : 3.5;
            // A backdrop street may climb above its block's base (Pall Mall over the Mall): FrontageDressing lifts the front onto
            // its pavement by up to a quarter of the building's height, 5 m at most.
            var above = road.Id == Backdrop ? Math.Max(tolerance, Math.Min(5, heightM * .24)) : tolerance;
            if (p[2] - baseH > above || baseH - p[2] > tolerance) continue;
            var de = p[0] - east;
            var dn = p[1] - north;
            var outward = de * outEast + dn * outNorth;
            // Keep the entire front out of the carriageway, and reject walls facing along a street.
            if (outward < Math.Max(road.Width, 4) / 2 + 1.65 || outward > maxDistance) continue;
            var along = Math.Abs(de * outNorth - dn * outEast);
            if (along > width * .44 + 2.5) continue;
            var score = outward * outward + along * along;
            if (score >= Math.Min(best, maxDistance * maxDistance)) continue;
            nearest = road.Id;
            best = score;
        }
        return nearest;
    }

    static LondonBay? NamedBay(Building b, double outwardNorth, double width) => b.Id switch
    {
        "osm-4266528" or "osm-369241364" when outwardNorth < -.28 && width >= 7 => LondonBay.CarltonTerrace,
        "osm-4266528" or "osm-369241364" or "osm-4266524" or "osm-177208772" or "osm-183993054"
            or "osm-54478457" or "osm-228853238" or "osm-107945685" when width >= 5 => LondonBay.ParkMansion,
        "osm-20350084" or "osm-161800467" or "osm-161800469" when width >= 5 => LondonBay.AdmiraltyOffice,
        "osm-545040" when width >= 5 => LondonBay.TudorCourt,
        _ => null,
    };

    static LondonBay? ResidentialBay(LondonMasonry masonry, Building building) => masonry switch
    {
        LondonMasonry.Stucco => LondonBay.NashTerrace,
        LondonMasonry.Stone => LondonBay.ParkMansion,
        LondonMasonry.Glass => LondonBay.CurtainWall,
        LondonMasonry.Service => null,
        LondonMasonry.Mews => LondonBay.Mews,
        LondonMasonry.Tudor => LondonBay.TudorCourt,
        LondonMasonry.RedBrick or LondonMasonry.Georgian when building.HeightM is >= 12 and <= 21 &&
            AppearanceSeed(building.Id) % 3 != 0 => LondonBay.EdwardianBay,
        LondonMasonry.RedBrick => LondonBay.AdmiraltyOffice,
        LondonMasonry.ModernStone => null,
        _ => LondonBay.Townhouse,
    };

    static LondonBay? DistrictWall(Building building, double e, double n, double width)
    {
        if (building.Style == "nash_stucco" && width < 9 && e is > 527800 and < 529420 && n is > 182040 and < 183580)
            return LondonBay.NashTerrace;
        var aroundApsley = double.Hypot(e - 528399, n - 179907) < 118;
        var aroundMarble = double.Hypot(e - 527856, n - 180971) < 119;
        var aroundTrafalgar = double.Hypot(e - 530018, n - 180461) < 123;
        if (!aroundApsley && !aroundMarble && !aroundTrafalgar) return null;
        return building.Style == "modern" ? LondonBay.CurtainWall : LondonBay.ParkMansion;
    }

    // Buildings whose frontage was sourced one by one: they keep it whatever their street's profile says.
    static LondonBay? Sourced(string id) => id switch
    {
        "osm-39814415" or "osm-350425951" => LondonBay.DepartmentStore, // Selfridges and Orchard House
        "osm-148011237" => LondonBay.BrickShop, // the brick shop terrace opposite 55 Baker Street
        "osm-350425938" => LondonBay.TerracottaRetail, // banded masonry block west of Orchard Street
        "osm-350425942" => LondonBay.BrickRetail,
        "osm-26996750" => LondonBay.CurtainWall, // Park House
        "osm-3115658" or "osm-157618056" => LondonBay.StoneArch, // northern Baker Street stone block
        _ => null,
    };

    static LondonBay Pick(Building b, string road, double north) => b.Id switch
    {
        _ when road is "outer-circle-1" or "outer-circle-2" => LondonBay.NashTerrace,
        _ when road is "park-lane" or "marble-arch" or "charing-cross" && b.Style != "modern" =>
            b.Style == "brick" && AppearanceSeed(b.Id) % 3 == 0 ? LondonBay.Townhouse : LondonBay.ParkMansion,
        _ when b.Style == "modern" && b.HeightM >= 14 => LondonBay.CurtainWall,
        _ when road is "orchard-street" or "side-street" && b.Style == "civic" && b.HeightM >= 17 => LondonBay.DepartmentStore,
        _ when road == "oxford-street" && b.Style == "civic" => LondonBay.DepartmentStore,
        _ when road == "oxford-street" && b.HeightM >= 16 && AppearanceSeed(b.Id) % 7 < 2 => LondonBay.TerracottaRetail,
        _ when road == "oxford-street" && b.HeightM >= 16 && AppearanceSeed(b.Id) % 4 < 2 => LondonBay.BalconyRetail,
        _ when road == "oxford-street" => b.HeightM < 15 ? LondonBay.BrickShop : LondonBay.BrickRetail,
        _ when road == "baker-street" && north > 182085 && b.HeightM < 17 =>
            AppearanceSeed(b.Id) % 4 < 2 ? LondonBay.EdwardianBay : LondonBay.Townhouse,
        _ when b.Style is "civic" or "nash_stucco" && b.HeightM >= 15 => LondonBay.StoneArch,
        _ when road == "side-street" && b.HeightM is >= 13 and <= 20 && AppearanceSeed(b.Id) % 5 < 2 => LondonBay.EdwardianBay,
        _ when road == "side-street" || b.HeightM < 12.5 => LondonBay.Townhouse,
        _ when road is "baker-street" or "orchard-street" && b.HeightM <= 21 &&
            AppearanceSeed(b.Id) % 5 < 2 => LondonBay.StockGrocer,
        _ when road == "baker-street" && b.HeightM >= 14 && AppearanceSeed(b.Id) % 3 == 0 => LondonBay.OrielTerrace,
        _ => LondonBay.BrickShop,
    };

    /// <summary>A bay's elevation (variant 0-3), paint, sign and display. roof (F2): the building's roofline, which keeps its bays to
    /// that roof's two elevations (0-1 parapet, 2-3 mansard; frontages.json); null: any of the four.</summary>
    public static (int Variant, uint Paint, uint Sign, uint Display) Appearance(uint seed, LondonWall wall, int bay, LondonRoof? roof = null)
    {
        // Use the same frontage and signage for contiguous windows in a large shop.
        var unit = wall.Bay is LondonBay.DepartmentStore or LondonBay.CurtainWall or LondonBay.BrickRetail
            or LondonBay.BalconyRetail or LondonBay.TerracottaRetail ? bay / 3 : bay;
        // Formal terraces get a coherent elevation. Small retail units can change on one footprint.
        var individual = wall.Bay is LondonBay.BrickShop or LondonBay.StockGrocer or LondonBay.OrielTerrace
            or LondonBay.DepartmentStore or LondonBay.CurtainWall or LondonBay.BrickRetail
            or LondonBay.BalconyRetail or LondonBay.TerracottaRetail;
        var rowSeed = unchecked(seed + (uint)wall.Index * 5963);
        var unitSeed = unchecked(rowSeed + (uint)unit * 9283);
        // Facade-styled terraces come in runs, as London's speculative terraces were built: every terrace of a family in a 125 m
        // cell shares its elevation (and its batch).
        var styleSeed = individual ? rowSeed : roof is null ? seed : CellSeed(wall);
        var style = styleSeed ^ (styleSeed >> 13);
        // Cycle through all four distinct elevations in a row of shops, starting at a seeded offset.
        if (individual) style = unchecked(style + (uint)unit * ((styleSeed & 4) == 0 ? 1u : 3u));
        var variant = roof is { } r ? (r == LondonRoof.Mansard ? 2 : 0) + (wall.Backdrop ? 0 : (int)(style & 1)) : (int)(style & 3);
        return (variant,
            ((unitSeed >> 6) ^ unitSeed) % 12, ((unitSeed >> 15) ^ (unitSeed >> 2)) % 32,
            ((unitSeed >> 13) + (uint)(bay * 73)) & 255);
    }

    static uint CellSeed(LondonWall wall) =>
        unchecked((uint)(int)Math.Floor(wall.East / 125) * 73856093u ^ (uint)(int)Math.Floor(wall.North / 125) * 19349663u ^ (uint)wall.Bay * 83492791u);

    public static uint AppearanceSeed(string id)
    {
        uint hash = 2166136261;
        foreach (var c in id) hash = unchecked((hash ^ c) * 16777619);
        return hash;
    }
}
