namespace OpenBike.Core.World;

/// <summary>W5 richmond: the frontage families of route richmond's streets (LocalDistricts "richmond" and "kew"). The shops of George
/// Street, The Quadrant, Hill Street, Hill Rise and Kew Road by the station and the circus take RichmondParade; the Georgian houses of
/// Richmond Hill, Hill Rise, Petersham Road and Kew Green RichmondGeorgian; the Victorian villas of Kew Road and Kew Bridge Road
/// KewRoadVilla. Each wall keeps the elevation of its building's height (frontages.json, _frontages_richmond.py), so no storey is
/// stretched past a quarter.</summary>
public static class Richmond
{
    static bool House(FacadeTags? t) => t?.Use is "house" or "residential" or "detached" or "semidetached_house" or "terrace" or "apartments";

    // Named churches, halls, theatres and cinemas whose OSM tags don't say so (St Elizabeth of Portugal, the Old Town Hall with a
    // stray shop tag, the Orange Tree Theatre, the Odeon studio).
    static readonly System.Text.RegularExpressions.Regex Institution = new(
        @"\b(Church|Chapel|Cathedral|Abbey|Priory|Temple|Mosque|Synagogue|Meeting House|Fellowship|Memorial Hall|Town Hall|Hall of|Theatre|Cinema|Odeon|Museum)\b|^St\.? ",
        System.Text.RegularExpressions.RegexOptions.IgnoreCase);

    public static (LondonBay Bay, int? Elevation, double Pitch)? Style(Building b, FacadeTags? tags, string road, double east, double north,
        double width, uint seed)
    {
        // Churches, stations, schools, hotels, offices, Kew Gardens' glasshouses and the big modern blocks keep the shared rules.
        if (Institution.IsMatch(b.Name ?? "") || width < 3 || b.HeightM > 16 || b.Style == "civic" || tags?.Shop == "pub" ||
            tags?.Use is "church" or "chapel" or "school" or "hotel" or "office" or "train_station" or "garage" or "garages" or "shed"
                or "warehouse" or "industrial" or "glasshouse" or "laboratory" or "visitor_centre" or "pavilion" or "roof"
                or "college" or "parking" or "boathouse" ||
            b.Style == "modern" && (b.HeightM > 13 || width > 25)) return null;
        bool commercial = tags?.Shop is not null || tags?.Use is "retail" or "commercial";
        bool home = !commercial && House(tags);
        var (ce, cn) = (b.Footprint.Average(p => p[0]), b.Footprint.Average(p => p[1]));
        // A named building neither shop nor house: in the town a bank or clinic (the parade), on Kew Road and the hill a house put to
        // business; past Kew Bridge an institution (the leisure centre), left to the shared rules.
        if (!commercial && !home && !string.IsNullOrEmpty(b.Name) && cn >= 177900) return null;
        // The Old Deer Park and Kew Gardens lie west of Kew Road from 175 700 N to Kew Green: their buildings keep the shared rules.
        if (cn is > 175700 and < 177390 && ce < KewRoadE(cn)) return null;
        // A one-storey shop is the shared single-storey parade front; a low lodge, shed or wall building is left to the shared rules
        // (the shared mews front, or none if it is not the building's main wall).
        if (b.HeightM < 5.7) return commercial ? (LondonBay.Parade, null, 5.1) : null;
        // The town centre (George Street, The Quadrant, Hill Street, the foot of Hill Rise, Kew Road to the station) and the Kew Road
        // shops north of the circus: shops, and the untagged buildings between them, are the parade; houses and flats stand on the hill.
        bool town = ce is > 517700 and < 518140 && cn is > 174440 and < 175330;
        bool kewRoad = cn is >= 175330 and < 177390;
        if (commercial || town && !home)
            return (LondonBay.RichmondParade, b.HeightM < 8 ? 0 : b.HeightM < 11.2 ? (seed % 3 == 0 ? 2 : 1) : 3, 5);
        if (kewRoad || cn >= 177900)
            return b.HeightM > 13.5 ? null : (LondonBay.KewRoadVilla, (b.HeightM < 8.7 ? 0 : 2) + (int)(seed & 1), 6.6);
        // Richmond Hill, Hill Rise, Petersham Road and Kew Green: the Georgian terraces.
        return (LondonBay.RichmondGeorgian, b.HeightM < 8.2 ? 0 : b.HeightM < 11.5 ? (seed % 4 == 0 ? 2 : 1) : 3, 5.8);
    }

    // Kew Road's centreline (route richmond's kew-road-b, OSM), north to east: from Richmond Circus to Kew Green.
    static readonly (double N, double E)[] KewRoad =
        [(175375, 518178), (175676, 518459), (176042, 518629), (176451, 518711), (176855, 518817), (177236, 518986), (177630, 519014)];

    static double KewRoadE(double n)
    {
        for (var i = 1; i < KewRoad.Length; i++)
            if (n <= KewRoad[i].N)
                return KewRoad[i-1].E + (KewRoad[i].E - KewRoad[i-1].E) * (n - KewRoad[i-1].N) / (KewRoad[i].N - KewRoad[i-1].N);
        return KewRoad[^1].E;
    }
}
