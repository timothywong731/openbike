namespace OpenBike.Core.World;

/// <summary>The Union flags along The Mall (UrbanDressing places the kit's flagpole and cloth). No open dataset maps the Mall's
/// flagpoles (OSM has none; the trees hide them from LiDAR), so their rule comes from look-only photographs (content/urban/SOURCES.md):
/// white poles with a blue foot stand in the kerb line, in pairs across the road, two to every gap between the Mall lamp standards (which stand
/// further back), the gaff arm reaching over the road. They line the Mall from past the Memorial's widening to Admiralty Arch.</summary>
public static class MallFlags
{
    /// <summary>SceneryBuilder's Mall lamp standards along the Mall: paired across the road, the first 10 m along the edge, then every 55 m.</summary>
    public const double FirstLampM = 10, LampPitchM = 55;

    /// <summary>The first and last metres along the Mall edge a pole may stand at: past the Memorial's widening (as 0.12's row began), and
    /// the last lamp gap before Admiralty Arch's footprint, which the edge enters at 896.7 m.</summary>
    public const double StartM = 72, EndM = 890;

    /// <summary>The pole's centre behind the visual kerb (the lamps stand 1.5 m behind it).</summary>
    public const double KerbM = 0.6;

    /// <summary>The kit flagpole (tools/assets/urban.py): the gaff arm's reach toward the road and the cloth's lowest edge above the foot.</summary>
    public const double ArmM = 1.65, ClothLowM = 5.76;

    /// <summary>The nearest a pole stands to the centreline: its arm's tip a metre outside the lane corridor round the bots' line (which
    /// reaches 1.9 m past it).</summary>
    public const double ClearOffsetM = RiderTraffic.LaneM + 1.9 + 1 + ArmM;

    /// <summary>The pole's offset from the centreline, for the visual road's half width there: in the kerb line, or stepped back onto the
    /// pavement where the road narrows for the arch.</summary>
    public static double PoleOffsetM(double halfWidthM) => Math.Max(halfWidthM + KerbM, ClearOffsetM);

    /// <summary>Metres along the Mall edge of every pole station (both sides stand at each), in order.</summary>
    public static IEnumerable<double> Stations(double lengthM)
    {
        var end = Math.Min(EndM, lengthM - 1e-9);
        for (var lamp = FirstLampM; lamp < end; lamp += LampPitchM)
            foreach (var s in new[] { lamp + LampPitchM / 3, lamp + 2 * LampPitchM / 3 })
                if (s >= StartM && s <= end) yield return s;
    }

    /// <summary>The first station after <paramref name="afterM"/>, or +infinity past the last.</summary>
    public static double Next(double afterM, double lengthM) =>
        Stations(lengthM).Where(s => s > afterM + 1e-9).DefaultIfEmpty(double.PositiveInfinity).First();
}
