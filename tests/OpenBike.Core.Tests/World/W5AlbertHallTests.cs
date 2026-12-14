using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 albert-hall: the route's local families (AlbertHallLocal, LocalDistricts chiswick-king-street and kensington) reach real
/// buildings in the built london_p1 world (skipped without it).</summary>
public class W5AlbertHallTests
{
    static readonly string[] Ours = ["chiswick-king-street", "kensington"];

    static readonly Lazy<LondonFacadeData> Facades = new(() =>
        LondonFacadeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "facades.json"))));

    // The buildings of the two boxes, by the 500 m chunk that stores them, with the walls the game fits there (every graph edge, the
    // chunk's roads, facades.json and the frontages.json kit).
    static readonly Lazy<Dictionary<string, (Building B, LondonFrontages Site)>> Buildings = new(() =>
    {
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToArray();
        var kit = FrontageKit.Parse(File.ReadAllText(Path.Combine(London.Dir, "..", "..", "assets", "manifest", "frontages.json"))).Families;
        var found = new Dictionary<string, (Building, LondonFrontages)>();
        foreach (var d in LocalDistricts.All.Where(d => Ours.Contains(d.Name)))
            for (var i = (int)(d.E0 / 500); i <= (int)(d.E1 / 500); i++)
                for (var j = (int)(d.N0 / 500); j <= (int)(d.N1 / 500); j++)
                {
                    var path = Path.Combine(London.Dir, "chunks", $"{i}_{j}", "world.json");
                    if (!File.Exists(path)) continue;
                    var chunk = WorldData.Parse(File.ReadAllText(path));
                    var site = new LondonFrontages(edges, chunk.Roads, Facades.Value, kit);
                    foreach (var b in chunk.Buildings.Where(b => b.Footprint.Length >= 3)) found.TryAdd(b.Id, (b, site));
                }
        return found;
    });

    static (Building B, LondonWall[] Walls) Walled(string id)
    {
        var (b, site) = Buildings.Value[id];
        return (b, site.Walls(b).ToArray());
    }

    [Theory]
    [InlineData("osm-205748426", "chiswick-king-street", LondonBay.ChiswickParade, 0)]   // a two-storey Chiswick High Road shop, 80 m²
    [InlineData("osm-1004225146", "chiswick-king-street", LondonBay.ChiswickParade, 0)]  // King Street's two-storey shop row
    [InlineData("osm-205143224", "chiswick-king-street", LondonBay.ChiswickParade, 1)]   // a three-storey Chiswick High Road parade
    [InlineData("osm-205145200", "chiswick-king-street", LondonBay.ChiswickParade, 2)]   // ... in a stock-brick cell
    [InlineData("osm-944163558", "chiswick-king-street", LondonBay.ChiswickParade, 3)]   // King Street's four-storey terrace
    [InlineData("osm-182979944", "kensington", LondonBay.KensingtonTerrace, 0)]          // Kensington High Street's four-storey shops
    [InlineData("osm-145812787", "kensington", LondonBay.KensingtonTerrace, 3)]          // Hammersmith Road's arched terrace
    [InlineData("osm-13410831", "kensington", LondonBay.RedMansion, 3)]                  // Argyll Mansions, Hammersmith Road
    [InlineData("osm-803830470", "kensington", LondonBay.RedMansion, 0)]                 // Kensington High Street east's red brick
    public void A_route_building_wears_its_districts_front(string id, string district, LondonBay bay, int elevation)
    {
        if (!London.Available) return;
        var (b, walls) = Walled(id);
        Assert.Equal(district, LocalDistricts.At(b.Footprint[0][0], b.Footprint[0][1])?.Name);
        Assert.Contains(walls, w => w.Bay == bay && w.Elevation == elevation);
    }

    [Theory]
    [InlineData("osm-205902766")]   // a one-storey Chiswick High Road bookshop, 3.2 m
    [InlineData("osm-803830468")]   // a 4.2 m Kensington High Street shop
    public void A_low_building_gets_no_wall(string id)
    {
        if (!London.Available) return;
        var (b, walls) = Walled(id);
        Assert.True(b.HeightM < 4.7);
        Assert.NotNull(LocalDistricts.At(b.Footprint[0][0], b.Footprint[0][1]));
        Assert.Empty(walls);   // LowByStyleOnly: no family fits, and no squashed mews or primary wall from the shared rules
    }

    [Theory]
    [InlineData("osm-144735227")]   // St Mary's West Kensington (a church)
    [InlineData("osm-205748416")]   // Chiswick Police Station
    [InlineData("osm-32339533")]    // the Polish centre on King Street
    [InlineData("osm-205748412")]   // Chiswick's old fire station
    [InlineData("osm-148066400")]   // a King Street shopping centre's store, 1 500 m²
    [InlineData("osm-151790043")]   // the arcade on Kensington High Street, 1 900 m²
    [InlineData("osm-205145219")]   // a Chiswick High Road supermarket, 1 085 m²
    [InlineData("osm-1585560921")]  // a King Street house (use=house, no shop): every parade elevation has a shopfront
    public void Churches_civic_buildings_big_stores_and_houses_keep_the_shared_rules(string id)
    {
        if (!London.Available) return;
        var (b, walls) = Walled(id);
        var d = LocalDistricts.At(b.Footprint[0][0], b.Footprint[0][1]);
        Assert.NotNull(d);
        Assert.DoesNotContain(walls, w => d.Families.Contains(w.Bay));
    }

    [Fact]
    public void A_kensington_terrace_wall_is_left_to_the_kit()
    {
        if (!London.Available) return;
        // Kensington High Street is a WestElevation neighbourhood street: the district's own families keep their kit fronts, while
        // the same walls under a shared family still take the procedural one (bar the share StreetFront leaves to the kit anyway).
        var (fronts, procedural) = (0, 0);
        foreach (var id in new[] { "osm-182979944", "osm-182979950", "osm-182979942", "osm-182979947", "osm-182827406", "osm-823536446" })
        {
            var (b, walls) = Walled(id);
            var tags = Facades.Value.Tags(b.Id);
            foreach (var wall in walls.Where(w => w.Bay == LondonBay.KensingtonTerrace && WestElevation.District(w.Street, w.East, w.North) is not null))
            {
                fronts++;
                Assert.Null(WestElevation.StreetFront(b, wall, tags, default, (float)b.HeightM));
                if (WestElevation.StreetFront(b, wall with { Bay = LondonBay.Townhouse }, tags, default, (float)b.HeightM) is not null)
                    procedural++;
            }
        }
        Assert.True(fronts >= 4 && procedural >= 3, $"{procedural} of {fronts}");
    }

    [Theory]
    // Id-level checks only: ReplacedBy and FaceM are keyed by id, so no Building is needed.
    [InlineData("osm-3159273", "acton-town-station")]
    [InlineData("osm-285295097", "chiswick-park-station")]
    [InlineData("osm-175629798", "old-pack-horse")]
    [InlineData("osm-205748416", "chiswick-police-station")]
    [InlineData("osm-205748412", "chiswick-fire-station")]
    [InlineData("osm-1228717961", "rivercourt-methodist")]
    [InlineData("osm-991442039", "olympia")]
    [InlineData("osm-110348060", "st-mary-abbots")]
    [InlineData("osm-34119034", "derry-and-toms")]
    [InlineData("osm-23734116", "royal-geographical-society")]
    [InlineData("osm-130376173", "hyde-park-hotel")]
    public void A_landmark_replaces_its_osm_building_only_with_its_glb(string id, string model)
    {
        var heroes = new HashSet<string> { model };
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));   // a missing GLB keeps the OSM building drawn
        Assert.True(NearbySite.Replaces("london_p1", id, heroes));                    // SceneryBuilder.Common skips it before frontages fit walls
        Assert.True(StreetFurniture.FaceM("london_p1", id, heroes, RegentsSet.Empty) > 0);
    }

    [Fact]
    public void The_rgs_boundary_wall_stands_in_for_the_osm_barrier_across_its_notch()
    {
        if (!London.Available) return;
        var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "1053_359", "world.json")));
        var b = chunk.Buildings.Single(b => b.Id == "osm-23734116");
        var clear = StreetFurniture.ClearOfBuildings(StreetFurniture.RailOutlines("london_p1", b.Id, b.Footprint,
            new HashSet<string> { "royal-geographical-society" }, RegentsSet.Empty));
        // the OSM barrier on Kensington Gore, 3.5 m proud of the notch's back, inside the model's brick boundary wall
        foreach (var (e, n) in new[] { (526759.92, 179650.11), (526756.44, 179649.59), (526752.95, 179649.06), (526749.48, 179648.45) })
            Assert.False(clear(e, n, 0), $"{e} {n}");
    }
}
