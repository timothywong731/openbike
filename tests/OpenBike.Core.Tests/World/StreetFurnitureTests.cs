using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class StreetFurnitureTests
{
    const double E0 = 529000, N0 = 180000;

    // A straight 7 m road heading north from (E0, N0): its kerbs at E0 +- 3.5.
    static LineIndex Road(double width = 7) => new LineIndex().Add([[E0, N0], [E0, N0 + 400]], width / 2, 0);

    static CrossingZones Zones(string json = "{}") => new(MarkingsData.Parse(json));
    const string Zebra = """{"crossings":[{"kind":"zebra","points":[[528990,180200],[529010,180200]]}]}""";
    const string Plain = """{"crossings":[{"kind":"plain","points":[[528995,180200],[529005,180200]]}]}""";

    static List<StreetPlacement> Place(LineIndex roads, CrossingZones zones, params StreetItem[] items) =>
        StreetFurniture.Place(items, roads, zones, (_, _, _) => true);

    [Fact]
    public void Parse_ReadsItemsAndSkipsBrokenOnes()
    {
        var d = StreetFurnitureData.Parse("""
            {"attribution":["OSM"],"items":[{"k":"post_box","e":1,"n":2},{"k":"bus_stop","e":3,"n":4,"shelter":1},
             {"k":"sign","e":5,"n":6,"sign":"20","face":1.5},{"e":7,"n":8},{"k":"bicycle_rental","e":9,"n":10,"cap":24}]}
            """);
        Assert.Equal(["post_box", "bus_stop", "sign", "bicycle_rental"], d.Items.Select(i => i.K));
        Assert.Equal(1, d.Items[1].Shelter);
        Assert.Equal(("20", 1.5), (d.Items[2].Sign, d.Items[2].Face));
        Assert.Equal(24, d.Items[3].Cap);
        Assert.Same(StreetFurnitureData.Empty, StreetFurnitureData.Parse("not json"));
        Assert.Empty(StreetFurnitureData.Parse(null).Items);
    }

    [Fact]
    public void APostBoxSnapsToTheFootwaySideOfTheKerbAndFacesTheRoad()
    {
        // mapped 4 m behind the east kerb: it stands 0.75 m behind it, its front toward the road (west)
        var p = Assert.Single(Place(Road(), Zones(), new StreetItem("post_box", E0 + 7.5, N0 + 100)));
        Assert.Equal("pillar-box", p.Model);
        Assert.Equal(E0 + 3.5 + StreetFurniture.Spec("post_box").SetbackM, p.E, 6);
        Assert.Equal(N0 + 100, p.N, 6);
        Assert.Equal((-1, 0), (Math.Round(p.FaceE, 6), Math.Round(p.FaceN, 6)));
        // on the west side the other way round
        var w = Assert.Single(Place(Road(), Zones(), new StreetItem("post_box", E0 - 5, N0 + 100)));
        Assert.True(w.E < E0 - 3.5 && w.FaceE > 0.99);
    }

    [Fact]
    public void NothingStandsOnACarriageway_NorFarFromAnyKerb_NorOnTheCentreline()
    {
        // a side road 6 m wide joins from the east at n = 150; a box mapped on the main road by its mouth snaps behind the east kerb,
        // into the side road's carriageway, so it moves along the kerb clear of it
        var roads = Road().Add([[E0, N0 + 150], [E0 + 60, N0 + 150]], 3, 1);
        var corner = Assert.Single(Place(roads, Zones(), new StreetItem("post_box", E0 + 2.5, N0 + 152.9)));
        Assert.False(roads.Near(corner.E, corner.N, StreetFurniture.Spec("post_box").RadiusM));
        Assert.Empty(Place(Road(), Zones(), new StreetItem("post_box", E0 + 20, N0 + 100)));    // 16.5 m from the kerb: off any street
        Assert.Empty(Place(Road(), Zones(), new StreetItem("bus_stop", E0 + 0.1, N0 + 100))); // mapped on the road: no side to stand on
        foreach (var p in Place(roads, Zones(), new StreetItem("post_box", E0 + 5, N0 + 40), new StreetItem("sign", E0 - 4, N0 + 60, Sign: "30")))
            Assert.False(roads.Near(p.E, p.N, StreetFurniture.Spec(p.Model == "pillar-box" ? "post_box" : "sign").RadiusM));
    }

    [Fact]
    public void FurnitureSlidesAlongTheKerbOutOfACrossingMouth()
    {
        var z = Zones(Plain);
        Assert.True(z.InMouth(E0 + 4.2, N0 + 200.5, 0.3));            // behind the kerb, in the dropped kerb's mouth
        Assert.True(z.InMouth(E0 + 6.4, N0 + 199, 0.3));              // the blister behind it (the line's end + 2 m)
        Assert.False(z.InMouth(E0 + 4.2, N0 + 202.5, 0.3));
        Assert.False(z.InMouth(E0 + 9.5, N0 + 200, 0.3));             // well back on the footway
        var p = Assert.Single(Place(Road(), z, new StreetItem("post_box", E0 + 5, N0 + 200.2)));
        Assert.False(z.InMouth(p.E, p.N, StreetFurniture.Spec("post_box").RadiusM));
        Assert.InRange(Math.Abs(p.N - (N0 + 200)), CrossingZones.MouthHalfM, CrossingZones.MouthHalfM + 1.5);
    }

    [Fact]
    public void ABusStopKeepsOutOfAControlledCrossingsZigZags_ButOnlyOnTheRoadItCrosses()
    {
        var z = Zones(Zebra);
        Assert.True(z.InZigZag(E0 + 4, N0 + 212, 0.3, 0, 1));         // 12 m along the crossed road
        Assert.False(z.InZigZag(E0 + 4, N0 + 212, 0.3, 1, 0));        // a road running along the crossing's line is not crossed by it
        Assert.False(Zones(Plain).InZigZag(E0 + 4, N0 + 212, 0.3, 0, 1)); // an uncontrolled crossing has none
        var flags = Place(Road(), z, new StreetItem("bus_stop", E0 + 5, N0 + 205));
        var flag = Assert.Single(flags, p => p.Model == "bus-stop-flag");
        Assert.True(Math.Abs(flag.N - (N0 + 200)) > CrossingZones.ZigReachM("zebra"));
        Assert.True(Math.Abs(flag.N - (N0 + 200)) < CrossingZones.ZigReachM("zebra") + 2);
    }

    [Fact]
    public void AShelteredStopGetsAShelterBesideItsFlag_SetBackFurther()
    {
        var ps = Place(Road(), Zones(), new StreetItem("bus_stop", E0 + 6, N0 + 100, Shelter: 1));
        var flag = Assert.Single(ps, p => p.Model == "bus-stop-flag");
        var shelter = Assert.Single(ps, p => p.Model == "bus-shelter");
        Assert.True(shelter.E > flag.E);
        Assert.InRange(Math.Abs(shelter.N - flag.N), 2, 4);
        Assert.Equal(-1, shelter.FaceE, 6);   // open to the road
        Assert.DoesNotContain(Place(Road(), Zones(), new StreetItem("bus_stop", E0 + 6, N0 + 100)), p => p.Model == "bus-shelter");
    }

    [Fact]
    public void ARackOrADockIsModulesAlongTheKerb_ByCapacity()
    {
        var racks = Place(Road(), Zones(), new StreetItem("bicycle_parking", E0 + 5, N0 + 100, Cap: 14));
        Assert.Equal(3, racks.Count(p => p.Model == "cycle-stands"));
        Assert.All(racks, p => Assert.Equal(racks[0].E, p.E, 6));        // one row, along the kerb
        var docks = Place(Road(), Zones(), new StreetItem("bicycle_rental", E0 + 5, N0 + 100, Cap: 100));
        Assert.Equal(StreetFurniture.Spec("bicycle_rental").MaxModules, docks.Count);
        var ns = docks.Select(p => p.N).Order().ToArray();
        Assert.All(ns.Zip(ns.Skip(1)), q => Assert.Equal(StreetFurniture.Spec("bicycle_rental").ModuleM, q.Second - q.First, 6));
        Assert.Single(Place(Road(), Zones(), new StreetItem("bicycle_parking", E0 + 5, N0 + 100)));   // no capacity: one
    }

    [Fact]
    public void ASignFacesItsMappedTrafficOrTheNearestApproach()
    {
        // face = bearing the face looks along: pi faces south, toward traffic coming north
        var s = Assert.Single(Place(Road(), Zones(), new StreetItem("sign", E0 - 6, N0 + 100, Sign: "no_entry", Face: Math.PI)));
        Assert.Equal("sign-no-entry", s.Model);
        Assert.Equal((0, -1), (Math.Round(s.FaceE, 6), Math.Round(s.FaceN, 6)));
        var t = Assert.Single(Place(Road(), Zones(), new StreetItem("sign", E0 - 6, N0 + 100, Sign: "one_way")));
        Assert.Equal((0d, -1d), (t.FaceE, t.FaceN));
        var speed = Assert.Single(Place(Road(), Zones(), new StreetItem("sign", E0 + 6, N0 + 100, Sign: "20")));
        Assert.Equal((0d, 1d), (speed.FaceE, speed.FaceN));
        Assert.Empty(Place(Road(), Zones(), new StreetItem("sign", E0 - 6, N0 + 100, Sign: "give_way")));   // a sign the kit has no model for
    }

    [Fact]
    public void TheSameKindKeepsItsSpacing_AndFreeHasTheLastWord()
    {
        var two = Place(Road(), Zones(), new StreetItem("post_box", E0 + 5, N0 + 100), new StreetItem("post_box", E0 + 5, N0 + 104));
        Assert.Single(two);
        Assert.Equal(2, Place(Road(), Zones(), new StreetItem("post_box", E0 + 5, N0 + 100), new StreetItem("post_box", E0 + 5, N0 + 130)).Count);
        Assert.Empty(StreetFurniture.Place([new StreetItem("post_box", E0 + 5, N0 + 100)], Road(), Zones(), (_, _, _) => false));
        // the spacing runs along a kerb: a one-way street's no-entry pair, one each side of a 4 m carriageway (5.2 m apart), both stand
        var pair = Place(Road(4), Zones(), new StreetItem("sign", E0 - 3, N0 + 100, Sign: "no_entry", Face: Math.PI),
            new StreetItem("sign", E0 + 3, N0 + 100, Sign: "no_entry", Face: Math.PI));
        Assert.Equal([-1, 1], pair.Select(p => Math.Sign(p.E - E0)).Order());
        Assert.Single(Place(Road(4), Zones(), new StreetItem("sign", E0 + 3, N0 + 100, Sign: "no_entry"), new StreetItem("sign", E0 + 3, N0 + 101, Sign: "no_entry")));
    }

    [Fact]
    public void DifferentKindsKeepClearOfEachOther()
    {
        // worldbuild derives a one-way entry sign and a parking sign at the same spot: one post each, never two plates on one
        var signs = Place(Road(), Zones(), new StreetItem("sign", E0 - 6, N0 + 100, Sign: "one_way"), new StreetItem("sign", E0 - 6, N0 + 100, Sign: "parking"));
        var r = StreetFurniture.Spec("sign").RadiusM;
        Assert.True(signs.Count == 1 || double.Hypot(signs[0].E - signs[1].E, signs[0].N - signs[1].N) >= 2 * r);
        // a sign mapped by a rack's end keeps clear of the whole rack, not just its centre
        var rack = StreetFurniture.Spec("bicycle_parking");
        var ps = Place(Road(), Zones(), new StreetItem("bicycle_parking", E0 + 5, N0 + 100), new StreetItem("sign", E0 + 5, N0 + 100.6, Sign: "parking"));
        var stands = Assert.Single(ps, p => p.Model == "cycle-stands");
        var sign = Assert.Single(ps, p => p.Model == "sign-parking");
        var along = Math.Max(0, Math.Abs(sign.N - stands.N) - rack.HalfLenM);
        Assert.True(double.Hypot(sign.E - stands.E, along) >= rack.RadiusM + r);
    }

    [Fact]
    public void APieceKeepsClearOfALandmarksFace_AndNeverStandsInsideABuilding()
    {
        // a building 1.5 m behind the east kerb (E0 + 3.5) from N0 + 80 to N0 + 100.5, a parking sign mapped on its wall at N0 + 100
        double[][] outline = [[E0 + 5, N0 + 80], [E0 + 5, N0 + 100.5], [E0 + 20, N0 + 100.5], [E0 + 20, N0 + 80]];
        var item = new StreetItem("sign", E0 + 5, N0 + 100, Sign: "parking");
        List<StreetPlacement> At(double[][] footprint, double face) =>
            StreetFurniture.Place([item], Road(), Zones(), StreetFurniture.ClearOfBuildings([(footprint, face)]));
        foreach (var face in new[] { 0, StreetFurniture.LandmarkFaceM })   // 0.9 m from the outline: clear of a plain or 0.3 m proud face
            Assert.Equal(N0 + 100, Assert.Single(At(outline, face)).N, 6);
        var sign = Assert.Single(At(outline, 1.0));                // a landmark's face 1 m proud: along the kerb, past its corner
        var r = StreetFurniture.Spec("sign").RadiusM;
        var gap = double.Hypot(sign.E - (E0 + 5), Math.Max(0, sign.N - (N0 + 100.5)));
        Assert.True(gap >= r + 1.0 + StreetFurniture.BuildingClearM - 1e-9, $"{gap}");
        Assert.InRange(sign.N - (N0 + 100), 1.5, StreetFurniture.Spec("sign").SlideM);
        // a building over the whole footway, its outline 0.1 m behind the kerb: the footway spot is half a metre inside it, not free
        Assert.Empty(At([[E0 + 3.6, N0 + 80], [E0 + 3.6, N0 + 120], [E0 + 20, N0 + 120], [E0 + 20, N0 + 80]], 0));
    }

    [Fact]
    public void ALandmarkStandingFurtherProud_KeepsAPieceFurtherOff()
    {
        // a landmark's outline 2.5 m behind the east kerb (E0 + 3.5), a post box mapped against it: 0.75 m behind the kerb it stands 1.75 m
        // from the outline, clear of a 0.3 m face; South Africa House's entrance base stands 2.37 m proud, so that spot is not free there
        double[][] outline = [[E0 + 6, N0 + 80], [E0 + 6, N0 + 120], [E0 + 30, N0 + 120], [E0 + 30, N0 + 80]];
        var box = new StreetItem("post_box", E0 + 5.5, N0 + 100);
        var r = StreetFurniture.Spec("post_box").RadiusM;
        bool Free(double face) => StreetFurniture.ClearOfBuildings([(outline, face)])(E0 + 3.5 + StreetFurniture.Spec("post_box").SetbackM, N0 + 100, r);
        Assert.True(Free(0));
        Assert.True(Free(StreetFurniture.LandmarkFaceM));
        Assert.False(Free(2.37));
        Assert.Single(StreetFurniture.Place([box], Road(), Zones(), StreetFurniture.ClearOfBuildings([(outline, StreetFurniture.LandmarkFaceM)])));
        Assert.Empty(StreetFurniture.Place([box], Road(), Zones(), StreetFurniture.ClearOfBuildings([(outline, 4.2)])));   // no room along its kerb
    }

    [Theory]
    [InlineData("london_p1", "osm-30734455", true, 2.37)]          // South Africa House: its entrance base
    [InlineData("london_p1", "osm-30734455", false, 0)]            // its GLB missing: the OSM building is drawn, a plain building
    [InlineData("london_p1", "osm-5983916", true, 0.3)]            // the mosque: within LandmarkFaceM
    [InlineData("london_p1", "osm-107176545", false, 2.9)]         // Park Crescent East's colonnade (a Regent's model, whatever the heroes)
    [InlineData("regents_park", "osm-107176545", false, 2.9)]
    [InlineData("london_p1", "osm-684901994", false, 0.3)]         // Clarence Gate Lodge
    [InlineData("london_p1", "osm-1", true, 0)]
    public void FaceM_TheModelStandingOnTheBuilding_ElseAPlainBuilding(string area, string id, bool heroes, double face)
    {
        const string regents = """
            {"dir": "res://r/", "assets": [{"name": "park-crescent-east", "replaces": ["osm-107176545"], "site": {"e": 1, "n": 2}},
             {"name": "clarence-gate-lodge", "replaces": ["osm-684901994"], "site": {"e": 1, "n": 2}}]}
            """;
        IReadOnlySet<string> all = heroes ? new HashSet<string> { "south-africa-house", "london-central-mosque" } : new HashSet<string>();
        Assert.Equal(face, StreetFurniture.FaceM(area, id, all, RegentsSet.Parse(regents, _ => true)));
    }

    [Fact]
    public void ARailingKeepsOffCumberlandTerracesArches_FurtherThanTheStreetKit()
    {
        // the arches between Cumberland Terrace's blocks stand 6.42 m proud at railing height, its porticos 3.5 m (the street kit's FaceM):
        // OSM's railings across the arches kept their middles 5.2-5.4 m out, through the arch feet
        const string regents = """
            {"dir": "res://r/", "assets": [{"name": "cumberland-terrace", "replaces": ["osm-26709978"], "site": {"e": 1, "n": 2}}]}
            """;
        var set = RegentsSet.Parse(regents, _ => true);
        double[][] block = [[E0, N0], [E0, N0 + 40], [E0 + 20, N0 + 40], [E0 + 20, N0]];
        var kit = StreetFurniture.ClearOfBuildings([(block, StreetFurniture.FaceM("regents_park", "osm-26709978", new HashSet<string>(), set))]);
        var rail = StreetFurniture.ClearOfBuildings(StreetFurniture.RailOutlines("regents_park", "osm-26709978", block, new HashSet<string>(), set));
        Assert.True(kit(E0 - 5.4, N0 + 20, 0));
        Assert.False(rail(E0 - 5.4, N0 + 20, 0));
        Assert.True(rail(E0 - 6.7, N0 + 20, 0));
        Assert.Empty(StreetFurniture.RailOutlines("regents_park", "osm-1", block, new HashSet<string>(), set));   // a plain building
    }

    [Fact]
    public void ARailingKeepsOffApsleyHousesForecourtScreens_NotItsEastElevation()
    {
        // osm-120316250 and OSM fence 875842742 east of it, 3.5-8 m out: it passes the forecourt's SE gate pier (apsley-house.glb's screens
        // and piers stand 5.1-7.7 m proud each side of the portico, the house 0.99 m elsewhere) and runs on along the east elevation, where
        // the model has no railing; the street kit keeps its 7.71 m all round
        double[][] outline = [[528370.4, 179883.6], [528379.1, 179886.7], [528379.7, 179885.1], [528391.4, 179889.5], [528390.7, 179891.5],
            [528399.2, 179894.7], [528398.6, 179896.4], [528400.0, 179896.8], [528394.9, 179905.9], [528399.8, 179907.7], [528394.2, 179922.2],
            [528383.4, 179918.0], [528385.2, 179913.2], [528372.5, 179908.6], [528370.7, 179913.4], [528360.6, 179909.8]];
        IReadOnlySet<string> heroes = new HashSet<string> { "apsley-house" };
        var rail = StreetFurniture.ClearOfBuildings(StreetFurniture.RailOutlines("london_p1", "osm-120316250", outline, heroes, RegentsSet.Empty));
        Assert.Equal(7.71, StreetFurniture.FaceM("london_p1", "osm-120316250", heroes, RegentsSet.Empty));
        Assert.False(rail(528401.8, 179887.7, 0));     // the fence's section through the SE pier
        Assert.True(rail(528402.6, 179888.5, 0));      // the next one's end, 0.4 m past the pier
        Assert.True(rail(528404.43, 179893.55, 0));    // 5.3 m in front of the east elevation
        Assert.True(rail(528402.78, 179900.2, 0));     // 4.1 m
        Assert.False(rail(528399.8, 179907.7, 0));     // where it meets the house
        Assert.False(rail(528375.25, 179877.75, 0));   // the fence west of the portico, through its SW screen
        Assert.True(rail(528369.8, 179878.8, 0));      // and on to the SW pier, clear of the model
    }

    [Fact]
    public void ApsleyGate_KeepsAPieceOffItsPiersBases_SouthOfTheMonumentBand()
    {
        // 0.17's cycle-stand modules pressed 0.30 and 0.40 m into the east and central piers (their ends, r 0.6; apsley-gate.glb)
        Assert.True(StreetFurniture.ByApsleyGate(528354.86, 179876.74, 0.6));
        Assert.True(StreetFurniture.ByApsleyGate(528337.51, 179869.34, 0.6));
        // their other modules, 2.4 m clear, and a piece by an arch's opening (between two bases: InMonument's band alone)
        Assert.False(StreetFurniture.ByApsleyGate(528356.10, 179873.80, 0.6));
        Assert.False(StreetFurniture.ByApsleyGate(528338.60, 179866.30, 0.6));
        Assert.False(StreetFurniture.ByApsleyGate(528339.0, 179870.9, 0.3));
        // the central west pier's base reaches 1.94 m south of the band: a piece r off it by a corner is kept off, by more is clear
        double c = 1 / double.Hypot(1, .364), s = .364 * c;
        (double E, double N) At(double u, double v) => (528310 + u * c - v * s, 179861 + u * s + v * c);
        var (e, n) = At(26.54 - .4, -1.94 - .4);
        Assert.True(StreetFurniture.ByApsleyGate(e, n, 0.6));      // 0.57 m off its corner
        (e, n) = At(26.54 - .6, -1.94 - .6);
        Assert.False(StreetFurniture.ByApsleyGate(e, n, 0.6));     // 0.85 m
    }

    [Fact]
    public void APieceWithNoRoomByTheKerb_MappedOnAPedestrianStreet_StandsOnItsPavingBesideItsNode()
    {
        // a 4 m carriageway ending at N0 + 100, a 4 m pedestrian street carrying on north, a landmark's outline 3 m west of both (OSM:
        // Northumberland Street's paved end beside Grand Buildings), and cycle stands mapped 0.5 m off that outline
        var roads = new LineIndex().Add([[E0, N0], [E0, N0 + 100]], 2, 0);
        var paved = new LineIndex().Add([[E0, N0 + 100], [E0, N0 + 200]], 2, 1);
        var free = StreetFurniture.ClearOfBuildings([([[E0 - 20, N0], [E0 - 20, N0 + 200], [E0 - 3, N0 + 200], [E0 - 3, N0]], StreetFurniture.LandmarkFaceM)]);
        var item = new StreetItem("bicycle_parking", E0 - 2.5, N0 + 104);
        Assert.Empty(StreetFurniture.Place([item], roads, Zones(), free));          // by the kerb its footway is inside the landmark
        var p = Assert.Single(StreetFurniture.Place([item], roads, Zones(), free, paved: paved));
        var spec = StreetFurniture.Spec("bicycle_parking");
        Assert.InRange(p.E - (E0 - 3), spec.RadiusM + StreetFurniture.LandmarkFaceM + StreetFurniture.BuildingClearM, 2.5);   // clear, on its side
        Assert.InRange(p.N, N0 + 104 - spec.SlideM, N0 + 104 + spec.SlideM);
        Assert.False(roads.Near(p.E, p.N, spec.RadiusM));
        Assert.Equal((1, 0), (Math.Round(p.FaceE, 6), Math.Round(p.FaceN, 6)));     // facing across the street
        // a piece with room by a kerb stands there, and off the paving: a post box mapped in a pedestrian street's mouth slides out of it
        var mouth = new LineIndex().Add([[E0, N0 + 150], [E0 + 60, N0 + 150]], 2, 1);
        var box = Assert.Single(StreetFurniture.Place([new StreetItem("post_box", E0 + 5, N0 + 151)], Road(), Zones(), (_, _, _) => true, paved: mouth));
        Assert.Equal(E0 + 3.5 + StreetFurniture.Spec("post_box").SetbackM, box.E, 6);
        Assert.False(mouth.Near(box.E, box.N, StreetFurniture.Spec("post_box").RadiusM));
    }

    [Fact]
    public void APostBoxBesideALampMovesAlongTheKerb()
    {
        // a street lamp (0.35 m base) at kerb + 0.6 m, where free() says no; the box mapped beside it slides clear
        double le = E0 + 3.5 + 0.6, ln = N0 + 100, box = StreetFurniture.Spec("post_box").RadiusM;
        var p = Assert.Single(StreetFurniture.Place([new StreetItem("post_box", E0 + 5, N0 + 100)], Road(), Zones(),
            (e, n, rr) => double.Hypot(e - le, n - ln) >= rr + 0.35));
        Assert.NotEqual(N0 + 100, p.N, 3);
        Assert.True(double.Hypot(p.E - le, p.N - ln) >= box + 0.35);
        // a lamp between a dock's centre and its end: the dock is tested along its whole length, not at its ends and centre alone
        var dock = StreetFurniture.Spec("bicycle_rental");
        double de = E0 + 3.5 + dock.SetbackM, dn = N0 + 101.3;
        var d = Assert.Single(StreetFurniture.Place([new StreetItem("bicycle_rental", E0 + 5, N0 + 100)], Road(), Zones(),
            (e, n, rr) => double.Hypot(e - de, n - dn) >= rr + 0.35));
        Assert.True(double.Hypot(d.E - de, Math.Max(0, Math.Abs(d.N - dn) - dock.HalfLenM)) >= dock.RadiusM + 0.35 - 0.03);
    }

    [Fact]
    public void ADockStandsWholeOutOfACrossingMouthNotJustItsCentre()
    {
        // a 6 m dock mapped 3 m from a zebra: its centre alone would clear the mouth, its end would stand in it
        var dock = Assert.Single(Place(Road(), Zones(Zebra), new StreetItem("bicycle_rental", E0 + 5, N0 + 203.5)));
        var spec = StreetFurniture.Spec("bicycle_rental");
        Assert.True(Math.Abs(dock.N - (N0 + 200)) - spec.HalfLenM >= CrossingZones.MouthHalfM + spec.RadiusM);
    }

    [Fact]
    public void EveryPlacedPieceIsReportedWithItsCapsule()
    {
        // what the street kit stands goes to took (its ends along the kerb and its radius), so the high-street dressing keeps off it
        var took = new List<((double E, double N) A, (double E, double N) B, double R)>();
        var placed = StreetFurniture.Place([new StreetItem("bus_stop", E0 + 5, N0 + 100, Shelter: 1), new StreetItem("bicycle_rental", E0 + 5, N0 + 160, Cap: 12)],
            Road(), Zones(), (_, _, _) => true, took: (a, b, r) => took.Add((a, b, r)));
        Assert.Equal(placed.Count, took.Count);
        Assert.Contains(placed, p => p.Model == "bus-shelter");
        for (var i = 0; i < placed.Count; i++)
        {
            var (a, b, r) = took[i];
            Assert.Equal((placed[i].E, placed[i].N), (Math.Round((a.E + b.E) / 2, 6), Math.Round((a.N + b.N) / 2, 6)));
            var half = double.Hypot(b.E - a.E, b.N - a.N) / 2;
            var spec = placed[i].Model switch { "bus-shelter" => (1.5, 0.75), "bus-stop-flag" => (0, StreetFurniture.Spec("bus_stop").RadiusM),
                _ => (StreetFurniture.Spec("bicycle_rental").HalfLenM, StreetFurniture.Spec("bicycle_rental").RadiusM) };
            Assert.Equal(spec, (Math.Round(half, 6), r));
        }
    }

    [Theory]
    [InlineData(0.0, false)]               // faces north, along the ridden road: it would gate the rider's lane
    [InlineData(Math.PI, false)]           // faces south: the same
    [InlineData(Math.PI / 6, false)]       // 30 degrees off the road's line
    [InlineData(3 * Math.PI / 2, true)]    // faces west across the road: a side road's mouth, kept
    [InlineData(Math.PI / 3, true)]        // 60 degrees off: across
    public void ANoEntrySignGatingARiddenRoadIsLeftOut(double face, bool kept)
    {
        var ridden = Road();
        var item = new StreetItem("sign", E0 + 5, N0 + 100, Sign: "no_entry", Face: face);
        Assert.Equal(kept ? 1 : 0, StreetFurniture.Place([item], Road(), Zones(), (_, _, _) => true, ridden).Count);
        Assert.Single(Place(Road(), Zones(), item));   // no ridden road: placed
        // a one-way sign facing the rider is kept (it does not bar the lane); a no-entry sign on a road nobody rides is kept
        Assert.Single(StreetFurniture.Place([item with { Sign = "one_way" }], Road(), Zones(), (_, _, _) => true, ridden));
        var far = new LineIndex().Add([[E0 + 30, N0], [E0 + 30, N0 + 400]], 3.5, 0);
        Assert.Single(StreetFurniture.Place([item], Road(), Zones(), (_, _, _) => true, far));
    }

    [Fact]
    public void AKerbLampNeverStandsBesideAStandRowOrNearItsEnds()
    {
        // A row of stands along the kerb from (0, 0) to (2.6, 0), the basket lamps 1.57 m in front of it (Oxford Street at route m5917:
        // the lamp's baskets 1.1 m past the row's end).
        (double E, double N) a = (E0, N0), b = (E0 + 2.6, N0);
        Assert.True(StreetFurniture.InRowGap(E0 + 1.0, N0 - 1.57, a, b));     // in front of the row
        Assert.True(StreetFurniture.InRowGap(E0 - 1.98, N0 - 1.57, a, b));    // the Oxford Street lamp
        Assert.True(StreetFurniture.InRowGap(E0 + 2.6 + 2.3, N0 - 1.57, a, b)); // its baskets 1.4 m past the end
        Assert.False(StreetFurniture.InRowGap(E0 + 2.6 + 2.5, N0 - 1.57, a, b)); // 1.6 m: clear
        Assert.False(StreetFurniture.InRowGap(E0 - 2.5, N0 - 1.57, a, b));
        Assert.False(StreetFurniture.InRowGap(E0 + 1.0, N0 - 10, a, b));      // the far kerb's lamp
    }
}

