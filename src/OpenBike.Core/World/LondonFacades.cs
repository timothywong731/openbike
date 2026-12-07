using System.Text.Json;

namespace OpenBike.Core.World;

// Delivery plan F2: each building's facade style from data. facades.json (worldbuild/facades.py) carries what OSM and the EA LiDAR say
// about a building's street front; the street profiles below say what a street is built of where OSM is silent (most buildings: OSM
// maps building:material on about one in eight). Everything answers from the building's id and tags alone, so every chunk that
// draws a building agrees on its style.

/// <summary>One facades.json building: the street it fronts, building:levels, building=*, building:material and building:colour
/// families, roof (mansard, pitched, flat, dome), listing grade, the ground floor's trade, its shop count and the LiDAR's eaves and
/// ridge (metres above ground). Unknown: null.</summary>
public sealed record FacadeTags(string? Street = null, int? Levels = null, string? Use = null, string? Material = null, string? Colour = null,
    string? Roof = null, string? Grade = null, string? Shop = null, int Units = 0, double? Eaves = null, double? Ridge = null);

/// <summary>The area's facades.json; absent or unreadable: empty (every building keeps the street-free rules).</summary>
public sealed class LondonFacadeData(Dictionary<string, FacadeTags> buildings)
{
    sealed record File(Dictionary<string, FacadeTags>? Buildings);

    static readonly JsonSerializerOptions Options = new() { PropertyNameCaseInsensitive = true };

    public int Count => buildings.Count;

    public FacadeTags? Tags(string id) => buildings.GetValueOrDefault(id);

    public static LondonFacadeData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return new([]);
        try { return new(JsonSerializer.Deserialize<File>(json, Options)?.Buildings ?? []); }
        catch (JsonException) { return new([]); } // a damaged optional file is the same as an absent one
    }
}

/// <summary>A frontage's roofline: a parapet (balustraded on stone and stucco) or a slate mansard with dormers behind it.</summary>
public enum LondonRoof { Parapet, Mansard }

public static class LondonFacades
{
    // Per street: its masonry mix (weights), the share of buildings with a shop on the ground floor, the share with a mansard roof
    // (where neither OSM nor the LiDAR says), what a white building is (Portland stone or painted stucco), whether its stone buildings
    // include palazzi (St James's clubhouses, Whitehall's offices) and whether its big stone shops are department stores. From the
    // Historic England list entries and OSM along each street and look-only Geograph/Commons photographs (content/urban/SOURCES.md).
    sealed record Profile((LondonMasonry Masonry, int Weight)[] Mix, double Shops, double Mansards, LondonMasonry White, bool Palazzi = false,
        bool Stores = false);

    const LondonMasonry Stock = LondonMasonry.StockBrick, Red = LondonMasonry.RedBrick, Georgian = LondonMasonry.Georgian,
        Stucco = LondonMasonry.Stucco, Stone = LondonMasonry.Stone, Modern = LondonMasonry.ModernStone, Glass = LondonMasonry.Glass;

