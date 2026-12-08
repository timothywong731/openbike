using System.Numerics;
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
    public void ReplacedBy_NamesTheModelStandingInTheBuildingsStead()
    {
        var set = RegentsSet.Parse(Json, _ => true);
        Assert.Equal("chester-terrace", set.ReplacedBy("london_p1", "osm-211683014"));
        Assert.Equal("hanover-gate-lodge", set.ReplacedBy("regents_park", "osm-684995188"));
        Assert.Null(set.ReplacedBy("london_p1", "osm-5983916"));
        Assert.Null(set.ReplacedBy("hyde_park", "osm-26709927"));
    }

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

    const string Crescent = """
    {"dir": "res://assets/models/landmarks/", "assets": [
      {"name": "park-crescent-west", "replaces": ["osm-80888194"], "site": {"e": 528632.3, "n": 182056.9}},
      {"name": "park-crescent-east", "replaces": ["osm-107176545"], "site": {"e": 528786.1, "n": 182104.5}}]}
    """;
    const double Oe = 528000, On = 183200;

    static Vector2 At(double e, double n) { var v = WorldFrame.ToLocal(e, n, 0, Oe, On); return new(v.X, v.Z); }

    [Fact]
    public void WalkersKeepOffParkCrescentsColonnades()
    {
        var roads = new FootpathNet.Roads(RegentsSet.Parse(Crescent, _ => true).WalkClearings(), Oe, On);
        foreach (var (e, n, what) in new[] {   // on the column line, 2.15 m out from each quadrant's front (regents_survey.json)
            (528666.84, 182058.72, "west, a fifth along"), (528628.84, 182071.28, "west, half way"), (528597.31, 182096.10, "west, four fifths"),
            (528788.55, 182146.32, "east, a fifth along"), (528771.70, 182103.50, "east, half way"), (528738.14, 182071.63, "east, four fifths"),
            (528764.24, 182051.96, "east, the Portland Place return") })
            Assert.False(roads.Clear(At(e, n)), what);
        foreach (var (e, n, what) in new[] {   // 5.5 m out: the pavement past the colonnade
            (528667.00, 182062.07, "west"), (528630.41, 182074.24, "west"), (528769.00, 182105.49, "east"), (528736.57, 182074.59, "east") })
            Assert.True(roads.Clear(At(e, n)), what);
    }

    [Fact]
    public void ColonnadeClearingsOnlyForTheQuadrantsPlaced()
    {
        Assert.Empty(RegentsSet.Empty.WalkClearings());
        Assert.Empty(RegentsSet.Parse(Json, _ => true).WalkClearings());
        var west = RegentsSet.Parse(Crescent, path => path.EndsWith("west.glb"));
        var roads = new FootpathNet.Roads(west.WalkClearings(), Oe, On);
        Assert.False(roads.Clear(At(528628.84, 182071.28)));
        Assert.True(roads.Clear(At(528771.70, 182103.50)));
    }

    [LondonData]
    public void ParkCrescentsFootpaths_KeepOffItsColonnades()
    {
        // As NetworkLife cuts each streamed chunk: every network road, then the colonnades. No walker (a pair's side step off the path)
        // comes onto a colonnade's floor, and the crescent's pavements keep their walkers.
        var set = RegentsSet.Parse(Crescent, _ => true);
        var cuts = WalkerClearance.Cuts(RoadGraph.Load(London.Data.Value.World).Edges.Values, true).Concat(set.WalkClearings());
        var paths = new[] { "1057_364" }.SelectMany(c =>
            LifeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", c, "footpaths.json")), null, null).Footpaths).ToArray();
        var lines = set.WalkClearings().Select(c => c.Points).ToArray();
        var near = 0.0;
        foreach (var (points, closed) in FootpathNet.Cut(paths, new FootpathNet.Roads(cuts, Oe, On), Oe, On))
            for (var i = 0; i < points.Length - (closed ? 0 : 1); i++)
                for (var t = 0.0; t < 1; t += .25) {
                    var p = Vector2.Lerp(points[i], points[(i + 1) % points.Length], (float)t);
                    var gap = lines.Min(l => Gap(l, Oe + p.X, On - p.Y)) - RegentsSet.ColonnadeM / 2 - Pedestrians.PairSideM;
                    Assert.True(gap > 0, $"a footpath at ({Oe + p.X:0.0}, {On - p.Y:0.0}) is {-gap:0.00} m into a colonnade");
                    if (gap < 10) near += Vector2.Distance(points[i], points[(i + 1) % points.Length]) / 4;
                }
        Assert.True(near > 100, $"only {near:0} m of footpath left beside the crescent");
    }

    static double Gap(double[][] line, double e, double n) => Enumerable.Range(0, line.Length - 1).Min(i => {
        double ax = line[i][0], ay = line[i][1], dx = line[i + 1][0] - ax, dy = line[i + 1][1] - ay;
        var t = Math.Clamp(((e - ax) * dx + (n - ay) * dy) / (dx * dx + dy * dy), 0, 1);
        return Math.Sqrt(Math.Pow(e - ax - t * dx, 2) + Math.Pow(n - ay - t * dy, 2));
    });

    [Fact]
    public void ASiteWithoutCoordinatesIsAnError() =>
        Assert.Throws<System.Text.Json.JsonException>(() => RegentsSet.Parse("""
            {"dir": "res://x/", "assets": [{"name": "a", "site": {"e": 1}}]}
            """, _ => true));
}
