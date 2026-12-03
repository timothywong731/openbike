using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class LifeDataTests
{
    const string Footpaths = """{"paths":[{"id":"osm-1","kind":"osm","closed":false,"points":[[1,2,3],[3,2,3]]},{"id":"pavement-left","kind":"pavement","closed":true,"points":[[0,0,1],[2,0,1],[2,2,1]]}]}""";
    const string Lanes = """{"oncoming":{"offset_m":-2.5,"points":[[5,6,7],[5,4,7]]},"bays":[{"side":"left","source":"osm","points":[[0,0,0],[2,0,0]]}],"ambient_roads":[{"name":"Park Road","points":[[9,9,1],[11,9,1]]}]}""";
    const string Poi = """{"start":{"e":528238.4,"n":182184.65,"z":29.178,"heading_rad":-1.870399},"lakes":[{"e":1,"n":2,"z":3,"area_m2":2277}],"tree_clusters":[{"e":4,"n":5,"z":6,"count":12}]}""";

    [Fact] public void Parse_PresentFiles()
    {
        var d = LifeData.Parse(Footpaths, Lanes, Poi);
        Assert.Equal(2, d.Footpaths.Length);
        Assert.True(d.Footpaths[1].Closed);
        Assert.Equal(new[] { 0.0, 0.0, 1.0 }, d.Footpaths[1].Points[0]);
        Assert.Equal(-2.5, d.Lanes.Oncoming!.OffsetM);
        Assert.Equal("left", Assert.Single(d.Lanes.Bays).Side);
        Assert.Equal("Park Road", Assert.Single(d.Lanes.AmbientRoads).Name);
        Assert.Equal(-1.870399, d.Pois.Start!.HeadingRad, 6);
        Assert.Equal(2277, Assert.Single(d.Pois.Lakes).AreaM2);
        Assert.Equal(12, Assert.Single(d.Pois.TreeClusters).Count);
    }

    [Fact] public void Parse_AbsentFiles_AreEmpty()
    {
        var d = LifeData.Parse(null, null, null);
        Assert.Empty(d.Footpaths);
        Assert.Null(d.Lanes.Oncoming); Assert.Empty(d.Lanes.Bays); Assert.Empty(d.Lanes.AmbientRoads);
        Assert.Null(d.Pois.Start); Assert.Empty(d.Pois.Lakes); Assert.Empty(d.Pois.TreeClusters);
    }

    [Fact] public void Parse_OneFileMissing_OthersStillLoad()
    {
        var d = LifeData.Parse(null, Lanes, "");
        Assert.Empty(d.Footpaths);
        Assert.NotNull(d.Lanes.Oncoming);
        Assert.Null(d.Pois.Start);
    }

    [Fact] public void Parse_PartialAndDamagedFiles_AreTolerated()
    {
        var d = LifeData.Parse("{not json", """{"oncoming":null}""", """{"start":null}""");
        Assert.Empty(d.Footpaths);
        Assert.Null(d.Lanes.Oncoming); Assert.Empty(d.Lanes.Bays);
        Assert.Empty(d.Pois.Lakes);
    }

    [Fact] public void Parse_EntriesMissingPoints_AreSkipped()
    {
        var d = LifeData.Parse("""{"paths":[{"id":"a","kind":"osm","closed":false},null,{"id":"b","kind":"osm","closed":false,"points":[[0,0,0],[2,0,0]]}]}""",
            """{"oncoming":{"offset_m":-2.5},"bays":[{"side":"left","source":"osm"},null],"ambient_roads":[{"name":"x"}]}""", null);
        Assert.Equal("b", Assert.Single(d.Footpaths).Id);
        Assert.Null(d.Lanes.Oncoming); Assert.Empty(d.Lanes.Bays); Assert.Empty(d.Lanes.AmbientRoads);
        Assert.All(d.Footpaths, f => Assert.NotNull(f.Points));
    }
}
