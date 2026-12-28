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
      {"name": "tower-bridge", "kit_only": true, "site": {"e": 533670.31, "n": 180265.24}},
      {"name": "unsited", "kit_only": true}
     ]
    }
    """;

    [Fact]
    public void Parse_TheSitedModelsInOrder_WithTheMallFlag()
    {
        var (dir, sites) = HeritageSite.Parse(Json);
        Assert.Equal("res://assets/models/landmarks/", dir);
        Assert.Equal([new HeritageSite("admiralty-arch", 529967.8, 180310.29, true), new HeritageSite("marble-arch", 527852, 180968, false),
            new HeritageSite("tower-bridge", 533670.31, 180265.24)], sites);
    }

    [Fact]
    public void Parse_ASiteWithoutEOrN_ThrowsNamingTheModel()
    {
        var e = Assert.Throws<JsonException>(() => HeritageSite.Parse("""{"dir": "res://a/", "assets": [{"name": "marble-arch", "site": {"e": 1}}]}"""));
        Assert.Contains("marble-arch", e.Message);
    }

    [Fact]
    public void ShippedManifest_IsHeritageDressingsSites_AdmiraltyArchAloneOnTheMall()
    {
        var root = AppContext.BaseDirectory;
        while (!File.Exists(Path.Combine(root, "OpenBike.sln"))) root = Path.GetDirectoryName(root)!;
        var manifest = File.ReadAllText(Path.Combine(root, "game/assets/manifest/heritage.json"));
        var (dir, sites) = HeritageSite.Parse(manifest);
        Assert.Equal("res://assets/models/landmarks/", dir);
        using var plots = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/wharf_plots.json")));
        var wharf = plots.RootElement.EnumerateObject().Select(plot => {
            var name = plot.Value[0].GetString()!;
            Assert.Equal(name, NearbySite.ReplacedBy("london_p1", "osm-" + plot.Name));
            Assert.False(NearbySite.Replaces("london_p1", "osm-" + plot.Name, new HashSet<string>()));
            return name;
        }).ToArray();
        Assert.Equal(82, wharf.Length);
        using var districtFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/districts.json")));
        var districts = districtFile.RootElement.EnumerateObject().Select(plot => {
            foreach (var way in plot.Value.GetProperty("ways").EnumerateArray())
            {
                var id = "osm-" + way.GetInt64();
                Assert.Equal(plot.Name, NearbySite.ReplacedBy("london_p1", id));
                Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));
            }
            var location = plot.Value.GetProperty("site");
            Assert.Contains(new HeritageSite(plot.Name, location[0].GetDouble(), location[1].GetDouble()), sites);
            return plot.Name;
        }).ToArray();
        Assert.Equal(42, districts.Length);
        using var barnesFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/barnes_survey.json")));
        var barnes = barnesFile.RootElement.EnumerateObject().Count(m => sites.Any(s => s.Name == m.Name));   // W5 barnes
        Assert.Equal(8, barnes);
        using var ealingFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/ealing_survey.json")));
        var ealing = ealingFile.RootElement.EnumerateObject().Count(m => sites.Any(s => s.Name == m.Name));   // W5 ealing
        Assert.Equal(12, ealing);
        using var albertHallFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/albert_hall_survey.json")));
        var albertHall = albertHallFile.RootElement.EnumerateObject().Count(m => sites.Any(s => s.Name == m.Name));   // W5 albert-hall
        Assert.Equal(11, albertHall);
        using var chelseaFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/chelsea_bridge_palace_survey.json")));
        var chelsea = chelseaFile.RootElement.EnumerateObject().Count(m => sites.Any(s => s.Name == m.Name));   // W5 task-11 (R3)
        Assert.Equal(8, chelsea);
        using var actonWestFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/acton_west_survey.json")));
        var actonWest = actonWestFile.RootElement.EnumerateObject().Count(m => sites.Any(s => s.Name == m.Name));   // W5 acton-west
        Assert.Equal(5, actonWest);
        using var palaceFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/palace_limehouse_survey.json")));
        var palace = palaceFile.RootElement.EnumerateObject().Count(m => sites.Any(s => s.Name == m.Name));   // W5 palace-limehouse
        Assert.Equal(15, palace);
        using var tcrFile = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/palace_tottenham_court_road_survey.json")));
        var tcr = tcrFile.RootElement.EnumerateObject().Count(m => sites.Any(s => s.Name == m.Name));   // W5 palace-tottenham-court-road
        Assert.Equal(15, tcr);
        var lm162 = 5 + 5 + 7 + 6 + 6 + 6 + 6 + 4 + 3 + 2 + 5 + 5 + 5 + 5 + 5 + 7 + 5 + 5 + 3 + 5 + 6 + 7 + 6;   // 1.6.2 and 1.6.3 landmark groups
        const int lm164 = 26 + 10 + 12 + 7 + 3 + 9;   // buildings, central memorials, park monuments, City and gardens, ridden and river bridges
        // base (58: W4 added three wharf levels heroes, 1.5 the Old Admiralty, 1.6 the Piccadilly Circus screen) + richmond + albert-bridge + wharf + districts + barnes + ealing + albert-hall + chelsea-bridge-palace + acton-west + palace-limehouse + palace-tottenham-court-road
        using var street = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "tools/assets/street_landmarks.json")));
        var landmarks = street.RootElement.EnumerateObject().ToArray();
        Assert.True(landmarks.Length > 100);
        foreach (var plot in landmarks)
        {
            Assert.Equal(plot.Name, NearbySite.ReplacedBy("london_p1", plot.Value.GetProperty("way").GetString()!));
            var at = plot.Value.GetProperty("site");
            Assert.Contains(new HeritageSite(plot.Name, at[0].GetDouble(), at[1].GetDouble()), sites);
        }
        using var heritage = JsonDocument.Parse(manifest);
        var structures = heritage.RootElement.GetProperty("assets").EnumerateArray()
            .Where(a => a.TryGetProperty("site", out var site) && site.TryGetProperty("structureWay", out _)).ToArray();
        Assert.Equal(8, structures.Length);
        foreach (var item in structures)
            Assert.Equal(item.GetProperty("name").GetString(),
                NearbySite.ReplacedBy("london_p1", item.GetProperty("site").GetProperty("structureWay").GetString()!));
        Assert.Equal(landmarks.Length + 58 + 8 + 23 + wharf.Length + districts.Length + barnes + ealing + albertHall + chelsea + actonWest + palace + tcr + lm162 + lm164 + 10 + 18 + 35 + structures.Length, sites.Length);
        Assert.Equal(18, sites.Count(s => s.StairBearing.HasValue));
        Assert.Equal(4, sites.Count(s => s.Name.StartsWith("tube-oxford-", StringComparison.Ordinal)));
        Assert.Contains(new HeritageSite("holborn-viaduct", 531580.5, 181513.46), sites);
        Assert.Contains(new HeritageSite("all-souls", 528933.5, 181535.2), sites);
        Assert.Contains(new HeritageSite("shaftesbury-fountain", 529557.5, 180645.5), sites);
        Assert.Equal(sites.Length, sites.Select(s => s.Name).Distinct().Count());
        Assert.Equal(["admiralty-arch"], sites.Where(s => s.Mall).Select(s => s.Name));
        // spot checks against the sites the C# table carried (0.15): the arches the riders pass through and the square
        Assert.Contains(new HeritageSite("wellington-arch", 528445.05, 179799.05, false), sites);
        Assert.Contains(new HeritageSite("nelson-column", 530018.74, 180419.57, false), sites);
        Assert.Contains(new HeritageSite("trafalgar-square", 529989, 180525, false), sites);
        Assert.All(sites, s => Assert.True(s.E is > 516000 and < 538500 && s.N is > 170000 and < 184000, s.Name));   // London network BNG
        Assert.Contains(new HeritageSite("tower-bridge", 533670.31, 180265.24), sites);
        Assert.Contains(new HeritageSite("st-pauls-cathedral", 532054.4, 181142.44), sites);
        Assert.Contains(new HeritageSite("the-shard", 532907.75, 180121.57), sites);
        var folder = Path.Combine(root, "game/assets/models/landmarks");
        Assert.Empty(Directory.EnumerateFiles(folder, "*-lod1.glb*"));
        foreach (var site in sites)
            Assert.True(File.Exists(Path.Combine(folder, site.Name + ".glb")), site.Name);
        // Includes Regent's Park and Palace models placed outside the heritage manifest.
        foreach (var model in Directory.EnumerateFiles(folder, "*.glb"))
            Assert.Contains("meshes/generate_lods=false", File.ReadAllLines(model + ".import"));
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
