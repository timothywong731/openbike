using OpenBike.Core.World;
using static OpenBike.Core.Tests.World.StreetRulesLaneTests;

namespace OpenBike.Core.Tests.World;

/// <summary>The 1.4 furniture finish: mast arms by lane count, lettered name plates and direction signs, the wall fixtures, the OSM lamp
/// override, the Embankments' dolphins, the shelters by context, the stacked plates and the kerb stones.</summary>
public class StreetFinishTests
{
    const double E0 = 529000, N0 = 180000;
    static readonly StreetPalette Palette = StreetPalette.Parse(File.ReadAllText(
        Path.Combine(RepoHygieneTests.Root(), "game/assets/manifest/street-palettes.json")));

    [Fact] // R-SIG: a primary over three lanes or more is a mast arm, two heads from four; secondaries and narrow approaches stay poles
    public void MastArmsStandOverWideApproaches()
    {
        string? M(string role, int? ln, Func<string, bool>? has = null) => StreetRules.Model(new("signal", E0, N0, Role: role, Ln: ln), null, has ?? (_ => true));
        Assert.Equal("signal-mast-arm", M("primary", 3));
        Assert.Equal("signal-mast-arm-twin", M("primary", 5));
        Assert.Contains(M("primary", 2), new[] { "signal-pole-primary", "signal-pole-primary-plain" });
        Assert.Contains(M("primary", null), new[] { "signal-pole-primary", "signal-pole-primary-plain" });
        Assert.Contains(M("secondary", 4), new[] { "signal-pole-secondary", "signal-pole-secondary-b2b" });
        Assert.Equal("signal-pole-primary", M("primary", 3, m => m == "signal-pole-primary"));   // no mast arm in the kit: the pole
        Assert.Equal(3, StreetFurnitureData.Parse("""{"items":[{"k":"signal","e":1,"n":2,"role":"primary","ln":3}]}""").Items[0].Ln);
    }

    [Fact] // a lettered plate blanks its stand-in strokes and is drawn as long as its name; a direction sign blanks its legend
    public void LetteredSignsBlankTheirStandInsAndFitTheirText()
    {
        var plate = new StreetItem("name_plate", E0, N0, B: "wcc", Txt: "Whitehall");
        var s = StreetRules.States(plate, 0b1111, Palette);
        Assert.Equal((1, 1), (s & 3, s >> 2 & 3));                                    // red district (Westminster), strokes blank
        Assert.Equal(0, StreetRules.States(plate with { Txt = null, B = "eal" }, 0b1111, Palette) & 15);
        Assert.Equal(1, StreetRules.PlateScale("Strand"));
        Assert.InRange(StreetRules.PlateScale("Tottenham Court Road"), 2.4, 2.8);
        Assert.Equal(StreetRules.PlateMaxScale, StreetRules.PlateScale("Saint Martin's Le Grand and Somewhere Else Entirely"));
        Assert.Equal(1, StreetRules.States(new StreetItem("ads", E0, N0, Txt: "^|The West|A4"), 0, Palette));
        Assert.Equal(0, StreetRules.States(new StreetItem("ads", E0, N0), 0, Palette));
        Assert.Equal(new[] { ('^', "The North", "A4"), ('<', "The West", "A315"), ('>', "The City", "") },
            StreetRules.AdsRows("^|The North|A4;<|The West|A315;>|The City|"));
        Assert.Equal(new[] { ('^', "Oxford Circus", ""), ('<', "Marble Arch", "") }, StreetRules.AdsRows("Oxford Circus;Marble Arch"));
        Assert.Equal("ads-sign", StreetRules.Model(new("ads", E0, N0, Txt: "x"), null, _ => true));
        // a long plate's lane footprint grows with it: with a 1 m foot a short plate by a 3 m track stands, a long one would reach the lane
        var road = Edge("r", "a", "b", 3, (E0, N0), (E0, N0 + 200));
        var roads = new LineIndex().Add([[E0, N0], [E0, N0 + 200]], 1.5);
        List<StreetPlacement> Plate(string name) => StreetFurniture.Place([new StreetItem("name_plate", E0 + 5, N0 + 100, V: "posts", Txt: name)],
            roads, new CrossingZones(MarkingsData.Empty), (_, _, _) => true, model: _ => "street-name-plate-posts", lane: LaneGuard.For([road]),
            foot: _ => 1.0);
        Assert.Single(Plate("Strand"));
        Assert.Empty(Plate("Tottenham Court Road"));
    }

