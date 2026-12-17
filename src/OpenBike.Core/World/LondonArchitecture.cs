using System.Numerics;

namespace OpenBike.Core.World;

public enum LondonMasonry { StockBrick, RedBrick, Georgian, Stucco, Stone, ModernStone, Glass, Mews, Service, Tudor }

/// <summary>Stable finishes for the London buildings that share a streamed mesh.</summary>
public readonly record struct LondonArchitecture(LondonMasonry Masonry, uint Seed)
{
    /// <summary>The building's finish; tags (facades.json, F2): OSM's material and colour win over the style rules, the street's mix
    /// over the seeded fallbacks.</summary>
    public static LondonArchitecture For(Building building, double e, double n, FacadeTags? tags = null)
    {
        var seed = LondonFrontages.AppearanceSeed(building.Id);
        var masonry = building.Id switch
        {
            "osm-4266524" or "osm-4266528" or "osm-177208772" or "osm-183993054" or "osm-369241364" or
            "osm-157534204" or "osm-157534206" or "osm-160537348" or "osm-38446815" or "osm-2147869" or
            "osm-228853238" or "osm-107945685" or "osm-161800470" or "osm-297204228" or
            "osm-107065569" => LondonMasonry.Stone,   // The Cumberland, Marble Arch (1933, Portland stone; OSM has no material)
            "osm-1322140" => LondonMasonry.RedBrick, // Ealing Broadway Centre
            "osm-1065790883" => LondonMasonry.ModernStone, // The Oaks
            "osm-54478457" => LondonMasonry.Stucco,
            "osm-20350084" or "osm-161800467" or "osm-161800469" or "osm-1185170787" => LondonMasonry.RedBrick,
            "osm-545040" => LondonMasonry.Tudor,
            "osm-37743403" => LondonMasonry.Service,
            "osm-10807015" => LondonMasonry.Service, // National Army Museum (1971): its own block, no fitted front (W5)
            _ when tags is { Material: not null } or { Colour: not null } && (building.HeightM >= 8.3 || tags.Material is "brick" or "stone" or "stucco" or "tudor") &&
                LondonFacades.Masonry(tags, seed, building.HeightM) is { } tagged => tagged,
            _ when WestLondon.InDistrict(e, n) && WestLondon.Finish(building, tags, e) is { } west => west,
            _ when building.Style == "civic" => LondonMasonry.Stone,
            _ when building.Style == "nash_stucco" => LondonMasonry.Stucco,
            _ when building.Style == "modern" => seed % 3 == 0 ? LondonMasonry.Glass : LondonMasonry.ModernStone,
            _ when building.HeightM < 3.8 && tags is { Colour: "white" } => LondonMasonry.Stucco, // a white lodge or kiosk, not a grey box
            _ when building.HeightM < 3.8 => LondonMasonry.Service,
            _ when building.HeightM < 8.3 => seed % 4 == 0 ? LondonMasonry.Service : LondonMasonry.Mews,
            _ when LondonFacades.Masonry(tags, seed, building.HeightM) is { } street => street,
            _ when District(e, n, building.HeightM, seed) is { } district => district,
            _ when building.HeightM > 34 => seed % 4 == 0 ? LondonMasonry.RedBrick : LondonMasonry.ModernStone,
            _ when e is > 529105 and < 530105 && n is > 179743 and < 180450 =>
                (seed % 7) switch { 0 => LondonMasonry.StockBrick, 1 => LondonMasonry.RedBrick,
                    2 or 3 => LondonMasonry.Georgian, 4 => LondonMasonry.Stucco, _ => LondonMasonry.Stone },
            _ => (seed % 8) switch { 0 => LondonMasonry.RedBrick, 1 or 2 => LondonMasonry.Georgian,
                3 => LondonMasonry.Stucco, 4 => LondonMasonry.Stone, 5 => LondonMasonry.ModernStone, _ => LondonMasonry.StockBrick },
        };
        // A listed building is historic fabric: only OSM's own material makes it glass or modern (worldbuild's modern style or the
        // tall-block rules do not).
        if (tags is { Listed: true } && masonry is LondonMasonry.Glass or LondonMasonry.ModernStone) masonry = LondonFacades.Historic(tags);
        return new(masonry, seed);
    }

    const LondonMasonry Stock = LondonMasonry.StockBrick, Red = LondonMasonry.RedBrick, Georgian = LondonMasonry.Georgian,
        Stucco = LondonMasonry.Stucco, Stone = LondonMasonry.Stone, Modern = LondonMasonry.ModernStone, Glass = LondonMasonry.Glass;

    // The nine routes' districts (BNG boxes, first match wins): a building no tag or street profile places takes its district's mix.
    // Tall is the height (m, OSM's height or levels, else the LiDAR's) above which the tall mix stands in.
    static readonly (double E0, double N0, double E1, double N1, double Tall, (LondonMasonry, int)[] Mix, (LondonMasonry, int)[] High)[] Districts =
    [
        (536900, 179800, 538300, 180700, 20, [(Modern, 50), (Glass, 50)], [(Glass, 75), (Modern, 25)]),       // Canary Wharf: glass towers
        (534300, 179000, 538500, 181300, 30, [(Stock, 40), (Modern, 40), (Red, 10), (Glass, 10)], [(Glass, 60), (Modern, 40)]), // Docklands, Limehouse, Wapping
        (531300, 180550, 533700, 181700, 30, [(Stone, 55), (Modern, 25), (Glass, 12), (Red, 8)], [(Glass, 55), (Stone, 20), (Modern, 25)]), // City: Portland stone, modern glass
        (530550, 179000, 534300, 180350, 30, [(Stock, 45), (Modern, 30), (Red, 15), (Glass, 10)], [(Modern, 50), (Glass, 50)]), // South Bank, Southwark: brick warehouses, concrete
        (524800, 178800, 528300, 179900, 34, [(Red, 40), (Stucco, 35), (Stone, 15), (Stock, 10)], [(Red, 50), (Stone, 50)]), // Kensington, Knightsbridge: mansion blocks, stucco
        (516000, 172000, 519000, 177800, 30, [(Georgian, 40), (Stock, 30), (Red, 20), (Stucco, 10)], [(Modern, 60), (Red, 40)]), // Richmond, Kew: Georgian brick
        (519000, 175000, 524800, 179650, 30, [(Red, 35), (Stock, 35), (Stucco, 12), (Modern, 13), (Georgian, 5)], [(Modern, 60), (Red, 40)]), // Chiswick, Hammersmith, Barnes, Putney
    ];

    /// <summary>The masonry of a building in one of the nine routes' districts, from its seed; null outside them.</summary>
    public static LondonMasonry? District(double e, double n, double height, uint seed)
    {
        foreach (var d in Districts)
        {
            if (e < d.E0 || e >= d.E1 || n < d.N0 || n >= d.N1) continue;
            var mix = height > d.Tall ? d.High : d.Mix;
            var pick = (int)(seed % (uint)mix.Sum(m => m.Item2));
            foreach (var (m, w) in mix)
                if ((pick -= w) < 0) return m;
        }
        return null;
    }

    // RGB is material seed, facade family and height in metres divided by 100. The London shader decodes it per building.
    public Vector3 Finish(float height) => new((Seed & 255) / 255f, ((int)Masonry + .5f) / 16, Math.Clamp(height / 100, 0, 1));

    public float Bays(float width)
    {
        var target = Masonry switch
        {
            LondonMasonry.ModernStone or LondonMasonry.Glass => 2.7f,
            LondonMasonry.Stone or LondonMasonry.Tudor => 3.7f,
            LondonMasonry.Service or LondonMasonry.Mews => 3.25f,
            _ => 2.95f,
        };
        return width < 2.15f ? 0 : Math.Max(1, MathF.Round(width / (target + ((Seed >> 8 & 15) / 15f - .5f) * .48f)));
    }

    public float RoofRise(float height) => Masonry switch
    {
        LondonMasonry.Mews when height is >= 4 and < 10 => Math.Min(1.65f, height * .21f),
        LondonMasonry.StockBrick or LondonMasonry.Georgian or LondonMasonry.Stucco or LondonMasonry.RedBrick
            when height is >= 8 and < 24 && (Seed >> 15 & 3) != 0 => Math.Min(2.15f, height * .115f),
        _ => 0,
    };
}
