using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 richmond: the local frontage families of route richmond (Richmond.Style, LocalDistricts "richmond" and "kew").</summary>
public class W5RichmondTests
{
    static readonly string[] Ours = ["richmond", "kew"];

    [Fact]
    public void Richmond_boxes_overlap_no_other_district()
    {
        foreach (var d in LocalDistricts.All.Where(d => Ours.Contains(d.Name)))
            foreach (var o in LocalDistricts.All.Where(o => o != d))
                Assert.True(d.E1 <= o.E0 || o.E1 <= d.E0 || d.N1 <= o.N0 || o.N1 <= d.N0, $"{d.Name} overlaps {o.Name}");
    }

    // The real buildings of the two boxes, by the 500 m chunk that stores them, with the walls the game fits there (FrontageDressing:
    // every graph edge, the chunk's roads, facades.json and the frontages.json kit).
    static readonly Lazy<Dictionary<string, (Building Building, LondonFrontages Site)>> Buildings = new(() =>
    {
        var root = Path.GetFullPath(Path.Combine(London.Dir, "..", "..", ".."));
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToArray();
        var facades = LondonFacadeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "facades.json")));
        var kit = FrontageKit.Parse(File.ReadAllText(Path.Combine(root, "game", "assets", "manifest", "frontages.json"))).Families;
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
    // George Street's shops: Boots (four storeys: the oriel and mansard), Reiss and Jigsaw (three: the stock or gabled front).
    [InlineData("osm-432267499", LondonBay.RichmondParade, 3, 3)]
    [InlineData("osm-432267497", LondonBay.RichmondParade, 1, 2)]
    [InlineData("osm-431995389", LondonBay.RichmondParade, 1, 2)]
    // Richmond Hill's Georgian houses of four, three and two storeys.
    [InlineData("osm-477667815", LondonBay.RichmondGeorgian, 3, 3)]
    [InlineData("osm-477667817", LondonBay.RichmondGeorgian, 1, 2)]
    [InlineData("osm-477667813", LondonBay.RichmondGeorgian, 0, 0)]
    // Kew Road's villas of three and two storeys.
    [InlineData("osm-586656965", LondonBay.KewRoadVilla, 2, 3)]
    [InlineData("osm-587759635", LondonBay.KewRoadVilla, 0, 1)]
    [InlineData("osm-587870052", LondonBay.KewRoadVilla, 0, 1)]
    public void A_street_wall_takes_its_district_family_at_its_height(string id, LondonBay bay, int lowest, int highest)
    {
        var (b, site) = Buildings.Value[id];
        var walls = site.Walls(b).Where(w => w.Bay == bay).ToArray();
        Assert.NotEmpty(walls);
        Assert.All(walls, w => Assert.InRange(w.Elevation ?? -1, lowest, highest));
    }

    [LondonTheory]
    [InlineData("osm-55458978")]    // Museum No. 1, in Kew Gardens across Kew Road
    [InlineData("osm-158513353")]   // the church on Kew Road
    [InlineData("osm-477667819")]   // The Roebuck, a pub: the shared pub front
    [InlineData("osm-648419141")]   // St Elizabeth of Portugal, a church with no tags
    [InlineData("osm-648419140")]   // The Vineyard Life Church
    [InlineData("osm-91030899")]    // Richmond Old Town Hall, tagged shop=food
    [InlineData("osm-432769892")]   // Orange Tree Theatre
    [InlineData("osm-432809894")]   // Odeon Richmond Studio
    public void Institutions_gardens_and_pubs_keep_the_shared_rules(string id)
    {
        var (b, site) = Buildings.Value[id];
        Assert.DoesNotContain(site.Walls(b), w => w.Bay is LondonBay.RichmondParade or LondonBay.RichmondGeorgian or LondonBay.KewRoadVilla);
    }

    [Theory]
    [InlineData("osm-24864723", "star-and-garter")]
    [InlineData("osm-222578405", "old-vicarage-school")]
    [InlineData("osm-91030820", "odeon-richmond")]
    [InlineData("osm-165333328", "richmond-station")]
    [InlineData("osm-432769894", "orange-tree")]
    [InlineData("osm-296365927", "st-john-the-divine")]
    [InlineData("osm-118583562", "kew-campanile")]
    [InlineData("osm-1086799782", "kew-bridge-station")]
    public void A_landmark_replaces_its_osm_building_only_with_its_model(string id, string model)
    {
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));   // no GLB: the OSM building stays
        Assert.True(NearbySite.Replaces("london_p1", id, new HashSet<string> { model }));
        Assert.True(StreetFurniture.FaceM("london_p1", id, new HashSet<string> { model }, RegentsSet.Empty) > 0);
    }
}