    [Fact] // the stacked time plate hangs under the bus lane and red route signs; the school sign has its own plate
    public void SupplementaryPlatesStackUnderTheirSigns()
    {
        Assert.Equal(new[] { "sign-plate-time" }, StreetRules.Extras("sign-bus-lane"));
        Assert.Equal(new[] { "sign-plate-time" }, StreetRules.Extras("sign-red-route"));
        Assert.Empty(StreetRules.Extras("sign-school"));
        var m = AssetManifest.Parse([("s.json", """{"dir": "res://x/", "assets": [{"name": "sign-plate-time", "stack": 0.275}]}""")]);
        Assert.Equal(0.275, m.Find("sign-plate-time")!.Stack);
    }

    [Fact] // a fixture walks back from its kerb point to the first building face, and stands just in front of it
    public void WallFixturesFindTheFaceBehindThem()
    {
        var clear = StreetFurniture.ClearOfBuildings([([[E0 + 6, N0 - 10], [E0 + 20, N0 - 10], [E0 + 20, N0 + 10], [E0 + 6, N0 + 10]], 0)]);
        var w = StreetFurniture.WallAhead(E0 + 4, N0, 1, 0, 3, clear);
        Assert.NotNull(w);
        Assert.Equal(E0 + 5.98, w!.Value.E, 2);
        Assert.Null(StreetFurniture.WallAhead(E0 + 4, N0, 1, 0, 1.5, clear));   // the face is 2 m away: too far
        Assert.Null(StreetFurniture.WallAhead(E0 + 4, N0, -1, 0, 3, clear));    // nothing that way
        Assert.Equal("hydrant-plate-wall", StreetRules.Model(new("hydrant", E0, N0, V: "wall"), null, _ => true));
        Assert.Equal("hydrant-marker", StreetRules.Model(new("hydrant", E0, N0), null, _ => true));
        var lantern = new StreetItem("wall_lamp", E0, N0, B: "hou", V: "wall");
        var v = PropVariation.For("wall-lamp", E0, N0, new PropContext(Palette, "hou"));
        Assert.Equal("heritage-windsor-wall", StreetRules.Model(lantern, v with { Paint = [null, null, null] }, _ => true));
        // which lamps may go on a wall: heritage and built up, in the City or on a narrow street
        Assert.True(StreetRules.WallLampWanted(new(0, 10, "l", "shop", "primary", "col", Cons: true), 9));
        Assert.True(StreetRules.WallLampWanted(new(0, 10, "l", "residential", "residential", "wcc", Cons: true), 6));
        Assert.False(StreetRules.WallLampWanted(new(0, 10, "l", "residential", "residential", "wcc", Cons: true), 9));
        Assert.False(StreetRules.WallLampWanted(new(0, 10, "l", "park", "residential", "col", Cons: true), 6));
        Assert.False(StreetRules.WallLampWanted(new(0, 10, "l", "shop", "primary", "col"), 6));
        var e = Edge("lane", "a", "b", 6, (E0, N0), (E0, N0 + 300));
        var lamps = StreetRules.Edge(e, [new(0, 400, "l", "shop", "tertiary", "col", Cons: true), new(0, 400, "r", "shop", "tertiary", "col", Cons: true)],
            StreetRules.Rules.Lamps);
        Assert.NotEmpty(lamps);
        Assert.All(lamps, l => Assert.Equal(StreetRules.Wallable, l.V));
    }

    [Fact] // where OSM maps a street's lamps (three a 100 m or more) its lamps light it; a stray mapped lamp only keeps its own spacing
    public void OsmLampsOverrideTheRuleLamps()
    {
        StreetItem[] rule = [new("lamp", E0, N0 + 100), new("lamp", E0, N0 + 400)];
        StreetItem[] dense = [new("lamp", E0, N0 + 70), new("lamp", E0, N0 + 105), new("lamp", E0, N0 + 140)];
        Assert.Equal(N0 + 400, Assert.Single(StreetRules.OsmWins(rule, dense)).N);
        StreetItem[] sparse = [new("lamp", E0, N0 + 60), new("lamp", E0, N0 + 145)];
        Assert.Equal(2, StreetRules.OsmWins(rule, sparse).Count());
    }

