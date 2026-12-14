using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 palace-limehouse: the East End's local frontage families along route palace-limehouse (CableStreet.Style,
/// LocalDistricts "cable-street").</summary>
public class W5PalaceLimehouseTests
{
    static readonly string[] Ours = ["cable-street"];
    static readonly LondonBay[] Families = [LondonBay.CableTerrace, LondonBay.StepneyWalkup, LondonBay.StepneyDeck];

    [Fact]
    public void Cable_street_box_overlaps_no_other_district()
    {
        foreach (var d in LocalDistricts.All.Where(d => Ours.Contains(d.Name)))
            foreach (var o in LocalDistricts.All.Where(o => o != d))
                Assert.True(d.E1 <= o.E0 || o.E1 <= d.E0 || d.N1 <= o.N0 || o.N1 <= d.N0, $"{d.Name} overlaps {o.Name}");
    }

    // The real buildings of the box, by the 500 m chunk that stores them, with the walls the game fits there (FrontageDressing: every
    // graph edge, the chunk's roads, facades.json and the frontages.json kit).
    static readonly Lazy<IReadOnlyList<FrontageFamily>> Kit = new(() => FrontageKit.Parse(File.ReadAllText(
        Path.Combine(Path.GetFullPath(Path.Combine(London.Dir, "..", "..", "..")), "game", "assets", "manifest", "frontages.json"))).Families);

