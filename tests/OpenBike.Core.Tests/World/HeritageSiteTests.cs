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
      {"name": "county-hall", "kit_only": true, "lod1": true, "site": {"e": 530660, "n": 179795}},
      {"name": "unsited", "kit_only": true}
     ]
    }
    """;

    [Fact]
    public void Parse_TheSitedModelsInOrder_WithTheMallAndLod1Flags()
    {
        var (dir, sites) = HeritageSite.Parse(Json);
        Assert.Equal("res://assets/models/landmarks/", dir);
        Assert.Equal([new HeritageSite("admiralty-arch", 529967.8, 180310.29, true), new HeritageSite("marble-arch", 527852, 180968, false),
            new HeritageSite("county-hall", 530660, 179795, Lod1: true)], sites);
    }

    [Fact]
    public void Parse_ASiteWithoutEOrN_ThrowsNamingTheModel()
    {
        var e = Assert.Throws<JsonException>(() => HeritageSite.Parse("""{"dir": "res://a/", "assets": [{"name": "marble-arch", "site": {"e": 1}}]}"""));
        Assert.Contains("marble-arch", e.Message);
    }

    [Fact]
    public void ShippedManifest_IsHeritageDressingsThirtyTwoSites_AdmiraltyArchAloneOnTheMall()
    {
        var root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "OpenBike.sln"))) root = Path.GetDirectoryName(root)!;
        var (dir, sites) = HeritageSite.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/heritage.json")));
        Assert.Equal("res://assets/models/landmarks/", dir);
        Assert.Equal(32, sites.Length);
        Assert.Contains(new HeritageSite("all-souls", 528933.5, 181535.2), sites);
        Assert.Contains(new HeritageSite("shaftesbury-fountain", 529557.5, 180645.5), sites);
        Assert.Equal(sites.Length, sites.Select(s => s.Name).Distinct().Count());
        Assert.Equal(["admiralty-arch"], sites.Where(s => s.Mall).Select(s => s.Name));
        // spot checks against the sites the C# table carried (0.15): the arches the riders pass through and the square
        Assert.Contains(new HeritageSite("wellington-arch", 528445.05, 179799.05, false), sites);
        Assert.Contains(new HeritageSite("nelson-column", 530018.74, 180419.57, false), sites);
        Assert.Contains(new HeritageSite("trafalgar-square", 529989, 180525, false), sites);
        // Westminster (the nine routes), each with a far LOD
        Assert.Equal(["palace-of-westminster", "westminster-bridge", "london-eye", "county-hall", "westminster-abbey"],
            sites.Where(s => s.Lod1).Select(s => s.Name));
        Assert.All(sites, s => Assert.True(s.E is > 525000 and < 532000 && s.N is > 178000 and < 184000, s.Name));   // central London BNG
    }

    static HeritageSite Shipped(string name)
    {
        var root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "OpenBike.sln"))) root = Path.GetDirectoryName(root)!;
        return Assert.Single(HeritageSite.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/heritage.json"))).Sites, s => s.Name == name);
    }

    [Fact]
    public void ShippedManifest_CarriesTheMosquesSite_TheLegacyWorldAndTheKitsKeepOutReadByName() =>
        Shipped("london-central-mosque");   // HeritageDressing.Site: SceneryBuilder.Mosque and UrbanDressing.InMonument have no copy of it

    [LondonData]
    public void TheMosquesSite_StandsOnItsOsmPlot()
    {
        // mosque.py's SITE: the GLB's origin in the courtyard between the hall and the north wing, inside the OSM outline's box
        var site = Shipped("london-central-mosque");
        var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "1054_365", "world.json")));
        var fp = Assert.Single(chunk.Buildings, b => b.Id == "osm-5983916").Footprint;
        Assert.InRange(site.E, fp.Min(p => p[0]), fp.Max(p => p[0]));
        Assert.InRange(site.N, fp.Min(p => p[1]), fp.Max(p => p[1]));
    }
}
