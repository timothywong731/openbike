namespace OpenBike.Core.World;

/// <summary>W5 chelsea-bridge-palace: the Style functions of LocalDistricts' chelsea-embankment, pimlico-road and victoria-grosvenor
/// entries (the route walk's local types; elevations: tools/assets/_frontages_chelsea_bridge_palace.py, with albert-bridge's
/// RedMansion and richmond's RichmondGeorgian). Guards on facades.json's street, use, shop, material and height; a building they do
/// not take keeps the shared rules (null).</summary>
public static class ChelseaBridgePalaceLocal
{
    // The route's surveyed landmarks (tools/assets/chelsea_bridge_palace_survey.json ways), Buckingham Palace, Victoria Station and
    // the Victoria Palace Theatre: never a local front.
    static readonly HashSet<string> Named = ["osm-140328710", "osm-742341354", "osm-174444765", "osm-111759951", "osm-78961",
        "osm-147249462", "osm-902224518", "osm-1182683505", "osm-5208404", "osm-6036811", "osm-107160897"];

    static bool Trade(FacadeTags? t) => t?.Shop is not null || t?.Use is "retail" or "commercial";

    static (double E, double N) Centre(Building b) => (b.Footprint.Average(p => p[0]), b.Footprint.Average(p => p[1]));