    [Fact] // the dolphins stand along the Embankment's river wall at their pitch, facing the road; none on a bridge's parapet or elsewhere
    public void DolphinsLineTheEmbankmentsRiverWall()
    {
        var bank = Edge("ve", "a", "b", 9, (E0, N0), (E0, N0 + 300)) with { RoadName = "Victoria Embankment" };
        var wall = new BoundaryRun("stone-parapet", 0, [[E0 - 12, N0, 4], [E0 - 12, N0 + 300, 4]], "osm/way/1");
        var bridge = new BoundaryRun("stone-parapet", 0, [[E0 - 12, N0 + 150, 4], [E0 - 80, N0 + 150, 4]], "osm/way/2");
        var rail = new BoundaryRun("iron-rail", 0, [[E0 + 12, N0, 4], [E0 + 12, N0 + 300, 4]], "osm/way/3");
        var d = StreetRules.Dolphins([wall, bridge, rail], [bank]);
        Assert.Equal(12, d.Count);   // 12, 36 ... 276 m
        Assert.All(d, i => Assert.Equal(("dolphin", E0 - 12), (i.K, i.E)));
        Assert.Equal(StreetRules.DolphinPitchM, d[1].N - d[0].N, 6);
        Assert.All(d, i => Assert.Equal(Math.PI / 2, i.Face!.Value, 6));   // east, toward the road
        Assert.All(d, i => Assert.Equal(10, i.H));                         // at the road's level (Edge's 10 m), not the DTM's river
        var level = wall with { Pts = [[E0 - 12, N0, 10], [E0 - 12, N0 + 300, 10]] };
        Assert.All(StreetRules.Dolphins([level], [bank]), i => Assert.Equal(10 + StreetRules.ParapetM, i.H));   // on the coping
        Assert.Empty(StreetRules.Dolphins([wall], [bank with { RoadName = "Millbank" }]));
        Assert.Equal("embankment-dolphin-lamp", StreetRules.Model(d[0], null, _ => true));
    }

    [Fact] // the built London: the Victoria and Chelsea Embankments' river walls carry their dolphins (no-op without the world data)
    public void TheLondonEmbankmentsGetTheirDolphins()
    {
        if (!London.Available) return;
        var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")));
        var edges = RoadGraph.Load(ix.World(File.ReadAllText(Path.Combine(London.Dir, "graph.json")),
            File.ReadAllText(Path.Combine(London.Dir, "routes.json")))).Edges.Values.ToArray();
        var runs = BoundariesData.Parse(File.ReadAllText(Path.Combine(London.Dir, "boundaries.json"))).Runs;
        var d = StreetRules.Dolphins(runs, edges);
        Assert.InRange(d.Count(i => i.E > 530000), 30, 120);   // Victoria Embankment's river wall, where the network runs beside it
        Assert.InRange(d.Count(i => i.E < 528000), 5, 60);     // Chelsea Embankment's (the network has 211 m of it)
    }

    [Fact] // a stop's shelter: the caller's first that stands either side of its flag, the cantilever where the footway is narrow
    public void SheltersFitTheirFootway()
    {
        var road = new LineIndex().Add([[E0, N0], [E0, N0 + 400]], 3.5, 0);
        var zones = new CrossingZones(MarkingsData.Empty);
        var stop = new StreetItem("bus_stop", E0 + 4.5, N0 + 100, Shelter: 1);
        List<StreetPlacement> Run(Func<double, double, double, bool> free) =>
            StreetFurniture.Place([stop], road, zones, free, shelters: _ => ["bus-shelter-2bay", "bus-shelter-cantilever"]);
        var wide = Run((_, _, _) => true);
        var two = Assert.Single(wide, p => p.Model == "bus-shelter-2bay");
        Assert.InRange(Math.Abs(two.N - N0 - 100), 3.7, 3.9);   // its 2.3 m half and 1.5 m past the flag
        var narrow = Run((e, _, r) => e + r < E0 + 5.8);         // a building 2.3 m behind the kerb
        Assert.Contains(narrow, p => p.Model == "bus-shelter-cantilever");
        Assert.DoesNotContain(narrow, p => p.Model == "bus-shelter-2bay");
        var picks = Enumerable.Range(0, 200).Select(k => PropVariation.For("shelter", E0 + k * 9.1, N0, new PropContext(Palette, "wcc", "primary")).Model).ToHashSet();
        Assert.Contains("bus-shelter-countdown", picks);
        Assert.DoesNotContain("bus-shelter-cantilever", picks);   // a primary road's stops: the big shelters
    }

    [Fact] // granite kerbs in Westminster and in conservation areas, concrete elsewhere; each borough's stone its own
    public void KerbStonesFollowTheBoroughAndHeritage()
    {
        var wcc = StreetRules.KerbColour(Palette, "wcc", false)!.Value;
        var eal = StreetRules.KerbColour(Palette, "eal", false)!.Value;
        var ealOld = StreetRules.KerbColour(Palette, "eal", true)!.Value;
        Assert.True(eal.X > wcc.X + 0.05);   // concrete reads lighter than granite
        Assert.Equal(wcc, ealOld);
        Assert.NotEqual(wcc, StreetRules.KerbColour(Palette, "col", false)!.Value);
        Assert.Null(StreetRules.KerbColour(StreetPalette.Empty, "wcc", false));
        Assert.InRange(wcc.X, 0.2, 0.3);   // linear, about the old granite (0.24)
    }
}
