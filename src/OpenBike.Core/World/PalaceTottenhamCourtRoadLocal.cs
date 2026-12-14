namespace OpenBike.Core.World;

/// <summary>W5 palace-tottenham-court-road: the Style functions of LocalDistricts' charing-cross-road and covent-garden entries (the
/// route walk's local types; elevations: tools/assets/_frontages_palace_tottenham_court_road.py, 0-1 non-mansard, 2-3 mansard).
/// Guards on facades.json's use, shop, roof and height; a building they do not take keeps the shared rules (null), and the districts'
/// LowByStyleOnly keeps one under 4.7 m without a wall.</summary>
public static class PalaceTottenhamCourtRoadLocal
{
    // The route's surveyed landmarks (tools/assets/palace_tottenham_court_road_survey.json ways): never a local front.
    static readonly HashSet<string> Named = ["osm-41117907", "osm-41117906", "osm-183366864", "osm-107056902", "osm-139940240",
        "osm-172645316", "osm-96237045", "osm-139810507", "osm-40463234", "osm-183362109", "osm-140469329", "osm-1902531",
        "osm-31119923", "osm-109555", "osm-1083568906", "osm-425013598"];

    /// <summary>Churches, stations, theatres, pubs, the hand-surveyed WestLondon.Sites fronts (the Porcupine) and any landmark a
    /// model replaces keep their own fronts.</summary>
    static bool Kept(Building b, FacadeTags? tags, double width) =>
        width < 3 || b.Style == "civic" || Named.Contains(b.Id) || WestLondon.Sites.ContainsKey(b.Id) ||
        NearbySite.ReplacedBy("london_p1", b.Id) is not null || tags?.Material == "glass" || tags?.Shop == "pub" ||
        tags?.Use is "church" or "train_station" or "theatre" or "pub";

    /// <summary>CharingCrossRoad, 6-24 m (6 m bays): under 15 m the red-brick block with its arched top floor (1) or, under a
    /// mansard, the stock-brick music-shop range (2, every low Denmark Street front); taller the red-brick block under its shaped
    /// gable (0) or its mansard (3). The mansard is OSM's or the LiDAR's roof, else a third of the untagged roofs.</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? CharingCrossRoad(Building b, FacadeTags? tags, string road,
        double east, double north, double width, uint seed)
    {
        if (b.HeightM is < 6 or > 24 || Kept(b, tags, width)) return null;
        var low = b.HeightM < 15;
        var mansard = tags?.Roof == "mansard" || tags?.Roof is null && seed % 3 == 0 || low && tags?.Street == "Denmark Street";
        return (LondonBay.CharingCrossRoad, mansard ? (low ? 2 : 3) : (low ? 1 : 0), 6.0);
    }

    /// <summary>CoventGardenShop, 5-24 m (5.4 m bays): under OSM's or the LiDAR's mansard the stock-brick block (2) or, from 15 m,
    /// the red-brick and terracotta one (3), as an untagged roof from 16.5 m; else the cream stucco Italianate block (1) for a
    /// stucco or white front or from 15 m, the Georgian stock-brick one (0) below.</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? CoventGarden(Building b, FacadeTags? tags, string road,
        double east, double north, double width, uint seed)
    {
        if (b.HeightM is < 5 or > 24 || Kept(b, tags, width)) return null;
        if (tags?.Roof == "mansard" || tags?.Roof is null && b.HeightM >= 16.5)
            return (LondonBay.CoventGardenShop, b.HeightM < 15 ? 2 : 3, 5.4);
        var stucco = tags?.Material == "stucco" || tags?.Colour == "white";
        return (LondonBay.CoventGardenShop, stucco || b.HeightM >= 15 ? 1 : 0, 5.4);
    }
}
