using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class ParkKitTests
{
    const string Json = """
        {"attribution":["(c) OpenStreetMap contributors, ODbL"],"items":[
         {"kind":"bandstand","e":528048.27,"n":180065.31,"fe":0,"fn":1,"w":10.8,"d":10.6,"osm":"way/559264585","replaces":"osm-559264585"},
         {"kind":"k6","e":528400,"n":180100,"fe":1,"fn":0,"w":0,"d":0,"osm":"node/1"},
         {"kind":"spaceship","e":1,"n":2,"fe":1,"fn":0},
         {"e":1,"n":2}]}
        """;

    [Fact] public void Parse_ReadsItemsAndWhatTheyReplace_DroppingUnknownKinds()
    {
        var d = ParkKitData.Parse(Json);
        Assert.Equal(["bandstand", "k6"], d.Items.Select(i => i.Kind));
        Assert.True(d.Replaces("osm-559264585"));
        Assert.False(d.Replaces("osm-1"));
        Assert.Equal(10.8, d.Items[0].W);
        Assert.Single(d.Attribution);
    }

    [Theory, InlineData(null), InlineData(""), InlineData("{not json"), InlineData("[]")]
    public void Parse_AbsentOrBrokenIsEmpty(string? json)
    {
        var d = ParkKitData.Parse(json);
        Assert.Empty(d.Items);
        Assert.False(d.Replaces("osm-559264585"));
    }

    [Fact] public void Model_NamesEveryKindsAsset()
    {
        Assert.Equal("bandstand", ParkKit.Model("bandstand"));
        Assert.Equal("k2-kiosk", ParkKit.Model("k2"));
        Assert.Equal("k6-kiosk", ParkKit.Model("k6"));
        Assert.Equal("cabmen-shelter", ParkKit.Model("cabmen"));
        Assert.All(ParkKit.Kinds, k => Assert.NotNull(ParkKit.Model(k)));
        Assert.Null(ParkKit.Model("spaceship"));
    }

    [Fact] public void Fit_StretchesABoxyModelToItsFootprintWithinLimits_AndKeepsRoundOnesRound()
    {
        Assert.Equal((1.0, 1.0, 1.0), ParkKit.Fit(new ParkKitItem("kiosk", 0, 0, 0, 1), 3, 2.4));   // a point: as built
        var (sx, sy, sz) = ParkKit.Fit(new ParkKitItem("pavilion", 0, 0, 0, 1, W: 12, D: 9), 10, 8);
        Assert.Equal(1.2, sx, 6); Assert.Equal(1.125, sz, 6);
        Assert.InRange(sy, 1.0, 1.25);
        var huge = ParkKit.Fit(new ParkKitItem("hut", 0, 0, 0, 1, W: 40, D: 1), 4, 3);
        Assert.Equal((ParkKit.MaxStretch, ParkKit.MinStretch), (huge.Sx, huge.Sz));
        var band = ParkKit.Fit(new ParkKitItem("bandstand", 0, 0, 0, 1, W: 12, D: 9), 10.8, 10.8);
        Assert.Equal(band.Sx, band.Sz);   // octagonal: never squashed
        Assert.Equal(10.5 / 10.8, band.Sx, 6);
    }

    [Fact] public void Reach_KeepsSmallKitNearTheRidesAndBuildingsFurther()
    {
        Assert.True(ParkKit.ReachM("k6") < ParkKit.ReachM("fountain"));
        Assert.True(ParkKit.ReachM("fountain") <= ParkKit.ReachM("bandstand"));
        Assert.True(ParkKit.ReachM("bandstand") <= 350);   // nothing placed beyond the props' cull range
    }

    [Fact] public void ClearOfCrossings_MeasuresToTheCrossingLine()
    {
        CrossingLine[] xs = [new("zebra", [[0, -5], [0, 5]])];
        Assert.False(ParkKit.ClearOfCrossings(xs, 2, 0, 3));
        Assert.True(ParkKit.ClearOfCrossings(xs, 3.5, 0, 3));
        Assert.False(ParkKit.ClearOfCrossings(xs, 1, 6.5, 3));   // past the line's end, within reach of it
        Assert.True(ParkKit.ClearOfCrossings([], 0, 0, 3));
    }
}

public class HangingBasketsTests
{
    [Fact] public void Hangs_IsAFixedAnswerPerColumn_AboutThreeInFour()
    {
        var hung = 0;
        for (var i = 0; i < 2000; i++)
        {
            double e = 527000 + i * 30.7, n = 181000 + i * 1.3;
            Assert.Equal(HangingBaskets.Hangs(e, n), HangingBaskets.Hangs(e, n));
            if (HangingBaskets.Hangs(e, n)) hung++;
        }
        Assert.InRange(hung, 1350, 1650);
    }

