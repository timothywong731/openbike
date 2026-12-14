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
    [InlineData("osm-205145219", "chiswick-king-street", LondonBay.ChiswickParade, 0)]   // a two-storey Chiswick High Road shop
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
    public void Churches_civic_buildings_and_big_stores_keep_the_shared_rules(string id)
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
}
