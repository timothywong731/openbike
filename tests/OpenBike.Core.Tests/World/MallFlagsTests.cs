using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class MallFlagsTests
{
    const double RideWidthM = 9, LengthM = 1020.6; // the-mall edge (graph.json)
    const double AdmiraltyFootprintM = 896.7;     // where the edge's centreline enters UrbanDressing.InMonument's Admiralty Arch box

    static double[] Stations() => MallFlags.Stations(LengthM).ToArray();

    [Fact]
    public void TwoPolesStandBetweenEachPairOfLampsAtThirdsOfThePitch()
    {
        var third = MallFlags.LampPitchM / 3;
        foreach (var s in Stations())
        {
            var fromLamp = (s - MallFlags.FirstLampM) % MallFlags.LampPitchM;
            Assert.True(Math.Abs(fromLamp - third) < 1e-6 || Math.Abs(fromLamp - 2 * third) < 1e-6, $"{s:0.0} m is not a third of the way");
        }
        var lamps = Enumerable.Range(0, 40).Select(k => MallFlags.FirstLampM + k * MallFlags.LampPitchM).ToArray();
        var gaps = lamps.Zip(lamps.Skip(1)).Where(p => p.First + third >= MallFlags.StartM && p.Second <= MallFlags.EndM).ToArray();
        Assert.Equal(15, gaps.Length);
        foreach (var (a, b) in gaps)
            Assert.Equal(2, Stations().Count(s => a < s && s < b));
    }

    [Fact]
    public void NoPoleStandsNearerALampThanAThirdOfThePitch()
    {
        foreach (var s in Stations())
        {
            var fromLamp = (s - MallFlags.FirstLampM) % MallFlags.LampPitchM;
            Assert.True(Math.Min(fromLamp, MallFlags.LampPitchM - fromLamp) >= MallFlags.LampPitchM / 3 - 1e-6, $"{s:0.0} m");
        }
    }

    /// <summary>The flags line the Mall from past the Memorial's widening to the mouth of Admiralty Arch, the arch's narrowing included:
    /// no gap at the arch end, and none inside the arch's footprint.</summary>
    [Fact]
    public void PolesLineTheMallFromTheMemorialToTheArchMouth()
    {
        var s = Stations();
        var thirds = Enumerable.Range(0, 60).Select(k => MallFlags.FirstLampM + k * MallFlags.LampPitchM / 3).Where((_, k) => k % 3 != 0);
        Assert.Equal(thirds.Where(x => x >= 72 && x <= MallFlags.EndM).Select(x => Math.Round(x, 6)), s.Select(x => Math.Round(x, 6)));
        Assert.Equal(s.OrderBy(x => x), s);
        Assert.Equal(30, s.Length); // 15 lamp gaps from the Memorial to the arch, two poles in each
        Assert.True(MallFlags.EndM < AdmiraltyFootprintM);
        Assert.True(s[^1] >= MallFlags.EndM - MallFlags.LampPitchM / 3 - 1e-6, $"last pole {s[^1]:0.0} m");
        Assert.Contains(s, x => NearbySite.MallWidth(RideWidthM, x) < 18 - 1e-6); // the narrowing before the arch is lined too
    }

    [Fact]
    public void AShortEdgeEndsTheStations() =>
        Assert.All(MallFlags.Stations(400), x => Assert.True(x < 400));

    [Fact]
    public void NextStepsThroughTheStationsThenStops()
    {
        var s = Stations();
        var walked = new List<double>();
        for (var at = MallFlags.Next(0, LengthM); !double.IsInfinity(at); at = MallFlags.Next(at, LengthM)) walked.Add(at);
        Assert.Equal(s, walked);
    }

    /// <summary>The kit pole (urban.py): its gaff arm reaches over the road and the cloth hangs from it, but both stay out of the owner's lane
    /// corridor: the arm's tip a metre outside the bots' line plus the corridor's reach, and the cloth's lowest edge above the corridor's
    /// ceiling. Where the road narrows for the arch the pole steps back onto the pavement rather than standing in the kerb line.</summary>
    [Fact]
    public void ArmAndClothStayClearOfTheRiddenCorridor()
    {
        foreach (var s in Stations())
        {
            var half = NearbySite.MallWidth(RideWidthM, s) / 2;
            var pole = MallFlags.PoleOffsetM(half);
            Assert.True(pole >= half + MallFlags.KerbM - 1e-9, $"pole {pole:0.00} m in front of the kerb at {s:0.0} m");
            Assert.True(pole - MallFlags.ArmM >= RiderTraffic.LaneM + 1.9 + 1 - 1e-9, $"arm tip {pole - MallFlags.ArmM:0.00} m from the centreline at {s:0.0} m");
        }
        Assert.Equal(9 + MallFlags.KerbM, MallFlags.PoleOffsetM(9), 6);                          // full width (18 m): in the kerb line
        Assert.True(MallFlags.PoleOffsetM(RideWidthM / 2) > RideWidthM / 2 + MallFlags.KerbM);  // narrowest: stepped back
        Assert.True(MallFlags.ClothLowM > LaneCorridor.MaxH + 2);
    }
}
