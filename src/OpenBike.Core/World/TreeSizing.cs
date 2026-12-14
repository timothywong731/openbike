namespace OpenBike.Core.World;

/// <summary>Which tree mesh stands at a mapped tree, how tall and which way it faces (SceneryBuilder, PalaceDressing). Eight species
/// (TreeSpecies picks one per tree), three variants each, from tools/assets/trees.py: unit height with the trunk base at the origin.
/// The models are listed in game/assets/manifest/trees.json (group = species), which the game loads.</summary>
public static class TreeSizing
{
    public const string Plane = "london-plane", Lime = "lime", Chestnut = "horse-chestnut", Oak = "oak", Poplar = "lombardy-poplar",
        Cherry = "cherry", Beech = "copper-beech", Birch = "silver-birch";

    /// <summary>A position hash: every chunk that lists a tree gives it the same seed, so a tree on a chunk edge matches.</summary>
    public static int Seed(double e, double n)
    {
        unchecked
        {
            var h = (long)(e * 131.0) * 73856093L ^ (long)(n * 131.0) * 19349663L;
            h ^= h >> 15; h *= 0x2c1b3c6dL; h ^= h >> 12;
            return (int)(h & 0x7fffffff);
        }
    }

    /// <summary>The tree's height in metres, its unit mesh's uniform scale: the LiDAR canopy height with a seeded ±10 %, then clamped
    /// to the species' range (a cherry 4-9 m ... a Lombardy poplar 14-26 m), so a merged 25-31 m canopy is not a 2x giant.</summary>
    public static float Size(double dsmHeightM, int seed, string species)
    {
        var (lo, hi) = species switch
        {
            Plane => (10.0, 24.0),
            Lime => (8.0, 20.0),
            Chestnut or Oak => (9.0, 20.0),
            Poplar => (14.0, 26.0),
            Cherry => (4.0, 9.0),
            Beech => (10.0, 22.0),
            Birch => (6.0, 20.0),
            _ => throw new ArgumentException($"unknown tree species {species}", nameof(species)),
        };
        return (float)Math.Clamp(dsmHeightM * (0.9 + 0.2 * ((seed >> 20 & 255) / 255.0)), lo, hi);
    }

    /// <summary>The mesh: one of the species' three variants. The scene is summer, so a cherry is in leaf (variant 0 or 1); its third, in
    /// pink blossom, is the kit view's spring look and never placed.</summary>
    public static string Model(string species, int seed)
    {
        var v = (seed >> 10 & 255) % (species == Cherry ? 6 : 3);
        return $"tree-{species}-{(species == Cherry ? v % 2 : v)}";
    }

    /// <summary>Yaw from bits the variant and size don't use, so repeats of a model don't line up.</summary>
    public static float YawRad(int seed) => (seed & 1023) / 1024f * MathF.Tau;
}

/// <summary>Where a tree stands, for its species: a main road (the network's), an avenue (Park Lane, The Mall, Constitution Hill), a
/// garden square, a park at the water's edge, the open park, a wood, a side street (or a back garden: off the network's roads, out of
/// the parks), or scrub or a heath (Barnes Common).</summary>
public enum TreeSite { Street, Avenue, Garden, Waterside, Park, Wood, SideStreet, Heath }

/// <summary>Which species a mapped tree is: OSM's own tag where it has one (vegetation.json carries the genus), otherwise by place.</summary>
public static class TreeSpecies
{
    /// <summary>A LiDAR canopy under this (metres) is a small ornamental: a cherry, except on an avenue.</summary>
    public const double SmallM = 7;

    /// <summary>Our species nearest an OSM genus (lower case; "needleleaved" for a conifer known only by leaf_type, which the narrow
    /// poplar stands in for), or null when none is near enough and the place decides.</summary>
    public static string? FromOsm(string? genus) => genus?.ToLowerInvariant() switch
    {
        "platanus" => TreeSizing.Plane,
        "tilia" => TreeSizing.Lime,
        "aesculus" or "castanea" => TreeSizing.Chestnut,
        "quercus" => TreeSizing.Oak,
        "betula" => TreeSizing.Birch,
        "populus" or "needleleaved" => TreeSizing.Poplar,
        "prunus" or "pyrus" or "malus" or "sorbus" or "crataegus" or "magnolia" or "amelanchier" or "cercis" => TreeSizing.Cherry,
        _ => null,   // fagus too: most beeches are green and the kit's is the copper beech, a specimen (Pick)
    };