    static readonly Dictionary<string, Profile> Streets = new()
    {
        // Georgian stock-brick terraces with shops, post-war infill and a few stone and red-brick blocks.
        ["Baker Street"] = new([(Stock, 45), (Georgian, 12), (Red, 10), (Stone, 13), (Modern, 15), (Stucco, 5)], .9, .5, Stucco),
        // Four-storey stock-brick terraces (1780-1820), unbroken, a little stucco at the ends; few shops.
        ["Gloucester Place"] = new([(Stock, 80), (Georgian, 10), (Stucco, 6), (Red, 4)], .08, .6, Stucco),
        ["Montagu Square"] = new([(Stock, 85), (Stucco, 15)], 0, .6, Stucco),
        ["Portman Square"] = new([(Stock, 50), (Stone, 25), (Modern, 15), (Georgian, 10)], .05, .55, Stone),
        // Edwardian stone and faience stores, red-brick and terracotta blocks, post-war glass.
        ["Oxford Street"] = new([(Stone, 40), (Red, 15), (Stock, 15), (Modern, 20), (Glass, 10)], 1, .35, Stone, Stores: true),
        ["Marylebone Road"] = new([(Stone, 45), (Stock, 25), (Modern, 15), (Red, 10), (Stucco, 5)], .1, .4, Stone),
        // Portland-stone hotels and mansions, the stucco houses of its south end.
        ["Park Lane"] = new([(Stone, 50), (Stucco, 20), (Modern, 15), (Red, 15)], .1, .45, Stone),
        ["Hamilton Place"] = new([(Stone, 60), (Stucco, 20), (Stock, 20)], 0, .5, Stone),
        // Red-brick and stone mansion blocks and stores.
        ["Knightsbridge"] = new([(Stone, 35), (Red, 30), (Stock, 15), (Modern, 15), (Stucco, 5)], .7, .5, Stone, Stores: true),
        ["Piccadilly"] = new([(Stone, 55), (Red, 15), (Modern, 15), (Stock, 15)], .6, .5, Stone, Stores: true),
        // Government offices in Portland stone.
        ["Whitehall"] = new([(Stone, 85), (Red, 10), (Modern, 5)], .1, .45, Stone, Palazzi: true),
        ["Strand"] = new([(Stone, 50), (Stock, 15), (Red, 15), (Modern, 20)], .85, .4, Stone, Stores: true),
        ["Cockspur Street"] = new([(Stone, 80), (Modern, 20)], .3, .4, Stone),
        ["Pall Mall East"] = new([(Stone, 80), (Modern, 20)], .3, .4, Stone),
        // Clubland: stone and stucco palazzi, a few brick houses.
        ["Pall Mall"] = new([(Stone, 60), (Stucco, 20), (Red, 10), (Stock, 10)], .1, .4, Stone, Palazzi: true),
        ["Waterloo Place"] = new([(Stone, 70), (Stucco, 30)], .1, .4, Stone, Palazzi: true),
        ["St James's Square"] = new([(Stone, 50), (Stock, 30), (Stucco, 20)], 0, .5, Stone, Palazzi: true),
        ["Carlton House Terrace"] = new([(Stucco, 80), (Stone, 20)], 0, .3, Stucco, Palazzi: true),
    };

    /// <summary>Does the street have a profile (its buildings' masonry, shops and roofs follow it)?</summary>
    public static bool IsStyledStreet(string? street) => street is not null && Streets.ContainsKey(street);

    // The streets delivery plan F2 names: their buildings get fitted frontages along their whole length, beyond the ridden district.
    static readonly HashSet<string> Fitted = ["Baker Street", "Gloucester Place", "Marylebone Road", "Oxford Street", "Park Lane",
        "Portman Square", "Knightsbridge", "Piccadilly", "Whitehall", "Strand", "Pall Mall", "St James's Square", "Waterloo Place"];

    /// <summary>Is the street one whose buildings get frontages along its whole length (F2's streets)?</summary>
    public static bool IsFittedStreet(string? street) => street is not null && Fitted.Contains(street);

    static double Roll(uint seed, uint salt)
    {
        var h = unchecked((seed ^ salt) * 0x9E3779B1u);
        h ^= h >> 15;
        h = unchecked(h * 0x85EBCA77u);
        h ^= h >> 13;
        return (h % 10007) / 10007.0;
    }

    /// <summary>The masonry OSM's building:material and building:colour say, else the building's street mix (tall blocks: modern);
    /// null when neither says.</summary>
    public static LondonMasonry? Masonry(FacadeTags? tags, uint seed, double height)
    {
        if (tags is null) return null;
        var profile = tags.Street is null ? null : Streets.GetValueOrDefault(tags.Street);
        var white = profile?.White ?? Stucco;
        LondonMasonry? tagged = (tags.Material, tags.Colour) switch
        {
            ("brick", "red") or (null, "red") => Red,
            ("brick", "dark") or (null, "dark") => Georgian,
            ("brick", "white") => Stucco, // painted brick
            ("brick", _) or (null, "stock") => Stock,
            ("stucco", _) => Stucco,
            ("stone", _) => Stone,
            ("glass", _) => Glass,
            ("modern", _) => Modern,
            ("tudor", _) => LondonMasonry.Tudor,
            (null, "white") => white,
            (null, "grey") => Stone, // weathered Portland stone
            _ => null,
        };
        if (tagged is not null || profile is null) return tagged;
        if (height > 30) return Roll(seed, 11) < .35 ? Glass : Modern;
        var total = profile.Mix.Sum(m => m.Weight);
        var pick = Roll(seed, 3) * total;
        foreach (var (masonry, weight) in profile.Mix)
            if ((pick -= weight) < 0) return masonry;
        return profile.Mix[^1].Masonry;
    }

    /// <summary>Do the family's four elevations split by roofline (frontages.json: 0-1 parapet, 2-3 mansard)? Glass, mews, the
    /// Tudor court and Carlton's pavilions keep their own roofs.</summary>
    public static bool HasRoofline(LondonBay bay) =>
        bay is not (LondonBay.CurtainWall or LondonBay.Mews or LondonBay.TudorCourt or LondonBay.CarltonPavilion);