    /// <summary>Chelsea's homes (6 m RedMansion, 5.8 m RichmondGeorgian), 5.7-22 m, mapped as a house, terrace, residence or flats.
    /// The red-brick Queen Anne and Pont Street Dutch mansions of Chelsea Embankment, Cheyne Court, Tite Street, Ormonde Gate, Sloane
    /// Court and Franklins Row, and the Victorian red-brick houses of Cheyne Walk and Oakley Street west of 527 450 E (beside Albert
    /// Bridge), take the mansion from 10 m: the entrance floor and two storeys under the mansard (3) to 17 m, taller the six-storey
    /// gabled mansion (1); flats from 10 m on the other streets too. Lower homes, and the houses of Cheyne Walk's Georgian east end,
    /// Royal Hospital Road, Christchurch Street, Paradise Walk, Physic Place, Bloomfield Terrace and St Barnabas Street, take the
    /// Georgian house by height: two storeys (0) under 7.5 m, three of brown brick (1, a quarter the stucco house with its balcony, 2)
    /// under 11.5 m, four (3) to 14.5 m. Shops, offices, the Physic Garden's and the Royal Hospital's buildings, the National Army
    /// Museum, Pier House and the landmarks keep the shared rules.</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Chelsea(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        var street = tags?.Street;
        var h = b.HeightM;
        if (width < 3 || h is < 5.7 or > 22 || b.Style is "modern" or "civic" || Named.Contains(b.Id) ||
            tags?.Use is not ("house" or "terrace" or "residential" or "apartments") || tags.Shop is "pub" or "food") return null;
        var (ce, _) = Centre(b);
        bool mansion = street is "Chelsea Embankment" or "Cheyne Court" or "Tite Street" or "Ormonde Gate" or "Sloane Court West"
            or "Sloane Court East" or "Franklins Row" || street is "Cheyne Walk" or "Oakley Street" && ce < 527450;
        bool georgian = street is "Cheyne Walk" or "Royal Hospital Road" or "Christchurch Street" or "Paradise Walk" or "Physic Place"
            or "Bloomfield Terrace" or "St. Barnabas Street";
        if (!mansion && !georgian) return null;
        if (h >= 10 && (mansion || tags.Use == "apartments"))
            return (LondonBay.RedMansion, h < 17 ? 3 : 1, 6);
        return h < 7.5 ? (LondonBay.RichmondGeorgian, 0, 5.8)
            : h < 11.5 ? (LondonBay.RichmondGeorgian, seed % 4 == 0 ? 2 : 1, 5.8)
            : h <= 14.5 ? (LondonBay.RichmondGeorgian, 3, 5.8) : null;
    }

    /// <summary>PimlicoParade on Pimlico Road and the corners of Lower Sloane Street and Bloomfield Terrace (5.2 m plots): a shop, an
    /// untagged building or flats over shops, 7.7-16.5 m: under 12 m the stucco shop house where OSM maps stucco (2), else the red-brick
    /// parade (0) or, a third of them, the one with the canted bay under a Dutch gable (1); taller the stock-brick block under its
    /// mansard (3). Pimlico Road's two-storey shops under 7.7 m keep the shared low shop; the corner blocks over 16.5 m, the pub, the
    /// church and the medical centre keep the shared rules. Everything else in the box is Chelsea's (the Sloane Court mansions, the
    /// Bloomfield Terrace and St Barnabas Street houses).</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Pimlico(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        const double pitch = 5.2;
        var street = tags?.Street;
        var h = b.HeightM;
        bool parade = street == "Pimlico Road" || street is "Lower Sloane Street" or "Bloomfield Terrace" && Trade(tags);
        if (!parade || tags?.Use is "house" or "terrace") return Chelsea(b, tags, road, east, north, width, seed);
        if (width < 3 || h is < 7.7 or > 16.5 || b.Style == "civic" || Named.Contains(b.Id) || tags?.Shop == "pub" ||
            tags?.Use is not (null or "retail" or "commercial" or "apartments" or "residential")) return null;
        if (h >= 12) return (LondonBay.PimlicoParade, 3, pitch);
        return (LondonBay.PimlicoParade, tags?.Material == "stucco" ? 2 : seed % 3 == 0 ? 1 : 0, pitch);
    }

    // Buckingham Palace Road north of Victoria Square (from 179 315 N) and Palace Place: the red-brick mansions over shops, but the
    // Rubens' Portland-stone front, which is Grosvenor Gardens' French block.
    const string Rubens = "osm-538457911";

    /// <summary>Victoria's streets by the Palace (6 m bays): on Buckingham Palace Road north of Victoria Square and Palace Place, and
    /// any building OSM maps in brick, the red-brick mansions 9-27 m (over shops: the gabled block to 18 m, 0, taller the mansard one,
    /// 2; homes the mansard mansion to 17 m, 3, taller the gabled one, 1). Else GrosvenorGardens on Grosvenor Gardens, Beeston Place,
    /// Victoria Square, Lower Grosvenor Place and Buckingham Palace Road: 11-17.5 m the Regency stucco house of Victoria Square (0), over
    /// a shopfront (1) where OSM maps a shop or, off Victoria Square and Beeston Place, no house; 19-26.5 m the French Second Empire
    /// block under its mansard (2), taller to 31 m the block under its pavilion roof (3). The landmarks, the modern blocks (the Nova
    /// towers, University House), pubs, mews and Eaton Lane keep the shared rules.</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Victoria(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        const double pitch = 6;
        var street = tags?.Street;
        var h = b.HeightM;
        if (width < 3 || h is < 9 or > 31 || b.Style is "modern" or "civic" || Named.Contains(b.Id) || tags?.Material == "glass" ||
            tags?.Use is "church" or "hotel" or "office" or "garage" or "garages")
            return null;
        var (_, cn) = Centre(b);
        bool red = street is "Buckingham Palace Road" && cn > 179315 && b.Id != Rubens || street is "Palace Place"
            || tags?.Material == "brick" && street is "Grosvenor Gardens" or "Buckingham Palace Road";
        if (red)
            return h > 27 ? null : Trade(tags)
                ? (LondonBay.RedMansion, h < 18 ? 0 : 2, pitch)
                : (LondonBay.RedMansion, h < 17 ? 3 : 1, pitch);
        if (tags?.Shop == "pub" || street is not ("Grosvenor Gardens" or "Beeston Place" or "Victoria Square" or "Lower Grosvenor Place"
                or "Buckingham Palace Road")) return null;
        if (h < 11 || h is > 17.5 and < 19) return null;
        if (h <= 17.5)
        {
            bool shop = tags?.Shop is not null || tags?.Use != "house" && street is "Buckingham Palace Road" or "Lower Grosvenor Place";
            return (LondonBay.GrosvenorGardens, shop ? 1 : 0, pitch);
        }
        return (LondonBay.GrosvenorGardens, h < 26.5 ? 2 : 3, pitch);
    }
}
