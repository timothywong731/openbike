namespace OpenBike.Core.World;

/// <summary>The Union flags along The Mall (UrbanDressing places the kit's flagpole and cloth). No open dataset maps the Mall's
/// flagpoles (OSM has none; the trees hide them from LiDAR), so their rule comes from look-only photographs (content/urban/SOURCES.md):
/// white poles with a blue foot stand in the kerb line, in pairs across the road, two to every gap between the crowned lamps (which stand
/// further back), the gaff arm reaching over the road. They line the Mall where it is at its full ceremonial width.</summary>
public static class MallFlags
{
    /// <summary>SceneryBuilder's crowned lamps along the Mall: paired across the road, the first 10 m along the edge, then every 55 m.</summary>
    public const double FirstLampM = 10, LampPitchM = 55;

    /// <summary>The pole's centre behind the visual kerb (the lamps stand 1.5 m behind it).</summary>
    public const double KerbM = 0.6;

    /// <summary>The kit flagpole (tools/assets/urban.py): the gaff arm's reach toward the road and the cloth's lowest edge above the foot.</summary>
    public const double ArmM = 1.65, ClothLowM = 5.76;

    /// <summary>The pole's offset from the centreline, for the visual road's half width there.</summary>
    public static double PoleOffsetM(double halfWidthM) => halfWidthM + KerbM;

    /// <summary>Metres along the Mall edge of every pole station (both sides stand at each), in order.</summary>
    public static IEnumerable<double> Stations(double rideWidthM, double lengthM)
    {
        var full = Math.Max(18, rideWidthM) - 1e-9;
        for (var lamp = FirstLampM; lamp < lengthM; lamp += LampPitchM)
            foreach (var s in new[] { lamp + LampPitchM / 3, lamp + 2 * LampPitchM / 3 })
                if (s < lengthM && NearbySite.MallWidth(rideWidthM, s) >= full) yield return s;
    }

    /// <summary>The first station after <paramref name="afterM"/>, or +infinity past the last.</summary>
    public static double Next(double afterM, double rideWidthM, double lengthM) =>
        Stations(rideWidthM, lengthM).Where(s => s > afterM + 1e-9).DefaultIfEmpty(double.PositiveInfinity).First();
}
