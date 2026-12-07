namespace OpenBike.Core.World;

/// <summary>Which tree mesh stands at a mapped tree, how tall and which way it faces (SceneryBuilder, PalaceDressing). One style:
/// the London plane on streets, the common lime in parks, and small "ornamental" trees (LiDAR canopy under 7 m) on the lime
/// meshes. The meshes come from tools/assets/trees.py, unit height with the trunk base at the origin.</summary>
public static class TreeSizing
{
    public const string Plane = "london-plane", Lime = "lime", Ornamental = "ornamental";
    public static readonly string[] Models = [.. new[] { Plane, Lime }.SelectMany(s => Enumerable.Range(0, 3).Select(i => $"tree-{s}-{i}"))];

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
    /// per species (plane 10-24 m, lime 8-20 m, ornamental 4-8 m), so a merged 25-31 m canopy is not a 2x giant.</summary>
    public static float Size(double dsmHeightM, int seed, string species)
    {
        var (lo, hi) = species switch
        {
            Plane => (10.0, 24.0),
            Lime => (8.0, 20.0),
            Ornamental => (4.0, 8.0),
            _ => throw new ArgumentException($"unknown tree species {species}", nameof(species)),
        };
        return (float)Math.Clamp(dsmHeightM * (0.9 + 0.2 * ((seed >> 20 & 255) / 255.0)), lo, hi);
    }

    /// <summary>The mesh: one of the species' three variants (ornamentals use the lime's).</summary>
    public static string Model(string species, int seed) => $"tree-{(species == Plane ? Plane : Lime)}-{(seed >> 10 & 255) % 3}";

    /// <summary>Yaw from bits the variant and size don't use, so repeats of a model don't line up.</summary>
    public static float YawRad(int seed) => (seed & 1023) / 1024f * MathF.Tau;
}
