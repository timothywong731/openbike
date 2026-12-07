namespace OpenBike.Core.World;

/// <summary>Measured east-front frame and the authored Palace pilot's replacement footprints (BNG metres).</summary>
public static class PalaceSite
{
    public const double E = 529076, N = 179683;
    public const double Ue = 0.573576436351046, Un = -0.8191520442889918;
    public static (double U, double V) Local(double e, double n) =>
        ((e - E) * Ue + (n - N) * Un, (e - E) * -Un + (n - N) * Ue);
    public static (double E, double N) Bng(double u, double v) =>
        (E + u * Ue - v * Un, N + u * Un + v * Ue);
    public static bool ReplacesBuilding(string area, string id, bool available) =>
        available && area == "london_p1" && id is "osm-5208404" or "osm-374945234" or "osm-554703202" or "osm-554703205";
    static bool Forecourt(double u, double v) => Math.Abs(u) <= 74 && v >= 0 && v <= 51;
    public static bool InForecourt(double e, double n) { var (u, v) = Local(e, n); return Forecourt(u, v); }
    public static bool InMemorial(double e, double n) => double.Hypot(e - 529154, n - 179739) <= 36;
    /// <summary>The roundabout round the Memorial (Queen's Gardens and the Mall's mouth into it), laid in the Mall's red asphalt: within
    /// RedRingM of the Memorial, off its own ground and the Palace forecourt. The terrain shows its road cells red there, so the gaps the
    /// road ribbons leave at the junctions read as the one red surface.</summary>
    public const double RedRingM = 58;
    public static bool InRedRing(double e, double n) => double.Hypot(e - 529154, n - 179739) <= RedRingM && !InMemorial(e, n) && !InForecourt(e, n);
    /// <summary>The memorial's pool floor: the lowest ground on its 25.8 m rim, where palace.py starts its steps.
    /// The radius is the basin lip (31.3 m) plus one terrain cell's diagonal, so no ground triangle tilts up into the water.</summary>
    public const double MemorialBase = 4.86, MemorialGroundRadius = 34;
    /// <summary>Terrain height to draw: inside the memorial no higher than its floor, so the heightmap's mound under the
    /// monument never pokes through the steps or the basin. palace.py's SiteData.height mirrors it for the paving.</summary>
    public static double MemorialGround(double e, double n, double terrainH) =>
        double.Hypot(e - 529154, n - 179739) <= MemorialGroundRadius ? Math.Min(terrainH, MemorialBase) : terrainH;
    /// <summary>A FootpathNet.Roads entry that keeps walkers off the memorial, which they would otherwise cross on the
    /// heightmap, above its steps and basin.</summary>
    public static (double[][] Points, bool Closed, float ClearM) MemorialWalkClearing => ([[529154, 179739], [529154, 179739]], false, 36f);
    public static bool ReplaceVegetation(double e, double n)
    {
        var (u, v) = Local(e, n);
        return Forecourt(u, v) || InMemorial(e, n) || Math.Abs(u) <= 85 && v >= 155 && v <= 440;
    }
    public static bool ReplaceFurniture(double e, double n)
    {
        var (u, v) = Local(e, n);
        return Forecourt(u, v) || InMemorial(e, n) || Math.Abs(u) <= 14 && v >= 140 && v <= 440;
    }
    public static double MallBlend(double distance)
    {
        var t = Math.Clamp((distance - 250) / 50, 0, 1);
        return 1 - t * t * (3 - 2 * t);
    }
    public static int Visitors(int walkers) => Math.Clamp(walkers / 3, 0, 12);
    public static int VisitorReserve(int walkers, double e, double n)
    {
        var gate = Bng(0, 47);
        return double.Hypot(e - gate.E, n - gate.N) <= 212 ? Visitors(walkers) : 0; // 180 m visibility plus the group's 32 m radius
    }
    public static double GardenBlend(double e, double n)
    {
        var (u, v) = Local(e, n);
        var t = Math.Clamp(Math.Min(85 - Math.Abs(u), Math.Min(v - 155, 440 - v)) / 50, 0, 1);
        return t * t * (3 - 2 * t);
    }

    /// <summary>Remove the quads the authored forecourt or memorial replace from one intact RoadRibbon, preserving its bends,
    /// closing seam and metre UVs.</summary>
    public static MeshData ClearAuthoredGround(MeshData road, double originE, double originN)
    {
        var kept = new List<int>(road.Indices.Length);
        for (var q = 0; q < road.Indices.Length; q += 6)
        {
            var row = q / 3;
            double x = 0, z = 0;
            for (var i = 0; i < 4; i++) { x += road.Positions[(row + i) * 3]; z += road.Positions[(row + i) * 3 + 2]; }
            double e = originE + x / 4, n = originN - z / 4;
            if (!InForecourt(e, n) && !InMemorial(e, n))
                for (var i = 0; i < 6; i++) kept.Add(road.Indices[q + i]);
        }
        return kept.Count == road.Indices.Length ? road : road with { Indices = kept.ToArray() };
    }
}
