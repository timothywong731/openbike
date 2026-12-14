namespace OpenBike.Core.World;

/// <summary>W5 albert-bridge: the Style functions of LocalDistricts' putney, wandsworth-riverside and knightsbridge entries (the
/// route walk's local types; elevations: tools/assets/_frontages_albert_bridge.py). Guards on facades.json's street, use, shop and
/// height; a building they do not take keeps the shared rules (null).</summary>
public static class AlbertBridgeLocal
{
    // The route's surveyed landmarks (tools/assets/albert_bridge_survey.json ways) and Oratory House: never a local front.
    static readonly HashSet<string> Named = ["osm-149173453", "osm-851727368", "osm-231522322", "osm-3848545", "osm-237702955",
        "osm-32427834", "osm-211484721", "osm-149173466", "osm-25739565", "osm-535163549", "osm-369245408", "osm-149173469",
        "osm-149173471", "osm-300351504", "osm-185084284", "osm-290321029", "osm-149173477", "osm-38215816", "osm-96128938",
        "osm-1011414093", "osm-38318289", "osm-26706806", "osm-29795", "osm-851727369"];

    static bool Trade(FacadeTags? t) => t?.Shop is not null || t?.Use is "retail" or "commercial";

    /// <summary>PutneyParade on Lower Richmond Road, Putney High Street and Putney Bridge Road (5.4 m plots): a shop under 9.5 m the
    /// two-storey stock-brick parade (0), taller the three-storey red-brick parade (1: Putney High Street, a third of the others) or
    /// the gabled bay parade (2); a house 4.7-11 m the bay-fronted terrace house (3). A shop under 4.7 m is the one-storey Parade on
    /// purpose; a lower house (a single-storey cottage or extension), flats, pubs, churches, garages and civic buildings keep the
    /// shared rules, which front a low building only on a side street, with the mews if its masonry is the mews'.</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Putney(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        const double pitch = 5.4;
        var street = tags?.Street;
        if (width < 3 || b.HeightM > 14 || b.Style == "civic" || Named.Contains(b.Id) || tags?.Shop == "pub" ||
            tags?.Use is "church" or "garage" or "garages" or "pub" or "school" or "civic" ||
            street is not ("Lower Richmond Road" or "Putney High Street" or "Putney Bridge Road")) return null;
        if (Trade(tags) || tags?.Use is null && street == "Putney High Street")
            return b.HeightM < 4.7 ? (LondonBay.Parade, null, 5.1)
                : b.HeightM < 9.5 ? (LondonBay.PutneyParade, 0, pitch)
                : (LondonBay.PutneyParade, street == "Putney High Street" || seed % 3 == 0 ? 1 : 2, pitch);
        return tags?.Use is "house" or "terrace" or "residential" && b.HeightM is >= 4.7 and <= 11
            ? (LondonBay.PutneyParade, 3, pitch) : null;
    }

    /// <summary>RiversideBlock on the Wandsworth and Battersea riverside's streets (7 m bays), 8-36 m flats, offices of trade or
    /// unmapped blocks: under 16 m the four-storey brick (0) or, on Lombard Road and half the others, the rendered 1990s block (1);
    /// to 23 m the six-storey block with its set-back attic (2); taller the eight-storey rendered block (3). Houses, industry,
    /// warehouses, offices, hotels and churches keep the shared rules, as do sheds OSM maps only as a shop (the self-storage blocks).</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Riverside(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        const double pitch = 7;
        if (width < 3 || b.HeightM is < 8 or > 36 || b.Style == "civic" || Named.Contains(b.Id) ||
            tags?.Use is not (null or "apartments" or "residential" or "commercial") || tags?.Use is null && tags?.Shop == "shop" ||
            tags?.Street is not ("Swandon Way" or "Smugglers Way" or "Juniper Drive" or "York Road" or "Gartons Way" or "Mendip Road"
                or "Chatfield Road" or "Lombard Road" or "Bridges Court" or "Vicarage Crescent" or "Battersea Square")) return null;
        if (b.HeightM < 16) return (LondonBay.RiversideBlock, tags.Street == "Lombard Road" || (seed & 1) == 1 ? 1 : 0, pitch);
        return (LondonBay.RiversideBlock, b.HeightM < 23 ? 2 : 3, pitch);
    }

    /// <summary>RedMansion on Brompton Road and the Knightsbridge streets off it (6 m bays), 9-27 m (taller, stretched past a third):
    /// a building with shops (OSM's shop or trade, or no use on Brompton Road) the gabled block over shops to 18 m (0), taller the
    /// mansard one (2); homes the gabled mansion from 14.5 m (1), lower the mansard one (3). The named landmarks, modern and glass
    /// blocks, churches and pubs keep the shared rules; so do buildings under 9 m (the mews masonry of a low one fronts only a side
    /// street, with the mews).</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Knightsbridge(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        const double pitch = 6;
        var street = tags?.Street;
        if (width < 3 || b.HeightM is < 9 or > 27 || b.Style is "modern" or "civic" || Named.Contains(b.Id) ||
            tags?.Material == "glass" || tags?.Use is "church" or "oratory" || tags?.Shop == "pub" ||
            street is not ("Brompton Road" or "Thurloe Place" or "Brompton Square" or "Montpelier Street" or "Cheval Place"
                or "Brompton Place" or "Beauchamp Place" or "Hans Road" or "Ovington Gardens")) return null;
        return Trade(tags) || tags?.Use is null && street == "Brompton Road"
            ? (LondonBay.RedMansion, b.HeightM < 18 ? 0 : 2, pitch)
            : (LondonBay.RedMansion, b.HeightM < 14.5 ? 3 : 1, pitch);
    }
}
