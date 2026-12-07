using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class MallFlagsTests
{
    const double RideWidthM = 9, LengthM = 1020.6; // the-mall edge (graph.json)

    static double[] Stations() => MallFlags.Stations(RideWidthM, LengthM).ToArray();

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
        foreach (var (a, b) in lamps.Zip(lamps.Skip(1)).Where(p => p.First >= 72 && p.Second <= 795))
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

    /// <summary>The flags line the Mall where it is at its full ceremonial width: none on the Memorial's widening or the arch's narrowing
    /// (where the visual road closes in on the ridden one), and no gap at either end of the full-width stretch.</summary>
    [Fact]
    public void PolesLineOnlyTheFullWidthMall()
    {
        var s = Stations();
        Assert.NotEmpty(s);
        Assert.All(s, x => Assert.Equal(18, NearbySite.MallWidth(RideWidthM, x), 6));
        var thirds = Enumerable.Range(0, 60).Select(k => MallFlags.FirstLampM + k * MallFlags.LampPitchM / 3).Where((_, k) => k % 3 != 0);
        Assert.Equal(thirds.Where(x => x >= 72 && x <= 795).Select(x => Math.Round(x, 6)), s.Select(x => Math.Round(x, 6)));
        Assert.Equal(s.OrderBy(x => x), s);
        Assert.InRange(s.Length, 24, 28); // 13 lamp gaps along the full-width stretch, two poles in each
    }

    [Fact]
    public void NextStepsThroughTheStationsThenStops()
    {
        var s = Stations();
        var walked = new List<double>();
        for (var at = MallFlags.Next(0, RideWidthM, LengthM); !double.IsInfinity(at); at = MallFlags.Next(at, RideWidthM, LengthM)) walked.Add(at);
        Assert.Equal(s, walked);
    }

    /// <summary>The kit pole (urban.py): its gaff arm reaches over the road and the cloth hangs from it, but both stay out of the owner's lane
    /// corridor: the arm's tip outside the bots' line plus the corridor's reach, and the cloth's lowest edge above the corridor's ceiling.</summary>
    [Fact]
    public void ArmAndClothStayClearOfTheRiddenCorridor()
    {
        foreach (var s in Stations())
        {
            var tip = MallFlags.PoleOffsetM(NearbySite.MallWidth(RideWidthM, s) / 2) - MallFlags.ArmM;
            Assert.True(tip > RiderTraffic.LaneM + 1.9 + 1, $"arm tip {tip:0.00} m from the centreline at {s:0.0} m");
        }
        Assert.True(MallFlags.ClothLowM > LaneCorridor.MaxH + 2);
    }
}
