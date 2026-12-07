using System.Text.Json;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class HeritageSiteTests
{
    const string Json = """
    {
     "dir": "res://assets/models/landmarks/",
     "assets": [
      {"name": "admiralty-arch", "kit_only": true, "mall": true, "site": {"e": 529967.8, "n": 180310.29}},
      {"name": "marble-arch", "kit_only": true, "site": {"e": 527852, "n": 180968}},
      {"name": "unsited", "kit_only": true}
     ]
    }
    """;

    [Fact]
    public void Parse_TheSitedModelsInOrder_WithTheMallFlag()
    {
        var (dir, sites) = HeritageSite.Parse(Json);
        Assert.Equal("res://assets/models/landmarks/", dir);
        Assert.Equal([new HeritageSite("admiralty-arch", 529967.8, 180310.29, true), new HeritageSite("marble-arch", 527852, 180968, false)], sites);
    }

    [Fact]
    public void Parse_ASiteWithoutEOrN_ThrowsNamingTheModel()
    {
        var e = Assert.Throws<JsonException>(() => HeritageSite.Parse("""{"dir": "res://a/", "assets": [{"name": "marble-arch", "site": {"e": 1}}]}"""));
        Assert.Contains("marble-arch", e.Message);
    }

    [Fact]
    public void ShippedManifest_IsHeritageDressingsTwentyFiveSites_AdmiraltyArchAloneOnTheMall()
    {
        var root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "OpenBike.sln"))) root = Path.GetDirectoryName(root)!;
        var (dir, sites) = HeritageSite.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/heritage.json")));
        Assert.Equal("res://assets/models/landmarks/", dir);
        Assert.Equal(25, sites.Length);
        Assert.Equal(sites.Length, sites.Select(s => s.Name).Distinct().Count());
        Assert.Equal(["admiralty-arch"], sites.Where(s => s.Mall).Select(s => s.Name));
        // spot checks against the sites the C# table carried (0.15): the arches the riders pass through and the square
        Assert.Contains(new HeritageSite("wellington-arch", 528445.05, 179799.05, false), sites);
        Assert.Contains(new HeritageSite("nelson-column", 530018.74, 180419.57, false), sites);
        Assert.Contains(new HeritageSite("trafalgar-square", 529989, 180525, false), sites);
        Assert.All(sites, s => Assert.True(s.E is > 525000 and < 532000 && s.N is > 178000 and < 184000, s.Name));   // central London BNG
    }
}
