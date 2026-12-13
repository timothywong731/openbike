using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class LondonFacadesTests
{
    [Theory]
    [InlineData("Kew Green")]
    [InlineData("Church Road")]
    [InlineData("The Quadrant")]
    [InlineData("Kensington High Street")]
    [InlineData("Parliament Street")]
    [InlineData("New Oxford Street")]
    [InlineData("Cornhill")]
    public void DistrictParades_FitBeyondTheJunctionAndRespectMappedMaterials(string street)
    {
        Assert.True(LondonFacades.IsFittedStreet(street));
        Assert.True(LondonFacades.IsStyledStreet(street));
        Assert.Equal(LondonMasonry.RedBrick, LondonFacades.Masonry(new FacadeTags(street, Material: "brick", Colour: "red"), 15, 12));
    }

    static readonly double[][] Ring = [[-10, -8], [0, -8], [0, 4], [-10, 4]];

    static GraphEdge Edge(string id) => new(id, "", "a", "b", [
        new(8, -8, 24, 0, 0, 0, id, 0, 1), new(8, -2, 24, 0, 0, 0, id, 6, 1), new(8, 4, 24, 0, 0, 0, id, 12, 1)], 12, 9);

    [Fact]
    public void ParsesFacadesJsonAndNeverThrows()
    {
        var data = LondonFacadeData.Parse("""
            {"attribution":["x"],"buildings":{"osm-1":{"street":"Baker Street","levels":4,"use":"terrace","material":"brick",
            "colour":"red","grade":"II","nhle":"1066000","roof":"mansard","shop":"food","units":3,"eaves":12.5,"ridge":15.2},
            "osm-2":{"street":"Pall Mall"}},"streets":{"Baker Street":1}}
            """);
        Assert.Equal(2, data.Count);
        Assert.Equal(new FacadeTags("Baker Street", 4, "terrace", "brick", "red", "mansard", "II", "food", 3, 12.5, 15.2, "1066000"),
            data.Tags("osm-1"));
        Assert.True(data.Tags("osm-1")!.Listed);
        Assert.False(data.Tags("osm-2")!.Listed);
        Assert.Equal(new FacadeTags("Pall Mall"), data.Tags("osm-2"));
        Assert.Null(data.Tags("osm-3"));
        Assert.Equal(0, LondonFacadeData.Parse(null).Count);
        Assert.Equal(0, LondonFacadeData.Parse("{not json").Count);
        Assert.Equal(0, LondonFacadeData.Parse("""{"buildings":{"osm-1":{"levels":"four"}}}""").Count);
    }

    [Theory]
    [InlineData("brick", null, LondonMasonry.StockBrick)]
    [InlineData("brick", "stock", LondonMasonry.StockBrick)]
    [InlineData("brick", "red", LondonMasonry.RedBrick)]
    [InlineData("brick", "dark", LondonMasonry.Georgian)]
    [InlineData("stucco", null, LondonMasonry.Stucco)]
    [InlineData("stone", "white", LondonMasonry.Stone)]
    [InlineData("glass", null, LondonMasonry.Glass)]
    [InlineData("modern", null, LondonMasonry.ModernStone)]
    [InlineData("tudor", null, LondonMasonry.Tudor)]
    [InlineData(null, "red", LondonMasonry.RedBrick)]
    [InlineData(null, "stock", LondonMasonry.StockBrick)]
    public void OsmMaterialAndColourSetTheMasonry(string? material, string? colour, LondonMasonry expected)
    {
        foreach (var street in new[] { null, "Pall Mall", "Gloucester Place" })
            Assert.Equal(expected, LondonFacades.Masonry(new FacadeTags(street, Material: material, Colour: colour), 0, 16));
    }

    [Theory]
    [InlineData("Pall Mall", LondonMasonry.Stone)]
    [InlineData("Whitehall", LondonMasonry.Stone)]
    [InlineData("Marylebone Road", LondonMasonry.Stone)]
    [InlineData("Gloucester Place", LondonMasonry.Stucco)]
    public void AWhiteBuildingIsStoneOrStuccoAsItsStreetIs(string street, LondonMasonry expected) =>
        Assert.Equal(expected, LondonFacades.Masonry(new FacadeTags(street, Colour: "white"), 0, 16));

    [Theory]
    [InlineData("Gloucester Place", LondonMasonry.StockBrick, .7)]
    [InlineData("Whitehall", LondonMasonry.Stone, .6)]   // E8: 70 per cent, the brick of its north end the rest
    [InlineData("Cable Street", LondonMasonry.StockBrick, .55)]
    [InlineData("Bank Street", LondonMasonry.Glass, .75)]
    [InlineData("Kensington Gore", LondonMasonry.RedBrick, .65)]
    [InlineData("Parliament Street", LondonMasonry.Stone, .85)]
    [InlineData("Baker Street", LondonMasonry.StockBrick, .35)]
    [InlineData("Oxford Street", LondonMasonry.Stone, .3)]
    [InlineData("High Street", LondonMasonry.RedBrick, .4)]
    [InlineData("Holland Park Avenue", LondonMasonry.Stucco, .4)]
    [InlineData("Notting Hill Gate", LondonMasonry.Glass, .2)]
    public void UntaggedBuildingsFollowTheirStreetsMix(string street, LondonMasonry main, double share)
    {
        var picks = Enumerable.Range(0, 400).Select(i =>
            LondonFacades.Masonry(new FacadeTags(street), LondonFrontages.AppearanceSeed($"osm-{i}"), 16)).ToArray();
        Assert.All(picks, p => Assert.NotNull(p));
        Assert.True(picks.Count(p => p == main) >= share * picks.Length, $"{street}: {picks.Count(p => p == main)} of 400 {main}");
        Assert.True(picks.Distinct().Count() >= 2, $"{street} is not all one masonry");
        Assert.Null(LondonFacades.Masonry(new FacadeTags("Nowhere Lane"), 7, 16));
        Assert.Null(LondonFacades.Masonry(null, 7, 16));
    }

    [Fact]
    public void TallPostWarBlocksAreModern()
    {
        Assert.Contains(LondonFacades.Masonry(new FacadeTags("Baker Street", Use: "office"), 3, 34),
            new LondonMasonry?[] { LondonMasonry.ModernStone, LondonMasonry.Glass });
        Assert.Equal(LondonMasonry.StockBrick, LondonFacades.Masonry(new FacadeTags("Baker Street", Material: "brick"), 3, 34));
    }

    // Dover House (osm-1902531, Whitehall, Grade I, NHLE 1066101) and a Pall Mall block (osm-157534202, Grade II, NHLE 1242618) as
    // facades.json has them: neither is a post-war front, whatever Whitehall's modern share or the tall-block rule would roll.
    public static TheoryData<string, string, string, string, double, double, double> ListedBuildings => new()
    {
        { "osm-1902531", "Whitehall", "I", "1066101", 7.5, 17.0, 14.5 },
        { "osm-157534202", "Pall Mall", "II", "1242618", 22.6, 33.9, 32.6 },
    };

    [Theory]
    [MemberData(nameof(ListedBuildings))]
    public void AListedBuildingIsNeverGlassOrModern(string id, string street, string grade, string nhle, double eaves, double ridge,
        double height)
    {
        var tags = new FacadeTags(street, Roof: "mansard", Grade: grade, Eaves: eaves, Ridge: ridge, Nhle: nhle);
        var building = new Building(id, "", Ring, 24, height, "brick");
        var masonry = LondonArchitecture.For(building, -5, -2, tags).Masonry;
        Assert.DoesNotContain(masonry, new[] { LondonMasonry.Glass, LondonMasonry.ModernStone });
        Assert.Equal(masonry, LondonFacades.Masonry(tags, LondonFrontages.AppearanceSeed(id), height));
        var site = new LondonFrontages([], [new Road("osm-9", street, false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]])],
            new LondonFacadeData(new() { [id] = tags }));
        Assert.All(site.Walls(building), w => Assert.NotEqual(LondonBay.CurtainWall, w.Bay));
        // Every seed, the tallest blocks and a front OSM calls glass: still no curtain wall on a listed building.
        for (uint seed = 0; seed < 400; seed++)
        {
            Assert.DoesNotContain(LondonFacades.Masonry(tags, seed * 2654435761u, 34), new LondonMasonry?[] { LondonMasonry.Glass, LondonMasonry.ModernStone });
            Assert.NotEqual(LondonBay.CurtainWall, LondonFacades.Bay(tags, LondonMasonry.Glass, false, 34, seed));
        }
        Assert.Contains(Enumerable.Range(0, 400).Select(i => LondonFacades.Masonry(tags with { Grade = null, Nhle = null },
            LondonFrontages.AppearanceSeed($"osm-{i}"), 34)), m => m is LondonMasonry.Glass or LondonMasonry.ModernStone);
    }

    [Theory]
    [InlineData("glass")]
    [InlineData("modern")]
    public void AListedGlassOrConcreteBuildingKeepsAStoneShellUnderItsStoneFront(string material)
    {
        // M12: Bay fronts a listed building OSM calls glass or concrete in stone, so its shell is stone too (no glass shell under a
        // stone front). None in today's data; Dover House's tags stand in.
        var tags = new FacadeTags("Whitehall", Material: material, Grade: "I", Nhle: "1066101");
        Assert.Equal(LondonMasonry.Stone, LondonFacades.Masonry(tags, 0, 14.5));
        Assert.Equal(LondonMasonry.Stone, LondonFacades.Historic(tags));
        var building = new Building("osm-1902531", "", Ring, 24, 14.5, "modern");
        Assert.Equal(LondonMasonry.Stone, LondonArchitecture.For(building, -5, -2, tags).Masonry);
        Assert.NotEqual(LondonBay.CurtainWall, LondonFacades.Bay(tags, LondonMasonry.Stone, false, 14.5, 0));
        // Unlisted, OSM's word stands.
        var plain = tags with { Grade = null, Nhle = null };
        Assert.Equal(material == "glass" ? LondonMasonry.Glass : LondonMasonry.ModernStone, LondonFacades.Masonry(plain, 0, 14.5));
    }

    [Fact]
    public void CarltonHouseTerraceKeepsNashsMallElevation()
    {
        // Both blocks (Grade I, NHLE 1209780 and 1209794) as facades.json has them: a LiDAR "mansard" read off the podium for the
        // west block, nothing for the east one. Their Mall walls stay carlton-terrace (variant 0) with its balustrade, no roofline roll.
        var mall = new GraphEdge("the-mall", "", "a", "b", [new(-5, -40, 24, 0, 0, 0, "the-mall", 0, 1),
            new(20, -40, 24, 0, 0, 0, "the-mall", 25, 1)], 25, 12);
        var data = new LondonFacadeData(new()
        {
            ["osm-369241364"] = new FacadeTags("The Mall", Roof: "mansard", Grade: "I", Shop: "food", Units: 1, Eaves: 4.4, Ridge: 28.6,
                Nhle: "1209794"),
            ["osm-4266528"] = new FacadeTags("Carlton House Terrace", Grade: "I", Eaves: 30.1, Ridge: 34.2, Nhle: "1209780"),
        });
        foreach (var id in new[] { "osm-369241364", "osm-4266528" })
        {
            var b = new Building(id, "", Ring, 24, 27.2, "brick");
            var walls = new LondonFrontages([mall], null, data).Walls(b).ToArray();
            var front = Assert.Single(walls, w => w.OutNorth < -.9);
            Assert.Equal(LondonBay.CarltonTerrace, front.Bay);
            Assert.Null(front.Roof);
            Assert.All(walls, w => Assert.Null(w.Roof));
            Assert.All(Enumerable.Range(0, front.Count), i =>
                Assert.Equal(0, LondonFrontages.Appearance(LondonFrontages.AppearanceSeed(id), front, i, front.Roof).Variant));
        }
    }

    [Fact]
    public void EdwardianCornerBlocksOnTheStoreAndOfficeStreetsCarryLeadDomes()
    {
        var oxford = Enumerable.Range(0, 400).Count(i => LondonFacades.Domed(new FacadeTags("Oxford Street"), LondonFrontages.AppearanceSeed($"osm-{i}")));
        Assert.InRange(oxford, 80, 200);
        Assert.InRange(Enumerable.Range(0, 400).Count(i => LondonFacades.Domed(new FacadeTags("Whitehall"), LondonFrontages.AppearanceSeed($"osm-{i}"))), 60, 200);
        Assert.All(Enumerable.Range(0, 100), i => Assert.False(LondonFacades.Domed(new FacadeTags("Gloucester Place"), (uint)i * 7919)));
        Assert.All(Enumerable.Range(0, 100), i => Assert.False(LondonFacades.Domed(new FacadeTags("Pall Mall"), (uint)i * 7919)));
        Assert.True(LondonFacades.Domed(new FacadeTags("Gloucester Place", Roof: "dome"), 0), "OSM's roof:shape=dome");
        Assert.False(LondonFacades.Domed(null, 0));
        // A listed building keeps the roof its list entry describes: no rolled dome (Selfridges, 1357436), only OSM's.
        Assert.All(Enumerable.Range(0, 400), i => Assert.False(LondonFacades.Domed(
            new FacadeTags("Oxford Street", Grade: "II*", Nhle: "1357436"), LondonFrontages.AppearanceSeed($"osm-{i}"))));
        Assert.True(LondonFacades.Domed(new FacadeTags("Whitehall", Grade: "II", Roof: "dome"), 0));
    }

    static readonly Road[] Corner = [new("osm-9", "Oxford Street", false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]]),
        new("osm-10", "Oxford Street", false, false, 12, [[-40, -16, 24], [-5, -16, 24], [20, -16, 24]])];

    static LondonTurret[] Turrets(FacadeTags tags, double height = 22, string id = "osm-77", IEnumerable<Road>? roads = null)
    {
        var site = new LondonFrontages([], roads ?? Corner, new LondonFacadeData(new() { [id] = tags }));
        var b = new Building(id, "", Ring, 24, height, "brick");
        return [.. site.Turrets(b, [.. site.Walls(b)], 2.5)];
    }

    [Fact]
    public void ADomedCornerBlockGetsItsTurretBehindTheCorner()
    {
        // A stone store on two Oxford Street fronts (south and east): the turret stands on the corner's bisector, its 2.5 m drum
        // touching both fronts from behind, facing out.
        var store = new FacadeTags("Oxford Street", Material: "stone", Roof: "dome", Shop: "fashion");
        var t = Assert.Single(Turrets(store));
        Assert.Equal(-2.5, t.East, 3);
        Assert.Equal(-5.5, t.North, 3);
        Assert.Equal(Math.Sqrt(.5), t.OutEast, 3);
        Assert.Equal(-Math.Sqrt(.5), t.OutNorth, 3);
        // Every chunk agrees: the same turret whichever pieces of the streets a chunk holds.
        Assert.Equal(t, Assert.Single(Turrets(store, roads: [Corner[0] with { Points = [[8, -2, 24], [8, 40, 24]] }, Corner[1]])));
        // A corner into a side street, whose wall keeps the building's own extrusion, is a corner all the same.
        Assert.Equal(t, Assert.Single(Turrets(store, roads: [Corner[0], Corner[1] with { Name = "Duke Street" }])));
    }

    [Fact]
    public void NoTurretOffTheDomedStreetsOrOnTerracesLowBlocksAndSourcedFronts()
    {
        Assert.Empty(Turrets(new FacadeTags("Oxford Street", Material: "stone", Roof: "dome", Shop: "fashion"), height: 13));
        Assert.Empty(Turrets(new FacadeTags("Oxford Street", Material: "brick", Roof: "dome", Use: "residential")));   // a townhouse
        Assert.Empty(Turrets(new FacadeTags("Oxford Street", Material: "stone", Roof: "dome", Shop: "fashion"), id: "osm-39814415"));  // Selfridges
        var streets = Corner.Select(r => r with { Name = "Pall Mall" }).ToArray();
        Assert.All(Enumerable.Range(0, 30), i => Assert.Empty(Turrets(new FacadeTags("Pall Mall", Material: "stone", Shop: "fashion"),
            id: $"osm-{i}", roads: streets)));
        // One front only: no corner.
        Assert.Empty(Turrets(new FacadeTags("Oxford Street", Material: "stone", Roof: "dome", Shop: "fashion"), roads: [Corner[0]]));
    }

    [Fact]
    public void RoofFollowsOsmAndTheLidarElseTheStreet()
    {
        Assert.Equal(LondonRoof.Mansard, LondonFacades.Roof(new FacadeTags(Roof: "mansard"), LondonMasonry.StockBrick, 0));
        Assert.Equal(LondonRoof.Mansard, LondonFacades.Roof(new FacadeTags(Roof: "pitched"), LondonMasonry.Stone, 0));
        Assert.Equal(LondonRoof.Parapet, LondonFacades.Roof(new FacadeTags(Roof: "flat"), LondonMasonry.StockBrick, 0));
        Assert.Equal(LondonRoof.Parapet, LondonFacades.Roof(new FacadeTags(Roof: "mansard"), LondonMasonry.Glass, 0));
        var gloucester = Enumerable.Range(0, 200).Count(i => LondonFacades.Roof(new FacadeTags("Gloucester Place"),
            LondonMasonry.StockBrick, LondonFrontages.AppearanceSeed($"osm-{i}")) == LondonRoof.Mansard);
        Assert.InRange(gloucester, 90, 160);
    }

    [Fact]
    public void ShopfrontsWhereOsmHasShopsOrTheStreetIsAShoppingStreet()
    {
        Assert.True(LondonFacades.Shopfront(new FacadeTags("Gloucester Place", Shop: "food"), 0));
        Assert.False(LondonFacades.Shopfront(new FacadeTags("Oxford Street", Use: "residential"), 0));
        Assert.All(Enumerable.Range(0, 50), i => Assert.True(LondonFacades.Shopfront(new FacadeTags("Oxford Street"), (uint)i)));
        Assert.True(Enumerable.Range(0, 200).Count(i => LondonFacades.Shopfront(new FacadeTags("Gloucester Place"), (uint)i * 7919)) < 30);
        Assert.False(LondonFacades.Shopfront(null, 0));
    }

    [Theory]
    [InlineData(LondonMasonry.StockBrick, false, null, 14, LondonBay.Townhouse)]
    [InlineData(LondonMasonry.StockBrick, true, "grocer", 15, LondonBay.StockGrocer)]
    [InlineData(LondonMasonry.StockBrick, true, "florist", 15, LondonBay.StockGrocer)]
    [InlineData(LondonMasonry.StockBrick, true, "books", 15, LondonBay.OrielTerrace)]
    [InlineData(LondonMasonry.StockBrick, true, "food", 15, LondonBay.BrickShop)]
    [InlineData(LondonMasonry.RedBrick, false, null, 16, LondonBay.EdwardianBay)]
    [InlineData(LondonMasonry.RedBrick, false, null, 24, LondonBay.AdmiraltyOffice)]
    [InlineData(LondonMasonry.Stucco, false, null, 15, LondonBay.NashTerrace)]
    [InlineData(LondonMasonry.Stucco, true, "food", 15, LondonBay.StoneArch)]
    [InlineData(LondonMasonry.Stone, true, "fashion", 22, LondonBay.DepartmentStore)]
    [InlineData(LondonMasonry.Glass, true, null, 25, LondonBay.CurtainWall)]
    [InlineData(LondonMasonry.ModernStone, false, null, 30, LondonBay.CurtainWall)]
    [InlineData(LondonMasonry.Tudor, false, null, 12, LondonBay.TudorCourt)]
    public void BayFamilyFromMasonryShopAndHeight(LondonMasonry masonry, bool shop, string? trade, double height, LondonBay expected) =>
        Assert.Equal(expected, LondonFacades.Bay(new FacadeTags("Oxford Street", Shop: trade), masonry, shop, height, 0));

    [Fact]
    public void StoneWithoutShopsIsAMansionOrAClubhouse()
    {
        var club = Enumerable.Range(0, 60).Select(i => LondonFacades.Bay(new FacadeTags("Waterloo Place"), LondonMasonry.Stone, false, 22,
            LondonFrontages.AppearanceSeed($"osm-{i}"))).ToHashSet();
        Assert.Equal(new HashSet<LondonBay?> { LondonBay.ParkMansion, LondonBay.CarltonTerrace }, club);
        Assert.Equal(LondonBay.ParkMansion, LondonFacades.Bay(new FacadeTags("Park Lane"), LondonMasonry.Stone, false, 22, 0));
        Assert.Equal(LondonBay.StoneArch, LondonFacades.Bay(new FacadeTags("Pall Mall", Shop: "fashion"), LondonMasonry.Stone, true, 22, 0));
        Assert.Contains(Enumerable.Range(0, 60).Select(i => LondonFacades.Bay(new FacadeTags("Whitehall"), LondonMasonry.Stone, false, 22,
            LondonFrontages.AppearanceSeed($"osm-{i}"))), b => b == LondonBay.CarltonTerrace);
        Assert.Null(LondonFacades.Bay(new FacadeTags("Baker Street"), LondonMasonry.ModernStone, false, 9, 0));
    }

    [Fact]
    public void PallMallIsStoneClubhouseFronts()
    {
        // M12 (0.15 review, Pall Mall west): Clubland's pool is the stone Italianate palazzo, not Marylebone's yellow-brick houses or the
        // Park Lane mansion. Untagged buildings are Portland stone; whatever OSM's colour (three stock-brick blocks today), a front is a
        // clubhouse (CarltonTerrace) or, with a shop, a stone arcade; a parapet keeps the palazzo elevation, not Nash's Mall front.
        for (var i = 0; i < 400; i++)
        {
            var seed = LondonFrontages.AppearanceSeed($"osm-{i}");
            Assert.Equal(LondonMasonry.Stone, LondonFacades.Masonry(new FacadeTags("Pall Mall"), seed, 16));
            foreach (var masonry in new[] { LondonMasonry.Stone, LondonMasonry.Stucco, LondonMasonry.StockBrick, LondonMasonry.RedBrick, LondonMasonry.Georgian })
            {
                Assert.Equal(LondonBay.CarltonTerrace, LondonFacades.Bay(new FacadeTags("Pall Mall"), masonry, false, 9 + i % 25, seed));
                Assert.Equal(LondonBay.StoneArch, LondonFacades.Bay(new FacadeTags("Pall Mall", Shop: "food"), masonry, true, 9 + i % 25, seed));
            }
        }
        var tags = new FacadeTags("Pall Mall", Levels: 5, Colour: "stock", Roof: "flat");
        var site = new LondonFrontages([], [new Road("osm-9", "Pall Mall", false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]])],
            new LondonFacadeData(new() { ["osm-415467413"] = tags }));
        var wall = Assert.Single(site.Walls(new Building("osm-415467413", "", Ring, 24, 19, "brick")));
        Assert.Equal((LondonBay.CarltonTerrace, LondonRoof.Parapet, 1), (wall.Bay, wall.Roof!.Value, wall.Elevation!.Value));
        Assert.Equal(LondonMasonry.StockBrick, LondonFacades.Masonry(tags, 0, 19)); // its shell keeps OSM's brick
    }

    [Fact]
    public void ThePubFrontIsOnlyWhereOsmMapsAPub()
    {
        // M12 (0.15 review): the tiled public house (BrickShop 0) and the oxblood tavern (TerracottaRetail 3) front a building OSM maps
        // a pub in, and only that; anyone else gets the other elevation of the roofline (a cafe or a tea room).
        foreach (var trade in new string?[] { null, "food", "fashion", "shop" })
        {
            Assert.Equal(1, LondonFacades.Elevation(LondonBay.BrickShop, 0, trade));
            Assert.Equal(2, LondonFacades.Elevation(LondonBay.TerracottaRetail, 3, trade));
            foreach (var v in new[] { 1, 2, 3 }) Assert.Equal(v, LondonFacades.Elevation(LondonBay.BrickShop, v, trade));
            foreach (var v in new[] { 0, 1, 2 }) Assert.Equal(v, LondonFacades.Elevation(LondonBay.TerracottaRetail, v, trade));
        }
        // A mapped pub takes its roofline's pub front; other families and the other roofline keep theirs.
        Assert.Equal(new[] { 0, 0, 2, 3 }, Enumerable.Range(0, 4).Select(v => LondonFacades.Elevation(LondonBay.BrickShop, v, "pub")));
        Assert.Equal(new[] { 0, 1, 3, 3 }, Enumerable.Range(0, 4).Select(v => LondonFacades.Elevation(LondonBay.TerracottaRetail, v, "pub")));
        Assert.Equal(new[] { 0, 1, 2, 3 }, Enumerable.Range(0, 4).Select(v => LondonFacades.Elevation(LondonBay.StoneArch, v, null)));
    }

    [Fact]
    public void NamedStreetsGetFrontagesAndPrecedenceStays()
    {
        Assert.True(LondonFacades.IsStyledStreet("Pall Mall"));
        Assert.True(LondonFacades.IsStyledStreet("Gloucester Place"));
        Assert.False(LondonFacades.IsStyledStreet("Kinnerton Street"));
        Assert.False(LondonFacades.IsStyledStreet(null));
        // A Pall Mall building facing a Pall Mall side street gets its street's style...
        var site = new LondonFrontages([], [new Road("osm-9", "Pall Mall", false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]])],
            new LondonFacadeData(new() { ["osm-77"] = new FacadeTags("Pall Mall", Material: "stone") }));
        var wall = Assert.Single(site.Walls(new Building("osm-77", "", Ring, 24, 22, "brick")));
        Assert.Equal(LondonBay.CarltonTerrace, wall.Bay);
        // ...and the sourced overrides (Orchard House, the Admiralty's red brick; Selfridges: LondonFrontageTests) keep theirs.
        var oxford = new LondonFrontages([Edge("oxford-street")], null,
            new LondonFacadeData(new() { ["osm-350425951"] = new FacadeTags("Oxford Street", Material: "brick", Colour: "red") }));
        Assert.Equal(LondonBay.DepartmentStore, Assert.Single(oxford.Walls(new Building("osm-350425951", "", Ring, 24, 22, "civic"))).Bay);
    }

    [Fact]
    public void EveryChunkAgreesOnABuildingsStyle()
    {
        var data = new LondonFacadeData(new() { ["osm-5"] = new FacadeTags("Baker Street", Levels: 4, Shop: "food") });
        var b = new Building("osm-5", "", Ring, 24, 15, "brick");
        LondonWall One(IEnumerable<Road> side) => Assert.Single(new LondonFrontages([], side, data).Walls(b));
        var a = One([new Road("osm-1", "Baker Street", false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]])]);
        var c = One([new Road("osm-1-1", "Baker Street", false, false, 12, [[8, -2, 24], [8, 40, 24]]),
            new Road("osm-8", "York Street", false, false, 9, [[-50, 60, 24], [40, 60, 24]])]);
        Assert.Equal(a, c);
        Assert.NotNull(a.Roof);
        Assert.Null(Assert.Single(new LondonFrontages([Edge("baker-street")]).Walls(b)).Roof); // no facades.json: no roofline
        Assert.Equal(LondonArchitecture.For(b, -5, -2, data.Tags("osm-5")), LondonArchitecture.For(b, -5, -2, data.Tags("osm-5")));
    }

    [Fact]
    public void BeyondTheDistrictOnlyTheStreetsOwnBuildingsGetFrontages()
    {
        var data = new LondonFacadeData(new() { ["osm-77"] = new FacadeTags("Pall Mall", Material: "stone"),
            ["osm-78"] = new FacadeTags("Crown Passage", Material: "stone") });
        var site = new LondonFrontages([], [new Road("osm-9", "Pall Mall", false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]])], data);
        Assert.True(Assert.Single(site.Walls(new Building("osm-77", "", Ring, 24, 22, "brick"))).Backdrop);
        Assert.Empty(site.Walls(new Building("osm-78", "", Ring, 24, 22, "brick")));
        Assert.False(LondonFacades.IsFittedStreet("Montagu Square"));
        // "Pall Mall/St James's": the square and Waterloo Place close Pall Mall's views.
        Assert.True(LondonFacades.IsFittedStreet("St James's Square"));
        Assert.True(LondonFacades.IsFittedStreet("Waterloo Place"));
        Assert.True(LondonFacades.IsStyledStreet("Montagu Square"));
    }

    [Fact]
    public void ABackdropStreetUpASlopeStillFindsItsBuildings()
    {
        // Pall Mall runs up to 4.5 m above the Mall-side ground its south-side blocks are based on; FrontageDressing lifts a
        // front to its pavement by up to a quarter of the building's height (5 m at most).
        var data = new LondonFacadeData(new() { ["osm-77"] = new FacadeTags("Pall Mall", Material: "stone") });
        var site = new LondonFrontages([], [new Road("osm-9", "Pall Mall", false, false, 12, [[8, -40, 24.5], [8, -2, 24.5], [8, 40, 24.5]])], data);
        Assert.True(Assert.Single(site.Walls(new Building("osm-77", "", Ring, 20, 22, "brick"))).Backdrop);
        Assert.Empty(site.Walls(new Building("osm-77", "", Ring, 20, 9, "brick")));   // a low block could not be lifted that far
    }

    [Fact]
    public void TerracesInACellShareAnElevationAndBackdropsKeepTheFirst()
    {
        var a = new LondonWall(0, LondonBay.Townhouse, 527910, 181510, 1, 0, 20, 4);
        var b = a with { North = 181560 };
        for (uint seed = 0; seed < 50; seed++)
        {
            Assert.Equal(LondonFrontages.Appearance(seed, a, 0, LondonRoof.Mansard).Variant,
                LondonFrontages.Appearance(seed * 7919 + 3, b, 2, LondonRoof.Mansard).Variant);
            Assert.Equal(2, LondonFrontages.Appearance(seed, a with { Backdrop = true }, 1, LondonRoof.Mansard).Variant);
            Assert.Equal(0, LondonFrontages.Appearance(seed, a with { Bay = LondonBay.BrickShop, Backdrop = true }, 3, LondonRoof.Parapet).Variant);
        }
    }

    [Fact]
    public void GlassAndMewsKeepTheirOwnRoofs()
    {
        var data = new LondonFacadeData(new() { ["osm-6"] = new FacadeTags("Baker Street", Material: "glass", Roof: "mansard") });
        var wall = Assert.Single(new LondonFrontages([Edge("baker-street")], null, data).Walls(new Building("osm-6", "", Ring, 24, 25, "modern")));
        Assert.Equal(LondonBay.CurtainWall, wall.Bay);
        Assert.Null(wall.Roof);
        Assert.False(LondonFacades.HasRoofline(LondonBay.Mews));
        Assert.True(LondonFacades.HasRoofline(LondonBay.Townhouse));
    }

    [Fact]
    public void AppearanceKeepsToTheBuildingsRoofClass()
    {
        var wall = new LondonWall(0, LondonBay.BrickShop, 0, 0, 1, 0, 54, 12);
        for (uint seed = 0; seed < 300; seed += 7)
        {
            var mansard = Enumerable.Range(0, 12).Select(i => LondonFrontages.Appearance(seed, wall, i, LondonRoof.Mansard).Variant).ToHashSet();
            var parapet = Enumerable.Range(0, 12).Select(i => LondonFrontages.Appearance(seed, wall, i, LondonRoof.Parapet).Variant).ToHashSet();
            Assert.Subset(new HashSet<int> { 2, 3 }, mansard);
            Assert.Subset(new HashSet<int> { 0, 1 }, parapet);
            Assert.Equal(2, mansard.Count);
        }
    }

    [Theory]
    [InlineData("pub", 0, 0)]
    [InlineData("fashion", 56, 32)]
    [InlineData("books", 0, 40)]
    [InlineData("florist", 8, 48)]
    [InlineData("grocer", 16, 56)]
    [InlineData("shop", 40, 40)]
    [InlineData(null, 24, 24)]
    public void AShopsSignReadsItsOsmTrade(string? trade, int elevation, int block)
    {
        for (uint seed = 0; seed < 20; ++seed)
            Assert.Equal(block, LondonFacades.SignBlock(trade, elevation, seed));
    }

    [Fact]
    public void FoodShopsAreCafesDiningRoomsAndTeaRooms()
    {
        var blocks = Enumerable.Range(0, 60).Select(i => LondonFacades.SignBlock("food", 0, (uint)i * 2654435761u)).ToHashSet();
        Assert.Equal([8, 16, 24], blocks.Order());
    }

    [Fact]
    public void ADepartmentStoresFasciasReadItsOwnNamesWhateverItsRestaurants()
    {
        // Selfridges (osm-39814415) maps shop=food from its in-store restaurants: its fronts still read the store's own block.
        for (uint seed = 0; seed < 20; ++seed)
        {
            Assert.Equal(40, LondonFacades.SignBlock("food", 40, seed, LondonBay.DepartmentStore));
            Assert.Equal(40, LondonFacades.SignBlock("fashion", 40, seed, LondonBay.DepartmentStore));
            Assert.Equal(32, LondonFacades.SignBlock("fashion", 40, seed, LondonBay.BrickShop));
        }
    }
}

