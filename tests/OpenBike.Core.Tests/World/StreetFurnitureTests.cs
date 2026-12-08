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
    public void ASignFacesItsTraffic_OrTheRoadWhenOsmSaysNothing()
    {
        // face = bearing the face looks along: pi faces south, toward traffic coming north
        var s = Assert.Single(Place(Road(), Zones(), new StreetItem("sign", E0 - 6, N0 + 100, Sign: "no_entry", Face: Math.PI)));
        Assert.Equal("sign-no-entry", s.Model);
        Assert.Equal((0, -1), (Math.Round(s.FaceE, 6), Math.Round(s.FaceN, 6)));
        var t = Assert.Single(Place(Road(), Zones(), new StreetItem("sign", E0 - 6, N0 + 100, Sign: "one_way")));
        Assert.Equal(1, t.FaceE, 6);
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
        List<StreetPlacement> At(double[][] footprint, bool landmark) =>
            StreetFurniture.Place([item], Road(), Zones(), StreetFurniture.ClearOfBuildings([(footprint, landmark)]));
        var plain = Assert.Single(At(outline, false));             // 0.9 m from a plain building's outline: where its node is
        Assert.Equal(N0 + 100, plain.N, 6);
        var sign = Assert.Single(At(outline, true));               // a landmark's face stands up to 0.3 m proud: along the kerb, 0.6 m clear
        var r = StreetFurniture.Spec("sign").RadiusM;
        var gap = double.Hypot(sign.E - (E0 + 5), Math.Max(0, sign.N - (N0 + 100.5)));
        Assert.True(gap >= r + StreetFurniture.LandmarkFaceM + StreetFurniture.LandmarkClearM - 1e-9, $"{gap}");
        Assert.InRange(sign.N - (N0 + 100), 0.5, StreetFurniture.Spec("sign").SlideM);
        Assert.Equal(0.6, StreetFurniture.LandmarkClearM);
        // a building over the whole footway, its outline 0.1 m behind the kerb: the footway spot is half a metre inside it, not free
        Assert.Empty(At([[E0 + 3.6, N0 + 80], [E0 + 3.6, N0 + 120], [E0 + 20, N0 + 120], [E0 + 20, N0 + 80]], false));
    }

    [Fact]
    public void APieceWithNoRoomByTheKerb_MappedOnAPedestrianStreet_StandsOnItsPavingBesideItsNode()
    {
        // a 4 m carriageway ending at N0 + 100, a 4 m pedestrian street carrying on north, a landmark's outline 3 m west of both (OSM:
        // Northumberland Street's paved end beside Grand Buildings), and cycle stands mapped 0.5 m off that outline
        var roads = new LineIndex().Add([[E0, N0], [E0, N0 + 100]], 2, 0);
        var paved = new LineIndex().Add([[E0, N0 + 100], [E0, N0 + 200]], 2, 1);
        var free = StreetFurniture.ClearOfBuildings([([[E0 - 20, N0], [E0 - 20, N0 + 200], [E0 - 3, N0 + 200], [E0 - 3, N0]], true)]);
        var item = new StreetItem("bicycle_parking", E0 - 2.5, N0 + 104);
        Assert.Empty(StreetFurniture.Place([item], roads, Zones(), free));          // by the kerb its footway is inside the landmark
        var p = Assert.Single(StreetFurniture.Place([item], roads, Zones(), free, paved: paved));
        var spec = StreetFurniture.Spec("bicycle_parking");
        Assert.InRange(p.E - (E0 - 3), spec.RadiusM + StreetFurniture.LandmarkFaceM + StreetFurniture.LandmarkClearM, 2.5);   // clear, on its side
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