public class StreetFurnitureModelsTests
{
    [Fact] // the menu flyover reads these models' surfaces before it streams (StreetKit.Warm)
    public void Models_AreEveryPieceThePlacementCanChoose()
    {
        Assert.Superset(new HashSet<string> { "bus-shelter", "bus-stop-flag", "cycle-hire-dock", "cycle-stands", "pillar-box", "sign-20-mph", "sign-30-mph",
            "sign-cycle-route", "sign-no-entry", "sign-one-way", "sign-parking" }, StreetFurniture.Models.ToHashSet());
        // furniture 1.4: the rules' and the v2 kinds' models (StreetRules.AllModels), every one a frozen name or a stand-in the kit has
        var frozen = File.ReadAllText(Path.Combine(RepoHygieneTests.Root(), "docs/art/street-furniture-names.md"));
        var kit = string.Join("\n", Directory.GetFiles(Path.Combine(RepoHygieneTests.Root(), "game/assets/manifest"), "*.json").Select(File.ReadAllText));
        Assert.All(StreetRules.AllModels, m => Assert.True(frozen.Contains($"`{m}`") || kit.Contains($"\"{m}\""), m));
    }
}

/// <summary>The street kit on the built london_p1 world, StreetKit.Chunk's Core part: OSM's items in each chunk, snapped to the network's
/// carriageways (The Mall at its modelled width) and the chunk's own, kept off its roads, crossings and buildings (not off the trees,
/// footpaths, monuments and generated kerbside furniture the game also keeps them off, so the game places a few fewer).</summary>
public class LondonStreetKitTests
{
    static string Root => Path.GetFullPath(Path.Combine(London.Dir, "..", "..", ".."));