/// <summary>F2 on the built london_p1 world and its facades.json: every styled street gets frontages, in more than one family, and the
/// per-street density note (run with --logger "console;verbosity=detailed" to read it).</summary>
public class LondonFacadesDataTests(Xunit.Abstractions.ITestOutputHelper output)
{
    [LondonFacadesData]
    public void DistrictElevationsReachStreetFacingWallsAcrossLondon()
    {
        var facades = LondonFacadeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "facades.json")));
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToArray();
        var streets = new Dictionary<WestElevation.Neighbourhood, HashSet<string>>();
        var heroes = HeritageSite.Parse(File.ReadAllText(Path.Combine(
            London.Dir, "..", "..", "assets", "manifest", "heritage.json"))).Sites.Select(s => s.Name).ToHashSet();
        foreach (var dir in Directory.GetDirectories(Path.Combine(London.Dir, "chunks")))
        {
            var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(dir, "world.json")));
            var site = new LondonFrontages(edges, chunk.Roads, facades);
            foreach (var b in chunk.Buildings)
            {
                if (NearbySite.Replaces("london_p1", b.Id, heroes) || WestLondon.Sites.ContainsKey(b.Id)) continue;
                foreach (var w in site.Walls(b))
                {
                    if (WestElevation.District(w.Street, w.East, w.North) is not { } area ||
                        WestElevation.StreetFront(b, w, facades.Tags(b.Id), default, (float)b.HeightM) is not { } front) continue;
                    if (!streets.TryGetValue(area, out var ids)) streets[area] = ids = [];
                    if (ids.Add(b.Id) && ids.Count == 1)
                    {
                        var mesh = front.Mesh;
                        Assert.True(mesh.Indices.Length > 90);
                        Assert.True(mesh.Positions.All(float.IsFinite) && mesh.Normals.All(float.IsFinite));
                    }
                }
            }
        }
        foreach (var area in Enum.GetValues<WestElevation.Neighbourhood>())
            output.WriteLine($"{area} buildings: {streets.GetValueOrDefault(area)?.Count ?? 0}");
        Assert.All(Enum.GetValues<WestElevation.Neighbourhood>(), area => Assert.Contains(area, streets.Keys));
    }

    sealed class Tally
    {
        public int Buildings, Walls, Bays, Mansard, Shops;
        public readonly Dictionary<LondonBay, int> Families = [];
        public readonly HashSet<(int, int, LondonBay, int)> Batches = [];
    }

    static readonly HashSet<LondonBay> ShopFamilies = [LondonBay.BrickShop, LondonBay.StoneArch, LondonBay.DepartmentStore, LondonBay.BrickRetail,
        LondonBay.CurtainWall, LondonBay.OrielTerrace, LondonBay.BalconyRetail, LondonBay.StockGrocer, LondonBay.TerracottaRetail];

    static readonly string[] Brief = ["Baker Street", "Gloucester Place", "Marylebone Road", "Oxford Street", "Park Lane", "Portman Square",
        "Knightsbridge", "Piccadilly", "Whitehall", "Strand", "Pall Mall",
        "The Broadway", "The Mall (Ealing)", "Uxbridge Road", "High Street", "Holland Park Avenue", "Notting Hill Gate"];

    [LondonFacadesData]
    public void EveryStyledStreetHasVariedFrontages()
    {
        var path = Path.Combine(London.Dir, "facades.json");
        var facades = LondonFacadeData.Parse(File.ReadAllText(path));
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToArray();
        var stats = new Dictionary<string, Tally>();
        var seen = new HashSet<string>();
        foreach (var dir in Directory.GetDirectories(Path.Combine(London.Dir, "chunks")))
        {
            var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(dir, "world.json")));
            var site = new LondonFrontages(edges, chunk.Roads, facades);
            foreach (var b in chunk.Buildings)
            {
                if (facades.Tags(b.Id)?.Street is not { } street || !LondonFacades.IsStyledStreet(street) || !seen.Add(b.Id)) continue;
                var s = stats.TryGetValue(street, out var x) ? x : stats[street] = new();
                s.Buildings++;
                foreach (var w in site.Walls(b))
                {
                    s.Walls++;
                    s.Bays += w.Count;
                    s.Families[w.Bay] = s.Families.GetValueOrDefault(w.Bay) + w.Count;
                    if (w.Roof == LondonRoof.Mansard) s.Mansard += w.Count;
                    if (ShopFamilies.Contains(w.Bay)) s.Shops += w.Count;
                    var seed = LondonFrontages.AppearanceSeed(b.Id);
                    for (var i = 0; i < w.Count; i++) // the game batches per 500 m tile, family and elevation (FrontageDressing)
                        s.Batches.Add(((int)Math.Floor(w.East / 500), (int)Math.Floor(w.North / 500), w.Bay,
                            LondonFrontages.Appearance(seed, w, i, w.Roof).Variant));
                }
            }
        }
        foreach (var (street, s) in stats.OrderByDescending(kv => kv.Value.Bays))
            output.WriteLine($"{street}: {s.Buildings} buildings, {s.Walls} fitted walls, {s.Bays} bays ({s.Shops} shopfronts, " +
                $"{s.Mansard} under a mansard), {s.Families.Count} families in {s.Batches.Count} batches; " +
                string.Join(", ", s.Families.OrderByDescending(f => f.Value).Select(f => $"{f.Key} {f.Value}")));
        foreach (var street in Brief)
        {
            Assert.True(stats.TryGetValue(street, out var s) && s.Bays > 0, $"{street}: no fitted frontage");
            Assert.True(s.Families.Count >= 2 || s.Bays < 6, $"{street}: one bay family only");
        }
    }

    [LondonFacadesData]
    public void AWallABackdropWinsOffItsOwnStreetFallsBackToItsNearerRoad()
    {
        // The Park Lane corner blocks on South Street and Aldford Street are not on a fitted street: their Park Lane fronts keep
        // the 0.14 ParkMansion bays though a backdrop street is nearer.
        var facades = LondonFacadeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "facades.json")));
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToArray();
        var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "1056_360", "world.json")));
        var site = new LondonFrontages(edges, chunk.Roads, facades);
        foreach (var id in new[] { "osm-135706345", "osm-8589514" })
            Assert.Contains(site.Walls(chunk.Buildings.Single(b => b.Id == id)),
                w => w.Bay == LondonBay.ParkMansion && !w.Backdrop && w.OutEast < -.5); // facing west, to Park Lane
    }
}

/// <summary>A test on the built london_p1 world and its facades.json (worldbuild.facades, F2); skipped, with the path, without them.</summary>
public sealed class LondonFacadesDataAttribute : FactAttribute
{
    public LondonFacadesDataAttribute()
    {
        if (!London.Available || !File.Exists(Path.Combine(London.Dir, "facades.json")))
            Skip = $"london_p1 world data or its facades.json not found at {London.Dir} (gitignored; python -m worldbuild.facades london_p1 --out ...)";
    }
}
