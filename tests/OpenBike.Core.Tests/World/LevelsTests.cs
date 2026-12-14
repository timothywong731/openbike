using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class LevelsTests
{
    const string Json = """
        {"attribution":["(c) OpenStreetMap contributors, ODbL"],
         "decks":[{"id":"d1","line":[[0,0],[40,0]],"top":[10,12],"width":6,"parapet":"glass"}],
         "stairs":[{"id":"s1","line":[[0,0,1],[3,0,4]],"width":2}],
         "sunken":[{"id":"u1","ring":[[0,0],[10,0],[10,10]],"floor":-3,"street":0,"edge":"wall"}]}
        """;

    [Fact] public void Parse_ReadsAllThreeLists_AndBrokenIsEmpty()
    {
        var d = LevelsData.Parse(Json);
        Assert.Single(d.Attribution);
        Assert.Equal("glass", Assert.Single(d.Decks).Parapet);
        Assert.Equal(12, d.Decks[0].Top[1]);
        Assert.Equal(4, Assert.Single(d.Stairs).Line[1][2]);
        Assert.Equal("wall", Assert.Single(d.Sunken).Edge);
        Assert.Same(LevelsData.Empty, LevelsData.Parse("{x"));
        Assert.Same(LevelsData.Empty, LevelsData.Parse(null));
    }

    [Fact] public void Segments_PartitionAcrossAdjacentChunks()
    {
        double[][] line = [[490, 0], [500, 0], [510, 0], [520, 0]];
        var a = Levels.Segments(line, 0, -250, 500, 250).ToList();
        var b = Levels.Segments(line, 500, -250, 1000, 250).ToList();
        Assert.Equal(3, a.Sum(s => s.To - s.From) + b.Sum(s => s.To - s.From));
        Assert.Equal([(0, 1)], a);
        Assert.Equal([(1, 3)], b);
    }

    [Theory, InlineData(9.6, 6.0, true), InlineData(9.5, 6.0, false)]
    public void ClearsRoad_NeedsThreeMetresUnderTheSoffit(double top, double road, bool ok) => Assert.Equal(ok, Levels.ClearsRoad(top, road));

    [Fact] public void Piers_KeepOffCarriageways()
    {
        var deck = new Deck("d", [[0, 0], [40, 0]], [10, 14], 6, "steel");
        var piers = Levels.Piers(deck, (e, n) => e >= 15 && e <= 25).ToList();
        Assert.Equal([0.0, 39.0], piers.Select(p => p.E));
        Assert.Equal(10 + 4 * 39 / 40.0, piers[1].Top, 6);
    }
}
