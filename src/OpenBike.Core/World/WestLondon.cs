namespace OpenBike.Core.World;

/// <summary>West London street fronts. Eastings separate the different stretches of the A4020,
/// which share the same street name. The limits keep the profiles out of central London.</summary>
public static class WestLondon
{
    public static bool InDistrict(double e, double n) => e is >= 517450 and < 525940 && n is > 179650 and < 181150;

    static bool House(FacadeTags? t) => t?.Use is "house" or "residential" or "detached" or "semidetached_house" or "terrace";

    public static LondonMasonry? Finish(Building b, FacadeTags? tags, double east)
    {
        if (b.Id.StartsWith("ea-villa-", StringComparison.Ordinal)) return b.HeightM < 9.4 ? LondonMasonry.RedBrick : LondonMasonry.StockBrick;
        if (b.Id.StartsWith("ea-block-", StringComparison.Ordinal)) return LondonMasonry.RedBrick;
        if (b.Id.StartsWith("ea-parade-", StringComparison.Ordinal)) return LondonMasonry.StockBrick;
        if (tags?.Shop is null && House(tags))
            return east >= 523900 ? LondonMasonry.Stucco : east < 522000 ? LondonMasonry.RedBrick : LondonMasonry.StockBrick;
        return null;
    }

    public static (LondonBay Bay, int? Elevation, double Pitch)? Style(Building b, FacadeTags? tags,
        string road, double east, double width, uint seed)
    {
        if (width < 3 || b.HeightM > 22 || b.Style == "civic" ||
            tags?.Use is "church" or "garage" or "garages" or "shed" or "warehouse" or "industrial" or "train_station") return null;
        bool main = LondonFrontages.IsRoad(road);
        bool parade = b.Id.StartsWith("ea-parade-", StringComparison.Ordinal);
        bool commercial = tags?.Shop is not null || tags?.Use == "retail" || parade;
        bool home = !commercial && (House(tags) || b.Id.StartsWith("ea-villa-", StringComparison.Ordinal));
        // Uxbridge Road crosses Ealing Common before the shops, gardens and flats of Acton,
        // then becomes a dense parade again east of Askew Road.
        bool highStreet = main && (east < 518220 || east is > 518830 and < 519050 or > 519680 and < 520480
            or > 522300 and < 523800 or > 524480 and < 524620 or > 524950 and < 525550);
        if (b.HeightM < 5.7)
            return commercial || highStreet && !home && b.HeightM >= 3 ? (LondonBay.Parade, null, 5.1) : null;
        if (tags?.Shop == "pub") return (LondonBay.BrickShop, 0, 5);
        if (commercial || !home && highStreet && tags?.Use is not ("apartments" or "office" or "hotel"))
        {
            if (b.HeightM < 9) return (LondonBay.LowShop, (int)(seed % 2), 5);
            if (b.HeightM < 14 && east < 523800)
                return east < 520500 && seed % 3 != 0 ? (LondonBay.BrickShop, 1, 4.9) : (LondonBay.StockGrocer, null, 5);
            return null;
        }
        if (tags?.Use is "office" or "hotel" || b.Style == "modern" || width < 4) return null;
        if (b.Id.StartsWith("ea-block-", StringComparison.Ordinal) || tags?.Use == "apartments" && east < 523900)
            return b.HeightM > 12 ? (LondonBay.MansionBlock, 0, 6.4) : (LondonBay.WestHouse, 2, 6.6);
        if (!home && (!main || width > 30 || !string.IsNullOrEmpty(b.Name))) return null;
        if (east >= 523900 && b.HeightM >= 10 && tags?.Material is not "brick")
            return b.HeightM <= 18 ? (LondonBay.WestHouse, 3, 6.6) : (LondonBay.ParkMansion, null, 5.3);
        if (b.HeightM < 9.4) return (LondonBay.WestHouse, (int)(seed & 1), 6.6);
        return b.HeightM <= 13.7 ? (LondonBay.WestHouse, 2, 6.6) : null;
    }

    public enum Kind { Arcade, Common, Grocer, Oaks, TownHall, Church, Market, Station, Rail, Holland,
        Tower, Office, Theatre, Hotel, Gate, Pub, Inn, Shop, Circus, Broadcasting, Toys, GrandHotel }

