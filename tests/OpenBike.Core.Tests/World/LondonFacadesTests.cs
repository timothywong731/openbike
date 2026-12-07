using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class LondonFacadesTests
{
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
        Assert.Equal(new FacadeTags("Baker Street", 4, "terrace", "brick", "red", "mansard", "II", "food", 3, 12.5, 15.2),
            data.Tags("osm-1"));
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
    [InlineData("Whitehall", LondonMasonry.Stone, .75)]
    [InlineData("Pall Mall", LondonMasonry.Stone, .5)]
    [InlineData("Baker Street", LondonMasonry.StockBrick, .35)]
    [InlineData("Oxford Street", LondonMasonry.Stone, .3)]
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
        var club = Enumerable.Range(0, 60).Select(i => LondonFacades.Bay(new FacadeTags("Pall Mall"), LondonMasonry.Stone, false, 22,
            LondonFrontages.AppearanceSeed($"osm-{i}"))).ToHashSet();
        Assert.Equal(new HashSet<LondonBay?> { LondonBay.ParkMansion, LondonBay.CarltonTerrace }, club);
        Assert.Equal(LondonBay.ParkMansion, LondonFacades.Bay(new FacadeTags("Park Lane"), LondonMasonry.Stone, false, 22, 0));
        Assert.Equal(LondonBay.StoneArch, LondonFacades.Bay(new FacadeTags("Pall Mall", Shop: "fashion"), LondonMasonry.Stone, true, 22, 0));
        Assert.Contains(Enumerable.Range(0, 60).Select(i => LondonFacades.Bay(new FacadeTags("Whitehall"), LondonMasonry.Stone, false, 22,
            LondonFrontages.AppearanceSeed($"osm-{i}"))), b => b == LondonBay.CarltonTerrace);
        Assert.Null(LondonFacades.Bay(new FacadeTags("Baker Street"), LondonMasonry.ModernStone, false, 9, 0));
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
        Assert.Contains(wall.Bay, new[] { LondonBay.ParkMansion, LondonBay.CarltonTerrace });
        // ...and the sourced overrides (Selfridges, the Admiralty's red brick) keep theirs.
        var oxford = new LondonFrontages([Edge("oxford-street")], null,
            new LondonFacadeData(new() { ["osm-39814415"] = new FacadeTags("Oxford Street", Material: "brick", Colour: "red") }));
        Assert.Equal(LondonBay.DepartmentStore, Assert.Single(oxford.Walls(new Building("osm-39814415", "", Ring, 24, 22, "civic"))).Bay);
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
}

/// <summary>F2 on the built london_p1 world and its facades.json: every styled street gets frontages, in more than one family, and the
/// per-street density note (run with --logger "console;verbosity=detailed" to read it).</summary>
public class LondonFacadesDataTests(Xunit.Abstractions.ITestOutputHelper output)
{
    sealed class Tally
    {
        public int Buildings, Walls, Bays, Mansard, Shops;
        public readonly Dictionary<LondonBay, int> Families = [];
        public readonly HashSet<(int, int, LondonBay, int)> Batches = [];
    }

    static readonly HashSet<LondonBay> ShopFamilies = [LondonBay.BrickShop, LondonBay.StoneArch, LondonBay.DepartmentStore, LondonBay.BrickRetail,
        LondonBay.CurtainWall, LondonBay.OrielTerrace, LondonBay.BalconyRetail, LondonBay.StockGrocer, LondonBay.TerracottaRetail];

    static readonly string[] Brief = ["Baker Street", "Gloucester Place", "Marylebone Road", "Oxford Street", "Park Lane", "Portman Square",
        "Knightsbridge", "Piccadilly", "Whitehall", "Strand", "Pall Mall"];

    [LondonData]
    public void EveryStyledStreetHasVariedFrontages()
    {
        var path = Path.Combine(London.Dir, "facades.json");
        Assert.True(File.Exists(path), "facades.json not built (python -m worldbuild.facades london_p1 --out ...)");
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
}
