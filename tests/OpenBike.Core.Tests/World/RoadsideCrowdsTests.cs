using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class RoadsideCrowdsTests
{
    // A straight road due north, 2 km, 8 m wide; a second one branching off at its far end, and a third, so that end is a junction.
    static GraphEdge Road(string id, string name, double e0, double n0, double e1, double n1, string from, string to, double width = 8)
    {
        var len = double.Hypot(e1 - e0, n1 - n0);
        return new GraphEdge(id, name, from, to,
            [.. Enumerable.Range(0, 11).Select(i => new TrackSample(e0 + (e1 - e0) * i / 10, n0 + (n1 - n0) * i / 10, 20, 0, 0, 0, id, len * i / 10, 1))],
            len, width);
    }

    static readonly GraphEdge[] Net = [
        Road("high", "Baker Street", 0, 0, 0, 2000, "a", "j"),
        Road("side1", "Somewhere Road", 0, 2000, 500, 2000, "j", "b"),
        Road("side2", "Elsewhere Road", 0, 2000, -500, 2000, "j", "c"),
    ];

    [Fact]
    public void Sites_keep_their_spacing_and_are_the_same_whichever_chunk_asks()
    {
        var all = RoadsideCrowds.Sites(Net, RoadDressings.For, [], (_, _) => true);
        Assert.NotEmpty(all);
        foreach (var g in all.GroupBy(s => s.EdgeId))
        {
            var at = g.Select(s => s.AtM).OrderBy(a => a).ToArray();
            for (var i = 1; i < at.Length; i++) Assert.True(at[i] - at[i - 1] >= RoadsideCrowds.MinGapM, $"{g.Key}: {at[i - 1]} then {at[i]}");
        }
        // two halves of the map (two chunks) get exactly the sites the whole does
        var south = RoadsideCrowds.Sites(Net, RoadsideRoads, [], (_, n) => n < 1000);
        var north = RoadsideCrowds.Sites(Net, RoadsideRoads, [], (_, n) => n >= 1000);
        Assert.Equal(RoadsideCrowds.Sites(Net, RoadsideRoads, [], (_, _) => true), south.Concat(north).OrderBy(s => s.EdgeId).ThenBy(s => s.AtM).ToList(),
            new SiteEq());
    }

    static RoadDressing RoadsideRoads(string name) => RoadDressings.For(name);

    sealed class SiteEq : IEqualityComparer<RoadsideCrowds.Site>
    {
        public bool Equals(RoadsideCrowds.Site? a, RoadsideCrowds.Site? b) => a == b;
        public int GetHashCode(RoadsideCrowds.Site s) => s.GetHashCode();
    }

    [Fact]
    public void High_streets_landmarks_and_junctions_draw_more_crowds_than_parks()
    {
        Assert.True(RoadsideCrowds.Chance(RoadDressing.Street, false, false) > RoadsideCrowds.Chance(RoadDressing.Town, false, false));
        Assert.True(RoadsideCrowds.Chance(RoadDressing.Town, false, false) > RoadsideCrowds.Chance(RoadDressing.Park, false, false));
        Assert.True(RoadsideCrowds.Chance(RoadDressing.Park, true, false) > RoadsideCrowds.Chance(RoadDressing.Street, false, false));
        Assert.True(RoadsideCrowds.Chance(RoadDressing.Town, false, true) > RoadsideCrowds.Chance(RoadDressing.Town, false, false));
        var all = RoadsideCrowds.Sites(Net, RoadsideRoads, [], (_, _) => true);
        var high = all.Count(s => s.EdgeId == "high") / 2000.0;
        var town = all.Count(s => s.EdgeId != "high" && !s.Junction) / 1000.0;
        Assert.True(high > town, $"{high} per m on the high street, {town} on the town roads");
        Assert.All(all.Where(s => s.EdgeId == "high"), s => Assert.True(s.Busy));
        Assert.Contains(all, s => s.Junction);
    }

    [Fact]
    public void Everything_laid_out_stays_out_of_the_lane_corridor()
    {
        var guard = LaneGuard.For(Net);
        var sites = RoadsideCrowds.Sites(Net, RoadsideRoads, [], (_, _) => true);
        // a narrow road too: its kerb is inside the corridor's reach, so the barriers there must move out or go
        var narrow = sites.Select(s => s with { KerbM = 1.2 }).ToList();
        var placed = 0;
        foreach (var s in sites.Concat(narrow))
        {
            var lay = RoadsideCrowds.Lay(s, 10, (e, n, r, z0, z1) => guard.Blocks(e, n, r, z0, z1), (_, _) => true);
            foreach (var p in lay.People.Concat(lay.Barriers)) Assert.False(guard.Blocks(p.E, p.N, 0.3, 0, 1.9), $"{s.EdgeId}@{s.AtM}: ({p.E}, {p.N})");
            foreach (var i in lay.Signs) Assert.False(guard.Blocks(lay.People[i].E, lay.People[i].N, RoadsideCrowds.SignHalfM, 0, RoadsideCrowds.SignTopM));
            if (lay.Overhead is { } o) { Assert.False(guard.Blocks(o.A.E, o.A.N, 0.15)); Assert.False(guard.Blocks(o.B.E, o.B.N, 0.15)); }
            placed += lay.People.Count;
        }
        Assert.True(placed > 0);
        Assert.True(RoadsideCrowds.OverheadM > LaneCorridor.MaxH);
    }

    [Fact]
    public void A_crowd_stands_behind_its_barriers_facing_the_road()
    {
        var s = new RoadsideCrowds.Site("high", 500, 0, 500, 0, 4, 1, false, true, 7);
        var lay = RoadsideCrowds.Lay(s, 10, (_, _, _, _, _) => false, (_, _) => true);
        Assert.Equal(10, lay.People.Count);
        Assert.NotEmpty(lay.Barriers);
        // heading north, left side: west of the road (e < 0), the barriers nearer the road than anyone, everyone facing east (yaw ~ pi/2)
        var barrier = lay.Barriers.Max(b => b.E);
        Assert.All(lay.Barriers, b => Assert.Equal(-(4 + RoadsideCrowds.BarrierM), b.E, 6));
        Assert.All(lay.People, p => { Assert.True(p.E < barrier - 0.3); Assert.True(Math.Abs(p.YawRad - Math.PI / 2) < 0.5); });
        // nothing stands where standable says no: no barrier, no crowd
        Assert.Empty(RoadsideCrowds.Lay(s, 10, (_, _, _, _, _) => false, (_, _) => false).People);
    }
}
