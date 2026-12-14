using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 barnes: the route's local families reach real buildings in the built london_p1 world (skipped without it).</summary>
public class W5BarnesTests
{
    static readonly Lazy<LondonFacadeData> Facades = new(() =>
        LondonFacadeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "facades.json"))));

    // The buildings in the local districts' boxes, with their chunk's frontage rules (and the shipped kit) to wall them.
    static readonly Lazy<Dictionary<string, (Building B, LondonFrontages Site)>> Buildings = new(() =>
    {
        var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")));
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToArray();
        var kit = FrontageKit.Parse(File.ReadAllText(Path.Combine(London.Dir, "..", "..", "assets", "manifest", "frontages.json"))).Families;
        var found = new Dictionary<string, (Building, LondonFrontages)>();
        foreach (var c in ix.Chunks.Where(c => LocalDistricts.All.Any(d => c.E0 < d.E1 && c.E1 > d.E0 && c.N0 < d.N1 && c.N1 > d.N0)))
        {
            var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", c.Id, "world.json")));
            var site = new LondonFrontages(edges, chunk.Roads, Facades.Value, kit);
            foreach (var b in chunk.Buildings.Where(b => b.Footprint.Length >= 3 && LocalDistricts.At(b.Footprint[0][0], b.Footprint[0][1]) is not null))
                found.TryAdd(b.Id, (b, site));
        }
        return found;
    });

    static (Building B, LondonWall[] Walls) Walled(string id)
    {
        var (b, site) = Buildings.Value[id];
        return (b, site.Walls(b).ToArray());
    }

    [Theory]
    [InlineData("osm-688121647", "castelnau", LondonBay.CastelnauVilla, 3)]          // a three-storey Castelnau villa: the bay villa
    [InlineData("osm-589649622", "barnes-village", LondonBay.BarnesVillage, 2)]      // a three-storey Church Road shop
    [InlineData("osm-148755899", "shepherds-bush-road", LondonBay.BushTerrace, 1)]   // a Shepherds Bush Road shop: the stucco shops
    public void A_route_building_wears_its_districts_front(string id, string district, LondonBay bay, int elevation)
    {
        if (!London.Available) return;
        var (b, walls) = Walled(id);
        Assert.Equal(district, LocalDistricts.At(b.Footprint[0][0], b.Footprint[0][1])?.Name);
        Assert.Contains(walls, w => w.Bay == bay && w.Elevation == elevation);
    }

    [Fact]
    public void A_districts_own_family_wins_over_the_neighbourhood_front()
    {
        if (!London.Available) return;
        var (b, walls) = Walled("osm-688121647");
        var tags = Facades.Value.Tags(b.Id);
        var wall = walls.First(w => w.Bay == LondonBay.CastelnauVilla && WestElevation.District(w.Street, w.East, w.North) is not null);
        Assert.Null(WestElevation.StreetFront(b, wall, tags, default, 6));
        // The same wall under a shared family still takes Barnes' procedural front: only the district's own families skip it.
        Assert.NotNull(WestElevation.StreetFront(b, wall with { Bay = LondonBay.Townhouse }, tags, default, 6));
    }

    [Fact]
    public void A_west_wall_keeps_its_neighbourhood_front()
    {
        if (!London.Available) return;
        // An Ealing Broadway parade (osm-96400092's wall 3): Parade is one of the west district's own families, so only the guard's
        // west exception leaves it its procedural front, as it was before W5.
        var (b, walls) = Walled("osm-96400092");
        var wall = walls.Single(w => w.Index == 3);
        Assert.Equal(LondonBay.Parade, wall.Bay);
        var front = WestElevation.StreetFront(b, wall, Facades.Value.Tags(b.Id), default, (float)b.HeightM);
        Assert.NotNull(front);
        Assert.Equal(618, front.Mesh.Indices.Length);
        Assert.Equal(1236, front.Mesh.Positions.Length);
    }

    [Fact]
    public void The_district_is_the_buildings_not_the_walls()
    {
        if (!London.Available) return;
        // A Shepherds Bush Road shop's wall moved past the box's east edge: the building's district (its first footprint point, as
        // LondonFrontages.Walls picks it) still keeps the neighbourhood front off its BushTerrace wall.
        var (b, walls) = Walled("osm-148755899");
        var wall = walls.First(w => w.Bay == LondonBay.BushTerrace) with { East = 523600 };
        Assert.Null(LocalDistricts.At(wall.East, wall.North));
        Assert.Null(WestElevation.StreetFront(b, wall, Facades.Value.Tags(b.Id), default, 6));
    }

    [Fact]
    public void A_semi_detached_pair_mirrors_about_its_party_wall()
    {
        if (!London.Available) return;
        // A Castelnau pair's 14.2 m front: elevation 0 (door left, stack right), then 1 (door right, stack left).
        var (b, walls) = Walled("osm-689323227");
        var wall = walls.Single(w => w.Index == 0);
        Assert.Equal((LondonBay.CastelnauVilla, 2), (wall.Bay, wall.Count));
        var kit = FrontageKit.Parse(File.ReadAllText(Path.Combine(London.Dir, "..", "..", "assets", "manifest", "frontages.json")))
            .Families.ToDictionary(f => f.Bay);
        Assert.Equal([0, 1], LondonFrontages.Looks(wall, LondonFrontages.AppearanceSeed(b.Id), Facades.Value.Tags(b.Id), kit, walls)
            .Select(l => l.Variant));
    }

    [Theory]
    // Id-level checks only: all these ids, osm-13132325-1 too, are keyed by id, so no Building is needed (and none is in the fixture).
    [InlineData("osm-462981981", "st-mary-barnes")]
    [InlineData("osm-13132325", "old-fire-station-hammersmith")]
    [InlineData("osm-13132325-1", "old-fire-station-hammersmith")]
    [InlineData("osm-976661502", "hammersmith-police-station")]
    [InlineData("osm-223327756", "the-grampians")]
    [InlineData("osm-14397528", "shepherds-bush-pavilion")]
    [InlineData("osm-972442641", "the-george-hammersmith")]
    [InlineData("osm-1002485821", "the-swan-hammersmith")]
    [InlineData("osm-574526415", "sun-inn-barnes")]
    public void A_landmark_replaces_its_osm_building_only_with_its_glb(string id, string model)
    {
        var heroes = new HashSet<string> { model };
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));   // a missing GLB keeps the OSM building drawn
        Assert.True(NearbySite.Replaces("london_p1", id, heroes));                    // SceneryBuilder.Common skips it before frontages fit walls
        Assert.True(StreetFurniture.FaceM("london_p1", id, heroes, RegentsSet.Empty) > 0);
    }
}
