using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class RoadMarkingsTests
{
    const double E0 = 529000, N0 = 180000;
    static readonly WayTags Street = new(Hw: "residential");

    // A straight road heading north from (E0, N0), points every 2 m at h = 10: s = metres north, offset + = east (right of travel).
    static MarkRoad Road(double length = 200, double width = 7, WayTags? tags = null, bool rev = false, string id = "r", bool edge = false) =>
        new(id, [.. Enumerable.Range(0, (int)(length / 2) + 1).Select(k => new[] { E0, N0 + 2.0 * k, 10 })], width,
            [new MarkSpan(0, tags ?? Street, rev)], 0, EdgeLines: edge);

    static Carriageways Index(MarkRoad r, params (double[][] Pts, double Width)[] others)
    {
        var ix = new Carriageways().Add(r.Tag, r.Points, r.WidthM / 2, RoadMarkings.RankOf(r.Spans[0].Tags));
        var k = 99;
        foreach (var (p, w) in others) ix.Add(k++, p, w / 2);
        return ix;
    }

    static MarkingsData Data(string json) => MarkingsData.Parse(json);
    static readonly MarkingsData None = MarkingsData.Empty;

    [Theory]
    [InlineData(1, Up.Ahead)]
    [InlineData(-1, Up.Back)]
    public void RoundaboutArrowsFollowTheGameLoop(int dir, Up up)
    {
        var r = Road(length: 40, tags: new WayTags(Hw: "primary", Lanes: 2, TurnF: "left|through"), rev: true)
            with { RoundaboutDir = dir };
        var arrows = RoadMarkings.Place(r, None, Index(r)).Marks.Where(m => m.Glyph == Glyph.Ahead).ToArray();
        Assert.Equal(2, arrows.Length);
        Assert.All(arrows, m => Assert.Equal(up, m.Up));
    }

    [Fact] public void GulliesAvoidCrossingsShortKerbsAndCycleDividers()
    {
        var drains = RoadMarkings.Gullies([new(0, 72, -1, [19]), new(10, 18, 1, []), new(0, 72, 1, [], 1.7), new(40, 60, 1, [])]);
        Assert.Equal([(54.0, -1), (50.0, 1)], drains);
    }

    [Fact] public void RoadAndPavementPaintsHaveDistinctColours()
    {
        var paints = Enum.GetValues<Paint>();
        Assert.Equal(paints.Length, paints.Select(RoadMarkingMesh.Colour).Distinct().Count());
    }

    [Fact] public void YellowBoxClipsBothDiagonalsAndInterruptsParkingBays()
    {
        var road = Road(tags: Street with { KerbL = "sy", KerbR = "bay" });
        var data = Data("""{"boxes":[[529000,180100],[529000,180001],[529040,180030]]}""");
        var ms = RoadMarkings.Place(road, data, Index(road)).Marks;
        var diagonals = ms.Where(m => m.Paint == Paint.Yellow && Math.Abs(m.S1 - m.S0) > 1e-6 && Math.Abs(m.O1 - m.O0) > 1e-6).ToArray();
        Assert.Contains(diagonals, m => m.O0 < m.O1);
        Assert.Contains(diagonals, m => m.O0 > m.O1);
        Assert.All(diagonals, m => { Assert.InRange(m.S0, 96.5, 103.5); Assert.InRange(m.S1, 96.5, 103.5); });
        var bays = At(ms, 3.5 - RoadMarkings.BayM);
        Assert.NotEmpty(bays);
        Assert.DoesNotContain(bays, m => m.S0 < 100 && m.S1 > 100);
        Assert.NotEmpty(At(ms, -3.5 + RoadMarkings.KerbLine1M));
    }

    static List<Mark> At(List<Mark> ms, double offset, double tol = 0.02) => [.. ms.Where(m => m.Glyph == Glyph.Solid && m.S0 != m.S1 && Math.Abs(m.O0 - offset) < tol && Math.Abs(m.O1 - offset) < tol)];

    [Fact]
    public void PaintFollowsTheChangeOfSlopeInsideADash()
    {
        var r = Road(length: 4) with { Points = [[0, 0, 8], [0, 2, 7.5], [0, 4, 7.4]] };
        var m = RoadMarkingMesh.Build(r, [new(0, 0, 4, 0, .1, Paint.White)], [], 0, 0, .15f, (_, _) => 0);
        Assert.Equal(12, m.Indices.Length);
        Assert.Contains(Enumerable.Range(0, m.Positions.Length / 3), i =>
            Math.Abs(m.Positions[3 * i + 2] + 2) < .001 && Math.Abs(m.Positions[3 * i + 1] - 7.656) < .001);
    }

    [Fact]
    public void AnInsideKerbStopsBeforeItFoldsAcrossItsOwnRoad()
    {
        var r = Road() with { Points = [[0, 0], [0, 20], [1, 21], [2, 21], [4, 19], [4, 0]] };
        var (_, kerbs, _) = RoadMarkings.Place(r, None, Index(r));
        Assert.Contains(kerbs, k => k.Side == -1);
        Assert.DoesNotContain(kerbs, k => k.Side == 1 && k.S0 <= 10 && k.S1 >= 10);
    }

    [Fact]
    public void ACentreLineOf4mDashesAnd5mGapsRunsOnTwoWayRoadsAtLeast5_5mWide()
    {
        var r = Road();
        var (ms, _, _) = RoadMarkings.Place(r, None, Index(r));
        var centre = At(ms, 0);
        Assert.True(centre.Count > 15);
        Assert.All(centre, m => { Assert.Equal(RoadMarkings.LineW, m.W); Assert.InRange(m.S1 - m.S0, 0.5, 4.0001); Assert.Equal(Paint.White, m.Paint); });
        var full = centre.Where(m => m.S1 - m.S0 > 3.99).ToList();
        Assert.All(full.Zip(full.Skip(1)), p => Assert.Equal(9, p.Second.S0 - p.First.S0, 3));
        var narrow = Road(width: 4.5);
        Assert.Empty(At(RoadMarkings.Place(narrow, None, Index(narrow)).Marks, 0));
        var oneway = Road(tags: Street with { Oneway = 1, Lanes = 1 });
        Assert.Empty(At(RoadMarkings.Place(oneway, None, Index(oneway)).Marks, 0));
    }

    [Fact]
    public void LaneLinesSplitTheLanesAndTheCentreLineSitsBetweenTheDirections()
    {
        var r = Road(width: 13, tags: Street with { Hw = "primary", Lanes = 4 });
        var ms = RoadMarkings.Place(r, None, Index(r)).Marks;
        Assert.NotEmpty(At(ms, -3.25)); Assert.NotEmpty(At(ms, 0)); Assert.NotEmpty(At(ms, 3.25));
        var asym = Road(width: 10.5, tags: Street with { Hw = "primary", Lanes = 3, Fwd = 2, Bwd = 1 });
        var am = RoadMarkings.Place(asym, None, Index(asym)).Marks;
        Assert.NotEmpty(At(am, -1.75));                       // the forward lanes' line, left of the centre
        Assert.NotEmpty(At(am, 1.75));                        // the centre: two lanes forward (left), one back
        var (f, b, _) = RoadMarkings.Lanes(asym.Spans[0].Tags, false, 10.5); Assert.Equal((2, 1), (f, b));
        (f, b, _) = RoadMarkings.Lanes(asym.Spans[0].Tags, true, 10.5); Assert.Equal((1, 2), (f, b));   // a reversed way swaps them
    }

    [Fact]
    public void DoubleYellowLinesLieOnTheirKerbAndFollowAReversedWay()
    {
        var r = Road(tags: Street with { KerbR = "dy" });
        var ms = RoadMarkings.Place(r, None, Index(r)).Marks;
        var y1 = At(ms, 3.5 - RoadMarkings.KerbLine1M); var y2 = At(ms, 3.5 - RoadMarkings.KerbLine2M);
        Assert.NotEmpty(y1); Assert.NotEmpty(y2);
        Assert.All(y1.Concat(y2), m => Assert.Equal(Paint.Yellow, m.Paint));
        Assert.DoesNotContain(ms, m => m.Paint == Paint.Yellow && m.O0 < 0);
        var rev = Road(tags: Street with { KerbR = "dr" }, rev: true);
        var rm = RoadMarkings.Place(rev, None, Index(rev)).Marks;
        Assert.Contains(At(rm, -3.5 + RoadMarkings.KerbLine1M), m => m.Paint == Paint.Red);
        Assert.DoesNotContain(rm, m => m.Paint == Paint.Red && m.O0 > 0);
    }

    [Fact]
    public void ASideRoadGivesWayAtTheMajorRoadsKerbWithATriangleAndHazardLineBeforeIt()
    {
        // the side road ends on the centreline of an east-west major road 12 m wide at its north end (s = 200)
        var r = Road(tags: Street with { Giveway = [[E0, N0 + 200]] });
        double[][] major = [[E0 - 100, N0 + 200], [E0 + 100, N0 + 200]];
        var ms = RoadMarkings.Place(r, None, Index(r, (major, 12))).Marks;
        var lines = ms.Where(m => m.S0 == m.S1 && m.W == RoadMarkings.TransverseW).ToList();
        var first = lines.Max(m => m.S0);
        Assert.InRange(first, 193.5, 194.2);                 // the major road's kerb is 6 m back from its centreline
        Assert.Contains(lines, m => Math.Abs(m.S0 - (first - RoadMarkings.GiveWayPairM)) < 1e-6);
        Assert.All(lines, m => { Assert.True(m.O1 <= 0.001); Assert.InRange(m.O1 - m.O0, 0.05, 0.61); });   // across the approach half only, in 0.6 m marks
        var tri = Assert.Single(ms, m => m.Glyph == Glyph.GiveWay);
        Assert.Equal(first - RoadMarkings.TriangleBackM, (tri.S0 + tri.S1) / 2, 3);
        Assert.Equal(Up.Back, tri.Up);                        // its point faces the driver
        Assert.Contains(At(ms, 0), m => m.W == RoadMarkings.HazardW && m.S0 > first - RoadMarkings.HazardM - 1);
        Assert.DoesNotContain(At(ms, 0), m => m.S1 > first);
        Assert.DoesNotContain(At(ms, 0), m => m.W == RoadMarkings.HazardW && m.S1 < first - RoadMarkings.HazardM - 0.01);
    }

    [Fact]
    public void AZebraHasStripesZigZagsGiveWayLinesAndLookRightAtBothKerbs()
    {
        var data = Data("""{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]]}]}""");
        var r = Road(width: 7.2);
        var ms = RoadMarkings.Place(r, data, Index(r)).Marks;
        var stripes = ms.Where(m => m.W == RoadMarkings.StripeW && m.Glyph == Glyph.Solid).ToList();
        Assert.Equal(6, stripes.Count);                       // 0.6 m white, 0.6 m road, across 6.9 m
        Assert.All(stripes, m => { Assert.Equal(98.5, m.S0, 6); Assert.Equal(101.5, m.S1, 6); });
        var zigs = ms.Where(m => m.S0 != m.S1 && Math.Abs(m.O1 - m.O0) > 0.2 && m.W == RoadMarkings.LineW).ToList();
        Assert.Equal(2 * 3 * 8, zigs.Count);                  // both sides, both kerbs and the centre, 8 marks of 2 m
        Assert.All(zigs, m => Assert.Equal(RoadMarkings.ZigM, m.S1 - m.S0, 6));
        Assert.All(zigs, m => Assert.Equal(0.5, Math.Abs(m.O1 - m.O0) + m.W, 6));   // 500 mm across the 100 mm line's outer edges (1001.3)
        var kerbEdge = zigs.Max(m => Math.Max(Math.Abs(m.O0), Math.Abs(m.O1))) + RoadMarkings.LineW / 2;
        Assert.Equal(0.25, 3.6 - kerbEdge, 6);                // ... and 250 mm from the kerb (SI 1997/2400 diagram 1)
        Assert.DoesNotContain(At(ms, 0), m => m.S1 > 84 && m.S0 < 116);   // the zig-zags replace the centre line
        var gw = ms.Where(m => m.S0 == m.S1 && m.W == RoadMarkings.TransverseW).ToList();
        Assert.Contains(gw, m => Math.Abs(m.S0 - (100 - 1.5 - 1.1)) < 1e-6 && m.O1 <= 0.001);
        Assert.Contains(gw, m => Math.Abs(m.S0 - (100 + 1.5 + 1.1)) < 1e-6 && m.O0 >= -0.001);
        var looks = ms.Where(m => m.Glyph is Glyph.LookRight or Glyph.LookLeft).ToList();
        Assert.Equal(2, looks.Count);
        Assert.All(looks, m => Assert.Equal(Glyph.LookRight, m.Glyph));
        Assert.Contains(looks, m => m.O0 < 0 && m.Up == Up.Right);   // read from the left kerb, its top away from it
        var oneway = Road(width: 7.2, tags: Street with { Oneway = 1, Lanes = 2 });
        var om = RoadMarkings.Place(oneway, data, Index(oneway)).Marks;
        Assert.Contains(om, m => m.Glyph == Glyph.LookLeft && m.O0 > 0);      // the far kerb of a one-way looks left
        Assert.Contains(om, m => m.Glyph == Glyph.LookRight && m.O0 < 0);
    }

    // the 1001.3 zig-zag marks (the white 100 mm diagonals) on one line: centre (0) or a kerb's (+-(half - 0.50))
    static List<Mark> Zigs(List<Mark> ms, double line) => [.. ms.Where(m => m.S0 != m.S1 && m.W == RoadMarkings.LineW && Math.Abs(m.O1 - m.O0) > 0.2
        && Math.Abs((m.O0 + m.O1) / 2 - line) < 0.05).OrderBy(m => m.S0)];

    [Fact]
    public void AStandAloneSignalCrossingHasZigZags_OneAtASignalJunctionHasNone()
    {
        // TSRGD 2016 Sch. 14 / TSM ch. 5: zig-zags mark a stand-alone Pelican/Puffin/Toucan's controlled area; a junction's signal
        // crossings have stop lines and studs only, and the centre and kerbside lines run up to the stop lines. The crossing's "clear"
        // (worldbuild markings.py): how far its street runs clear of another road, left and right of the crossing as drawn.
        var r = Road(tags: Street with { KerbL = "dy" });
        var alone = RoadMarkings.Place(r, Data("""{"crossings":[{"kind":"signals","points":[[528990,180100],[529010,180100]]}]}"""), Index(r)).Marks;
        foreach (var line in new[] { -3.0, 0, 3.0 }) Assert.Equal(16, Zigs(alone, line).Count);
        // a side road joins from the east 10 m north: its 7 m carriageway's edge 6.45 m on (ahead along the road: the crossing's left)
        var data = Data("""{"crossings":[{"kind":"signals","points":[[528990,180100],[529010,180100]],"clear":[6.45,25]}]}""");
        double[][] side = [[E0, N0 + 110], [E0 + 80, N0 + 110]];
        var junction = RoadMarkings.Place(r, data, Index(r, (side, 7))).Marks;
        foreach (var line in new[] { -3.0, 0, 3.0 }) Assert.Empty(Zigs(junction, line));
        Assert.Contains(junction, m => m.S0 == m.S1 && Math.Abs(m.S0 - 95.5) < 1e-6 && m.W == RoadMarkings.StopLineW);   // its stop line stays
        Assert.Contains(At(junction, 0), m => m.S1 > 90 && m.S1 < 95.5);                                                    // the centre line runs up to it
        Assert.Contains(At(junction, -3.5 + RoadMarkings.KerbLine1M), m => m.S1 > 94 && m.S1 < 95.5);                        // and the yellows
    }

    [Fact]
    public void TheZigZagsComeWithTheCrossing_NotWithTheChunksRoads()
    {
        // A chunk's road index holds only its own side roads, and the street is placed in every chunk it passes through, each keeping
        // the marks inside it: a side road just over a chunk's edge must not turn a junction's crossing into a stand-alone one there
        // (Baker Street at Marylebone Road, 0.16 review), nor lengthen a run up to a mouth. Same crossing, with and without the road.
        double[][] side = [[E0, N0 + 110], [E0 + 80, N0 + 110]];
        var r = Road(width: 7.2);
        foreach (var json in new[] {
            """{"crossings":[{"kind":"signals","points":[[528990,180100],[529010,180100]],"clear":[6.45,25]}]}""",   // a junction's
            """{"crossings":[{"kind":"signals","points":[[529010,180100],[528990,180100]],"clear":[25,6.45]}]}""",   // drawn east to west
            """{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]],"clear":[6.45,25]}]}""",     // a zebra: one side cut
            """{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]]}]}""" })                      // clear both ways
        {
            var data = Data(json);
            var with = RoadMarkings.Place(r, data, Index(r, (side, 7))).Marks;
            var without = RoadMarkings.Place(r, data, Index(r)).Marks;
            foreach (var line in new[] { -3.1, 0, 3.1 }) Assert.Equal(Zigs(without, line), Zigs(with, line));
        }
        var cut = RoadMarkings.Place(r, Data("""{"crossings":[{"kind":"zebra","points":[[529010,180100],[528990,180100]],"clear":[25,6.45]}]}"""), Index(r)).Marks;
        Assert.DoesNotContain(Zigs(cut, 0), m => m.S0 > 100);       // the side road's 6.45 m leaves no room for two marks north
        Assert.Equal(8, Zigs(cut, 0).Count(m => m.S1 < 100));      // and the south keeps its 8
    }

    [Fact]
    public void MotorLanesAndTurnArrowsShareOnlyTheSpaceOutsideTheTrack()
    {
        var tags = Street with { Track = "left", Lanes = 3, Fwd = 2, TurnF = "left|through" };
        var road = Road(width: 12, tags: tags);
        var (marks, kerbs, _) = RoadMarkings.Place(road, None, Index(road));
        var island = Assert.Single(kerbs, k => k.InsetM > 0);
        Assert.Equal(.45, island.WidthM, 6);
        Assert.Equal(2.3, island.InsetM, 6);
        var centre = -6 + 2.3 + (12 - 2.3) * 2 / 3;
        Assert.NotEmpty(At(marks, centre));
        Assert.Equal(-centre, RoadMarkings.Lanes(tags, true, 12).CentreFrac * 6, 6);
        Assert.Contains(marks, m => m.Glyph == Glyph.Left && Math.Abs(m.O0 - (-3.7 + 9.7 / 6)) < .01);
    }

    [Fact]
    public void ProtectedTracksHaveAnInsetKerbButPaintedLanesAndCrossingsStayClear()
    {
        var road = Road(width: 9, tags: Street with { Track = "left", Cycle = "right" }, rev: true);
        var data = Data("""{"crossings":[{"kind":"plain","points":[[528990,180100],[529010,180100]]}]}""");
        var (marks, kerbs, _) = RoadMarkings.Place(road, data, Index(road));
        var dividers = kerbs.Where(k => k.InsetM > 0).ToArray();
        Assert.NotEmpty(dividers);
        Assert.All(dividers, k => Assert.True(k.Side == 1 && (k.S1 < 98.5 || k.S0 > 101.5)));
        Assert.Contains(marks, m => m.Paint == Paint.CycleBlue && m.Layer == Layer.Surface && m.O0 > 0);
        var mesh = RoadMarkingMesh.Build(road, [], dividers, E0, N0, .15f, (_, _) => 10);
        Assert.NotEmpty(mesh.Indices);
        for (int i = 0; i < mesh.Positions.Length; i += 3) Assert.InRange(mesh.Positions[i], 2.8f, 3.01f);
        var narrow = road with { WidthM = 7 };
        Assert.DoesNotContain(RoadMarkings.Place(narrow, None, Index(narrow)).Kerbs, k => k.InsetM > 0);
    }

    [Fact]
    public void SeparateTrackGetsAStreetSideKerbOnlyBesideTraffic()
    {
        var path = Road(width: 4, tags: new WayTags(Hw: "cycleway"));
        Assert.Empty(RoadMarkings.Place(path, None, Index(path)).Kerbs);
        var index = Index(path).Add(42, [[E0 + 6, N0 + 30], [E0 + 6, N0 + 170]], 3, 5);
        var edge = Assert.Single(RoadMarkings.Place(path, None, index).Kerbs);
        Assert.Equal(1, edge.Side);
        Assert.InRange(edge.S0, 25, 32);
        Assert.InRange(edge.S1, 168, 175);
    }

    [Fact]
    public void DedicatedTwoWayTrackGetsOpposingCyclistSymbols()
    {
        var road = Road(width: 4, tags: new WayTags(Hw: "cycleway"));
        var marks = RoadMarkings.Place(road, None, Index(road)).Marks;
        Assert.Contains(marks, m => m.Glyph == Glyph.Cycle && m.Up == Up.Back && m.O0 > 0);
        Assert.Contains(marks, m => m.Glyph == Glyph.Cycle && m.Up == Up.Ahead && m.O0 < 0);
    }

    [Fact]
    public void ACycleTracksCrossingsHaveNoZigZags()
    {
        // zig-zags keep motor traffic from stopping and overtaking at a crossing: the car-free tracks ridden as roads (Park Lane's,
        // Constitution Hill's) have none; their give way and stop lines stay
        var track = Road(width: 4, tags: new WayTags(Hw: "cycleway"));
        foreach (var kind in new[] { "zebra", "signals" })
        {
            var ms = RoadMarkings.Place(track, Data($$"""{"crossings":[{"kind":"{{kind}}","points":[[528990,180100],[529010,180100]]}]}"""), Index(track)).Marks;
            Assert.DoesNotContain(ms, m => m.S0 != m.S1 && m.W == RoadMarkings.LineW && Math.Abs(m.O1 - m.O0) > 0.2);
            Assert.Contains(ms, m => m.S0 == m.S1 && m.W is RoadMarkings.TransverseW or RoadMarkings.StopLineW);
        }
    }

    [Fact]
    public void TwoCrossingsCloseTogether_ShareOneContinuousZigZagBetweenThem()
    {
        // zebras 30 m apart: their 16 m controlled areas overlap; laid twice out of step they crossed into diamonds (rhp 4650)
        var data = Data("""{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]]},{"kind":"zebra","points":[[528990,180130],[529010,180130]]}]}""");
        var r = Road(width: 7.2);
        var ms = RoadMarkings.Place(r, data, Index(r)).Marks;
        foreach (var line in new[] { -3.1, 0, 3.1 })
        {
            var between = Zigs(ms, line).Where(m => m.S0 > 100 && m.S1 < 130).ToList();
            Assert.True(between.Count >= 2);
            Assert.All(between.Zip(between.Skip(1)), p =>
            {
                Assert.Equal(p.First.S1, p.Second.S0, 6);   // end to end: one line, no mark over another
                Assert.Equal(p.First.O1, p.Second.O0, 6);   // in step: each mark starts where the last one turned
            });
            Assert.Equal(100 + RoadMarkings.CrossingHalfM + RoadMarkings.ZebraGiveWayM + 0.1, between[0].S0, 6);
            Assert.Equal(130 - RoadMarkings.CrossingHalfM - RoadMarkings.ZebraGiveWayM - 0.1, between[^1].S1, 6);
            Assert.Equal(16, Zigs(ms, line).Count(m => m.S1 <= 100 || m.S0 >= 130));   // the outer sides keep their 8 each
        }
    }

    [Theory]
    [InlineData("zebra", 15, 2.7)]     // 15 m apart: each one's 16 m area reached over the other's give way line and stripes
    [InlineData("signals", 18, 4.6)]   // a zebra and a signal crossing: the stop line 3 m back
    public void TwoCrossingsUnder21mApart_ZigZagOnlyBetweenTheirApproachLines(string second, double apart, double zig0)
    {
        // TSM ch. 5: between two controlled crossings the zig-zags run from one's give way or stop line to the other's, never over them
        var data = Data($$"""{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]]},{"kind":"{{second}}","points":[[528990,{{180100 + apart}}],[529010,{{180100 + apart}}]]}]}""");
        var r = Road(width: 7.2);
        var ms = RoadMarkings.Place(r, data, Index(r)).Marks;
        foreach (var line in new[] { -3.1, 0, 3.1 })
        {
            var zigs = Zigs(ms, line);
            Assert.DoesNotContain(zigs, m => m.S1 > 100 - 2.7 + 1e-6 && m.S0 < 100 + 2.7 - 1e-6);                       // clear of the first's
            Assert.DoesNotContain(zigs, m => m.S1 > 100 + apart - zig0 + 1e-6 && m.S0 < 100 + apart + zig0 - 1e-6);   // and the second's
            var between = zigs.Where(m => m.S0 > 100 && m.S1 < 100 + apart).ToList();
            Assert.True(between.Count >= 2, $"{between.Count} marks between");
            Assert.Equal(100 + 2.7, between[0].S0, 6);
            Assert.Equal(100 + apart - zig0, between[^1].S1, 6);
            Assert.All(between.Zip(between.Skip(1)), p => Assert.Equal(p.First.S1, p.Second.S0, 6));   // one line, end to end
            Assert.Equal(16, zigs.Count(m => m.S1 <= 100 || m.S0 >= 100 + apart));                    // the outer sides keep their 8
        }
        // 7 m apart: 1.6 m between the approach lines is no room for two marks of 1 m: none between
        var near = RoadMarkings.Place(r, Data("""{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]]},{"kind":"zebra","points":[[528990,180107],[529010,180107]]}]}"""), Index(r)).Marks;
        foreach (var line in new[] { -3.1, 0, 3.1 }) Assert.DoesNotContain(Zigs(near, line), m => m.S0 > 100 && m.S1 < 107);
    }

    [Fact]
    public void AZigZagRunStopsBeforeASideRoadsMouth()
    {
        // a zebra 14 m short of a 6 m side road (its near edge 16.95 m on, as markings.py measures it): the run beyond it ends clear of
        // the mouth, two marks at least or none
        var data = Data("""{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]],"clear":[16.95,25]}]}""");
        var r = Road(width: 7.2);
        double[][] side = [[E0, N0 + 120], [E0 + 80, N0 + 120]];
        var ms = RoadMarkings.Place(r, data, Index(r, (side, 6))).Marks;
        foreach (var line in new[] { -3.1, 0, 3.1 })
        {
            var beyond = Zigs(ms, line).Where(m => m.S0 > 100).ToList();
            Assert.True(beyond.Count >= 2, $"{beyond.Count} marks");
            Assert.All(beyond, m => Assert.True(m.S1 <= 120 - 3 - 0.5 + 1e-6, $"{m.S1}"));   // short of the 6 m side road's near edge
            Assert.Equal(8, Zigs(ms, line).Count(m => m.S1 <= 100));                   // the open side keeps its 8
        }
    }

    [Fact]
    public void ASignalCrossingHasStudsAndAStopLine3mBeforeItOnEachApproach()
    {
        var data = Data("""{"crossings":[{"kind":"signals","points":[[528990,180100],[529010,180100]]}]}""");
        var r = Road();
        var ms = RoadMarkings.Place(r, data, Index(r)).Marks;
        var stops = ms.Where(m => m.S0 == m.S1 && m.W == RoadMarkings.StopLineW && m.Glyph == Glyph.Solid).ToList();
        Assert.Contains(stops, m => Math.Abs(m.S0 - 95.5) < 1e-6 && m.O1 <= 0.001);
        Assert.Contains(stops, m => Math.Abs(m.S0 - 104.5) < 1e-6 && m.O0 >= -0.001);
        Assert.Contains(ms, m => m.S0 == m.S1 && Math.Abs(m.S0 - 98.5) < 1e-6 && m.W == 0.15);
    }

    [Fact]
    public void KerbsStopWhereASideRoadJoinsAndDropAtCrossingsWithRedBlisterAtControlledOnes()
    {
        var data = Data("""{"crossings":[{"kind":"zebra","points":[[528990,180060],[529010,180060]]},{"kind":"plain","points":[[528990,180150],[529010,180150]]}]}""");
        var r = Road();
        double[][] side = [[E0, N0 + 120], [E0 + 80, N0 + 120]];   // joins from the east (the right side)
        var (ms, kerbs, _) = RoadMarkings.Place(r, data, Index(r, (side, 6)));
        var right = kerbs.Where(k => k.Side == 1).ToList();
        var left = Assert.Single(kerbs, k => k.Side == -1);
        Assert.Equal(2, right.Count);
        Assert.InRange(right[0].S1, 115, 117.1); Assert.InRange(right[1].S0, 122.9, 125);
        Assert.Equal(0, left.S0, 6); Assert.Equal(200, left.S1, 6);
        Assert.Equal(RoadMarkings.KerbDropM, RoadMarkings.KerbHeight(left, 60), 6);
        Assert.Equal(RoadMarkings.KerbUpM, RoadMarkings.KerbHeight(left, 60 + RoadMarkings.DropHalfM + RoadMarkings.RampM + 0.1), 6);
        Assert.InRange(RoadMarkings.KerbHeight(left, 60 + RoadMarkings.DropHalfM + 0.5), RoadMarkings.KerbDropM + 0.01, RoadMarkings.KerbUpM - 0.01);
        var tactile = ms.Where(m => m.Layer == Layer.Footway).ToList();
        Assert.Equal(4, tactile.Count);
        Assert.Equal(2, tactile.Count(m => m.Paint == Paint.TactileRed && Math.Abs(m.W - RoadMarkings.BlisterRedM) < 1e-9));
        Assert.Equal(2, tactile.Count(m => m.Paint == Paint.TactileBuff && Math.Abs((m.S0 + m.S1) / 2 - 150) < 1e-6));
        Assert.All(tactile, m => Assert.True(Math.Abs(m.O0) >= 3.5 + RoadMarkings.KerbW));   // on the footway, behind the kerb
    }

    [Fact]
    public void KerbsLineOnlyTheCarriagewayAndTheRedAsphalt_NotAParkPathsFootwayFlagsOrCycleTrack()
    {
        // A network edge that starts on a park footway (untagged: the Broadwalk, the Park Lane path), runs down a street, then a paved
        // cycle track (Cumberland Gate), the paved plaza named Constitution Hill, then its red asphalt (a cycleway in OSM, kerbed in life).
        var r = Road() with { Spans = [new MarkSpan(0, WayTags.None), new MarkSpan(40, Street), new MarkSpan(70, Street with { Lanes = 2 }),
            new MarkSpan(100, new WayTags(Hw: "cycleway", Surf: "flags")), new MarkSpan(120, new WayTags(Hw: "cycleway", Surf: "flags", Red: 1)),
            new MarkSpan(150, new WayTags(Hw: "cycleway", Red: 1))] };
        var kerbs = RoadMarkings.Place(r, None, Index(r)).Kerbs;
        foreach (var side in new[] { -1, 1 })
        {
            var runs = kerbs.Where(k => k.Side == side).OrderBy(k => k.S0).ToList();
            Assert.Equal(2, runs.Count);   // the street's two spans make one run
            Assert.Equal((40.0, 100.0), (runs[0].S0, runs[0].S1));
            Assert.Equal((150.0, 200.0), (runs[1].S0, runs[1].S1));
        }
        Assert.Empty(RoadMarkings.Place(Road(tags: WayTags.None), None, Index(Road(tags: WayTags.None))).Kerbs);   // an untagged path: none
    }

    [Fact]
    public void ACarRoadKeepsItsKerbsOverAnUntaggedStretch()
    {
        // West Carriage Drive over the Serpentine Bridge: the span matched the bridge's cycle track, which markings.json leaves out.
        var r = Road() with { Spans = [new MarkSpan(0, Street), new MarkSpan(80, WayTags.None), new MarkSpan(140, Street)], Cars = true };
        var kerbs = RoadMarkings.Place(r, None, Index(r)).Kerbs;
        foreach (var side in new[] { -1, 1 })
            Assert.Equal([(0.0, 200.0)], kerbs.Where(k => k.Side == side).Select(k => (k.S0, k.S1)));
    }

    [Fact]
    public void ACarRoadKeepsBothKerbsOverAsphaltOrWaterBehind()
    {
        // The Serpentine Bridge: water behind one kerb, the raster's asphalt behind the other; the Mall's apron by Admiralty Arch.
        var r = Road() with { Cars = true };
        byte? Ground(double e, double n) => e < E0 ? RoadMarkings.Water : RoadMarkings.Asphalt;
        var kerbs = RoadMarkings.Place(r, None, Index(r), ground: Ground).Kerbs;
        foreach (var side in new[] { -1, 1 })
            Assert.Equal([(0.0, 200.0)], kerbs.Where(k => k.Side == side).Select(k => (k.S0, k.S1)));
    }

    [Fact]
    public void AnEdgeLineRunsOnWhereTheKerbDropsOverAsphaltBehind()
    {
        // The Hyde Park Corner island: the kerb drops over the at-grade apron, the 1012.1 edge line still marks the ridden carriageway.
        var r = Road(edge: true);
        byte? Ground(double e, double n) => e > E0 && n - N0 is > 40 and < 100 ? RoadMarkings.Asphalt : RoadMarkings.Paving;
        var (ms, kerbs, _) = RoadMarkings.Place(r, None, Index(r), ground: Ground);
        Assert.Equal(2, kerbs.Count(k => k.Side == 1));
        var edge = At(ms, 3.5 - RoadMarkings.EdgeLineM);
        Assert.Equal(200, edge.Sum(m => m.S1 - m.S0), 3);
    }

    [Fact]
    public void AKerbNeedsGroundThatIsNotAsphaltBehindIt_AndABlisterNeedsFootwayPaving()
    {
        // Hyde Park Corner: the road raster's asphalt runs on past a carriageway's mapped edge. Behind the right (east) kerb the ground is
        // asphalt from s 40 to 100 and grass from s 100; paving everywhere else and all along the left.
        var data = Data("""{"crossings":[{"kind":"zebra","points":[[528990,180060],[529010,180060]]},{"kind":"plain","points":[[528990,180150],[529010,180150]]}]}""");
        var r = Road();
        byte? Ground(double e, double n) => e < E0 + 3.5 ? RoadMarkings.Paving : n - N0 is > 40 and < 100 ? RoadMarkings.Asphalt : n - N0 >= 100 ? (byte)1 : RoadMarkings.Paving;
        var (ms, kerbs, _) = RoadMarkings.Place(r, data, Index(r), ground: Ground);
        var right = kerbs.Where(k => k.Side == 1).ToList();
        Assert.Equal(2, right.Count);                                                  // no kerb over the asphalt...
        Assert.InRange(right[0].S1, 38, 40.5); Assert.InRange(right[1].S0, 99.5, 102);
        Assert.Equal(200, right[1].S1, 6);                                             // ...but beside grass it stays
        var left = Assert.Single(kerbs, k => k.Side == -1);
        Assert.Equal((0, 200), (left.S0, left.S1));
        // the zebra's right blister had no kerb, the plain crossing's would lie on grass: only the left (paved) side keeps them
        var tactile = ms.Where(m => m.Layer == Layer.Footway).ToList();
        Assert.Equal(2, tactile.Count);
        Assert.All(tactile, m => Assert.True(m.O0 < 0));
        Assert.Single(tactile, m => m.Paint == Paint.TactileRed);
        // asphalt only in the first metre behind the kerb (a narrow island the 2 m raster half covers): the kerb stays
        byte? Strip(double e, double n) => e - E0 is > 3.5 and < 3.5 + RoadMarkings.KerbW + 1 ? RoadMarkings.Asphalt : RoadMarkings.Paving;
        Assert.Equal(2, RoadMarkings.Place(r, data, Index(r), ground: Strip).Kerbs.Count);
        // off the landcover grid (a null class) nothing changes
        Assert.Equal(4, RoadMarkings.Place(r, data, Index(r), ground: (_, _) => null).Marks.Count(m => m.Layer == Layer.Footway));
    }

    [Fact]
    public void ABusLaneIsRedWithItsLineAndTextAndACycleLaneHasItsLineAndSymbol()
    {
        var r = Road(width: 10, tags: Street with { Hw = "primary", Bus = "left", Cycle = "right" });
        var ms = RoadMarkings.Place(r, None, Index(r)).Marks;
        var red = ms.Where(m => m.Paint == Paint.BusRed).ToList();
        Assert.NotEmpty(red);
        Assert.All(red, m => { Assert.Equal(Layer.Surface, m.Layer); Assert.Equal(-5 + RoadMarkings.BusLaneM / 2, m.O0, 6); Assert.Equal(RoadMarkings.BusLaneM, m.W); });
        Assert.Contains(At(ms, -5 + RoadMarkings.BusLaneM), m => m.W == RoadMarkings.BusLineW);
        Assert.Contains(ms, m => m.Glyph == Glyph.BusLane && m.Up == Up.Ahead && m.O0 < 0);
        Assert.Contains(At(ms, 5 - RoadMarkings.CycleLaneM), m => m.W == RoadMarkings.CycleLineW);
        Assert.Contains(ms, m => m.Glyph == Glyph.Cycle && m.Up == Up.Back && m.O0 > 0);   // the far side's traffic runs back
    }

    [Fact]
    public void JunctionSignalsGetStopLinesAndAnAdvancedStopLineWhereACycleLaneArrives()
    {
        var data = Data("""{"signals":[[529000,180200]]}""");
        var r = Road(tags: Street with { Hw = "primary", Cycle = "left" });
        double[][] major = [[E0 - 100, N0 + 200], [E0 + 100, N0 + 200]];
        var ms = RoadMarkings.Place(r, data, Index(r, (major, 10))).Marks;
        var stops = ms.Where(m => m.S0 == m.S1 && m.W == RoadMarkings.StopLineW).Select(m => m.S0).Distinct().OrderBy(s => s).ToList();
        Assert.Equal(2, stops.Count);
        Assert.InRange(stops[1], 192.4, 193.1);               // 2 m back from the major road's kerb
        Assert.Equal(RoadMarkings.AslDepthM, stops[1] - stops[0], 6);
        Assert.Contains(ms, m => m.Glyph == Glyph.Cycle && m.S0 > stops[0] && m.S1 < stops[1]);
    }

    [Fact]
    public void ASignalNodeBesideASignalCrossingIsTheCrossingsAndOneOnAJunctionApproachMarksThatJunction()
    {
        // UK mapping: a traffic_signals node 12 m out from a signal crossing, no junction near: only the crossing's two stop lines
        var data = Data("""{"crossings":[{"kind":"signals","points":[[528990,180100],[529010,180100]]}],"signals":[[529000,180112]]}""");
        var r = Road();
        var stops = RoadMarkings.Place(r, data, Index(r)).Marks.Where(m => m.S0 == m.S1 && m.W == RoadMarkings.StopLineW).Select(m => Math.Round(m.S0, 6)).Distinct().Order().ToList();
        Assert.Equal([95.5, 104.5], stops);
        // a node 4 m before a major road's kerb (mapped on the approach): one stop line 2 m back from that kerb, none the other way
        var approach = Data("""{"signals":[[529000,180190]]}""");
        double[][] major = [[E0 - 100, N0 + 200], [E0 + 100, N0 + 200]];
        var am = RoadMarkings.Place(r, approach, Index(r, (major, 12))).Marks.Where(m => m.S0 == m.S1 && m.W == RoadMarkings.StopLineW).ToList();
        Assert.All(am, m => { Assert.InRange(m.S0, 191.5, 192.1); Assert.True(m.O1 <= 0.001); });
        Assert.NotEmpty(am);
        // a lone node with no junction or crossing near marks nothing
        var lone = Data("""{"signals":[[529000,180100]]}""");
        Assert.DoesNotContain(RoadMarkings.Place(r, lone, Index(r)).Marks, m => m.S0 == m.S1 && m.W == RoadMarkings.StopLineW);
    }

    [Fact]
    public void ABelishaBeaconStandsBehindEachKerbAtEachEndOfAZebraAndNoneAtASignalCrossing()
    {
        var zebra = Data("""{"crossings":[{"kind":"zebra","points":[[528990,180100],[529010,180100]]}]}""");
        var r = Road(width: 7);
        var beacons = RoadMarkings.Place(r, zebra, Index(r)).Beacons;
        Assert.Equal(4, beacons.Count);
        Assert.Equal([98.2, 98.2, 101.8, 101.8], beacons.Select(b => Math.Round(b.S, 6)).Order());
        // the post (0.052 m) stands clear of the blister (1.4 m either side of the line) and of the flush dropped kerb
        Assert.All(beacons, b => Assert.True(Math.Abs(b.S - 100) - 0.052 > Math.Max(1.4, RoadMarkings.DropHalfM)));
        Assert.All(beacons, b => Assert.Equal(3.5 + RoadMarkings.BeaconBackM, Math.Abs(b.O), 6));   // on the footway, off the carriageway
        Assert.Equal(2, beacons.Count(b => b.O < 0));
        var signals = Data("""{"crossings":[{"kind":"signals","points":[[528990,180100],[529010,180100]]}]}""");
        Assert.Empty(RoadMarkings.Place(r, signals, Index(r)).Beacons);
        // no beacon where a side road's carriageway meets the kerb
        double[][] side = [[E0, N0 + 100], [E0 + 80, N0 + 100]];
        Assert.DoesNotContain(RoadMarkings.Place(r, zebra, Index(r, (side, 6))).Beacons, b => b.O > 0);
    }

    [Fact]
    public void AParkRoadHasEdgeLinesInFromItsKerbsCutAtCrossingsAndJunctionsAndATownStreetNone()
    {
        static List<Mark> Edge(List<Mark> ms, int side) => At(ms, side * (3.5 - RoadMarkings.EdgeLineM));
        var data = Data("""{"crossings":[{"kind":"zebra","points":[[528990,180060],[529010,180060]]}]}""");
        var r = Road(edge: true);
        double[][] join = [[E0, N0 + 140], [E0 + 80, N0 + 140]];   // joins from the east (the right side)
        var ms = RoadMarkings.Place(r, data, Index(r, (join, 6))).Marks;
        foreach (var side in new[] { -1, 1 })
        {
            var edge = Edge(ms, side);
            Assert.True(edge.Sum(m => m.S1 - m.S0) > 120);
            Assert.All(edge, m => { Assert.Equal(RoadMarkings.LineW, m.W); Assert.Equal(Paint.White, m.Paint); Assert.Equal(Glyph.Solid, m.Glyph); });
            Assert.DoesNotContain(edge, m => m.S1 > 60 - 18 && m.S0 < 60 + 18);   // not through the zebra or its zig-zags
        }
        Assert.DoesNotContain(Edge(ms, 1), m => m.S1 > 137 && m.S0 < 143);     // cut at the junction's mouth
        Assert.Contains(Edge(ms, -1), m => m.S1 > 137 && m.S0 < 143);          // the far kerb runs on
        var plain = Road();
        Assert.Empty(Edge(RoadMarkings.Place(plain, None, Index(plain)).Marks, 1));
        var yellow = Road(tags: Street with { KerbR = "dy" }, edge: true);      // a kerb with yellow lines takes no edge line
        var ym = RoadMarkings.Place(yellow, None, Index(yellow)).Marks;
        Assert.Empty(Edge(ym, 1)); Assert.NotEmpty(Edge(ym, -1));
        var track = Road(width: 4, tags: WayTags.None, edge: true);             // a park's car-free track has them too, a wide plaza not
        Assert.NotEmpty(At(RoadMarkings.Place(track, None, Index(track)).Marks, 2 - RoadMarkings.EdgeLineM));
        var plaza = Road(width: 15, tags: WayTags.None, edge: true);
        Assert.Empty(RoadMarkings.Place(plaza, None, Index(plaza)).Marks);
        Assert.True(RoadMarkings.ParkRoad("West Carriage Drive")); Assert.True(RoadMarkings.ParkRoad("The Mall"));
        Assert.False(RoadMarkings.ParkRoad("Baker Street"));
    }

    [Fact]
    public void TurnLaneArrowsSitInTheirLanesBeforeTheEndTheyLeadTo()
    {
        var r = Road(width: 7, tags: Street with { Hw = "primary", Oneway = 1, Lanes = 2, TurnF = "left|through;right" });
        var ms = RoadMarkings.Place(r, None, Index(r)).Marks;
        var arrows = ms.Where(m => m.Glyph is Glyph.Left or Glyph.AheadRight).ToList();
        Assert.Equal(4, arrows.Count);                         // two rows, 10 m and 32 m back
        Assert.Contains(arrows, m => m.Glyph == Glyph.Left && Math.Abs(m.O0 + 1.75) < 1e-6 && Math.Abs((m.S0 + m.S1) / 2 - 190) < 1e-6);
        Assert.Contains(arrows, m => m.Glyph == Glyph.AheadRight && Math.Abs(m.O0 - 1.75) < 1e-6);
        Assert.All(arrows, m => Assert.Equal(Up.Ahead, m.Up));
        Assert.Equal(Glyph.AheadLeft, RoadMarkings.ArrowFor("through;slight_left"));
        Assert.Null(RoadMarkings.ArrowFor("none"));
    }

    [Fact]
    public void ACarFreeTrackHasOnlyACentreLineAndAWidePlazaNone()
    {
        var track = Road(width: 4, tags: WayTags.None);
        var ms = RoadMarkings.Place(track, None, Index(track)).Marks;
        Assert.NotEmpty(At(ms, 0));
        Assert.All(ms, m => Assert.Equal(Paint.White, m.Paint));
        var plaza = Road(width: 15, tags: WayTags.None);
        Assert.Empty(RoadMarkings.Place(plaza, None, Index(plaza)).Marks);
    }

    [Fact]
    public void TheNextWayOfTheSameStreetIsNeitherAJunctionNorAnOverlap()
    {
        var r = Road(tags: Street with { Giveway = [[E0, N0 + 200]] });
        double[][] next = [[E0, N0 + 200], [E0, N0 + 300]];          // straight on from the road's end
        var ix = Index(r);
        ix.Add(50, next, 3.5, 4);
        var ms = RoadMarkings.Place(r, None, ix).Marks;
        Assert.DoesNotContain(ms, m => m.Glyph == Glyph.GiveWay || m.W == RoadMarkings.TransverseW);
        Assert.Contains(At(ms, 0), m => m.S1 > 195);                  // the centre line runs on to the end
    }

    [Fact]
    public void ABusierRoadAcrossOwnsThePaintWhereItCrossesAndAQuieterOneDoesNot()
    {
        var r = Road();
        double[][] across = [[E0 - 60, N0 + 100], [E0 + 60, N0 + 100]];
        var busy = Index(r); busy.Add(50, across, 6, 7);
        var quiet = Index(r); quiet.Add(50, across, 6, 2);
        static bool InBox(Mark m) => (m.S0 + m.S1) / 2 is > 94.5 and < 105.5;
        Assert.DoesNotContain(RoadMarkings.Place(r, None, busy).Marks, InBox);
        Assert.Contains(RoadMarkings.Place(r, None, quiet).Marks, InBox);
    }

    [Fact]
    public void IntervalsSubtractAndIntersect()
    {
        Assert.Equal([(0.0, 2.0), (5.0, 10.0)], RoadMarkings.Subtract([(0.0, 10.0)], [(2.0, 5.0)]));
        Assert.Equal([(3.0, 4.0)], RoadMarkings.Intersect([(0.0, 4.0)], [(3.0, 9.0)]));
    }

    [Fact]
    public void TheMeshLaysPaintFlatOnTheRoadAndKerbsStandTheirUpstandAboveIt()
    {
        var r = Road(length: 40, width: 7);
        var marks = new List<Mark> { new(10, 0, 14, 0, 0.1, Paint.White), new(20, -2, 22, -2, 1.0, Paint.White, Glyph.Ahead) };
        var kerbs = new List<KerbRun> { new(0, 40, 1, []) };
        var m = RoadMarkingMesh.Build(r, marks, kerbs, E0, N0, 0.15f, (_, _) => 10);
        Vector3 P(int i) => new(m.Positions[i * 3], m.Positions[i * 3 + 1], m.Positions[i * 3 + 2]);
        for (var i = 0; i < 4; i++)
        {
            Assert.Equal(10.156f, P(i).Y, 3);                     // track 10 + lift 0.15 + paint 0.006
            Assert.Equal(0.05f, Math.Abs(P(i).X), 3);            // 0.1 m wide about the centreline (x = east)
        }
        var (u0, v0, u1, v1) = RoadMarkingMesh.Cell(Glyph.Ahead);
        for (var i = 4; i < 8; i++)
        {
            Assert.InRange(m.Uvs[i * 2], u0 - 1e-5, u1 + 1e-5); Assert.InRange(m.Uvs[i * 2 + 1], v0 - 1e-5, v1 + 1e-5);
        }
        // the arrow's top (v0) is ahead: north = -z
        var top = Enumerable.Range(4, 4).MinBy(i => P(i).Z);
        Assert.Equal(v0, m.Uvs[top * 2 + 1], 4);
        var stone = Enumerable.Range(8, m.Positions.Length / 3 - 8);
        Assert.All(stone, i => Assert.InRange(m.Uvs[2 * i + 1], -4f, -1f));
        Assert.Contains(stone, i => m.Normals[3 * i + 1] is > .70f and < .71f && P(i).X < 3.52f);
        var maxY = Enumerable.Range(8, m.Positions.Length / 3 - 8).Max(i => P(i).Y);
        Assert.Equal(10.15f + (float)RoadMarkings.KerbUpM, maxY, 3);
        Assert.All(Enumerable.Range(8, m.Positions.Length / 3 - 8), i => Assert.InRange(P(i).X, 3.5f - 1e-3f, 3.5f + (float)RoadMarkings.KerbW + 1e-3f));
    }

    [Fact]
    public void AKerbOverALakeOrARailwayHangsNoWallBelowTheDeck()
    {
        var r = Road(length: 40, width: 7);
        var m = RoadMarkingMesh.Build(r, [], [new KerbRun(0, 40, 1, []), new KerbRun(0, 40, -1, [])], E0, N0, 0.15f, (_, _) => 10 - 5);   // terrain 5 m down
        var top = 10.15 + RoadMarkings.KerbUpM;
        for (var i = 0; i < m.Positions.Length / 3; i++) Assert.True(m.Positions[i * 3 + 1] >= top - 0.4, $"vertex {i} at {m.Positions[i * 3 + 1]}");
        var flat = RoadMarkingMesh.Build(r, [], [new KerbRun(0, 40, 1, [])], E0, N0, 0.15f, (_, _) => 10.1);   // on level ground it still meets it
        Assert.Equal(10.05f, Enumerable.Range(0, flat.Positions.Length / 3).Min(i => flat.Positions[i * 3 + 1]), 3);
    }

    [Fact]
    public void MarkingsDataParsesTheFileAndIgnoresAnAbsentOrBrokenOne()
    {
        var d = MarkingsData.Parse("""
            {"attribution":["TSRGD"],"ways":{"osm-1":{"hw":"primary","lanes":2,"kerb_l":"dy","giveway":[[1,2]]}},
             "edges":{"e":[{"from":0,"to":10,"way":"osm-1","rev":1}]},"crossings":[{"kind":"zebra","points":[[0,0],[1,1]]},{"kind":"plain","points":[[5,5]]}],
             "signals":[[3,4]]}
            """);
        Assert.True(d.Any);
        Assert.Equal("dy", d.Way("osm-1").KerbL);
        Assert.Equal(2, d.Way("osm-1").Lanes);
        Assert.Same(WayTags.None, d.Way("osm-9"));
        Assert.Equal(1, d.Edges["e"][0].Rev);
        Assert.Single(d.Crossings);                            // a one-point crossing is dropped
        Assert.Equal(1, d.Crossings[0].Tactile);
        Assert.Single(d.CrossingsNear(-1, -1, 2, 2));
        Assert.Empty(d.CrossingsNear(500, 500, 600, 600));
        Assert.False(MarkingsData.Parse(null).Any);
        Assert.False(MarkingsData.Parse("{not json").Any);
    }
}
