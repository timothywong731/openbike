using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class CarParksTests
{
    const string Json = """
        {"attribution":["(c) OpenStreetMap contributors, ODbL"],
         "car_parks":[{"id":"osm-1","surface":[[[[0,0],[40,0],[40,20],[0,20]],[[10,5],[15,5],[15,10],[10,10]]]],
                       "bays":[[20,2.4,1.5708],[22.5,2.4,1.5708],[1]],"trees":[[25,2.4,1.5708]],"lamps":[]},
                      {"id":"broken","surface":[[[[0,0],[1,1]]]],"bays":[]}]}
        """;

    [Fact] public void Parse_KeepsWholeCarParks_AndDropsShortSpots()
    {
        var d = CarParksData.Parse(Json);
        var cp = Assert.Single(d.CarParks);
        Assert.Equal(2, cp.Bays.Length);
        Assert.Single(cp.Trees);
        Assert.Empty(cp.Lamps);
        Assert.Equal((0.0, 0.0, 40.0, 20.0), cp.Box);
        Assert.Single(d.Attribution);
        Assert.Same(CarParksData.Empty, CarParksData.Parse("{x"));
        Assert.Same(CarParksData.Empty, CarParksData.Parse(null));
    }

    [Theory, InlineData(5, 5, true), InlineData(12, 7, false), InlineData(41, 5, false), InlineData(39.9, 19.9, true)]
    public void OnSurface_IsInsideTheOutlineAndOutOfItsHoles(double e, double n, bool on) =>
        Assert.Equal(on, CarParksData.Parse(Json).CarParks[0].OnSurface(e, n));

    [Fact] public void Meeting_FindsCarParksByBox()
    {
        var d = CarParksData.Parse(Json);
        Assert.Single(d.Meeting(30, 10, 500, 500));
        Assert.Empty(d.Meeting(41, 0, 500, 500));
    }

    [Fact] public void Bay_LinesRunFromTheAisleBack_EitherSide()
    {
        // a bay facing north (yaw 90 degrees): its lines run 4.8 m north, 2.5 m apart
        var lines = CarParks.Lines([10, 10, Math.PI / 2]);
        Assert.Equal(2, lines.Length);
        foreach (var (a, b) in lines) { Assert.Equal(7.6, a.N, 6); Assert.Equal(12.4, b.N, 6); Assert.Equal(a.E, b.E, 6); }
        Assert.Equal(2.5, Math.Abs(lines[0].A.E - lines[1].A.E), 6);
    }

    [Fact] public void UnderBuilding_ByCentreOrCorner()
    {
        double[][] shed = [[0, 0], [10, 0], [10, 10], [0, 10]];
        Assert.True(CarParks.UnderBuilding([5, 5, 0], [shed]));
        Assert.True(CarParks.UnderBuilding([11.5, 5, 0], [shed]));   // 4.8 m deep along e: a corner at e 9.1
        Assert.False(CarParks.UnderBuilding([13, 5, 0], [shed]));
    }
}
