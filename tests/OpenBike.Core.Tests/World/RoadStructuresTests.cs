using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class RoadStructuresTests
{
    const string Json = """
        {"attribution":["(c) OpenStreetMap contributors, ODbL"],
         "decks":[{"id":"a:0","edge":"a","line":[[0,0,10],[2,0,10.1],[4,0,10.2]],"half":5,"ground":[4,null,4],"depth":1.2,
                   "parapet":"brick","over":"railway","ends":[true,false],"piers":[0,1,2],"rails":[true,true,false]},
                  {"id":"broken","edge":"a","line":[[0,0,1],[2,0,1]],"half":5,"ground":[1],"depth":1,"parapet":"steel","over":"water",
                   "ends":[true,true],"piers":[],"rails":[true,true]}],
         "spans":[{"id":"b:s1","edge":"b","line":[[0,0,5],[2,0,5]],"top":12,"soffit":10.6,"walls":4,"reach":8,"over":"railway","parapet":"brick"},
                  {"id":"low","edge":"b","line":[[0,0,5],[2,0,5]],"top":5,"soffit":6,"walls":4,"reach":8,"over":"road","parapet":"concrete"}],
         "barriers":[{"id":"c:b0","edge":"c","kind":"wbeam","side":"left","line":[[0,0,1],[9,0,1]],"road":"right"},
                     {"id":"c:j","edge":"c","kind":"jersey","side":"left","line":[[0,0,1],[9,0,1]],"road":"right"}],
         "walls":[{"id":"d:w","edge":"d","side":"left","line":[[0,0,1],[2,0,1]],"top":[3,3.2],"kind":"brick"}],
         "banks":[{"id":"e:b","edge":"e","side":"right","toe":[[0,0,1],[2,0,1]]}]}
        """;

    [Fact] public void Parse_KeepsWholePieces_AndDropsBrokenOnes()
    {
        var d = RoadStructuresData.Parse(Json);
        var deck = Assert.Single(d.Decks);
        Assert.Equal([1], deck.Piers);            // a pier at either end is an abutment's job
        Assert.Null(deck.Ground[1]);
        Assert.Equal("b:s1", Assert.Single(d.Spans).Id);   // a soffit over its top is no structure
        Assert.Equal("wbeam", Assert.Single(d.Barriers).Kind);   // jersey barriers are another package's
        Assert.Single(d.Walls);
        Assert.Single(d.Banks);
        Assert.True(d.Any);
        Assert.Same(RoadStructuresData.Empty, RoadStructuresData.Parse("{x"));
        Assert.Same(RoadStructuresData.Empty, RoadStructuresData.Parse(null));
    }

    [Fact] public void Holds_TakesEachPieceInOneChunkOnly()
    {
        double[][] line = [[499, 0, 0], [501, 0, 0], [503, 0, 0]];
        Assert.True(RoadStructuresData.Holds(line, 500, 0, 1000, 500));
        Assert.False(RoadStructuresData.Holds(line, 0, 0, 500, 500));
    }

    [Fact] public void Pieces_CoverTheLine_TheLastOneShort()
    {
        var p = RoadStructuresData.Pieces([[0, 0, 0], [3, 0, 3], [5, 0, 5]], 2);
        Assert.Equal(3, p.Count);
        Assert.Equal([2, 0, 2], p[0].B);
        Assert.Equal([4, 0, 4], p[1].B);
        Assert.Equal([5, 0, 5], p[2].B);
    }

    [Fact] public void Pieces_PutEndPiecesFirstAndLast_WhenThereIsRoom()
    {
        double[][] line = [[0, 0, 0], [10, 0, 0]];
        var p = RoadStructuresData.Pieces(line, 2, 4);
        Assert.Equal([0.0, 4.0, 6.0], p.Select(x => x.A[0]));
        Assert.Equal([4.0, 6.0, 10.0], p.Select(x => x.B[0]));
        Assert.Equal(4, RoadStructuresData.Pieces([[0, 0, 0], [8, 0, 0]], 2, 4).Count); // no room for both ends and a unit: units only
    }
}