    // each placed piece's capsule (BNG), with its chunk's buildings
    static List<((double E, double N) A, (double E, double N) B, double R, Building[] Buildings)> Place(Func<string, double> face)
    {
        var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")));
        var markings = MarkingsData.Parse(File.ReadAllText(Path.Combine(London.Dir, "markings.json")));
        var items = StreetFurnitureData.Parse(File.ReadAllText(Path.Combine(London.Dir, "street_furniture.json"))).Items;
        var edges = London.Data.Value.World.Graph!.Edges;
        var pieces = new List<((double E, double N), (double E, double N), double, Building[])>();
        foreach (var c in ix.Chunks)
        {
            bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
            var mine = items.Where(i => Inside(i.E, i.N)).ToList();
            if (mine.Count == 0) continue;
            var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", c.Id, "world.json")));
            LineIndex carriageways = new(), all = new(), ridden = new(), paved = new();
            foreach (var e in edges)
            {
                var half = (e.Id == "the-mall" ? NearbySite.MallWidth(e.WidthM, 400) : e.WidthM) / 2;
                double[][] pts = [.. e.Points.Select(p => new[] { p.E, p.N })];
                carriageways.Add(pts, half); all.Add(pts, half); ridden.Add(pts, half);
            }
            foreach (var r in chunk.Roads.Where(r => !r.Rideable && r.Points.Length >= 2))
            {
                var half = (r.WidthM > 0 ? r.WidthM : 6) / 2;
                var dash = r.Id.LastIndexOf('-');   // RoadMarks.WayId: a chunk's piece of a way
                var way = markings.Way(dash > 4 && r.Id.StartsWith("osm-") && r.Id.IndexOf('-', 4) == dash ? r.Id[..dash] : r.Id);
                (way.Hw == "pedestrian" ? paved : all).Add(r.Points, half);
                if (RoadMarkings.Carriageway(way)) carriageways.Add(r.Points, half);
            }
            var buildings = StreetFurniture.ClearOfBuildings(chunk.Buildings.Select(b => (b.Footprint, face(b.Id))));
            StreetFurniture.Place(mine, carriageways, new CrossingZones(markings), (e, n, r) => Inside(e, n) && !all.Near(e, n, r) && buildings(e, n, r),
                ridden, (a, b, r) => pieces.Add((a, b, r, chunk.Buildings)), paved);
        }
        return pieces;
    }

