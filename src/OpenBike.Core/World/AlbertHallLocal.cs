using System.Text.RegularExpressions;

namespace OpenBike.Core.World;

/// <summary>W5 albert-hall: the Style functions of LocalDistricts' chiswick-king-street and kensington entries (the route walk's local
/// types; elevations: tools/assets/_frontages_albert_hall.py and _frontages_albert_bridge.py's RedMansion). Guards on facades.json's
/// street, use, shop and height; a building they do not take keeps the shared rules (null), and the districts' LowByStyleOnly keeps a
/// building under 4.7 m without a wall, as before the districts.</summary>
public static partial class AlbertHallLocal
{
    // Churches, stations, schools, civic and institutional buildings, hotels, cinemas and the big named blocks keep the shared rules
    // (Chiswick Police Station, the Polish centre, the 1930s courts and office houses of Kensington High Street), whatever OSM tags.
    [GeneratedRegex(@"\b(Church|Chapel|Station|School|College|Hall|Council|Association|Library|Police|Fire|Cinema|Odeon|Theatre|Hotel|Inn|Hilton|Museum|Cottage|Lodge)\b|^St\.? ")]
    private static partial Regex Institution();

    [GeneratedRegex(@"\b(Court|House|Square|Tower|Building)\b")]
    private static partial Regex Block();

    static bool Trade(FacadeTags? t) => t?.Shop is not null || t?.Use is "retail" or "commercial";

    static bool Home(FacadeTags? t) => t?.Use is "house" or "residential" or "terrace" or "apartments";

    // A run of neighbours (an 80 m cell) shares its brick, as the real rows do: one cell in three.
    static bool Cell(double east, double north) =>
        (((uint)Math.Floor(east / 80) ^ (uint)Math.Floor(north / 80)) * 2654435761u >> 28) % 3 == 0;

    static double Area(double[][] r) =>
        Math.Abs(Enumerable.Range(0, r.Length).Sum(i => r[i][0] * r[(i + 1) % r.Length][1] - r[(i + 1) % r.Length][0] * r[i][1])) / 2;

    /// <summary>The guards both districts share: a wall 3-40 m wide of a brick building (not modern or civic), no church, school,
    /// station, office, hotel or pub, no institution by name, no named block (a court, house or tower) unless a shop's own building
    /// (a bank or shop OSM names), not flats over shops, no shop building over 1 400 m² (a shopping centre's or an arcade's front;
    /// flats and houses are exempt, as the mansion blocks are bigger) and no grocer over 500 m² (a supermarket).</summary>
    static bool Taken(Building b, FacadeTags? tags, double width) =>
        width is >= 3 and <= 40 && b.Style is not ("modern" or "civic") && tags?.Shop != "pub" &&
        (Home(tags) || Area(b.Footprint) <= 1400) && !(tags?.Shop == "grocer" && Area(b.Footprint) > 500) &&
        tags?.Use is not ("church" or "chapel" or "school" or "college" or "university" or "train_station" or "fire_station" or "office"
            or "hotel" or "industrial" or "garage" or "garages" or "shed" or "shelter" or "civic") &&
        !Institution().IsMatch(b.Name) && (Trade(tags) && !Home(tags) || !Block().IsMatch(b.Name));

    /// <summary>ChiswickParade on Chiswick High Road and King Street (5.4 m plots), shops and untagged buildings (houses keep the shared
    /// rules: every elevation has a shopfront): 4.7-8.6 m King Street's two-storey shop cottage (0); to 11.8 m the three-storey
    /// red-brick parade (1) or, in a third of the 80 m cells, the stock one (2); to 16 m the four-storey gabled oriel parade (3).
    /// Each stretches at most 1.19 or squashes to 0.61 (the cottage's ridge, 7.75 m, over a 4.7 m shop).</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Chiswick(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        const double pitch = 5.4;
        var h = b.HeightM;
        if (h is < 4.7 or >= 16 || !Taken(b, tags, width) || tags?.Street is not ("Chiswick High Road" or "King Street") ||
            !(Trade(tags) || tags!.Use is null)) return null;
        return (LondonBay.ChiswickParade, h < 8.6 ? 0 : h < 11.8 ? Cell(east, north) ? 2 : 1 : 3, pitch);
    }

    /// <summary>The kensington district: Hammersmith Road and Kensington High Street west of the west box. KensingtonTerrace (6 m
    /// plots) for the shops and untagged buildings: 8.5-11.5 m, and to 14 m on Hammersmith Road or in a third of the cells, the arched
    /// terrace under its mansard (3, 12.35 m); to 14 m the four-storey shops (0, 13.71 m); to 17.5 m the mansard shops (2, 14.95 m);
    /// houses and flats of 9-14.5 m the stucco-fronted house (1). RedMansion (6 m) for the red-brick blocks: Hammersmith Road's mansion
    /// flats (a "Mansions" name, or flats or houses) of 12-17.5 m the mansard mansion (3, 13.38 m: stretched at most 1.31), and
    /// Kensington High Street east of 525 500 E, shops and untagged 11.5-18 m the gabled block over shops (0, 15.84 m).</summary>
    public static (LondonBay Bay, int? Elevation, double Pitch)? Kensington(Building b, FacadeTags? tags, string road, double east,
        double north, double width, uint seed)
    {
        const double pitch = 6;
        var h = b.HeightM;
        var street = tags?.Street;
        if (h is < 8.5 or > 18 || !Taken(b, tags, width) || street is not ("Hammersmith Road" or "Kensington High Street")) return null;
        bool shops = Trade(tags) || tags!.Use is null;
        bool hammersmith = street == "Hammersmith Road";
        if (hammersmith && h is >= 12 and <= 17.5 && (b.Name.Contains("Mansions", StringComparison.Ordinal) || !Trade(tags) && Home(tags)))
            return (LondonBay.RedMansion, 3, pitch);
        if (!hammersmith && east >= 525500 && shops && h >= 11.5) return (LondonBay.RedMansion, 0, pitch);
        if (!shops) return Home(tags) && h is >= 9 and <= 14.5 ? (LondonBay.KensingtonTerrace, 1, pitch) : null;
        if (h > 17.5) return null;
        return (LondonBay.KensingtonTerrace,
            h < 11.5 || h < 14 && (hammersmith || Cell(east, north)) ? 3 : h < 14 ? 0 : 2, pitch);
    }
}
