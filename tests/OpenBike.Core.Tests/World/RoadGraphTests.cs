using OpenBike.Core.World;
using static System.FormattableString;

namespace OpenBike.Core.Tests.World;

public class RoadGraphTests
{
    // A straight east-west road of `length` m cut at `cutAt` into `id` and `id~2`, with a side road leaving the cut: as network.py cuts a road at a junction.
    static class Graph
    {
        static string Node(string id, double e, double n) => Invariant($"{{\"id\":\"{id}\",\"e\":{e},\"n\":{n},\"h\":0,\"lat\":51.5,\"lon\":-0.15}}");
        static string Edge(string id, string from, (double E, double N) a, string to, (double E, double N) b) =>
            Invariant($"{{\"id\":\"{id}\",\"roadName\":\"Road\",\"from\":\"{from}\",\"to\":\"{to}\",\"widthM\":9.0,\"points\":[") +
            Invariant($"{{\"e\":{a.E},\"n\":{a.N},\"h\":0,\"lat\":51.5,\"lon\":-0.15}},{{\"e\":{b.E},\"n\":{b.N},\"h\":0,\"lat\":51.5,\"lon\":-0.15}}]}}");

        public static RoadGraph Split(string id, double length, double cutAt)
        {
            var json = "{\"nodes\":[" + string.Join(",", Node("S", 0, 0), Node("M", cutAt, 0), Node("T", length, 0), Node("U", cutAt, 100)) + "],\"edges\":[" +
                string.Join(",", Edge(id + "~2", "M", (cutAt, 0), "T", (length, 0)), Edge(id, "S", (0, 0), "M", (cutAt, 0)), Edge("side", "M", (cutAt, 0), "U", (cutAt, 100))) + "]}";
            return RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(json, "[]"));
        }
    }

    [Fact] public void SplitPieces_CarryTheirBaseRoadOffset()
    {
        var g = Graph.Split("the-mall", 300, cutAt: 120);
        Assert.Equal(0, g.Edges["the-mall"].BaseOffsetM);
        Assert.Equal(120, g.Edges["the-mall~2"].BaseOffsetM, 3);
        Assert.Equal(0, g.Edges["side"].BaseOffsetM);
    }

    [Fact] public void MallWidth_IsContinuousAcrossAPieceBoundary()
    {
        var g = Graph.Split("the-mall", 900, cutAt: 820); // inside the 795-870 Admiralty narrowing
        var a = g.Edges["the-mall"]; var b = g.Edges["the-mall~2"];
        var end = NearbySite.MallWidth(9, a.BaseOffsetM + a.Points[^1].RoadOffsetM);
        var start = NearbySite.MallWidth(9, b.BaseOffsetM + b.Points[0].RoadOffsetM);
        Assert.Equal(end, start, 6);
        Assert.NotEqual(NearbySite.MallWidth(9, 0), start); // the narrowing is in play, not the width at the Palace end
        Assert.True(NearbySite.PalaceRoadEdge("constitution-hill~2", 495, true)); // base-road metres, whatever the piece
    }
}
