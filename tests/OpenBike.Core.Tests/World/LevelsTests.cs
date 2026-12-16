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

    [Fact] public void Without_DropsOnlyTheNamedDecks()   // 1.6.4 bridges-river: a heritage bridge's own footways
    {
        var d = LevelsData.Parse(Json).Without(id => id == "d1");
        Assert.Empty(d.Decks);
        Assert.Single(d.Stairs);
        Assert.Single(d.Sunken);
        Assert.Single(LevelsData.Parse(Json).Without(_ => false).Decks);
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

    [Fact] public void Parse_ReadsRoadDecks_AndTheirWays()
    {
        var d = LevelsData.Parse("""
            {"decks":[{"id":"osm-7","line":[[0,0],[40,0]],"top":[10,12],"width":9.3,"parapet":"concrete","kind":"road","lanes":2},
                      {"id":"osm-8","line":[[0,5],[40,5]],"top":[10,12],"width":3,"parapet":"steel"}]}
            """);
        Assert.True(d.Decks[0].IsRoad);
        Assert.Equal(2, d.Decks[0].Lanes);
        Assert.False(d.Decks[1].IsRoad);
        Assert.Equal(["osm-7"], d.RoadDeckWays);
        Assert.Equal(Levels.RoadDeckDepthM, Levels.DepthM(d.Decks[0]));
        Assert.Equal(Levels.DeckDepthM, Levels.DepthM(d.Decks[1]));
    }

    [Fact] public void RoadPiers_StepAlong_AndMoveOffAStreetBelow()
    {
        var deck = new Deck("osm-1", [[0, 0], [100, 0]], [10, 10], 9.3, "concrete", "road", 2);
        Assert.Equal([15.0, 45, 75], Levels.RoadPiers(deck, (_, _) => false).Select(p => p.E));
        // a street across e 40..50: the pier at 45 moves to 54, the nearest clear step (its ring reaches 2.5 m), the others stay
        var piers = Levels.RoadPiers(deck, (e, _) => e >= 40 && e <= 50).ToList();
        Assert.Equal([15.0, 54, 75], piers.Select(p => p.E));
        Assert.All(piers, p => Assert.Single(p.Columns));
        Assert.Equal((1.0, 0.0), (piers[0].AlongE, piers[0].AlongN));
    }

    [Fact] public void RoadPiers_WideDecksStandOnTwoColumns_KeepingOnlyTheClearOne()
    {
        var deck = new Deck("osm-1", [[0, 0], [40, 0]], [10, 10], 20, "concrete", "road", 4);
        var both = Assert.Single(Levels.RoadPiers(deck, (_, _) => false));
        Assert.Equal([-7.5, 7.5], both.Columns.Select(c => c.N));
        // a road along n = +7..+12 under the deck's left side: only the right column stands
        var one = Assert.Single(Levels.RoadPiers(deck, (_, n) => n >= 7 && n <= 12));
        Assert.Equal(-7.5, Assert.Single(one.Columns).N);
        Assert.Empty(Levels.RoadPiers(deck, (_, _) => true));
    }
}