    // Per place, species and their share in percent (planes on the main roads; limes, oaks and chestnuts in the parks; poplars along
    // water; cherries in the garden squares; oaks and birches in the woods, birches on the heaths; a mix on the side streets, planes
    // still the most). 0.12's beech shares (park 8, garden 15) went to the plane and the lime: the kit has no green beech.
    static readonly (string Species, int Share)[] Park = [(TreeSizing.Lime, 30), (TreeSizing.Oak, 25), (TreeSizing.Chestnut, 22),
        (TreeSizing.Plane, 15), (TreeSizing.Birch, 8)];
    static readonly (string Species, int Share)[] Water = [(TreeSizing.Poplar, 55), (TreeSizing.Lime, 25), (TreeSizing.Chestnut, 20)];
    static readonly (string Species, int Share)[] Garden = [(TreeSizing.Cherry, 40), (TreeSizing.Plane, 25), (TreeSizing.Lime, 35)];
    static readonly (string Species, int Share)[] Wood = [(TreeSizing.Oak, 40), (TreeSizing.Birch, 25), (TreeSizing.Lime, 12),
        (TreeSizing.Chestnut, 8), (TreeSizing.Cherry, 10), (TreeSizing.Poplar, 5)];
    static readonly (string Species, int Share)[] Heath = [(TreeSizing.Birch, 55), (TreeSizing.Oak, 35), (TreeSizing.Cherry, 10)];
    static readonly (string Species, int Share)[] Side = [(TreeSizing.Plane, 40), (TreeSizing.Lime, 25), (TreeSizing.Birch, 15),
        (TreeSizing.Cherry, 12), (TreeSizing.Chestnut, 8)];

    /// <summary>The copper beech is a specimen: one spot per SpecimenCellM square, hashed into the square's middle half (so two spots are
    /// at least half a cell apart), and only a park or garden tree within SpecimenM of a spot is one: about 1 tree in 90, roughly 1 beech
    /// in 10, never in rows or clumps (two trees sharing a spot at most).</summary>
    public const double SpecimenCellM = 50, SpecimenM = 3;

    public static bool Specimen(double e, double n)
    {
        long i = (long)Math.Floor(e / SpecimenCellM), j = (long)Math.Floor(n / SpecimenCellM);
        var h = Mix(unchecked((uint)(i * 73856093L ^ j * 19349663L)));
        double se = (i + .25 + .5 * (h & 0xffff) / 65535.0) * SpecimenCellM, sn = (j + .25 + .5 * (h >> 16) / 65535.0) * SpecimenCellM;
        return double.Hypot(e - se, n - sn) < SpecimenM;
    }

    /// <summary>The species of the tree at (e, n): the OSM genus when it maps to one, else a plane on an avenue, a cherry for a small
    /// canopy, a copper beech on a park or garden specimen spot, else a seeded pick from the place's mix. The pick hashes the position
    /// seed again, so it is independent of the variant, size and yaw bits.</summary>
    public static string Pick(string? osmGenus, TreeSite site, double canopyM, double e, double n)
    {
        if (FromOsm(osmGenus) is { } tagged) return tagged;
        if (site == TreeSite.Avenue) return TreeSizing.Plane;
        if (canopyM < SmallM) return TreeSizing.Cherry;
        var mix = site switch { TreeSite.Park => Park, TreeSite.Waterside => Water, TreeSite.Garden => Garden, TreeSite.Wood => Wood,
            TreeSite.SideStreet => Side, TreeSite.Heath => Heath, _ => null };
        if (mix is null) return TreeSizing.Plane;
        if (site is TreeSite.Park or TreeSite.Garden && Specimen(e, n)) return TreeSizing.Beech;
        var roll = (int)(Mix((uint)TreeSizing.Seed(e, n)) % 100);
        foreach (var (species, share) in mix)
            if ((roll -= share) < 0) return species;
        return mix[^1].Species;
    }

    static uint Mix(uint h) // murmur3's finaliser
    {
        unchecked { h ^= h >> 16; h *= 0x85ebca6b; h ^= h >> 13; h *= 0xc2b2ae35; h ^= h >> 16; return h; }
    }
}
