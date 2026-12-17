using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class RailwaysTests
{
    const string Json = """
        {"attribution":["(c) OpenStreetMap contributors, ODbL"],
         "lines":[{"id":"w1:0","way":1,"kind":"viaduct-brick","rail":"rail","tracks":2,"gauge":1.435,"spacing":3.4,"elec":"3rd",
                   "fence":[false,true],"line":[[0,0,10],[2,0,10],[4,0,10]],"ground":[3,3,3],"span":"road:s1"},
                  {"id":"w2:0","way":2,"kind":"surface","rail":"subway","tracks":1,"gauge":1.435,"spacing":3.4,"elec":"4th",
                   "fence":[true,true],"line":[[0,0,1],[2,0,1]],"ground":[1],"level":[1.0]},
                  {"id":"w3:0","way":3,"kind":"surface","rail":"rail","tracks":1,"gauge":1.435,"spacing":3.4,"elec":"none",
                   "fence":[true],"line":[[0,0,1],[2,0,1]],"ground":[1,1]}],
         "platforms":[{"id":"osm-9","ring":[[0,0],[10,0],[10,3]],"h":2,"edges":[[[0,0],[10,0]],[[5,5]]]}],
         "stations":[{"id":"osm-7","e":1,"n":2}],
         "items":[{"model":"rail-ole-mast","e":1,"n":2,"h":3,"yaw":0.5},{"model":"rail-viaduct-bay-brick","e":1,"n":2,"h":3,"yaw":0,"w":9,"top":10,"ground":3},{"e":0,"n":0,"h":0,"yaw":0}],
         "decks":[{"id":"d","line":[[0,0,5],[2,0,5]],"half":2,"depth":0.8,"ground":[4,4]}],
         "piers":[{"e":0,"n":0,"top":5,"ground":1,"yaw":0,"w":8,"l":1.5,"kind":"brick"},{"e":0,"n":0,"top":1,"ground":5,"yaw":0,"w":8,"l":1.5,"kind":"brick"}],
         "walls":[{"id":"w","side":"left","line":[[0,0,1],[2,0,1]],"top":[4,4],"kind":"brick"}],
         "fences":[{"id":"f","kind":"mesh","line":[[0,0,1],[2,0,1]]},{"id":"g","kind":"mesh","line":[[0,0,1]]}]}
        """;

    [Fact] public void Parse_KeepsWholePieces_AndDropsBrokenOnes()
    {
        var d = RailwaysData.Parse(Json);
        Assert.Equal(["w1:0"], d.Lines.Select(l => l.Id));   // a ground list too short and a one-sided fence flag are dropped
        var l = d.Lines[0];
        Assert.True(l.Elevated);
        Assert.Equal("road:s1", l.Span);
        Assert.Equal([-1.7, 1.7], l.TrackOffsets);
        var p = Assert.Single(d.Platforms);
        Assert.Single(p.Edges);
        Assert.Empty(Assert.Single(d.Stations).Buildings);
        Assert.Equal(2, d.Items.Count);
        Assert.Equal(9, d.Items[1].W);
        Assert.Null(d.Items[0].Top);
        Assert.Single(d.Decks);
        Assert.Single(d.Piers);
        Assert.Single(d.Walls);
        Assert.Single(d.Fences);
        Assert.True(d.Any);
        Assert.Same(RailwaysData.Empty, RailwaysData.Parse("{x"));
        Assert.Same(RailwaysData.Empty, RailwaysData.Parse(""));
    }

    [Fact] public void Simplify_KeepsBendsAndSlopesAndDropsStraightRuns()
    {
        double[][] straight = [.. Enumerable.Range(0, 6).Select(i => new double[] { i * 2d, 0, 0 })];
        Assert.Equal([0, 5], RailwaysData.Simplify(straight));
        double[][] bend = [[0, 0, 0], [2, 0, 0], [4, 0, 0], [6, 1, 0], [8, 2, 0]];
        Assert.Contains(2, RailwaysData.Simplify(bend));
        double[][] hump = [[0, 0, 0], [2, 0, 0], [4, 0, .5], [6, 0, 0], [8, 0, 0]];
        Assert.Contains(2, RailwaysData.Simplify(hump));
        double[][] longRun = [.. Enumerable.Range(0, 21).Select(i => new double[] { i * 2d, 0, 0 })];
        Assert.True(RailwaysData.Simplify(longRun).Length >= 4);   // nothing longer than 12 m
    }

    [Fact] public void Every_StepsTheSleepersAcrossSegments()
    {
        double[][] line = [[0, 0, 0], [1, 0, 0], [1, 2, 2]];
        var at = RailwaysData.Every(line, .65).ToList();
        Assert.Equal(5, at.Count);   // 0, .65, 1.3, 1.95, 2.6 of 3 m
        Assert.Equal(Math.PI / 2, at[1].Bearing, 6);   // east
        Assert.Equal(0, at[2].Bearing, 6);             // then north
        Assert.Equal(.3, at[2].P[2], 6);               // .3 along the 1 in 1 rise
    }

    [Fact] public void Offset_GoesLeft()
    {
        double[][] line = [[0, 0, 1], [10, 0, 1]];   // east: left is north
        var o = RailwaysData.Offset(line, 2);
        Assert.Equal(2, o[0][1], 9);
        Assert.Equal(1, o[1][2]);
    }

    [Fact] public void Conductors_ByElectrification()
    {
        Assert.Equal(2, RailwaysData.Conductors("4th", 1.435).Length);
        Assert.Single(RailwaysData.Conductors("3rd", 1.435));
        Assert.Empty(RailwaysData.Conductors("ole", 1.435));
    }
}