    static double SegDist((double E, double N) a, (double E, double N) b, double e, double n)
    {
        double de = b.E - a.E, dn = b.N - a.N, len2 = de * de + dn * dn;
        var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - a.E) * de + (n - a.N) * dn) / len2, 0, 1);
        return double.Hypot(e - a.E - de * t, n - a.N - dn * t);
    }

    [LondonData]
    public void NoPieceStandsInALandmarksProudFront_AndTheAllowancesLoseNoOsmItem()
    {
        var heroes = HeritageSite.Parse(File.ReadAllText(Path.Combine(Root, "game/assets/manifest/heritage.json"))).Sites.Select(s => s.Name).ToHashSet();
        var regents = RegentsSet.Parse(File.ReadAllText(Path.Combine(Root, "game/assets/manifest/regents.json")), _ => true);
        double Face(string id) => StreetFurniture.FaceM("london_p1", id, heroes, regents);
        var now = Place(Face);
        // 0.17: only the heroes were landmarks, kept 0.6 m off a face 0.3 m proud of their outlines
        var before = Place(id => NearbySite.Replaces("london_p1", id, heroes) ? 0.8 : 0);
        Assert.True(now.Count > 1000, $"{now.Count}");
        Assert.True(now.Count >= before.Count, $"{before.Count} -> {now.Count}");   // some slide along their kerb, none is left out
        var near = 0;
        foreach (var (a, b, r, buildings) in now)
            foreach (var bld in buildings)
                if (Face(bld.Id) is var face and > 0)
                {
                    var fp = bld.Footprint;
                    var len = double.Hypot(b.E - a.E, b.N - a.N);
                    var gap = Enumerable.Range(0, (int)(len / .05) + 1).Select(k => len == 0 ? a : (E: a.E + (b.E - a.E) * k * .05 / len, N: a.N + (b.N - a.N) * k * .05 / len))
                        .Min(p => Enumerable.Range(0, fp.Length).Min(i => SegDist((fp[i][0], fp[i][1]), (fp[(i + 1) % fp.Length][0], fp[(i + 1) % fp.Length][1]), p.E, p.N)));
                    if (gap < r + face + 3) near++;
                    // BuildingClearM off its proud face, less what Place's samples along a piece (SampleM apart) may let an outline's corner in
                    Assert.True(gap >= r + face + StreetFurniture.BuildingClearM - StreetFurniture.SampleM * StreetFurniture.SampleM / 8 / r,
                        $"a piece at ({a.E:0.0}, {a.N:0.0}) stands {gap:0.00} m off {bld.Id}, {face} m proud");
                }
        Assert.True(near >= 10, $"{near}");   // the test sees the landmarks' street kit (Trafalgar Square's, Park Crescent's, ...)
    }
}
