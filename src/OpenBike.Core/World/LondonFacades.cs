using System.Text.Json;

namespace OpenBike.Core.World;

// Delivery plan F2: each building's facade style from data. facades.json (worldbuild/facades.py) carries what OSM and the EA LiDAR say
// about a building's street front; the street profiles below say what a street is built of where OSM is silent (most buildings: OSM
// maps building:material on about one in eight). Everything answers from the building's id and tags alone, so every chunk that
// draws a building agrees on its style.

/// <summary>One facades.json building: the street it fronts, building:levels, building=*, building:material and building:colour
/// families, roof (mansard, pitched, flat, dome), listing grade, the ground floor's trade, its shop count, the LiDAR's eaves and
/// ridge (metres above ground) and the Historic England list entry. Unknown: null.</summary>
public sealed record FacadeTags(string? Street = null, int? Levels = null, string? Use = null, string? Material = null, string? Colour = null,
    string? Roof = null, string? Grade = null, string? Shop = null, int Units = 0, double? Eaves = null, double? Ridge = null,
    string? Nhle = null)
{
    /// <summary>Historic England lists the building: historic fabric, which no rule but OSM's own material makes glass or modern.</summary>
    public bool Listed => Grade is not null || Nhle is not null;
}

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
    // include palazzi (St James's clubhouses, Whitehall's offices), whether its big stone shops are department stores and the share of
    // its Edwardian corner blocks crowned by a lead dome. From OSM along each street, its Historic England list entries and the
    // Geograph photographs on Wikimedia Commons viewed (look-only) in M11's re-measurement, E8 (content/urban/SOURCES.md).
    sealed record Profile((LondonMasonry Masonry, int Weight)[] Mix, double Shops, double Mansards, LondonMasonry White, bool Palazzi = false,
        bool Stores = false, double Domes = 0, bool Clubland = false);

    const LondonMasonry Stock = LondonMasonry.StockBrick, Red = LondonMasonry.RedBrick, Georgian = LondonMasonry.Georgian,
        Stucco = LondonMasonry.Stucco, Stone = LondonMasonry.Stone, Modern = LondonMasonry.ModernStone, Glass = LondonMasonry.Glass;

    static readonly Dictionary<string, Profile> Streets = new()
    {
        // West London. Warm brick terraces and shops through Acton, pale villas toward Holland Park,
        // glazed retail blocks interspersed with stucco at Notting Hill Gate. Tags take precedence.
        ["The Broadway"] = new([(Red, 40), (Stock, 20), (Stone, 20), (Modern, 20)], .95, .4, Stone),
        ["The Mall (Ealing)"] = new([(Red, 42), (Stock, 30), (Stone, 15), (Modern, 13)], .9, .35, Stucco),
        ["Uxbridge Road"] = new([(Red, 35), (Stock, 30), (Stucco, 10), (Modern, 20), (Glass, 5)], .52, .3, Stucco),
        ["High Street"] = new([(Red, 50), (Stock, 20), (Stone, 10), (Modern, 15), (Glass, 5)], .9, .48, Stucco),
        ["The Vale"] = new([(Red, 35), (Stock, 35), (Modern, 20), (Stucco, 10)], .33, .2, Stucco),
        ["Shepherds Bush Green"] = new([(Red, 30), (Stone, 30), (Modern, 25), (Glass, 15)], .85, .32, Stone),
        ["Holland Park Avenue"] = new([(Stucco, 62), (Red, 16), (Stock, 12), (Stone, 10)], .27, .5, Stucco),
        ["Holland Park"] = new([(Stucco, 75), (Stock, 15), (Red, 10)], .04, .45, Stucco),
        ["Royal Crescent"] = new([(Stucco, 95), (Stone, 5)], 0, .6, Stucco),
        ["Notting Hill Gate"] = new([(Glass, 28), (Modern, 28), (Stucco, 25), (Stone, 12), (Red, 7)], .95, .22, Stucco),
        ["Bayswater Road"] = new([(Stucco, 48), (Stone, 25), (Red, 15), (Modern, 12)], .18, .47, Stucco),
        // Georgian stock-brick terraces with shops, post-war infill and a few stone and red-brick blocks.
        ["Baker Street"] = new([(Stock, 45), (Georgian, 12), (Red, 10), (Stone, 13), (Modern, 15), (Stucco, 5)], .9, .5, Stucco),
        // Four-storey stock-brick terraces (1780-1820), unbroken, a little stucco at the ends; few shops.
        ["Gloucester Place"] = new([(Stock, 80), (Georgian, 10), (Stucco, 6), (Red, 4)], .08, .6, Stucco),
        ["Montagu Square"] = new([(Stock, 85), (Stucco, 15)], 0, .6, Stucco),
        ["Portman Square"] = new([(Stock, 50), (Stone, 25), (Modern, 15), (Georgian, 10)], .05, .55, Stone),
        // Edwardian stone and faience stores, red-brick and terracotta blocks, post-war glass.
        ["Oxford Street"] = new([(Stone, 40), (Red, 15), (Stock, 15), (Modern, 20), (Glass, 10)], 1, .35, Stone, Stores: true, Domes: .35),
        ["Marylebone Road"] = new([(Stone, 45), (Stock, 25), (Modern, 15), (Red, 10), (Stucco, 5)], .1, .4, Stone),
        // Portland-stone hotels and mansions, the stucco houses of its south end.
        ["Park Lane"] = new([(Stone, 50), (Stucco, 20), (Modern, 15), (Red, 15)], .1, .45, Stone),
        ["Hamilton Place"] = new([(Stone, 60), (Stucco, 20), (Stock, 20)], 0, .5, Stone),
        // Red-brick and stone mansion blocks and stores.
        ["Knightsbridge"] = new([(Stone, 35), (Red, 30), (Stock, 15), (Modern, 15), (Stucco, 5)], .7, .5, Stone, Stores: true, Domes: .35),
        ["Piccadilly"] = new([(Stone, 55), (Red, 15), (Modern, 15), (Stock, 15)], .6, .5, Stone, Stores: true, Domes: .25),
        // Government offices in Portland stone; at its north end Georgian stock-brick houses and Victorian red brick and terracotta
        // between them (E8: four of the twelve buildings OSM gives a material are brick, two of them stock; Geograph 1419082).
        ["Whitehall"] = new([(Stone, 70), (Red, 15), (Stock, 10), (Modern, 5)], .1, .45, Stone, Palazzi: true, Domes: .35),
        ["Strand"] = new([(Stone, 50), (Stock, 15), (Red, 15), (Modern, 20)], .85, .4, Stone, Stores: true, Domes: .35),
        ["Cockspur Street"] = new([(Stone, 80), (Modern, 20)], .3, .4, Stone),
        ["Regent Street"] = new([(Stone, 86), (Stucco, 8), (Modern, 6)], .99, .65, Stone),
        ["Regent Street St James's"] = new([(Stone, 90), (Stock, 10)], .85, .62, Stone),
        ["Piccadilly Circus"] = new([(Stone, 92), (Modern, 8)], 1, .5, Stone),
        ["Langham Place"] = new([(Stone, 84), (Red, 16)], .28, .42, Stone),
        ["Portland Place"] = new([(Stone, 38), (Stock, 43), (Stucco, 19)], .03, .21, Stucco),
        ["Park Square East"] = new([(Stucco, 95), (Stone, 5)], 0, .14, Stucco),
        ["Pall Mall East"] = new([(Stone, 80), (Modern, 20)], .3, .4, Stone),
        // Clubland: Barry's and Smirke's stone Italianate palazzi. M12 (0.15 review): its fronts are all clubhouses, brick-tagged or not.
        ["Pall Mall"] = new([(Stone, 100)], .1, .4, Stone, Palazzi: true, Clubland: true),
        ["Waterloo Place"] = new([(Stone, 70), (Stucco, 30)], .1, .4, Stone, Palazzi: true),
        ["St James's Square"] = new([(Stone, 50), (Stock, 30), (Stucco, 20)], 0, .5, Stone, Palazzi: true),
        ["Carlton House Terrace"] = new([(Stucco, 80), (Stone, 20)], 0, .3, Stucco, Palazzi: true),
        // The nine routes' main streets (their buildings' OSM tags win, as above). The City: Portland-stone banks and offices,
        // post-war and modern glass between them.
        ["Fleet Street"] = new([(Stone, 55), (Stock, 15), (Red, 15), (Modern, 15)], .8, .35, Stone, Domes: .2),
        ["Ludgate Hill"] = new([(Stone, 70), (Stock, 10), (Modern, 20)], .8, .3, Stone),
        ["Cheapside"] = new([(Stone, 45), (Modern, 35), (Glass, 15), (Red, 5)], .85, .2, Stone),
        ["Poultry"] = new([(Stone, 80), (Modern, 20)], .6, .2, Stone, Palazzi: true),
        ["Cornhill"] = new([(Stone, 85), (Modern, 15)], .6, .3, Stone, Palazzi: true),
        ["Threadneedle Street"] = new([(Stone, 85), (Modern, 15)], .3, .3, Stone, Palazzi: true),
        ["Lombard Street"] = new([(Stone, 80), (Modern, 20)], .3, .3, Stone, Palazzi: true),
        ["King William Street"] = new([(Stone, 75), (Modern, 25)], .5, .3, Stone),
        ["Leadenhall Street"] = new([(Glass, 40), (Modern, 35), (Stone, 25)], .4, .1, Stone),
        ["Queen Victoria Street"] = new([(Stone, 60), (Modern, 30), (Red, 10)], .3, .3, Stone),
        ["Cannon Street"] = new([(Stone, 45), (Modern, 40), (Glass, 15)], .4, .2, Stone),
        ["Eastcheap"] = new([(Stone, 50), (Red, 25), (Modern, 25)], .6, .3, Stone),
        ["Great Tower Street"] = new([(Stone, 40), (Modern, 40), (Glass, 20)], .5, .2, Stone),
        ["Upper Thames Street"] = new([(Modern, 60), (Stone, 25), (Glass, 15)], .05, .1, Stone),
        // Portland-stone public buildings and curved hotel fronts give way to the theatre streets.
        ["Parliament Street"] = new([(Stone, 95), (Red, 5)], 0, .35, Stone, Palazzi: true),
        ["Victoria Embankment"] = new([(Stone, 75), (Modern, 15), (Red, 10)], .02, .45, Stone, Palazzi: true),
        ["Aldwych"] = new([(Stone, 80), (Red, 15), (Modern, 5)], .35, .55, Stone, Palazzi: true, Domes: .3),
        ["Shaftesbury Avenue"] = new([(Red, 45), (Stone, 40), (Stock, 15)], .9, .55, Stone, Domes: .35),
        ["Charing Cross Road"] = new([(Red, 40), (Stone, 30), (Stock, 25), (Modern, 5)], .95, .4, Stone),
        // W5 palace-tottenham-court-road (ruling R10): Covent Garden's route streets, four storeys of stock brick and cream stucco
        // over shopfronts (Garrick Street's slate mansards), so their own edges front the covent-garden district's walls.
        ["Bedford Street"] = new([(Stock, 45), (Stucco, 35), (Red, 15), (Modern, 5)], .85, .35, Stucco),
        ["Garrick Street"] = new([(Stucco, 45), (Stock, 40), (Red, 10), (Modern, 5)], .8, .6, Stucco),
        ["Cranbourn Street"] = new([(Stock, 45), (Stucco, 25), (Red, 20), (Modern, 10)], .95, .35, Stucco),
        ["High Holborn"] = new([(Stone, 45), (Red, 25), (Modern, 30)], .7, .35, Stone),
        ["Newgate Street"] = new([(Stone, 55), (Modern, 30), (Glass, 15)], .45, .2, Stone),
        ["St Paul's Churchyard"] = new([(Stone, 85), (Modern, 15)], .4, .25, Stone),
        ["New Bridge Street"] = new([(Stone, 65), (Modern, 20), (Red, 15)], .3, .3, Stone),
        ["Farringdon Street"] = new([(Stone, 40), (Modern, 30), (Red, 20), (Glass, 10)], .25, .2, Stone),
        // South Bank and Southwark: stock-brick warehouses and terraces, post-war concrete.
        ["Borough High Street"] = new([(Stock, 50), (Red, 20), (Stone, 15), (Modern, 15)], .9, .3, Stucco),
        ["Tooley Street"] = new([(Stock, 50), (Modern, 30), (Stone, 10), (Glass, 10)], .5, .2, Stone),
        ["Southwark Street"] = new([(Stock, 35), (Red, 15), (Stone, 20), (Modern, 30)], .3, .2, Stone),
        ["Blackfriars Road"] = new([(Stock, 40), (Modern, 45), (Glass, 15)], .5, .15, Stone),
        ["Waterloo Road"] = new([(Stock, 45), (Modern, 35), (Red, 20)], .6, .2, Stucco),
        ["Westminster Bridge Road"] = new([(Stock, 40), (Modern, 40), (Stone, 20)], .4, .2, Stone),
        ["Borough Road"] = new([(Stock, 55), (Red, 25), (Modern, 20)], .3, .2, Stucco),
        ["Tower Bridge Road"] = new([(Stock, 50), (Red, 30), (Modern, 20)], .65, .28, Stucco),
        // Kensington and Knightsbridge: red-brick and terracotta mansion blocks, stucco, stone stores.
        ["Kensington High Street"] = new([(Red, 35), (Stone, 30), (Stucco, 15), (Modern, 20)], .95, .45, Stone, Stores: true, Domes: .25),
        ["Kensington Road"] = new([(Red, 40), (Stucco, 35), (Stone, 25)], .2, .5, Stucco),
        ["Brompton Road"] = new([(Red, 45), (Stone, 30), (Stucco, 15), (Modern, 10)], .9, .5, Stone, Stores: true, Domes: .3),
        ["Kensington Gore"] = new([(Red, 75), (Stucco, 20), (Stone, 5)], .02, .7, Stucco),
        ["Sydney Street"] = new([(Red, 55), (Stucco, 30), (Stock, 15)], .25, .45, Stucco),
        // Chiswick, Hammersmith, Barnes, Putney: Victorian and Edwardian parades, terraces and villas.
        ["Chiswick High Road"] = new([(Red, 40), (Stock, 35), (Stucco, 10), (Modern, 15)], .9, .35, Stucco),
        ["King Street"] = new([(Red, 35), (Stock, 30), (Modern, 25), (Stone, 10)], .95, .3, Stone),
        ["Hammersmith Road"] = new([(Red, 35), (Stock, 25), (Stone, 20), (Modern, 20)], .5, .3, Stone),
        ["Shepherds Bush Road"] = new([(Stock, 45), (Red, 35), (Stucco, 10), (Modern, 10)], .6, .3, Stucco),
        ["Putney High Street"] = new([(Red, 40), (Stock, 30), (Stone, 10), (Modern, 20)], .95, .35, Stucco),
        ["Upper Richmond Road"] = new([(Red, 40), (Stock, 30), (Modern, 30)], .4, .3, Stucco),
        ["Castelnau"] = new([(Stock, 50), (Stucco, 30), (Red, 20)], .05, .4, Stucco),
        ["Lower Richmond Road"] = new([(Stock, 50), (Red, 40), (Stucco, 10)], .4, .33, Stucco),
        ["Putney Bridge Road"] = new([(Stock, 40), (Red, 35), (Modern, 25)], .25, .24, Stucco),
        ["Hammersmith Broadway"] = new([(Red, 40), (Modern, 35), (Stone, 25)], .8, .25, Stone),
        ["Hammersmith Bridge Road"] = new([(Stock, 50), (Red, 30), (Stucco, 20)], .1, .35, Stucco),
        ["Priory Lane"] = new([(Stock, 55), (Red, 30), (Stucco, 15)], 0, .3, Stucco),
        ["Bollo Lane"] = new([(Stock, 45), (Modern, 35), (Red, 20)], .1, .1, Stucco),
        // Richmond: Georgian brick round the green and up the hill, Victorian shops in the town.
        ["George Street"] = new([(Georgian, 35), (Stock, 30), (Red, 20), (Stone, 15)], .95, .45, Stucco),
        ["Hill Rise"] = new([(Georgian, 50), (Stock, 30), (Stucco, 20)], .7, .5, Stucco),
        ["Richmond Hill"] = new([(Georgian, 60), (Stock, 25), (Stucco, 15)], .1, .55, Stucco),
        ["Kew Road"] = new([(Stock, 40), (Red, 40), (Georgian, 10), (Modern, 10)], .3, .35, Stucco),
        ["Kew Bridge Road"] = new([(Stock, 45), (Georgian, 25), (Modern, 30)], .35, .28, Stucco),
        // The Green and the village high streets, Georgian brick with painted shopfronts.
        ["Kew Green"] = new([(Georgian, 55), (Stock, 30), (Stucco, 15)], .16, .42, Stucco),
        ["Church Road"] = new([(Stock, 40), (Red, 35), (Stucco, 25)], .38, .22, Stucco),
        ["Vine Road"] = new([(Stock, 45), (Red, 40), (Stucco, 15)], .09, .17, Stucco),
        ["Barnes High Street"] = new([(Georgian, 30), (Red, 40), (Stock, 30)], .84, .32, Stucco),
        ["Hill Street"] = new([(Georgian, 42), (Red, 33), (Stone, 25)], .85, .39, Stone),
        ["The Quadrant"] = new([(Red, 52), (Stone, 35), (Modern, 13)], .91, .41, Stone, Domes: .18),
        ["Gunnersbury Lane"] = new([(Stock, 43), (Red, 40), (Stucco, 17)], .25, .17, Stucco),
        ["Gunnersbury Avenue"] = new([(Red, 56), (Stock, 28), (Modern, 16)], .07, .11, Stucco),
        ["Great West Road"] = new([(Modern, 50), (Glass, 22), (Red, 28)], .07, .05, Stone),
        ["Acton Lane"] = new([(Red, 50), (Stock, 35), (Modern, 15)], .32, .23, Stucco),
        ["Acton High Street"] = new([(Red, 55), (Stock, 22), (Stone, 13), (Modern, 10)], .9, .44, Stucco),
        ["Ealing Broadway"] = new([(Red, 45), (Stone, 28), (Modern, 27)], .95, .4, Stone),
        ["Queen Caroline Street"] = new([(Red, 40), (Stone, 20), (Modern, 40)], .53, .26, Stone),
        ["New Oxford Street"] = new([(Stone, 32), (Red, 27), (Modern, 26), (Glass, 15)], .89, .29, Stone, Stores: true),
        ["Holborn"] = new([(Stone, 46), (Red, 24), (Modern, 30)], .72, .42, Stone),
        ["Holborn Viaduct"] = new([(Stone, 50), (Modern, 25), (Glass, 25)], .31, .21, Stone),
        ["Mansion House Street"] = new([(Stone, 90), (Modern, 10)], .22, .4, Stone, Palazzi: true),
        ["Horseferry Road"] = new([(Red, 35), (Stone, 30), (Modern, 35)], .38, .24, Stone),
        ["Victoria Street"] = new([(Stone, 29), (Modern, 41), (Glass, 30)], .63, .19, Stone, Stores: true),
        ["Buckingham Palace Road"] = new([(Red, 43), (Stone, 29), (Modern, 28)], .7, .32, Stone),
        ["Wilton Road"] = new([(Stock, 31), (Red, 39), (Stone, 30)], .8, .25, Stone),
        ["King's Road"] = new([(Stock, 34), (Red, 20), (Stucco, 46)], .88, .32, Stucco),
        ["Oakley Street"] = new([(Stucco, 59), (Stock, 41)], .04, .53, Stucco),
        ["Chelsea Embankment"] = new([(Red, 40), (Stock, 28), (Stucco, 32)], .06, .44, Stone),
        ["York Road"] = new([(Stock, 25), (Modern, 45), (Glass, 30)], .31, .27, Stone),
        ["Upper Ground"] = new([(Stock, 28), (Modern, 52), (Glass, 20)], .18, .19, Stone),
        ["South Bank"] = new([(Stock, 30), (Modern, 50), (Glass, 20)], .35, .23, Stone),
        // Docklands: converted stock-brick warehouses, then glass and concrete.
        ["Cable Street"] = new([(Stock, 65), (Red, 20), (Modern, 15)], .2, .15, Stucco),
        ["Royal Mint Street"] = new([(Stock, 55), (Red, 15), (Modern, 30)], .12, .1, Stone),
        ["Limehouse Causeway"] = new([(Stock, 60), (Modern, 25), (Red, 15)], .18, .08, Stucco),
        ["North Colonnade"] = new([(Glass, 80), (Modern, 20)], .15, 0, Stone),
        ["South Colonnade"] = new([(Glass, 80), (Modern, 20)], .15, 0, Stone),
        ["Bank Street"] = new([(Glass, 85), (Modern, 15)], .1, 0, Stone),
        ["Churchill Place"] = new([(Glass, 80), (Modern, 20)], .1, 0, Stone),
        ["Westferry Road"] = new([(Modern, 50), (Glass, 25), (Stock, 25)], .1, .05, Stone),
        ["Narrow Street"] = new([(Stock, 70), (Modern, 30)], .05, .1, Stone),

        // W5 task-11 (R3)
        // chelsea-bridge-palace: the ride's own streets, so their walls face a fronted road (LocalDistricts' Style needs one). From
        // OSM and the route walk (look-only Street View): Royal Hospital Road's Queen Anne mansions and Georgian houses, Pimlico Road's
        // red- and stock-brick shop parades, Grosvenor Gardens' stone and brick Second Empire blocks, Victoria Square's stucco. No
        // modern share: their few modern blocks are OSM's (worldbuild's modern style), not a roll of the mix.
        ["Royal Hospital Road"] = new([(Red, 50), (Georgian, 20), (Stock, 18), (Stucco, 12)], .1, .35, Stucco),
        ["Pimlico Road"] = new([(Red, 45), (Stock, 33), (Stucco, 22)], .85, .3, Stucco),
        ["Grosvenor Gardens"] = new([(Stone, 55), (Red, 30), (Stucco, 15)], .15, .85, Stone),
        ["Beeston Place"] = new([(Red, 50), (Stone, 30), (Stucco, 20)], .05, .6, Stone),
        ["Victoria Square"] = new([(Stucco, 100)], .05, .05, Stucco),
    };

    /// <summary>Does the street have a profile (its buildings' masonry, shops and roofs follow it)?</summary>
    public static bool IsStyledStreet(string? street) => street is not null && Streets.ContainsKey(street);

    // The streets delivery plan F2 names: their buildings get fitted frontages along their whole length, beyond the ridden district.
    static readonly HashSet<string> Fitted = ["Baker Street", "Gloucester Place", "Marylebone Road", "Oxford Street", "Park Lane",
        "Portman Square", "Knightsbridge", "Piccadilly", "Whitehall", "Strand", "Pall Mall", "St James's Square", "Waterloo Place",
        "Barnes High Street", "Church Road", "Kew Green", "Hill Street", "The Quadrant", "George Street", "Hill Rise",
        "Notting Hill Gate", "Shepherds Bush Green", "Kensington High Street", "Hammersmith Broadway", "King Street",
        "Parliament Street", "Cornhill", "Cheapside", "High Holborn", "Holborn", "New Oxford Street", "Fleet Street",
        "Ealing Broadway", "Acton High Street", "Uxbridge Road", "Shepherds Bush Road", "Holland Park Avenue",
        "Victoria Street", "Wilton Road", "Buckingham Palace Road", "King's Road", "Oakley Street", "Chelsea Embankment",
        "Kew Road", "Richmond Hill", "Lower Richmond Road", "Putney High Street", "Castelnau", "Regent Street",
        "Waterloo Road", "Blackfriars Road", "York Road", "Upper Ground", "Westminster Bridge Road", "South Bank"];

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
    /// null when neither says. A listed building the mix or the tall-block rule would make post-war is its street's white; one OSM
    /// calls glass or concrete is Portland stone, as Bay fronts it (no glass shell under a stone front).</summary>
    public static LondonMasonry? Masonry(FacadeTags? tags, uint seed, double height)
    {
        if (tags is null) return null;
        var profile = tags.Street is null ? null : Streets.GetValueOrDefault(tags.Street);
        if (Tagged(tags, profile?.White ?? Stucco) is { } tagged) return tags.Listed && tagged is Glass or Modern ? Stone : tagged;
        if (profile is null) return null;
        var pick = height > 30 ? Roll(seed, 11) < .35 ? Glass : Modern : Mixed(profile, seed);
        return tags.Listed && pick is Glass or Modern ? profile.White : pick;
    }

    /// <summary>A listed building's masonry where a rule would make it post-war glass or concrete: OSM's own material (glass or
    /// concrete: Portland stone), else its street's white masonry (Portland stone or painted stucco), else Portland stone.</summary>
    public static LondonMasonry Historic(FacadeTags tags)
    {
        var white = tags.Street is { } s && Streets.TryGetValue(s, out var p) ? p.White : Stone;
        return Tagged(tags, white) switch { Glass or Modern => Stone, { } tagged => tagged, null => white };
    }

    static LondonMasonry Mixed(Profile profile, uint seed)
    {
        var pick = Roll(seed, 3) * profile.Mix.Sum(m => m.Weight);
        foreach (var (masonry, weight) in profile.Mix)
            if ((pick -= weight) < 0) return masonry;
        return profile.Mix[^1].Masonry;
    }

    static LondonMasonry? Tagged(FacadeTags tags, LondonMasonry white) =>
        (tags.Material, tags.Colour) switch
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

    /// <summary>Do the family's four elevations split by roofline (frontages.json: 0-1 parapet, 2-3 mansard)? Glass, mews, the
    /// Tudor court and Carlton's pavilions keep their own roofs.</summary>
    public static bool HasRoofline(LondonBay bay) => bay is not (
        LondonBay.WestHouse or LondonBay.Parade or LondonBay.CurtainWall or LondonBay.Mews or LondonBay.TudorCourt or LondonBay.CarltonPavilion
        or LondonBay.IonicStore

        // W5 albert-bridge
        or LondonBay.PutneyParade
        or LondonBay.RiversideBlock

        // W5 barnes
        or LondonBay.CastelnauVilla
        or LondonBay.BarnesVillage
        or LondonBay.BushTerrace

        // W5 richmond
        or LondonBay.RichmondParade or LondonBay.RichmondGeorgian or LondonBay.KewRoadVilla

        // W5 albert-hall
        or LondonBay.ChiswickParade
        or LondonBay.KensingtonTerrace

        // W5 ealing-broadway-trafalgar-square

        // W5 task-10 (R1, R2)
        // W5 palace-limehouse (R1)
        or LondonBay.CableTerrace
        or LondonBay.StepneyWalkup
        or LondonBay.StepneyDeck

        // W5 task-11 (R3)
        or LondonBay.PimlicoParade

        // W5 task-12 (R4, R5)

    );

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

    /// <summary>F1: is the building, where it is a corner block, crowned by a lead dome over its corner: OSM's roof:shape=dome, else
    /// its street's share of domed corner blocks (Oxford Street, the Strand, Knightsbridge, Piccadilly, Whitehall). A listed building
    /// keeps the roof its list entry describes (Selfridges' entry, 1357436: the dome "never materialised"), so only OSM domes it.</summary>
    public static bool Domed(FacadeTags? tags, uint seed) =>
        tags is not null && (tags.Roof == "dome" ||
            !tags.Listed && tags.Street is { } s && Streets.TryGetValue(s, out var p) && Roll(seed, 37) < p.Domes);

    /// <summary>Does the building have a shopfront: OSM maps a shop or food place in it, else (not a residential building) its
    /// street's share of shops: <paramref name="street"/>'s (the street a wall faces) where given, else its address's.</summary>
    public static bool Shopfront(FacadeTags? tags, uint seed, string? street = null)
    {
        if (tags is null) return false;
        if (tags.Shop is not null) return true;
        if (tags.Use is "residential" or "apartments" or "house" or "hotel" or "church" or "embassy" or "government" or "museum")
            return false;
        return (street ?? tags.Street) is { } s && Streets.TryGetValue(s, out var p) && Roll(seed, 5) < p.Shops;
    }

    /// <summary>F3: the sign atlas's block of eight invented names (tools/assets/frontage_signs.py) a shop unit's fascia reads, from
    /// the trade OSM maps in its building: pubs 0, food as cafes 8, dining rooms 16 or tea rooms 24 (by the unit's seed), fashion 32,
    /// books 40, florists 48, grocers 56; else, and always on a department store (its fascias read the store's own names, not
    /// its restaurants'), the elevation's own block.</summary>
    public static int SignBlock(string? trade, int elevation, uint unitSeed, LondonBay? bay = null) => bay == LondonBay.DepartmentStore ? elevation : trade switch
    {
        "pub" => 0,
        "food" => 8 + 8 * (int)(Roll(unitSeed, 23) * 3),
        "fashion" => 32,
        "books" => 40,
        "florist" => 48,
        "grocer" => 56,
        _ => elevation,
    };

    /// <summary>Is the street Clubland (Pall Mall), whose fronts keep to the stone palazzo?</summary>
    public static bool IsClubland(string? street) => street is not null && Streets.GetValueOrDefault(street) is { Clubland: true };

    /// <summary>M12: the elevation a bay shows for its building's OSM trade. The tiled public house and the oxblood tavern
    /// (frontages.json BrickShop 0, TerracottaRetail 3) front only a building OSM maps a pub in, anyone else the other elevation of
    /// that roofline (a cafe or a tea room); a mapped pub takes its roofline's pub front.</summary>
    public static int Elevation(LondonBay bay, int variant, string? trade)
    {
        if (PubFront(bay) is not { } p) return variant;
        if (trade == "pub") return variant >> 1 == p >> 1 ? p : variant;
        return variant == p ? variant ^ 1 : variant;
    }

    /// <summary>The family's pub front (frontages.json index), if it has one: the tiled public house, the oxblood tavern.</summary>
    public static int? PubFront(LondonBay bay) => bay switch { LondonBay.BrickShop => 0, LondonBay.TerracottaRetail => 3, _ => null };

    /// <summary>The bay family for a building's masonry, shopfront, trade and height (metres); null: no fitted frontage (the
    /// building's own extrusion stays). A listed building never gets a curtain wall: its glass or modern masonry fronts as stone.
    /// Clubland's masonry fronts are clubhouses, or stone arcades with a shop.</summary>
    public static LondonBay? Bay(FacadeTags? tags, LondonMasonry masonry, bool shop, double height, uint seed)
    {
        if (tags is { Listed: true } && masonry is Glass or Modern) masonry = Stone;
        var trade = tags?.Shop;
        var profile = tags?.Street is { } s ? Streets.GetValueOrDefault(s) : null;
        if (profile is { Clubland: true } && masonry is Stone or Stucco or Stock or Red or Georgian)
            return shop ? LondonBay.StoneArch : LondonBay.CarltonTerrace;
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
            // Wave G: a tall red-brick block OSM maps as homes or a hotel is a mansion block (Marylebone's, Knightsbridge's), not an office.
            LondonMasonry.RedBrick => height <= 21 ? LondonBay.EdwardianBay
                : tags?.Use is "residential" or "apartments" or "house" or "terrace" or "hotel" ? LondonBay.MansionBlock
                : LondonBay.AdmiraltyOffice,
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
