using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class LondonFrontageTests
{
    static LondonFrontages Site(string road = "baker-street") =>
        new([new GraphEdge(road, "Baker Street", "a", "b", [
            new(8, -8, 24, 0, 0, 0, road, 0, 1), new(8, -2, 24, 0, 0, 0, road, 6, 1), new(8, 4, 24, 0, 0, 0, road, 12, 1)
        ], 12, 9)]);

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void ReplacesOnlyTheWallFacingTheRoadRegardlessOfFootprintWinding(bool reverse)
    {
        double[][] ring = [[-10, -8], [0, -8], [0, 4], [-10, 4]];
        if (reverse) Array.Reverse(ring);
        var building = new Building("osm-148011237", "", ring, 24, 15, "brick");
        var wall = Assert.Single(Site().Walls(building));
        Assert.Equal(0, wall.East);
        Assert.Equal(-2, wall.North);
        Assert.Equal(1, wall.OutEast);
        Assert.Equal(0, wall.OutNorth);
        Assert.Equal(LondonBay.BrickShop, wall.Bay);
        Assert.Equal(3, wall.Count);
        Assert.Equal(12, wall.Width);
    }

    [Theory]
    [InlineData("outer-circle-1", "nash_stucco", LondonBay.NashTerrace)]
    [InlineData("park-lane", "civic", LondonBay.ParkMansion)]
    public void ParkFrontagesUseResidentialBays(string road, string style, LondonBay bay)
    {
        double[][] ring = [[-10, -8], [0, -8], [0, 4], [-10, 4]];
        var building = new Building("osm-example", "", ring, 24, 16, style);
        Assert.Equal(bay, Assert.Single(Site(road).Walls(building)).Bay);
        if (road == "outer-circle-1")
            Assert.DoesNotContain(Site(road).Walls(building with { Style = "brick" }), wall => wall.Bay == LondonBay.NashTerrace);
    }

    [Fact]
    public void SampledOxfordRetailUsesDeepRibbonWindows()
    {
        double[][] ring = [[-10, -8], [0, -8], [0, 4], [-10, 4]];
        var building = new Building("osm-350425938", "", ring, 24, 21, "brick");
        Assert.Equal(LondonBay.TerracottaRetail, Assert.Single(Site("oxford-street").Walls(building)).Bay);
    }

    [Fact]
    public void LargeRetailKeepsTheSameSignAndStyleAcrossTheFirstThreeWindows()
    {
        var wall = new LondonWall(1, LondonBay.TerracottaRetail, 0, 0, 1, 0, 42, 7);
        var seed = LondonFrontages.AppearanceSeed("osm-350425938");
        var first = LondonFrontages.Appearance(seed, wall, 0);
        var third = LondonFrontages.Appearance(seed, wall, 2);
        Assert.Equal((first.Variant, first.Paint, first.Sign), (third.Variant, third.Paint, third.Sign));
        Assert.NotEqual(first.Display, third.Display);
        Assert.InRange(first.Paint, 0u, 11u);
        Assert.InRange(first.Sign, 0u, 31u);

        var terrace = wall with { Bay = LondonBay.NashTerrace };
        Assert.All(Enumerable.Range(0, 7), i => Assert.Equal(
            LondonFrontages.Appearance(seed, terrace, 0).Variant, LondonFrontages.Appearance(seed, terrace, i).Variant));
    }

    [Fact]
    public void ShopUnitsUseAllFourElevationsAndKeepTheSameSignEachTime()
    {
        var wall = new LondonWall(1, LondonBay.BrickShop, 0, 0, 1, 0, 54, 12);
        var seed = LondonFrontages.AppearanceSeed("osm-148011237");
        var first = Enumerable.Range(0, wall.Count).Select(i => LondonFrontages.Appearance(seed, wall, i)).ToArray();
        Assert.Equal(4, first.Select(a => a.Variant).Distinct().Count());
        Assert.Equal(first, Enumerable.Range(0, wall.Count).Select(i => LondonFrontages.Appearance(seed, wall, i)));
    }

    [Theory]
    [InlineData(LondonBay.TerracottaRetail, "food")]
    [InlineData(LondonBay.DepartmentStore, null)]
    [InlineData(LondonBay.BrickShop, "fashion")]
    [InlineData(LondonBay.BrickShop, null)]
    public void NeighbouringUnitsNeverShareAName(LondonBay bay, string? trade)
    {
        // M12 (0.15 review: Oxford Street's "PORTMAN TEA ROOMS" four times running): a wall's shop units read consecutive names of
        // their block, so a three-bay unit shows its name three times and the next unit another.
        for (uint seed = 0; seed < 400; seed += 3)
        {
            var wall = new LondonWall((int)(seed % 5), bay, 0, 0, 1, 0, 60, 12);
            var names = Enumerable.Range(0, wall.Count).Select(i =>
            {
                var a = LondonFrontages.Appearance(seed * 2654435761u, wall, i, LondonRoof.Parapet);
                return LondonFacades.SignBlock(trade, 24, a.Sign, bay) + a.Sign % 8;
            }).ToArray();
            for (var i = 0; i + 3 < names.Length; i++)
                Assert.False(names[i] == names[i + 1] && names[i] == names[i + 2] && names[i] == names[i + 3], $"seed {seed}: {string.Join(",", names)}");
            var grouped = bay is LondonBay.TerracottaRetail or LondonBay.DepartmentStore;
            for (var i = 1; i < names.Length; i++)
                if (!grouped || i % 3 == 0) Assert.NotEqual(names[i - 1], names[i]);
        }
    }

    [Fact]
    public void RetainsOriginalWallsOutsideTheSampledAreaAndNextToTheCarriageway()
    {
        double[][] ring = [[-4, -8], [3, -8], [3, 4], [-4, 4]];
        var building = new Building("osm-148011237", "", ring, 24, 15, "brick");
        Assert.Empty(Site().Walls(building));
        Assert.Empty(Site("west-carriage-drive").Walls(building with { Footprint = [[-80, -8], [-66, -8], [-66, 4], [-80, 4]] }));
    }
}
