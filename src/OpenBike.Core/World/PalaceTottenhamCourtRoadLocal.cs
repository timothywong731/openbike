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

    /// <summary>Churches, stations, theatres (by use or by name: facades.json tags none), pubs, stone fronts (OSM's material, or a
    /// listed building whose masonry is stone), the hand-surveyed WestLondon.Sites fronts (the Porcupine) and any landmark a model
    /// replaces keep their own fronts.</summary>
    static bool Kept(Building b, FacadeTags? tags, double width, uint seed) =>
        width < 3 || b.Style == "civic" || Named.Contains(b.Id) || WestLondon.Sites.ContainsKey(b.Id) ||
        NearbySite.ReplacedBy("london_p1", b.Id) is not null || b.Name.Contains("Theatre") || b.Name.Contains("Coliseum") ||
        tags?.Material is "glass" or "stone" || tags?.Shop == "pub" || tags?.Use is "church" or "train_station" or "theatre" or "pub" ||
        tags is { Listed: true } && LondonFacades.Masonry(tags, seed, b.HeightM) == LondonMasonry.Stone;

    /// <summary>CharingCrossRoad on Charing Cross Road north of Cranbourn Street, its side streets the walk names and the Shaftesbury
    /// Avenue corners, 6-24 m (6 m bays). OSM's masonry wins: a stucco, white, grey or stone front keeps the shared rules (the street
    /// profile's stone and stucco families), a stock-brick one is the stock-brick music-shop range (2), as is every low Denmark Street
    /// front. Otherwise red brick: under 15 m the block with its arched top floor (1) or, under a mansard, the stock range (2); taller
    /// the block under its shaped gable (0) or its mansard (3). The roofline is LondonFacades.Roof's, as the shared side walls'.</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? CharingCrossRoad(Building b, FacadeTags? tags, string road,
        double east, double north, double width, uint seed)
    {
        if (b.HeightM is < 6 or > 24 || Kept(b, tags, width, seed) || tags?.Material == "stucco" ||
            tags?.Colour is "white" or "grey" ||
            tags?.Street is not ("Charing Cross Road" or "Denmark Street" or "Litchfield Street" or "Great Newport Street"
                or "Little Newport Street" or "West Street" or "Old Compton Street" or "Moor Street" or "Manette Street"
                or "Shaftesbury Avenue")) return null;
        var low = b.HeightM < 15;
        if (tags.Colour == "stock" || low && tags.Street == "Denmark Street") return (LondonBay.CharingCrossRoad, 2, 6.0);
        var mansard = LondonFacades.Roof(tags, LondonMasonry.RedBrick, seed) == LondonRoof.Mansard;
        return (LondonBay.CharingCrossRoad, mansard ? (low ? 2 : 3) : (low ? 1 : 0), 6.0);
    }

    /// <summary>CoventGardenShop on the brief's Covent Garden streets, 5-24 m (5.4 m bays), with LondonFacades.Masonry and Roof as
    /// the shared side walls: a stucco front is the cream Italianate block (1) under a parapet, and keeps the shared rules under a
    /// mansard (the family has no stucco mansard); under a mansard the stock-brick block (2) or, from 15 m, the red-brick and
    /// terracotta one (3); else the Georgian stock-brick block (0), or the Italianate one from 15 m.</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? CoventGarden(Building b, FacadeTags? tags, string road,
        double east, double north, double width, uint seed)
    {
        if (b.HeightM is < 5 or > 24 || Kept(b, tags, width, seed) ||
            tags?.Street is not ("Bedford Street" or "Garrick Street" or "Cranbourn Street" or "New Row" or "Rose Street"
                or "Floral Street" or "Maiden Lane" or "Chandos Place" or "Henrietta Street" or "St Martin's Court")) return null;
        var stucco = LondonFacades.Masonry(tags, seed, b.HeightM) == LondonMasonry.Stucco;
        var mansard = LondonFacades.Roof(tags, LondonMasonry.StockBrick, seed) == LondonRoof.Mansard;
        if (mansard) return stucco ? null : (LondonBay.CoventGardenShop, b.HeightM < 15 ? 2 : 3, 5.4);
        return (LondonBay.CoventGardenShop, stucco || b.HeightM >= 15 ? 1 : 0, 5.4);
    }
}