    /// <summary>The roofline: OSM's roof:shape or the LiDAR (facades.json's roof), else the street's share of mansards; glass and
    /// modern blocks are flat.</summary>
    public static LondonRoof Roof(FacadeTags? tags, LondonMasonry masonry, uint seed)
    {
        if (masonry is LondonMasonry.Glass or LondonMasonry.ModernStone) return LondonRoof.Parapet;
        return tags?.Roof switch
        {
            "mansard" or "pitched" or "dome" => LondonRoof.Mansard,
            "flat" => LondonRoof.Parapet,
            _ => Roll(seed, 7) < (tags?.Street is { } s && Streets.TryGetValue(s, out var p) ? p.Mansards : .5)
                ? LondonRoof.Mansard : LondonRoof.Parapet,
        };
    }

    /// <summary>Does the building have a shopfront: OSM maps a shop or food place in it, else (not a residential building) its
    /// street's share of shops.</summary>
    public static bool Shopfront(FacadeTags? tags, uint seed)
    {
        if (tags is null) return false;
        if (tags.Shop is not null) return true;
        if (tags.Use is "residential" or "apartments" or "house" or "hotel" or "church" or "embassy" or "government" or "museum")
            return false;
        return tags.Street is { } s && Streets.TryGetValue(s, out var p) && Roll(seed, 5) < p.Shops;
    }

    /// <summary>F3: the sign atlas's block of eight invented names (tools/assets/frontage_signs.py) a shop unit's fascia reads, from
    /// the trade OSM maps in its building: pubs 0, food as cafes 8, dining rooms 16 or tea rooms 24 (by the unit's seed), fashion 32,
    /// books 40, florists 48, grocers 56; else the elevation's own block.</summary>
    public static int SignBlock(string? trade, int elevation, uint unitSeed) => trade switch
    {
        "pub" => 0,
        "food" => 8 + 8 * (int)(Roll(unitSeed, 23) * 3),
        "fashion" => 32,
        "books" => 40,
        "florist" => 48,
        "grocer" => 56,
        _ => elevation,
    };

    /// <summary>The bay family for a building's masonry, shopfront, trade and height (metres); null: no fitted frontage (the
    /// building's own extrusion stays).</summary>
    public static LondonBay? Bay(FacadeTags? tags, LondonMasonry masonry, bool shop, double height, uint seed)
    {
        var trade = tags?.Shop;
        var profile = tags?.Street is { } s ? Streets.GetValueOrDefault(s) : null;
        return masonry switch
        {
            LondonMasonry.Tudor => LondonBay.TudorCourt,
            LondonMasonry.Mews or LondonMasonry.Service => null,
            LondonMasonry.Glass => height >= 10 ? LondonBay.CurtainWall : null,
            LondonMasonry.ModernStone => height >= 14 ? LondonBay.CurtainWall : shop ? LondonBay.BrickRetail : null,
            LondonMasonry.Stucco => shop ? LondonBay.StoneArch : LondonBay.NashTerrace,
            LondonMasonry.Stone when shop => profile is { Stores: true } && height >= 18 && trade is null or "fashion" or "shop"
                ? LondonBay.DepartmentStore : LondonBay.StoneArch,
            LondonMasonry.Stone => profile is { Palazzi: true } && Roll(seed, 13) < .5 ? LondonBay.CarltonTerrace : LondonBay.ParkMansion,
            LondonMasonry.RedBrick when shop => height >= 16 ? LondonBay.TerracottaRetail : LondonBay.BrickShop,
            LondonMasonry.RedBrick => height > 21 ? LondonBay.AdmiraltyOffice : LondonBay.EdwardianBay,
            _ when !shop => LondonBay.Townhouse,
            _ => trade switch
            {
                "grocer" or "florist" => LondonBay.StockGrocer,
                "books" => LondonBay.OrielTerrace,
                "food" or "pub" => LondonBay.BrickShop,
                _ when height >= 19 => Roll(seed, 17) < .5 ? LondonBay.BalconyRetail : LondonBay.BrickRetail,
                null => (Roll(seed, 19) * 6) switch { < 1 => LondonBay.StockGrocer, < 2 => LondonBay.OrielTerrace, _ => LondonBay.BrickShop },
                _ => LondonBay.BrickShop,
            },
        };
    }
}
