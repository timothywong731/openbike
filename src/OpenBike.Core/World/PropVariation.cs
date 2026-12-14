namespace OpenBike.Core.World;

/// <summary>Where a prop stands, for its variation: the palette and the street's borough, road class and conservation flag
/// (street_furniture.json's street_context).</summary>
public sealed record PropContext(StreetPalette Palette, string? Borough = null, string? RoadClass = null, bool Conservation = false);

/// <summary>One prop instance's look (furniture plan §4.3). Model: the family's variant (null: the palette lists none, the caller keeps
/// its own). Paint: slots 1-3 (index 0-2), null where the palette has no colour. Wear 0-0.35 darkens painted faces toward grime.
/// States: state slots 0-6, two bits each (state 0-2). Yaw, lean (tilt away from vertical, toward LeanAzimuthRad) and scale are
/// jitter about the placement.</summary>
public sealed record PropVariant(string? Model, Rgb?[] Paint, float Wear, int States, float YawRad, float Scale, float LeanRad,
    float LeanAzimuthRad)
{
    public int State(int slot) => States >> (2 * slot) & 3;

    /// <summary>Whether a face with this UV2 state code (tools/assets/_variation.py: 1 + 8·slot + mask, 0 always) shows.</summary>
    public bool Shows(int code) => code == 0 || ((code - 1) & 7 & 1 << State((code - 1) >> 3)) != 0;
}

/// <summary>Deterministic per-instance variation: everything comes from a PCG hash of (round(e·4), round(n·4), kind), so it never depends
/// on chunk order or worker thread, and a streamed seam or a reload gives the same street.</summary>
public static class PropVariation
{
    public const float MaxWear = 0.35f;

    /// <summary>PCG output permutation (Jarzynski and Olano 2020, "Hash Functions for GPU Rendering").</summary>
    public static uint Pcg(uint v)
    {
        unchecked
        {
            var state = v * 747796405u + 2891336453u;
            var word = (state >> (int)((state >> 28) + 4u) ^ state) * 277803737u;
            return word >> 22 ^ word;
        }
    }

    /// <summary>The instance seed: a quarter-metre grid cell and the kind. FNV-1a for the kind, as string.GetHashCode differs per run.</summary>
    public static uint Seed(string kind, double e, double n)
    {
        unchecked
        {
            var k = 2166136261u;
            foreach (var c in kind) k = (k ^ c) * 16777619u;
            return Pcg((uint)(long)Math.Round(e * 4) ^ Pcg((uint)(long)Math.Round(n * 4) ^ Pcg(k)));
        }
    }

    public static PropVariant For(string kind, double e, double n, PropContext context)
    {
        var seed = Seed(kind, e, n);
        // ponytail: each draw has its own stream index, so adding a draw later never shifts the others
        double R(uint i) => Pcg(seed ^ unchecked(i * 0x9E3779B9u)) / 4294967296.0;
        var p = context.Palette;

        var models = p.Models(kind, context.Borough, context.RoadClass, context.Conservation);
        var paint = new Rgb?[3];
        for (var s = 1; s <= 3; s++)
        {
            var colours = p.Paint(kind, s, context.Borough, context.RoadClass);
            if (colours.Count > 0)
                paint[s - 1] = Jitter(colours[(int)(R((uint)(10 + s)) * colours.Count)], R((uint)(20 + s)), R((uint)(30 + s)));
        }
        var states = 0;
        var weights = p.States(kind);
        for (var s = 0; s < Math.Min(weights.Count, 7); s++)
            states |= Pick(weights[s], R((uint)(40 + s))) << (2 * s);
        var j = p.Jitter(kind);
        return new(
            models.Count == 0 ? null : models[Pick([.. models.Select(m => m.Weight)], R(1))].Model,
            paint,
            (float)(MaxWear * R(2)),
            states,
            (float)(j.YawDeg * (2 * R(3) - 1) * Math.PI / 180),
            (float)(1 + j.Scale * (2 * R(4) - 1)),
            (float)(j.LeanDeg * R(5) * Math.PI / 180),
            (float)(R(6) * Math.Tau));
    }

    /// <summary>An index by weight, for u in [0, 1).</summary>
    static int Pick(IReadOnlyList<double> weights, double u)
    {
        var total = weights.Sum();
        if (total <= 0) return 0;
        var at = u * total;
        for (var i = 0; i < weights.Count; i++)
            if ((at -= weights[i]) < 0) return i;
        return weights.Count - 1;
    }

    /// <summary>A palette colour with hue ±2° and value ±6 %, for u, v in [0, 1).</summary>
    static Rgb Jitter(Rgb c, double u, double v)
    {
        var (h, s, val) = Hsv(c);
        return FromHsv((h + (2 * u - 1) * 2 / 360.0 + 1) % 1, s, Math.Clamp(val * (1 + (2 * v - 1) * 0.06), 0, 1));
    }

    static (double H, double S, double V) Hsv(Rgb c)
    {
        double r = c.R, g = c.G, b = c.B, max = Math.Max(r, Math.Max(g, b)), d = max - Math.Min(r, Math.Min(g, b));
        var h = d == 0 ? 0 : max == r ? (g - b) / d % 6 : max == g ? (b - r) / d + 2 : (r - g) / d + 4;
        return ((h / 6 + 1) % 1, max == 0 ? 0 : d / max, max);
    }

    static Rgb FromHsv(double h, double s, double v)
    {
        double f(double k) { var x = (k + h * 6) % 6; return v - v * s * Math.Max(0, Math.Min(Math.Min(x, 4 - x), 1)); }
        return new((float)f(5), (float)f(3), (float)f(1));
    }
}