    static readonly Lazy<Dictionary<string, (Building Building, LondonFrontages Site)>> Buildings = new(() =>
    {
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToArray();
        var facades = LondonFacadeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "facades.json")));
        var kit = Kit.Value;
        var found = new Dictionary<string, (Building, LondonFrontages)>();
        foreach (var d in LocalDistricts.All.Where(d => Ours.Contains(d.Name)))
            for (var i = (int)(d.E0 / 500); i <= (int)(d.E1 / 500); i++)
                for (var j = (int)(d.N0 / 500); j <= (int)(d.N1 / 500); j++)
                {
                    var path = Path.Combine(London.Dir, "chunks", $"{i}_{j}", "world.json");
                    if (!File.Exists(path)) continue;
                    var chunk = WorldData.Parse(File.ReadAllText(path));
                    var site = new LondonFrontages(edges, chunk.Roads, facades, kit);
                    foreach (var b in chunk.Buildings) found.TryAdd(b.Id, (b, site));
                }
        return found;
    });

    [LondonTheory]
    // 192-230 Cable Street's Georgian houses (Grade II), three storeys over a basement.
    [InlineData("osm-261826013", LondonBay.CableTerrace, 0, 0)]
    [InlineData("osm-261757264", LondonBay.CableTerrace, 0, 0)]
    // The Cable Street Inn, the terrace's corner pub.
    [InlineData("osm-261757271", LondonBay.CableTerrace, 2, 2)]
    // The shops at Dock Street: a three-storey shop and a four-storey one.
    [InlineData("osm-257192113", LondonBay.CableTerrace, 1, 1)]
    [InlineData("osm-257192108", LondonBay.CableTerrace, 3, 3)]
    // The 1930s walk-ups: Gosling House (five storeys, stock brick), Richard Neale House (cream), Fisher and Chamberlain Houses (four).
    [InlineData("osm-192355115", LondonBay.StepneyWalkup, 2, 2)]
    [InlineData("osm-192355128", LondonBay.StepneyWalkup, 3, 3)]
    [InlineData("osm-192357240", LondonBay.StepneyWalkup, 1, 1)]
    [InlineData("osm-192355114", LondonBay.StepneyWalkup, 1, 1)]
    // A three-storey pitched block on Cable Street (9.6 m): the three-storey walk-up, not the four-storey one squashed.
    [InlineData("osm-208091548", LondonBay.StepneyWalkup, 0, 0)]
    // The post-war slabs: Barnardo Gardens (three storeys), the four-storey block by Johnson Street, Edward Mann Close (five).
    [InlineData("osm-391408026", LondonBay.StepneyDeck, 0, 0)]
    [InlineData("osm-391409028", LondonBay.StepneyDeck, 1, 2)]
    [InlineData("osm-390650207", LondonBay.StepneyDeck, 3, 3)]
    public void A_street_wall_takes_its_district_family_at_its_height(string id, LondonBay bay, int lowest, int highest)
    {
        var (b, site) = Buildings.Value[id];
        var walls = site.Walls(b).Where(w => w.Bay == bay).ToArray();
        Assert.NotEmpty(walls);
        Assert.All(walls, w => Assert.InRange(w.Elevation ?? -1, lowest, highest));
    }

    [LondonTheory]
    [InlineData("osm-41981763")]    // St George's Town Hall: its own model
    [InlineData("osm-192355129")]   // Shadwell Station
    [InlineData("osm-264532955")]   // Wilton's Music Hall
    [InlineData("osm-257192112")]   // the Jack the Ripper Museum
    [InlineData("osm-258516638")]   // a modern block of the 2000s (LiDAR eaves 24 m)
    [InlineData("osm-192433913")]   // a two-storey house: no three-storey front squashed onto it
    [InlineData("osm-100623134")]   // St Paul's, Dock Street ("St. Pauls London Docks")
    [InlineData("osm-23095729")]    // the former St George's Swimming Pools
    [InlineData("osm-970926522")]
    [InlineData("osm-778627033")]   // The Artful Dodger (14.4 m): no pub elevation fits, and it is no shop
    [InlineData("osm-258521425")]   // a 14.4 m house on Cannon Street Road: no house elevation fits
    public void Landmarks_institutions_and_modern_blocks_keep_the_shared_rules(string id)
    {
        var (b, site) = Buildings.Value[id];
        Assert.DoesNotContain(site.Walls(b), w => Families.Contains(w.Bay));
    }

    [LondonData]
    public void Every_district_wall_scales_its_elevation_within_a_quarter()
    {
        // FrontageDressing fits the elevation's top to the building's height: no storey stretched or squashed past a quarter.
        var tops = Kit.Value.Where(f => Families.Contains(f.Bay)).ToDictionary(f => f.Bay, f => f.Files);
        var walls = 0;
        foreach (var (b, site) in Buildings.Value.Values)
            foreach (var w in site.Walls(b).Where(w => Families.Contains(w.Bay)))
            {
                var scale = (w.Height ?? b.HeightM) / tops[w.Bay][w.Elevation!.Value].Height;
                Assert.True(scale is >= .75 - 1e-6 and <= 1.25 + 1e-6, $"{b.Id} {w.Bay} {w.Elevation}: scale {scale:0.00}");
                walls++;
            }
        Assert.True(walls > 100, $"only {walls} district walls");
    }

    [Theory]
    [InlineData("osm-41981763", "Cable Street")]    // St George's Town Hall
    [InlineData("osm-192357239", "Cable Street")]   // the Church of St Mary, Cable Street
    [InlineData("osm-96563206", "Cable Street")]    // Cable Street Studios
    public void The_landmarks_get_no_district_family(string id, string street)
    {
        // A three-storey brick house on Cable Street would be a Georgian terrace front; the landmark ids are left to their models.
        double[][] ring = [[534700, 180890], [534710, 180890], [534710, 180900], [534700, 180900]];
        var tags = new FacadeTags(Street: street, Levels: 3, Use: "house");
        Assert.NotNull(CableStreet.Style(new Building("osm-0", "", ring, 0, 9.6, "brick"), tags, "cable-street", 534705, 180890, 10, 1));
        Assert.Null(CableStreet.Style(new Building(id, "", ring, 0, 9.6, "brick"), tags, "cable-street", 534705, 180890, 10, 1));
    }

    [Theory]
    [InlineData("osm-78294", "norman-shaw-north")]
    [InlineData("osm-297331784", "cleopatras-needle")]
    [InlineData("osm-107643576", "st-martin-within-ludgate")]
    [InlineData("osm-155419713", "st-mary-aldermary")]
    [InlineData("osm-141329939", "st-margaret-pattens")]
    [InlineData("osm-59213570", "all-hallows-by-the-tower")]
    [InlineData("osm-54949420", "tower-hill-memorial")]
    [InlineData("osm-166320158", "the-black-friar")]
    [InlineData("osm-159590822", "unilever-house")]
    [InlineData("osm-31116957", "institution-of-civil-engineers")]
    [InlineData("osm-41981763", "st-georges-town-hall")]
    [InlineData("osm-192357239", "st-mary-cable-street")]
    [InlineData("osm-96563206", "cable-street-studios")]
    public void A_landmark_replaces_its_osm_building_only_with_its_model(string id, string model)
    {
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));   // no GLB: the OSM building stays
        Assert.True(NearbySite.Replaces("london_p1", id, new HashSet<string> { model }));
        Assert.True(StreetFurniture.FaceM("london_p1", id, new HashSet<string> { model }, RegentsSet.Empty) > 0);
    }
}