    [Fact] public void Baskets_HangAboveTheLaneCorridor()
    {
        Assert.True(HangingBaskets.MountM > LaneCorridor.MaxH);
    }
}

public class ShopfrontPlantersTests
{
    // A 30 m shop wall facing north (out = (0, 1)), six 5 m bays, centred on (100, 50).
    static readonly LondonWall Shop = new(0, LondonBay.BrickShop, 100, 50, 0, 1, 30, 6);

    [Fact] public void For_FlanksSomeShopBaysWithAPairOutFromTheFacade()
    {
        var p = ShopfrontPlanters.For(Shop).ToList();
        Assert.NotEmpty(p);
        Assert.True(p.Count % 2 == 0 && p.Count < 12);   // pairs, not every bay
        Assert.All(p, x => Assert.Equal(50 + ShopfrontPlanters.OutM, x.N, 6));
        Assert.All(p, x => Assert.Equal((0.0, 1.0), (x.Fe, x.Fn)));
        Assert.All(p, x => Assert.InRange(x.E, 85, 115));
        // each pair stands at its bay's two ends, EdgeM in
        foreach (var pair in p.Chunk(2))
            Assert.Equal(5 - 2 * ShopfrontPlanters.EdgeM, Math.Abs(pair[1].E - pair[0].E), 6);
    }

    [Fact] public void For_IsTheSameWhicheverChunkAsks_AndOnlyForShops()
    {
        Assert.Equal(ShopfrontPlanters.For(Shop), ShopfrontPlanters.For(Shop));
        Assert.Empty(ShopfrontPlanters.For(Shop with { Bay = LondonBay.NashTerrace }));
        Assert.Empty(ShopfrontPlanters.For(Shop with { Bay = LondonBay.Townhouse }));
    }

    [Fact] public void For_PicksAboutOneBayInThree()
    {
        var bays = 0; var picked = 0;
        for (var i = 0; i < 300; i++)
        {
            var w = new LondonWall(0, LondonBay.StockGrocer, 527000 + i * 37.3, 181000 + i * 11.9, 1, 0, 25, 5);
            bays += 5; picked += ShopfrontPlanters.For(w).Count() / 2;
        }
        Assert.InRange(picked / (double)bays, 0.25, 0.42);
    }
}

public class ParkingMetersTests
{
    static MarkingsData Data(string ways, string edges) => MarkingsData.Parse("{\"ways\":{" + ways + "},\"edges\":{" + edges + "}}");

    [Fact] public void Bays_AreTheRunsWithABayKerb_OnTheEdgesSideOfIt()
    {
        var d = Data("""
            "w1":{"hw":"unclassified","kerb_l":"dy","kerb_r":"bay"},
            "w2":{"hw":"unclassified","kerb_l":"bay","kerb_r":"bay"},
            "w3":{"hw":"unclassified","kerb_l":"bay"},
            "w4":{"hw":"footway","kerb_l":"bay"}
            """, """
            "e":[{"from":0,"to":100,"way":"w1"},{"from":100,"to":150,"way":"w2"},{"from":150,"to":250,"way":"w3","rev":1},
                 {"from":250,"to":260,"way":"w4"},{"from":260,"to":263,"way":"w2"}]
            """);
        var b = ParkingMeters.Bays(d, "e").ToList();
        Assert.Equal([(0.0, 100.0, 1), (100.0, 150.0, -1), (100.0, 150.0, 1), (150.0, 250.0, 1)], b);   // w3 runs against the edge: its left is the edge's right
        Assert.Empty(ParkingMeters.Bays(d, "nowhere"));
    }

    [Fact] public void Spots_SpreadAMachineEveryFortyMetresOrSo_AtLeastOne()
    {
        Assert.Equal([110.0], ParkingMeters.Spots(100, 120));
        var s = ParkingMeters.Spots(0, 200).ToList();
        Assert.Equal(5, s.Count);
        Assert.Equal(20, s[0], 6); Assert.Equal(180, s[^1], 6);
        Assert.All(s.Zip(s.Skip(1)), p => Assert.Equal(40, p.Second - p.First, 6));
    }

    [Fact] public void Spots_StandOnTheFootwayBehindTheKerb()
    {
        Assert.True(ParkingMeters.BackM > RoadMarkings.KerbW);
        Assert.True(ParkingMeters.CrossingClearM >= 4);
    }
}
