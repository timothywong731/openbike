using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class DestinationRankingTests
{
    static RoadGraph G(string? graph = null) => RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(graph ?? NetworkCursorTests.Graph(), "[]"));
    static Destination D(string id, double e, double n, int imp = 1) => new(id, id, e, n, imp, null);
    static (GraphEdge, int) Way(RoadGraph g, string edge, int dir) => (g.Edges[edge], dir);

    [Fact] public void DistanceM_FollowsLegalTurnsOnly()
    {
        var r = new DestinationRanking(G(), [D("x", 1000, 300)]);
        Assert.Equal(("bc", 300.0), (r.AnchorOf("x").EdgeId, r.AnchorOf("x").OffsetM));
        Assert.Equal(1300, r.DistanceM("ab", 1, "x"), 9);
        Assert.Equal(300, r.DistanceM("bc", 1, "x"), 9);
        Assert.Equal(3700, r.DistanceM("ab", -1, "x"), 9); // heading away from it: B>A, J2, J1, D, then C>B backwards (700 m to it)
    }

    [Fact] public void Unreachable_IsInfinity_AndHasNoCard()
    {
        // No fixture road is one-way or a dead-end trap (a dead end forces the U-turn), so the nearest forbidden case is an island.
        var g = NetworkCursorTests.Graph()
            .Replace("{\"nodes\":[", "{\"nodes\":[{\"id\":\"P\",\"e\":5000,\"n\":5000,\"h\":0,\"lat\":51.5,\"lon\":-0.15},{\"id\":\"Q\",\"e\":5400,\"n\":5000,\"h\":0,\"lat\":51.5,\"lon\":-0.15},")
            .Replace("\"edges\":[", "\"edges\":[{\"id\":\"isl\",\"roadName\":\"Island Rd\",\"from\":\"P\",\"to\":\"Q\",\"points\":[{\"e\":5000,\"n\":5000,\"h\":0,\"lat\":51.5,\"lon\":-0.15},{\"e\":5400,\"n\":5000,\"h\":0,\"lat\":51.5,\"lon\":-0.15}],\"lengthM\":400,\"widthM\":7.0},");
        var gr = G(g);
        var r = new DestinationRanking(gr, [D("i", 5200, 5000, 3)]);
        Assert.Contains(r.Reachable, d => d.Id == "i");
        Assert.Equal(double.PositiveInfinity, r.DistanceM("ab", 1, "i"));
        Assert.Equal(200, r.DistanceM("isl", 1, "i"), 9);
        Assert.Empty(r.Cards([Way(gr, "ab", 1)])[0]);
        Assert.Null(r.Toward([Way(gr, "ab", 1)], "i"));
    }

    [Fact] public void FarDestination_IsDroppedWithReason()
    {
        var log = new List<string>();
        var r = new DestinationRanking(G(), [D("far", 1400, 400), D("near", 1000, 300)], log.Add);
        Assert.Equal(["near"], r.Reachable.Select(d => d.Id));
        Assert.Contains(log, m => m.Contains("far") && m.Contains("300 m"));
    }

    [Fact] public void Cards_KeepWithin15Percent_RankByImportanceThenDistance()
    {
        var g = G();
        var r = new DestinationRanking(g, [D("a", 1200, 0, 1), D("b", 1400, 0, 2), D("c", 1600, 0, 3)]);
        var cards = r.Cards([Way(g, "bc", 1), Way(g, "be", 1)]);
        Assert.Empty(cards[0]);
        Assert.Equal(["c", "b"], cards[1].Select(c => c.Destination.Id));
        Assert.Equal(600, cards[1][0].DistanceM, 9);
    }

    [Fact] public void Cards_SkipDestinationsWithinMinCardM()
    {
        var g = G();
        var r = new DestinationRanking(g, [D("near", 1000, 100), D("far", 1000, 300)]); // 100 m and 300 m along bc
        Assert.Equal(100, r.DistanceM("bc", 1, "near"), 9);
        Assert.Equal(["far"], r.Cards([Way(g, "bc", 1)])[0].Select(c => c.Destination.Id));
    }

    [Fact] public void Cards_AreDistinctAcrossWays()
    {
        var g = G();
        // On cd 100 m from C: 2100 m via A>B>C, 1900 m the other way round.
        var r = new DestinationRanking(g, [D("x", 900, 1000), D("tie", 1000, 1000)]);
        var cards = r.Cards([Way(g, "ab", 1), Way(g, "j2a", -1)]);
        Assert.DoesNotContain(cards[0], c => c.Destination.Id == "x");
        Assert.Equal(1900, cards[1].Single(c => c.Destination.Id == "x").DistanceM, 9);
        Assert.Equal(2000, r.DistanceM("ab", 1, "tie"), 9);
        Assert.Equal(2000, r.DistanceM("j2a", -1, "tie"), 9);
        Assert.Equal(["tie"], cards[0].Select(c => c.Destination.Id));
        Assert.DoesNotContain(r.Cards([Way(g, "j2a", -1), Way(g, "ab", 1)])[1], c => c.Destination.Id == "tie");
    }

    [Fact] public void Toward_PicksShortestWay()
    {
        var g = G();
        var r = new DestinationRanking(g, [D("x", 1200, 0)]);
        var w = r.Toward([Way(g, "bc", 1), Way(g, "be", 1)], "x");
        Assert.Equal(("be", 1), (w.GetValueOrDefault().Edge.Id, w.GetValueOrDefault().Dir));
    }
}
