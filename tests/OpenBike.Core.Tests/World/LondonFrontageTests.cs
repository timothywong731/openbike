using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class LondonFrontageTests
{
    [Theory]
    [InlineData("osm-1322140", LondonBay.BrickRetail)]
    [InlineData("osm-1065790883", LondonBay.BalconyRetail)]
    [InlineData("osm-112660656", LondonBay.CurtainWall)]
    [InlineData("osm-268111722", LondonBay.StoneArch)]
    [InlineData("osm-350425942", LondonBay.BrickRetail)]
    [InlineData("osm-26996750", LondonBay.CurtainWall)]
    [InlineData("osm-3115658", LondonBay.StoneArch)]
    public void NamedFrontsOverrideTheStreetDefault(string id, LondonBay bay)
    {
        var b = new Building(id, "", [[-10,-8],[0,-8],[0,4],[-10,4]], 24, 15, "brick");
        Assert.Equal(bay, Assert.Single(Site().Walls(b)).Bay);
    }

    static LondonFrontages Site(string road = "baker-street") =>
        new([new GraphEdge(road, "Baker Street", "a", "b", [
            new(8, -8, 24, 0, 0, 0, road, 0, 1), new(8, -2, 24, 0, 0, 0, road, 6, 1), new(8, 4, 24, 0, 0, 0, road, 12, 1)
        ], 12, 9)]);

    [Fact]
    public void ThresholdTracksEachBaysUphillEdgeAndLimitsTheLiftOnSteepBanks()
    {
        var building = new Building("terrace", "", [], 24, 10, "brick");
        static double Hill(double e, double n) => e > 0 ? 25 + n * .1 : 24;
        double Foot(double north) => LondonFrontages.Threshold(building, Hill, 0, north, 1, 0, 4);
        Assert.Equal(25.225, Foot(0), 5);
        Assert.Equal(25.625, Foot(4), 5);
        Assert.Equal(29, Foot(50), 5); // keep the building below its surveyed roof
        Assert.Equal(25.45, LondonFrontages.Threshold(building, Hill, 0, 0, 1, 0, 32), 5);
        var wall = new LondonWall(0, LondonBay.Townhouse, 0, 0, 1, 0, 12, 3);
        Assert.True(LondonFrontages.CanFitDoors(building, wall, Hill, 25, out var stepped));
        Assert.True(stepped);
        Assert.True(LondonFrontages.CanFitDoors(building, wall, Hill, 25.4, out stepped));
        Assert.False(stepped);
        Assert.False(LondonFrontages.CanFitDoors(building, wall, (_, n) => n > 3 ? 35 : 25, 25, out _));
        // The bay centres are clear, but a retaining wall crosses the end doorway.
        Assert.False(LondonFrontages.CanFitDoors(building, wall, (_, n) => n > 5 ? 26.2 : 25, 25, out _));
        Assert.Equal(25, LondonFrontages.Threshold(building with { HeightM = 4 }, (_, _) => 30, 0, 0, 1, 0, 5));
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void ReplacesOnlyTheWallFacingTheRoadRegardlessOfFootprintWinding(bool reverse)
    {
        double[][] ring = [[-10, -8], [0, -8], [0, 4], [-10, 4]];
        if (reverse) Array.Reverse(ring);
        var building = new Building("osm-148011237", "", ring, 24, 15, "brick");
        var wall = Assert.Single(Site().Walls(building));
        Assert.Equal(0, wall.East);
        Assert.Equal(-2, wall.North);
        Assert.Equal(1, wall.OutEast);
        Assert.Equal(0, wall.OutNorth);
        Assert.Equal(LondonBay.BrickShop, wall.Bay);
        Assert.Equal(3, wall.Count);
        Assert.Equal(12, wall.Width);
    }

    [Theory]
    [InlineData("outer-circle-1", "nash_stucco", LondonBay.NashTerrace)]
    [InlineData("park-lane", "civic", LondonBay.ParkMansion)]
    public void ParkFrontagesUseResidentialBays(string road, string style, LondonBay bay)
    {
        double[][] ring = [[-10, -8], [0, -8], [0, 4], [-10, 4]];
        var building = new Building("osm-example", "", ring, 24, 16, style);
        Assert.Equal(bay, Assert.Single(Site(road).Walls(building)).Bay);
        if (road == "outer-circle-1")
            Assert.DoesNotContain(Site(road).Walls(building with { Style = "brick" }), wall => wall.Bay == LondonBay.NashTerrace);
    }

    [Fact]
    public void SampledOxfordRetailUsesDeepRibbonWindows()
    {
        double[][] ring = [[-10, -8], [0, -8], [0, 4], [-10, 4]];
        var building = new Building("osm-350425938", "", ring, 24, 21, "brick");
        Assert.Equal(LondonBay.TerracottaRetail, Assert.Single(Site("oxford-street").Walls(building)).Bay);
    }

    [Fact]
    public void LargeRetailKeepsTheSameSignAndStyleAcrossTheFirstThreeWindows()
    {
        var wall = new LondonWall(1, LondonBay.TerracottaRetail, 0, 0, 1, 0, 42, 7);
        var seed = LondonFrontages.AppearanceSeed("osm-350425938");
        var first = LondonFrontages.Appearance(seed, wall, 0);
        var third = LondonFrontages.Appearance(seed, wall, 2);
        Assert.Equal((first.Variant, first.Paint, first.Sign), (third.Variant, third.Paint, third.Sign));
        Assert.NotEqual(first.Display, third.Display);
        Assert.InRange(first.Paint, 0u, 11u);
        Assert.InRange(first.Sign, 0u, 31u);

        var terrace = wall with { Bay = LondonBay.NashTerrace };
        Assert.All(Enumerable.Range(0, 7), i => Assert.Equal(
            LondonFrontages.Appearance(seed, terrace, 0).Variant, LondonFrontages.Appearance(seed, terrace, i).Variant));
    }

    [Fact]
    public void ShopUnitsUseAllFourElevationsAndKeepTheSameSignEachTime()
    {
        var wall = new LondonWall(1, LondonBay.BrickShop, 0, 0, 1, 0, 54, 12);
        var seed = LondonFrontages.AppearanceSeed("osm-148011237");
        var first = Enumerable.Range(0, wall.Count).Select(i => LondonFrontages.Appearance(seed, wall, i)).ToArray();
        Assert.Equal(4, first.Select(a => a.Variant).Distinct().Count());
        Assert.Equal(first, Enumerable.Range(0, wall.Count).Select(i => LondonFrontages.Appearance(seed, wall, i)));
    }

    [Theory]
    [InlineData(LondonBay.TerracottaRetail, "food")]
    [InlineData(LondonBay.DepartmentStore, null)]
    [InlineData(LondonBay.BalconyRetail, null)]
    [InlineData(LondonBay.CurtainWall, "fashion")]
    [InlineData(LondonBay.BrickShop, "fashion")]
    [InlineData(LondonBay.BrickShop, null)]
    public void AShopUnitLettersOneBayAndNeighboursNeverShareAName(LondonBay bay, string? trade)
    {
        // M12 (0.15 review: Oxford Street's "PORTMAN TEA ROOMS" four times running): a wall's shop units read consecutive names.
        // Wave G (0.17 review: "LANE & CUP" three times running on Baker Street): a large shop's three-bay unit reads its name once,
        // over its middle bay (a shorter unit at the wall's end over its first), its other bays a plain fascia of its paint.
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        var tags = new FacadeTags("Oxford Street", Shop: trade);
        var size = bay is LondonBay.BrickShop ? 1 : 3;
        for (uint seed = 0; seed < 400; seed += 3)
            foreach (var count in new[] { 1, 2, 4, 7, 12 })
            {
                var wall = new LondonWall((int)(seed % 5), bay, 0, 0, 1, 0, 60, count, LondonRoof.Parapet);
                var looks = LondonFrontages.Looks(wall, seed * 2654435761u, tags, kit, [wall]).ToArray();
                Assert.Equal(count, looks.Length);
                for (var start = 0; start < count; start += size)
                {
                    var unit = looks[start..Math.Min(count, start + size)];
                    Assert.Equal((unit.Length - 1) / 2, Assert.Single(unit.Select((l, i) => (l, i)), x => x.l.Lettered).i);
                    Assert.All(unit, l => Assert.Equal((unit[0].SignRow, unit[0].Paint), (l.SignRow, l.Paint)));   // one unit, one awning
                }
                var names = looks.Where(l => l.Lettered).Select(l => l.SignRow).ToArray();
                for (var i = 1; i < names.Length; i++) Assert.NotEqual(names[i - 1], names[i]);
            }
    }

    [Theory]
    [InlineData(LondonBay.BrickShop)]
    [InlineData(LondonBay.BrickRetail)]
    public void TheUnitsEitherSideOfAWallsSeamNeverShareAName(LondonBay bay)
    {
        // Wave G (0.18 capture: "HOUNDSTOOTH" twice running where a Pall Mall front breaks into two walls): a building's walls that
        // meet carry their units' names on along the street and round its corners, so no seam repeats a name. A square block's four
        // walls, each facing out, its bays running clockwise (FrontageDressing: along the wall's outward normal turned right).
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        var tags = new FacadeTags("Oxford Street", Shop: "fashion");
        for (uint seed = 0; seed < 600; seed += 7)
            foreach (var count in new[] { 1, 2, 4, 5 })
            {
                const double w = 20;
                LondonWall[] walls = [
                    new(0, bay, -w / 2, 0, -1, 0, w, count, LondonRoof.Parapet),    // west: bays run north
                    new(1, bay, 0, w / 2, 0, 1, w, count, LondonRoof.Parapet),      // north: east
                    new(2, bay, w / 2, 0, 1, 0, w, count, LondonRoof.Parapet),      // east: south
                    new(3, bay, 0, -w / 2, 0, -1, w, count, LondonRoof.Parapet)];   // south: west, to the west wall's start
                string[] Names(LondonWall wall, LondonWall[] building) => [.. LondonFrontages.Looks(wall, seed * 2654435761u, tags, kit,
                    building).Where(l => l.Lettered).Select(l => l.SignRow.ToString())];
                // A closed run starts after its sharpest corner, on a tie its lowest wall index (the west wall), so only the south
                // wall's seam with it may close on a repeat.
                for (var i = 1; i < 4; i++) Assert.NotEqual(Names(walls[i - 1], walls)[^1], Names(walls[i], walls)[0]);
                LondonWall[] three = [walls[3], walls[0], walls[1]];   // a run with an end, from the south wall
                for (var i = 1; i < 3; i++) Assert.NotEqual(Names(three[i - 1], three)[^1], Names(three[i], three)[0]);
            }
    }

    [Fact]
    public void ClublandKeepsItsPalazziWithoutNashsPavilions()
    {
        // A long Carlton terrace front (seven bays or more) has Nash's pavilions in its second and last-but-one bays; wave G (0.17
        // review: twelve pavilions on Pall Mall's clubhouses) not in Clubland, whose fronts are each one club's palazzo.
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        var wall = new LondonWall(0, LondonBay.CarltonTerrace, 0, 0, 1, 0, 40, 8, LondonRoof.Parapet);
        LondonBay[] Bays(string street) => [.. LondonFrontages.Looks(wall, 7, new FacadeTags(street), kit, [wall]).Select(l => l.Bay)];
        Assert.Equal([1, 6], Bays("Carlton House Terrace").Select((b, i) => (b, i)).Where(x => x.b == LondonBay.CarltonPavilion)
            .Select(x => x.i));
        Assert.DoesNotContain(LondonBay.CarltonPavilion, Bays("Pall Mall"));
    }

    [Fact]
    public void APubFrontsOnlyItsOwnUnits()
    {
        // Wave G (0.17 review: a hotel with a bar wore pub fronts on all its nineteen walls): a mapped pub fronts its building's
        // street walls for PubFrontM a mapped unit (a corner pub's two shopfronts on each street), the widest wall first; the rest of
        // the building's shops are untraded (no pub front, no pub name).
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        var main = new LondonWall(0, LondonBay.BrickShop, 0, 0, 1, 0, 27, 6, LondonRoof.Parapet);
        var side = new LondonWall(1, LondonBay.BrickShop, 0, 0, 0, 1, 13.5, 3, LondonRoof.Parapet);
        var back = new LondonWall(2, LondonBay.BrickShop, 0, 0, -1, 0, 54, 12, LondonRoof.Parapet);
        LondonWall[] walls = [side, back, main];
        bool[] Pub(LondonWall w, int units) =>
            [.. LondonFrontages.Looks(w, 11, new FacadeTags("Baker Street", Shop: "pub", Units: units), kit, walls)
                .Select(l => l.Variant == 0 && l.Bay == LondonBay.BrickShop)];
        // A unit joins while it overshoots what is left by less than a bay: 30 m over 4.5 m bays is seven of them.
        var fronts = walls.Sum(w => Pub(w, 1).Count(p => p) * w.Width / w.Count);
        Assert.InRange(fronts, LondonFrontages.PubFrontM, LondonFrontages.PubFrontM + 4.5);
        Assert.All(Pub(back, 1)[..7], Assert.True);   // the widest wall first, from its start
        Assert.DoesNotContain(true, Pub(back, 1)[7..]);
        Assert.DoesNotContain(true, Pub(main, 1));
        Assert.All(LondonFrontages.Looks(main, 11, new FacadeTags("Baker Street", Shop: "pub", Units: 1), kit, walls),
            l => Assert.NotInRange(l.SignRow, 0, 7));   // the other units read no pub names
        Assert.Equal(walls.Sum(w => w.Count), walls.Sum(w => Pub(w, 9).Count(p => p)));   // nine mapped pubs front it all
    }

    [Fact]
    public void APubReadsOneNameOnAllItsFronts()
    {
        // Wave G review: the Globe on Marylebone Road (osm-148155199, one mapped unit, 3 + 2 + 1 bays over 30.02 m) read five pub
        // names, its sixth bay a cafe. A pub is one house: all its fronts, its building's 30 m of them, read one name of the pub
        // block, once over each run of its units on a wall (a corner pub names itself on each street), the others a plain fascia.
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        LondonWall[] walls = [
            new(7, LondonBay.BrickShop, 0, 0, 1, 0, 14.92, 3, LondonRoof.Parapet),
            new(8, LondonBay.BrickShop, 30, 0, 0, 1, 9.88, 2, LondonRoof.Parapet),
            new(9, LondonBay.BrickShop, 60, 0, -1, 0, 5.22, 1, LondonRoof.Parapet)];
        var tags = new FacadeTags("Marylebone Road", Shop: "pub", Units: 1);
        for (uint seed = 0; seed < 300; seed += 7)
        {
            var looks = walls.Select(w => LondonFrontages.Looks(w, seed * 2654435761u, tags, kit, walls).ToArray()).ToArray();
            Assert.All(looks.SelectMany(l => l), l => Assert.Equal(0, l.Variant));   // all of it the tiled public house, no cafe
            Assert.All(looks, wall => Assert.Single(wall, l => l.Lettered));
            Assert.InRange(Assert.Single(looks.SelectMany(l => l).Select(l => l.SignRow).Distinct()), 0, 7);
        }
    }

    [Fact]
    public void APubWhoseRooflineHasNoPubFrontStillReadsItsName()
    {
        // Wave G review: Paxton's Head (osm-633865298) is the terracotta block on a parapet, whose roofline has no tavern front
        // (oxford-oxblood-tavern is a mansard): it keeps its elevation but its fascia reads its pub name, as in 0.17, not a bookshop's.
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        var wall = new LondonWall(0, LondonBay.TerracottaRetail, 0, 0, 1, 0, 12.47, 2, LondonRoof.Parapet);
        for (uint seed = 0; seed < 300; seed += 7)
        {
            var looks = LondonFrontages.Looks(wall, seed * 2654435761u, new FacadeTags("Knightsbridge", Shop: "pub", Units: 1), kit,
                [wall]).ToArray();
            Assert.InRange(Assert.Single(looks, l => l.Lettered).SignRow, 0, 7);
            Assert.All(looks, l => Assert.InRange(l.Variant, 0, 1));
        }
    }

    [Fact]
    public void NashsStuccoStepsDownToAMewsOnlyOnAMews()
    {
        // Wave G review: the Nash terrace stepped down to the brick coach-house mews wherever it did not fit, which put Ionic Villa
        // on the Outer Circle (osm-259749418, detached, three levels, 9.6 m) in brick mews doors. A villa, house or terrace OSM maps,
        // a named building or one on the Outer Circle keeps the stucco terrace, a storey off; a 9 m stucco block on a mews is a mews.
        var circle = new GraphEdge("outer-circle-1", "Outer Circle", "a", "b", [
            new(8, -8, 24, 0, 0, 0, "outer-circle-1", 0, 1), new(8, -2, 24, 0, 0, 0, "outer-circle-1", 6, 1),
            new(8, 4, 24, 0, 0, 0, "outer-circle-1", 12, 1)], 12, 9);
        var villa = new FacadeTags("Outer Circle", Levels: 3, Use: "detached", Roof: "mansard");
        var park = new LondonFrontages([circle], [], new LondonFacadeData(new() { ["osm-5"] = villa }), FrontageKitTests.Shipped());
        Assert.Equal(LondonBay.NashTerrace, Assert.Single(park.Walls(new Building("osm-5", "", Plot, 24, 9.6, "nash_stucco"))).Bay);
        park = new LondonFrontages([circle], [], new LondonFacadeData(new() { ["osm-5"] = villa with { Use = null } }),
            FrontageKitTests.Shipped());
        Assert.Equal(LondonBay.NashTerrace, Assert.Single(park.Walls(new Building("osm-5", "", Plot, 24, 9.6, "nash_stucco"))).Bay);
        // Behind the terraces, off any road the ridden district knows: Park Square Mews (osm-683993575).
        var mews = new FacadeTags("Park Square Mews", Roof: "mansard");
        double[][] block = [[528600, 182400], [528608, 182400], [528608, 182406], [528600, 182406]];
        var yard = new LondonFrontages([], [], new LondonFacadeData(new() { ["osm-5"] = mews, ["osm-6"] = mews with { Use = "terrace" } }),
            FrontageKitTests.Shipped());
        Assert.All(yard.Walls(new Building("osm-5", "", block, 24, 9, "nash_stucco")), w => Assert.Equal(LondonBay.Mews, w.Bay));
        Assert.NotEmpty(yard.Walls(new Building("osm-5", "", block, 24, 9, "nash_stucco")));
        Assert.All(yard.Walls(new Building("osm-6", "", block, 24, 9, "nash_stucco")), w => Assert.Equal(LondonBay.NashTerrace, w.Bay));
        Assert.All(yard.Walls(new Building("osm-5", "Chester Terrace", block, 24, 9, "nash_stucco")),
            w => Assert.Equal(LondonBay.NashTerrace, w.Bay));
    }

    static readonly double[][] Plot = [[-10, -8], [0, -8], [0, 4], [-10, 4]];

    static LondonWall[] Fronts(FacadeTags tags, double height, bool kit = true, double[][]? ring = null, string id = "osm-5") =>
        [.. new LondonFrontages([], [new Road("osm-1", tags.Street!, false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]])],
            new LondonFacadeData(new() { [id] = tags }), kit ? FrontageKitTests.Shipped() : null)
            .Walls(new Building(id, "", ring ?? Plot, 24, height, "brick"))];

    // A side street off Oxford Street (in the ridden district, not a backdrop street) and a building on it per (id, tags).
    static LondonFrontages Street(string street, Dictionary<string, FacadeTags> buildings) =>
        new([new GraphEdge("oxford-street", "Oxford Street", "a", "b", [
                new(-40, -50, 24, 0, 0, 0, "oxford-street", 0, 1), new(40, -50, 24, 0, 0, 0, "oxford-street", 80, 1)], 80, 12)],
            [new Road("osm-1", street, false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]])], new LondonFacadeData(buildings),
            FrontageKitTests.Shipped());

    [Fact]
    public void ModulesAreNotStretchedPastAStorey()
    {
        // M12 (0.15 review): a seven-level Baker Street cafe is not the four-storey brick shop stretched 1.4 times but the six-storey
        // brick retail block; a 30 m block on Gloucester Place is (wave G) the red-brick mansion block, 1.2 times, not the office
        // stretched 1.41 times, a townhouse twice its height or the bare shell (0.17 fix: The Cumberland at Marble Arch lost its front).
        var cafe = new FacadeTags("Baker Street", Levels: 7, Material: "brick", Roof: "flat", Shop: "food");
        Assert.Equal(LondonBay.BrickShop, Assert.Single(Fronts(cafe, 22.4, kit: false)).Bay);   // without the kit, as before
        Assert.Equal(LondonBay.BrickRetail, Assert.Single(Fronts(cafe, 22.4)).Bay);
        Assert.Equal(LondonBay.BrickShop, Assert.Single(Fronts(cafe with { Levels = 4 }, 14.5)).Bay);
        var house = new FacadeTags("Gloucester Place", Levels: 4, Material: "brick", Roof: "flat", Use: "residential");
        Assert.Equal(LondonBay.Townhouse, Assert.Single(Fronts(house, 14.5)).Bay);
        Assert.Equal(LondonBay.MansionBlock, Assert.Single(Fronts(house with { Levels = 9 }, 30)).Bay);
        // OSM's levels pick the storeys where the height would pass: six levels in 17 m is (wave G) the seven-storey mansion block,
        // the home of its character a storey off, not the four-storey house.
        Assert.Equal(LondonBay.MansionBlock, Assert.Single(Fronts(house with { Levels = 6 }, 17)).Bay);
        // Without levels the LiDAR eaves, measured in the elevation's own storeys: 19.5 m is six of the townhouse's 3.25 m storeys.
        Assert.Equal(LondonBay.Townhouse, Assert.Single(Fronts(house with { Levels = null, Eaves = 13.5 }, 16)).Bay);
        Assert.Equal(LondonBay.AdmiraltyOffice, Assert.Single(Fronts(house with { Levels = null, Eaves = 19.5 }, 18.5)).Bay);
        // Clubland keeps its palazzo; a block too tall for it is (wave G) the Portland-stone hotel, not the palazzo stretched 1.46 times.
        var club = new FacadeTags("Pall Mall", Levels: 9, Use: "residential", Material: "stone", Roof: "flat");
        Assert.Equal(LondonBay.CarltonTerrace, Assert.Single(Fronts(club, 24)).Bay);
        Assert.Equal(LondonBay.MansionHotel, Assert.Single(Fronts(club, 34)).Bay);
        // Where a family of its character fits, no front stretches past 1.33 or squashes below 0.55 of its elevation. Where none fits
        // the nearest stands in (0.17), bounded by the heights fronts are fitted on: from 8 m (Clubland's palazzo squashed to 0.35) to
        // Walls' 42 m cap (the red-brick office stretched 1.98 times).
        // Wave G: measured on every elevation the wall may draw (its roofline's pair, or the one it is pinned to), stone included.
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        var stone = house with { Material = "stone", Use = null };
        foreach (var height in new[] { 8.0, 12, 15, 18, 21, 24, 27, 30, 33, 36, 42 })
            foreach (var t in new[] { cafe, house, club, stone }.Select(t => t with { Levels = null }))
                foreach (var w in Fronts(t, height))
                    foreach (var file in Drawn(kit[w.Bay], w))
                    {
                        var fits = height is >= 15 and <= 27;
                        Assert.InRange(height / file.Height, fits ? .55 : .34, fits ? 1.33 : 2);
                    }
    }

    // The elevations a wall's bays may draw (LondonFrontages.Appearance): the pinned one, else its roofline's pair, else all four.
    static IEnumerable<FrontageFile> Drawn(FrontageFamily family, LondonWall w) =>
        w.Elevation is { } e ? [family.Files[e]]
            : w.Roof is { } r ? family.Files.Skip(r == LondonRoof.Mansard ? 2 : 0).Take(2) : family.Files;

    [Fact]
    public void AFamilyFitsOnTheElevationsItDraws()
    {
        // Wave G (0.17 review): Fits measured a family's first elevation of the roofline, but a wall draws both: the grocer's mansards
        // stand 15.33 m (stock-grocer) and 19.2 m (marylebone-florist). A 21.5 m grocer keeps its character on the elevation that fits
        // it (pinned), where it used to take the brick retail block; an 11 m one fits both and keeps both; a 9.5 m one the lower.
        var grocer = new FacadeTags("Baker Street", Material: "brick", Roof: "mansard", Shop: "grocer");
        var site = Street("Baker Street", new() { ["osm-5"] = grocer });
        LondonWall Wall(double height) => Assert.Single(site.Walls(new Building("osm-5", "", Plot, 24, height, "brick")));
        Assert.Equal((LondonBay.StockGrocer, (int?)3), (Wall(21.5).Bay, Wall(21.5).Elevation));
        Assert.Equal((LondonBay.StockGrocer, (int?)null), (Wall(11).Bay, Wall(11).Elevation));
        Assert.Equal((LondonBay.StockGrocer, (int?)2), (Wall(9.5).Bay, Wall(9.5).Elevation));
        // The bays draw the pinned elevation.
        var kit = FrontageKitTests.Shipped().ToDictionary(f => f.Bay);
        Assert.All(LondonFrontages.Looks(Wall(21.5), 7, grocer, kit, [Wall(21.5)]), l => Assert.Equal(3, l.Variant));
    }

    [Fact]
    public void AStoneBuildingTakesTheStoneFamilyOfItsUse()
    {
        // Wave G (0.17 fix wave): the street rule gives a side-street house the brick townhouse whatever it is built of; a Portland-stone
        // one takes the stone family of its use (the mansion), as a stone shop takes the stone arcade, where that fits its height.
        var tags = new FacadeTags("Great Cumberland Place", Roof: "flat", Material: "stone");
        var site = Street(tags.Street!, new() { ["osm-6"] = tags, ["osm-5"] = tags with { Material = "brick" } });
        Assert.Equal(LondonBay.ParkMansion, Assert.Single(site.Walls(new Building("osm-6", "", Plot, 24, 14, "brick"))).Bay);
        Assert.Contains(Assert.Single(site.Walls(new Building("osm-5", "", Plot, 24, 14, "brick"))).Bay,
            new[] { LondonBay.Townhouse, LondonBay.EdwardianBay });   // the brick house keeps the street rule's brick family
    }

    [Fact]
    public void AStoneBlockNoFamilyOfItsCharacterFitsTakesAStoneOne()
    {
        // 0.17 review: The Cumberland (Portland stone, 33 m) on Great Cumberland Place, a side street off Oxford Street, is a townhouse
        // by the street rule; neither the townhouse nor the red-brick office fits its height, so it takes the nearest stone family (the
        // palazzo its other fronts wear), not the red-brick office stretched 1.55 times. Wave G: the Portland-stone hotel, its entrance
        // (no shops), 1.14 times.
        var tags = new FacadeTags("Great Cumberland Place", Roof: "flat", Use: "hotel");
        var oxford = new GraphEdge("oxford-street", "Oxford Street", "a", "b", [
            new(-40, -50, 24, 0, 0, 0, "oxford-street", 0, 1), new(40, -50, 24, 0, 0, 0, "oxford-street", 80, 1)], 80, 12);
        var road = new Road("osm-1", tags.Street!, false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]]);
        var data = new LondonFacadeData(new() { ["osm-107065569"] = tags, ["osm-5"] = tags with { Material = "brick" } });
        var site = new LondonFrontages([oxford], [road], data, FrontageKitTests.Shipped());
        var stone = Assert.Single(site.Walls(new Building("osm-107065569", "", Plot, 24, 33, "brick")));
        Assert.Equal((LondonBay.MansionHotel, (int?)1), (stone.Bay, stone.Elevation));
        // A brick block of the same height keeps its character: (wave G) the red-brick mansion block a hotel use reads as.
        Assert.Equal(LondonBay.MansionBlock, Assert.Single(site.Walls(new Building("osm-5", "", Plot, 24, 33, "brick"))).Bay);
    }

    [Fact]
    public void AHotelWallsShopPodiumIsTheStreetItFaces()
    {
        // 0.18 review: osm-200228189 at Marble Arch, its address North Row (no shop, no use), fronts Oxford Street: its Oxford Street wall
        // keeps its shops (Oxford Street's share), its North Row wall the entrance floor. Mapped as a hotel, both are the entrance.
        var tags = new FacadeTags("North Row", Levels: 9, Material: "stone", Roof: "flat");
        var oxford = new GraphEdge("oxford-street", "Oxford Street", "a", "b",
            [.. Enumerable.Range(0, 41).Select(i => new TrackSample(-40 + 2 * i, -18, 24, 0, 0, 0, "oxford-street", 2 * i, 1))], 80, 12);
        var row = new Road("osm-1", "North Row", false, false, 12, [[8, -40, 24], [8, -2, 24], [8, 40, 24]]);
        LondonWall[] Walls(FacadeTags t) => [.. new LondonFrontages([oxford], [row], new LondonFacadeData(new() { ["osm-5"] = t }),
            FrontageKitTests.Shipped()).Walls(new Building("osm-5", "", Plot, 24, 30, "brick"))];
        var walls = Walls(tags);
        var south = Assert.Single(walls, w => w.OutNorth < -.9);
        var east = Assert.Single(walls, w => w.OutEast > .9);
        Assert.Equal((LondonBay.MansionHotel, (int?)0), (south.Bay, south.Elevation));   // on Oxford Street: the shop podium
        Assert.Equal((LondonBay.MansionHotel, (int?)1), (east.Bay, east.Elevation));     // on North Row: the entrance
        Assert.All(Walls(tags with { Use = "hotel" }), w => Assert.Equal(1, w.Elevation));
    }

    [Fact]
    public void TheKitReachesTheHeightsItMissed()
    {
        // Wave G (0.17 review): 376 bays were stretched past 1.33 and 160 squashed below 0.55, for want of families at those heights.
        // A 30 m Portland-stone block with shops is the stone hotel over its shop podium (The Cumberland, Park Lane's and Knightsbridge's
        // blocks), one without shops its entrance floor, on its roofline's pair; a 26 m red-brick block of flats is Marylebone's mansion
        // block, not the office; an 8.5 m brick shop the two-storey shop, not the four-storey one squashed to 0.52.
        LondonWall Wall(FacadeTags tags, double height) =>
            Assert.Single(Street(tags.Street!, new() { ["osm-5"] = tags }).Walls(new Building("osm-5", "", Plot, 24, height, "brick")));
        var hotel = new FacadeTags("Great Cumberland Place", Levels: 9, Material: "stone", Roof: "flat", Shop: "food");
        (LondonBay, int?) Hotel(FacadeTags tags) => (Wall(tags, 30).Bay, Wall(tags, 30).Elevation);
        Assert.Equal((LondonBay.MansionHotel, 0), Hotel(hotel));
        Assert.Equal((LondonBay.MansionHotel, 1), Hotel(hotel with { Shop = null }));
        Assert.Equal((LondonBay.MansionHotel, 2), Hotel(hotel with { Roof = "mansard" }));
        var flats = new FacadeTags("Gloucester Place", Levels: 8, Material: "brick", Colour: "red", Roof: "flat", Use: "apartments");
        Assert.Equal(LondonBay.MansionBlock, Wall(flats, 26).Bay);
        Assert.Equal(LondonBay.AdmiraltyOffice, LondonFacades.Bay(flats with { Use = "office" }, LondonMasonry.RedBrick, false, 26, 1));
        Assert.Equal(LondonBay.MansionBlock, LondonFacades.Bay(flats, LondonMasonry.RedBrick, false, 26, 1));
        var shop = new FacadeTags("Baker Street", Levels: 2, Material: "brick", Roof: "flat", Shop: "food");
        Assert.Equal(LondonBay.LowShop, Wall(shop, 8.5).Bay);
        Assert.Equal(LondonBay.BrickShop, Wall(shop with { Levels = 4 }, 14).Bay);
    }

    [Fact]
    public void ANarrowHouseIsTwoWindowsWide()
    {
        // M12: a house under 0.65 of the 7.2 m townhouse (4.7 m) is the two-window house (4.42 m), not three windows squeezed.
        var house = new FacadeTags("Gloucester Place", Levels: 4, Material: "brick", Roof: "flat", Use: "residential");
        double[][] narrow = [[-10, -2], [0, -2], [0, 2.2], [-10, 2.2]];
        var wall = Assert.Single(Fronts(house, 14.5, ring: narrow));
        Assert.Equal((LondonBay.NarrowTownhouse, 1), (wall.Bay, wall.Count));
        Assert.Equal((LondonBay.Townhouse, 2), (Assert.Single(Fronts(house, 14.5)).Bay, Assert.Single(Fronts(house, 14.5)).Count));
        // It shows its terrace's elevation: the townhouse's in its cell.
        var terrace = new LondonWall(1, LondonBay.Townhouse, 120, 40, 1, 0, 20, 3, LondonRoof.Parapet);
        Assert.Equal(LondonFrontages.Appearance(7, terrace, 0, LondonRoof.Parapet).Variant,
            LondonFrontages.Appearance(7, terrace with { Bay = LondonBay.NarrowTownhouse, Index = 4 }, 0, LondonRoof.Parapet).Variant);
    }

    [Fact]
    public void SelfridgesHasTwentyOneBaysOnOxfordStreetAndStandsToItsEaves()
    {
        // M12: Selfridges (osm-39814415, NHLE 1357436) as OSM and facades.json have it: its Oxford Street front (two edges, 155 m)
        // in the list entry's 21 bays, its Orchard Street and Duke Street fronts alike, not its north side; fitted with its shell to
        // the LiDAR eaves and balustrade (26.2 m), not OSM's six levels (19.2 m). No road need face it: its fronts are its own.
        double[][] ring = [[0, 0], [0, 104], [-64.3, 104], [-61, -21], [-77, -27]];   // Orchard St, north, Duke St, Oxford St (2)
        ring = [.. ring.Reverse()];
        var tags = new FacadeTags("Oxford Street", Levels: 6, Use: "retail", Grade: "II*", Shop: "food", Units: 10, Eaves: 25.2,
            Ridge: 31.8, Nhle: "1357436", Roof: "mansard");
        double[][] store = [[528212.7, 181070.8], [528288.6, 181089.3], [528364.2, 181103.6], [528342.6, 181227.4], [528279.8, 181213.8],
            [528193.5, 181173.2]];
        var site = new LondonFrontages([], [], new LondonFacadeData(new() { ["osm-39814415"] = tags }), FrontageKitTests.Shipped());
        var building = new Building("osm-39814415", "Selfridges", store, 22.3, 19.2, "civic");
        var walls = site.Walls(building).ToArray();
        Assert.All(walls, w => Assert.Equal((LondonBay.IonicStore, 0), (w.Bay, w.Elevation!.Value)));
        Assert.Equal(21, walls.Where(w => w.OutNorth < -.9).Sum(w => w.Count));
        Assert.DoesNotContain(walls, w => w.OutNorth > .5);
        Assert.Contains(walls, w => w.OutEast > .9);
        Assert.Contains(walls, w => w.OutEast < -.9);
        Assert.All(walls, w => Assert.Equal(25.2 + LondonFrontages.IonicParapet, w.Height!.Value, 3));
        Assert.Equal(25.2 + LondonFrontages.IonicParapet, LondonFrontages.ShellHeight(building, tags), 3);
        Assert.Equal(19.2, LondonFrontages.ShellHeight(building with { Id = "osm-5" }, tags));
        Assert.All(walls, w => Assert.InRange(w.Width / w.Count / LondonFrontages.IonicPitch, .93, 1.07));
    }

    [Fact]
    public void RetainsOriginalWallsOutsideTheSampledAreaAndNextToTheCarriageway()
    {
        double[][] ring = [[-4, -8], [3, -8], [3, 4], [-4, 4]];
        var building = new Building("osm-148011237", "", ring, 24, 15, "brick");
        Assert.Empty(Site().Walls(building));
        Assert.Empty(Site("west-carriage-drive").Walls(building with { Footprint = [[-80, -8], [-66, -8], [-66, 4], [-80, 4]] }));
    }
}
