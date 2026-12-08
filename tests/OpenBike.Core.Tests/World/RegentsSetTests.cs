using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class RegentsSetTests
{
    const string Json = """
    {
     "dir": "res://assets/models/landmarks/",
     "park": {"e0": 527250, "n0": 182000, "e1": 528950, "n1": 183700},
     "assets": [
      {"name": "chester-terrace", "kit_only": true, "batch": "east", "replaces": ["osm-26709927", "osm-211683014"],
       "site": {"e": 528754.4, "n": 182758.1, "h": 0, "bearing": 180}},
      {"name": "hanover-gate-lodge", "kit_only": true, "batch": "west", "replaces": ["osm-684995188"],
       "site": {"e": 527357.7, "n": 182646.0, "h": 0, "bearing": 180}},
      {"name": "regents-gate-pier", "kit_only": true}
     ]
    }
    """;

    [Fact]
    public void ParsesTheSitedAssetsWithTheirBatchesAndReplacedBuildings()
    {
        var set = RegentsSet.Parse(Json, _ => true);
        Assert.Equal("res://assets/models/landmarks/", set.Dir);
        Assert.Equal(["chester-terrace", "hanover-gate-lodge"], set.Sites.Select(s => s.Name));
        var chester = set.Sites[0];
        Assert.Equal(("east", 528754.4, 182758.1), (chester.Batch, chester.E, chester.N));
        Assert.Equal(["osm-26709927", "osm-211683014"], chester.Replaces);
    }

    [Theory]
    [InlineData("london_p1", "osm-26709927", true)]
    [InlineData("regents_park", "osm-211683014", true)]   // the legacy world has the same OSM buildings
    [InlineData("regents_park", "osm-684995188", true)]
    [InlineData("london_p1", "osm-5983916", false)]        // the mosque is HeritageDressing's
    [InlineData("hyde_park", "osm-26709927", false)]
    public void ReplacesItsBuildingsInBothRegentsWorlds(string area, string id, bool replaced) =>
        Assert.Equal(replaced, RegentsSet.Parse(Json, _ => true).Replaces(area, id));

    [Fact]
    public void AModelThatIsNotThereReplacesNothing()
    {
        var set = RegentsSet.Parse(Json, path => !path.EndsWith("chester-terrace.glb"));
        Assert.False(set.Replaces("london_p1", "osm-26709927"));
        Assert.True(set.Replaces("london_p1", "osm-684995188"));
        Assert.Equal(["hanover-gate-lodge"], set.Sites.Select(s => s.Name));
    }

    [Fact]
    public void EmptyReplacesNothing()
    {
        Assert.False(RegentsSet.Empty.Replaces("london_p1", "osm-26709927"));
        Assert.Empty(RegentsSet.Empty.Sites);
    }

    [Theory]
    [InlineData(527468.18, 182683.52, true)]    // Hanover Gate
    [InlineData(528588.72, 183319.78, true)]    // Gloucester Gate
    [InlineData(528245.94, 182175.28, true)]    // York Gate
    [InlineData(527000.0, 180200.0, false)]     // Hyde Park's gates keep the generic pier
    [InlineData(529500.0, 182500.0, false)]
    public void ThePark(double e, double n, bool inside) => Assert.Equal(inside, RegentsSet.Parse(Json, _ => true).InPark(e, n));

    [Fact]
    public void TheParkComesFromTheManifest()
    {
        var set = RegentsSet.Parse("""
            {"dir": "res://x/", "park": {"e0": 0, "n0": 0, "e1": 10, "n1": 10}, "assets": []}
            """, _ => true);
        Assert.True(set.InPark(5, 5));
        Assert.False(set.InPark(527468.18, 182683.52));
    }

    [Fact]
    public void WithoutBoundsNoGateIsInThePark()
    {
        Assert.False(RegentsSet.Parse("""{"dir": "res://x/", "assets": []}""", _ => true).InPark(527468.18, 182683.52));
        Assert.False(RegentsSet.Empty.InPark(527468.18, 182683.52));
    }

    [Fact]
    public void ASiteWithoutCoordinatesIsAnError() =>
        Assert.Throws<System.Text.Json.JsonException>(() => RegentsSet.Parse("""
            {"dir": "res://x/", "assets": [{"name": "a", "site": {"e": 1}}]}
            """, _ => true));
}
