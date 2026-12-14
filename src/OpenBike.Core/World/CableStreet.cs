using System.Text.RegularExpressions;

namespace OpenBike.Core.World;

/// <summary>W5 palace-limehouse: the East End's own fronts along route palace-limehouse (LocalDistricts "cable-street"; the kit in
/// _frontages_palace_limehouse.py). Royal Mint Street's Victorian shops and Cable Street's Georgian terraces (192-230, Grade II), their
/// shops and corner pubs take CableTerrace; the council flats take StepneyWalkup (the 1930s walk-ups OSM names, and the blocks whose
/// LiDAR ridge stands 2 m or more over their eaves: a pitched roof) or StepneyDeck (the flat-roofed post-war slabs). Each wall keeps
/// the elevation of its building's height and use, and a building no elevation fits within a quarter of its height (the game scales
/// the elevation's top to the building's) keeps the shared rules: no storey is stretched or squashed past a quarter.</summary>
public static class CableStreet
{
    // The 1930s walk-ups along Cable Street (walk notes): pitched clay-tile roofs whatever the LiDAR reads.
    static readonly HashSet<string> Walkups = ["Fisher House", "Chamberlain House", "Gosling House", "Newton House", "Richard Neale House"];
    static readonly HashSet<string> Rendered = ["Newton House", "Richard Neale House"];   // cream render (walk notes, 7050)

    // Replaced by their own models (W5 palace-limehouse): St George's Town Hall, the Church of St Mary, Cable Street Studios.
    static readonly HashSet<string> Landmarks = ["osm-41981763", "osm-192357239", "osm-96563206"];

    // Halls, museums, stations, studios, baths and wharves whose tags don't say so (Wilton's Music Hall, the Jack the Ripper Museum, the
    // Wapping Telephone Exchange, Reservoir Studios, St George's Swimming Pools, the Limehouse wharf conversions), and the saints'
    // churches named for their saint alone ("St. Pauls London Docks" on Dock Street).
    static readonly Regex Institution = new(
        @"\b(Church|Chapel|Hall|Museum|Station|Exchange|Centre|Studios?|Wharf|Building|School|Library|Mosque|Synagogue|Pools?|Baths)\b|^St\.?\s",
        RegexOptions.IgnoreCase);

    // The elevations' tops (frontages.json, the order of _frontages_palace_limehouse.FAMILIES; W5PalaceLimehouseTests checks both).
    static readonly double[] TerraceTops = [10.21, 10.51, 10.66, 12.81];
    static readonly double[] WalkupTops = [10.95, 13.8, 16.65, 16.65];
    static readonly double[] DeckTops = [9.56, 12.46, 12.46, 15.36];

    static readonly Regex Pub = new(@"\b(Inn|Arms|Tavern|Public House)\b", RegexOptions.IgnoreCase);

    // The streets of the terraces: the route's own, and the old side streets at its corners.
    static bool TerraceStreet(string? s) => s is null or "Cable Street" or "Royal Mint Street" or "Dock Street" or "Cannon Street Road"
        or "Horseferry Road" or "Narrow Street" or "Butcher Row";

    public static (LondonBay Bay, int? Elevation, double Pitch)? Style(Building b, FacadeTags? tags, string road, double east, double north,
        double width, uint seed)
    {
        var h = b.HeightM;
        var name = b.Name ?? "";
        bool walkup = Walkups.Contains(name);
        // Churches, stations, halls, the landmarks, modern towers (OSM or LiDAR over 19.5 m) and low sheds keep the shared rules; a
        // building under 8 m (the two-storey houses at 7650) is guarded on purpose: no squashed three-storey front.
        if (width < 3 || h < 8 || Landmarks.Contains(b.Id) || Institution.IsMatch(name) || b.Style is "civic" or "modern" ||
            !walkup && (h > 19.5 || tags?.Ridge > 19.5 || tags?.Eaves > 18.5) ||
            tags?.Use is "church" or "chapel" or "school" or "office" or "train_station" or "service" or "industrial" or "warehouse"
                or "garage" or "garages" or "shed" or "commercial" or "retail" or "hotel" or "construction") return null;
        bool pub = tags?.Shop == "pub" || Pub.IsMatch(name);
        bool shop = !pub && tags?.Shop is not null;
        // Flats: tagged so, named as the estates' blocks are, or an untagged or residential block of four storeys or more on the
        // estates' side streets (Dellow, Bewley, Sage and Hardinge Streets).
        bool flats = walkup || tags?.Use == "apartments" || Regex.IsMatch(name, @" (House|Court|Mansions|Close)$") ||
            tags?.Use is null or "residential" && h >= 11 && !TerraceStreet(tags?.Street);
        // Royal Mint Street's Victorian terrace (west of Dock Street): its untagged fronts are the shops.
        if (east < 534150)
            return TerraceStreet(tags?.Street) ? Terrace(h, pub, shop || tags?.Use is null) : null;
        if (pub || shop)
            return TerraceStreet(tags?.Street) ? Terrace(h, pub, true) : null;
        // The council estates between Cannon Street Road and Butcher Row.
        if (flats && east < 536000)
        {
            bool pitched = walkup || tags is { Ridge: { } ridge, Eaves: { } eaves } && ridge - eaves >= 2;
            if (pitched)
                return Fit(LondonBay.StepneyWalkup, WalkupTops, h < 11 ? 0 : h < 14.4 ? 1 : Rendered.Contains(name) ? 3 : 2, h, 9);
            return Fit(LondonBay.StepneyDeck, DeckTops, h < 11 ? 0 : h < 14 ? (seed & 1) == 0 ? 1 : 2 : 3, h, 7.2);
        }
        if (!flats && TerraceStreet(tags?.Street) && tags?.Use is null or "house" or "residential" or "terrace")
            return Terrace(h, false, false);
        return null;
    }

    // The terrace's elevations (the kit's order): the house, the house with a shop, the corner pub, the four-storey Victorian shop (for
    // shops only: a tall house or pub no elevation fits keeps the shared rules).
    static (LondonBay, int?, double)? Terrace(double h, bool pub, bool shop) =>
        Fit(LondonBay.CableTerrace, TerraceTops, pub ? 2 : shop ? h < 11.3 ? 1 : 3 : 0, h, 4.6);

    // The elevation, where the game's vertical scale (the building's height over the elevation's top) stays within a quarter.
    static (LondonBay, int?, double)? Fit(LondonBay bay, double[] tops, int elevation, double h, double pitch) =>
        h / tops[elevation] is >= .75 and <= 1.25 ? (bay, elevation, pitch) : null;
}
