using OpenBike.Core.World;

namespace OpenBike.Core.Session;

/// <summary>A roam ride's world: the network, the destination ranking, and the destination the rider starts from.</summary>
public sealed record RoamStart(RoadGraph Graph, DestinationRanking Ranking, Destination From)
{
    /// <summary>The start from <paramref name="from"/>'s anchor, S metres along the edge in the direction of travel: ahead along the
    /// edge, or back along it when its To is a dead end (the way on from there is only a U-turn).</summary>
    public static (GraphEdge Edge, int Dir, double S) Place(RoadGraph g, DestinationRanking r, Destination from)
    {
        var a = r.AnchorOf(from.Id); var e = g.Edges[a.EdgeId];
        if (e.RoundaboutDir == -1) return (e, -1, e.LengthM - a.OffsetM);
        return g.Exits(e.To, e, 1) is [var x] && x.Edge.Id == e.Id && x.Dir == -1 ? (e, -1, e.LengthM - a.OffsetM) : (e, 1, a.OffsetM);
    }
}