    // OSM wall midpoints (BNG) survive reordering of a way. A remapped facade falls back
    // to the ordinary kit if the survey is too far away.
    public readonly record struct Site(double E, double N, Kind Design, string Name);
    public static readonly IReadOnlyDictionary<string, Site[]> Sites = new Dictionary<string, Site[]>
    {
        ["osm-153661809"] = [new(529529.2, 180691.5, Kind.Circus, "RIDE"), new(529539.7, 180687.3, Kind.Circus, "LONDON"),
            new(529547, 180684.6, Kind.Circus, ""), new(529550.5, 180684.1, Kind.Circus, ""), new(529553.8, 180684.4, Kind.Circus, "")],
        ["osm-272198123"] = [new(529156.1, 180958.5, Kind.Toys, "HAMLEYS")],
        ["osm-10811256"] = [new(528875.5, 181583.9, Kind.Broadcasting, ""), new(528882.7, 181572.1, Kind.Broadcasting, ""),
            new(528890.6, 181561.5, Kind.Broadcasting, ""), new(528897.4, 181555.4, Kind.Broadcasting, "B B C"),
            new(528903.8, 181553.9, Kind.Broadcasting, ""), new(528862.7, 181624.8, Kind.Broadcasting, "")],
        ["osm-9261429"] = [new(528938.8, 181479.9, Kind.GrandHotel, "THE LANGHAM")],
        ["osm-1322140"] = [new(517824.2, 180756.8, Kind.Arcade, "EALING BROADWAY"), new(517850.0, 180770.3, Kind.Arcade, ""), new(517804.7, 180745.0, Kind.Arcade, "")],
        ["osm-686691593"] = [new(518890.8, 180430.2, Kind.Common, "EALING COMMON")],
        ["osm-26295319"] = [new(519955.3, 180199.8, Kind.Grocer, ""), new(519975.5, 180205.8, Kind.Grocer, "MORRISONS")],
        ["osm-1065790883"] = [new(520158.5, 180097.6, Kind.Oaks, "THE OAKS")],
        ["osm-502767565"] = [new(520342.0, 180053.0, Kind.TownHall, "ACTON TOWN HALL")],
        ["osm-502767566"] = [new(520382.7, 180050.0, Kind.Hotel, "ACTON CENTRE")],
        ["osm-107288953"] = [new(520024.3, 180155.0, Kind.Church, "")],
        ["osm-932670052"] = [new(523189.5, 180007.4, Kind.Market, "SHEPHERD’S BUSH MARKET")],
        ["osm-112603228"] = [new(523727.0, 179908.3, Kind.Station, "SHEPHERD’S BUSH")],
        ["osm-161469209"] = [new(523801.9, 179977.6, Kind.Rail, "SHEPHERD’S BUSH")],
        ["osm-389572600"] = [new(524631.1, 180232.8, Kind.Holland, "HOLLAND PARK"), new(524626.2, 180230.4, Kind.Holland, "")],
        ["osm-112660659"] = [new(525146.3, 180424.5, Kind.Tower, "")],
        ["osm-112660656"] = [new(525186.9, 180440.9, Kind.Office, "UNITED HOUSE"), new(525199.2, 180443.8, Kind.Office, "")],
        ["osm-268111722"] = [new(525138.9, 180396.1, Kind.Theatre, "CORONET")],
        ["osm-112660662"] = [new(525013.2, 180404.1, Kind.Hotel, "RUBY ZOE")],
        ["osm-370404944"] = [new(525248.8, 180455.1, Kind.Gate, "NOTTING HILL GATE")],
        ["osm-128621452"] = [new(517931.3, 180807.8, Kind.Pub, "THE NORTH STAR")],
        ["osm-128621476"] = [new(518148.7, 180786.5, Kind.Pub, "THE SIR MICHAEL BALCON")],
        ["osm-1177896520"] = [new(518976.7, 180413.1, Kind.Pub, "JONO’S BAR")],
        ["osm-367833213"] = [new(519780.5, 180243.6, Kind.Pub, "THE WHITE HART")],
        ["osm-1065872463"] = [new(520418.1, 180068.5, Kind.Pub, "THE WINDMILL")],
        ["osm-108646360"] = [new(519943.2, 180178.8, Kind.Inn, "THE KING’S HEAD")],
        ["osm-1580241909"] = [new(519699.3, 180224.5, Kind.Pub, "THE RED LION & PINEAPPLE")],
        ["osm-1066503791"] = [new(520037.0, 180124.9, Kind.Pub, "GEORGE & DRAGON")],
        ["osm-927266043"] = [new(522334.5, 180095.4, Kind.Pub, "POCKET WATCH")],
        ["osm-952193494"] = [new(521908.2, 180093.5, Kind.Pub, "THE ASKEW")],
        ["osm-12811040"] = [new(522176.2, 180078.8, Kind.Pub, "PRINCESS VICTORIA")],
        ["osm-948721326"] = [new(522368.2, 180071.4, Kind.Pub, "CONINGHAM ARMS")],
        ["osm-880067176"] = [new(522419.5, 180097.3, Kind.Pub, "THE QUEEN ADELAIDE")],
        ["osm-159244754"] = [new(523296.9, 179977.5, Kind.Pub, "THE GREEN")],
        ["osm-159244751"] = [new(523330.7, 179970.1, Kind.Pub, "THE DEFECTOR’S WELD")],
        ["osm-159741243"] = [new(524534.1, 180186.0, Kind.Pub, "THE CASTLE")],
        ["osm-785772761"] = [new(524776.8, 180308.6, Kind.Pub, "THE MITRE")],
        ["osm-149060320"] = [new(525547.2, 180552.2, Kind.Pub, "THE CHAMPION")],
        ["osm-159741189"] = [new(524505.0, 180172.1, Kind.Shop, "DAUNT BOOKS")],
        ["osm-159741213"] = [new(524511.5, 180175.1, Kind.Shop, "LIDGATE")],
        ["osm-112603207"] = [new(523220.5, 179975.0, Kind.Shop, "BUSH THEATRE")],
        ["osm-931657720"] = [new(522819.9, 180088.0, Kind.Shop, "BUSH HALL")],
    };
}
