using OpenBike.Core.World;
using static OpenBike.Core.Tests.World.StreetRulesLaneTests;

namespace OpenBike.Core.Tests.World;

public class StreetRulesTests
{
    static readonly StreetPalette Palette = StreetPalette.Parse(File.ReadAllText(
        Path.Combine(RepoHygieneTests.Root(), "game/assets/manifest/street-palettes.json")));

    [Fact] // the masked existing models paint as their family until a placement varies them (WP-A, WP-B retrofits)
    public void KitModels_PaintAsTheirFamily()
    {
        Assert.Equal("lamp", StreetRules.ModelFamily("modern-lamp"));
        Assert.Equal("lamp", StreetRules.ModelFamily("park-lantern-lod1"));
        Assert.Equal("signal", StreetRules.ModelFamily("road-signal"));
        Assert.Equal("cabinet", StreetRules.ModelFamily("signal-cabinet"));
        Assert.Equal("sign", StreetRules.ModelFamily("sign-no-entry"));
        Assert.Equal("railing", StreetRules.ModelFamily("hoop-fence"));
        Assert.Equal("wall", StreetRules.ModelFamily("dwarf-wall-brick-600"));
        Assert.Equal("bin", StreetRules.ModelFamily("street-bin"));
        Assert.Equal("shelter", StreetRules.ModelFamily("bus-shelter"));
        Assert.Equal("locker", StreetRules.ModelFamily("parcel-locker-wide"));
        Assert.Null(StreetRules.ModelFamily("pillar-box"));
    }

    [Fact] // on a bridge the DTM is the river: a piece beside the deck stands on it, one off it or on an ordinary street on the terrain
    public void StreetPieces_StandOnABridgesDeck()
    {
        var flat = Edge("b", "x", "y", 10, (E0, N0), (E0, N0 + 100));
        var bridge = flat with { Points = [.. flat.Points.Select(p => p with { H = 12 })] };
        static double River(double e, double n) => 2;
        Assert.Equal(12.15, StreetRules.Ground([bridge], River, E0 + 6.5, N0 + 50, 0.15), 6);
        Assert.Equal(2, StreetRules.Ground([bridge], River, E0 + 20, N0 + 50, 0.15));
        Assert.Equal(11.5, StreetRules.Ground([bridge], (_, _) => 11.5, E0 + 6.5, N0 + 50, 0.15));
        // the drawn deck stops at Half (here 6.5 m): past it the lift would hang a piece in the air over the river
        var deck = new RoadDeck("d", "b", [[E0, N0, 12], [E0, N0 + 100, 12]], 6.5, [2, 2], 1, "concrete", "water", [true, true], [], [true, true]);
        Assert.False(StreetRules.OverVoid([bridge], [deck], River, E0 + 6, N0 + 50, 0.3, 0.15));
        Assert.True(StreetRules.OverVoid([bridge], [deck], River, E0 + 9, N0 + 50, 0.3, 0.15));
        Assert.False(StreetRules.OverVoid([bridge], [deck], River, E0 + 20, N0 + 50, 0.3, 0.15));   // off the lift: on the terrain
        Assert.True(StreetRules.OverVoid([bridge], [], River, E0 + 9, N0 + 50, 0.3, 0.15));   // no support beyond the road
        Assert.True(StreetRules.OverVoid([bridge], [deck with { Line = [[E0, N0, 7], [E0, N0 + 100, 7]] }], River, E0 + 6, N0 + 50, .3, .15));
    }

    [Fact] // a lift gate has no palette family: the rule sets its arm, down three times in four, the same at the same spot
    public void LiftGates_RaiseOneArmInFour()
    {
        var states = Enumerable.Range(0, 400).Select(k => StreetRules.States(new StreetItem("lift_gate", E0 + k * 7.3, N0 + k % 13), 2, Palette)).ToList();
        Assert.All(states, s => Assert.InRange(s, 0, 1));
        Assert.InRange(states.Count(s => s == 1), 60, 140);
        Assert.Equal(states[5], StreetRules.States(new StreetItem("lift_gate", E0 + 5 * 7.3, N0 + 5), 0, Palette));
    }

    [Fact] // the manifest's lane footprint and mounting (WP-A foot and mount, WP-C mount_z)
    public void ManifestCarriesFootAndMounting()
    {
        var m = AssetManifest.Parse([("street-signs.json", """
            {"dir": "res://assets/models/street/", "assets": [{"name": "sign-plate-time", "foot": 0.29, "mount": "column", "stack": 0.275},
              {"name": "lamp-post-bin", "mount_z": 0.85}, {"name": "ads-sign", "foot": 0.07, "posts": [[-0.9, 0], [0.9, 0]]}]}
            """)]);
        Assert.Equal((0.29, "column"), (m.Find("sign-plate-time")!.Foot, m.Find("sign-plate-time")!.Mount));
        Assert.Equal(0.85, m.Find("lamp-post-bin")!.MountZ);
        Assert.Equal(0.97, m.Find("ads-sign")!.LaneRadiusM!.Value, 6);   // its far post, not its centre
        Assert.Null(m.Find("lamp-post-bin")!.LaneRadiusM);
        var ad = AssetManifest.Parse([("street-clutter.json", """
            {"dir": "res://assets/models/street/", "assets": [{"name": "billboard-48sheet", "poster": {"band": "landscape", "grid": [4, 4], "cell_uv": [0.25, 0.125]}}]}
            """)]).Find("billboard-48sheet")!;
        Assert.Equal((0.0, 0.0), ad.PosterOffset(0));
        Assert.Equal((0.75, 0.25), ad.PosterOffset(11));   // cell 11: column 3, row 2
        Assert.Equal(ad.PosterOffset(11), ad.PosterOffset(27));   // wrapped to the grid's 16 cells
        Assert.Equal((0.0, 0.0), m.Find("lamp-post-bin")!.PosterOffset(5));
    }

    const double E0 = 529000, N0 = 180000;

    [Fact]
    public void TheSameSpotGivesTheSamePropsInAnyChunkOrder()
    {
        // a 600 m high street across two 300 m "chunks": each chunk places only what stands inside it, as the streamer's do
        var e = Edge("high-street", "a", "b", 10, (E0, N0), (E0 + 600, N0));
        var roads = new LineIndex().Add([[E0, N0], [E0 + 600, N0]], 5);
        var items = StreetRules.Edge(e, Shops(e, "primary", "rbkc"), StreetRules.Rules.All);
        List<(string, double, double, PropVariant)> Chunk(double e0, double e1)
        {
            var placed = StreetFurniture.Place(items.Where(i => i.E >= e0 - 10 && i.E < e1 + 10), roads, new CrossingZones(MarkingsData.Empty),
                (x, _, _) => x >= e0 && x < e1, model: i => i.K);
            return [.. placed.Select(p => (p.Model, p.E, p.N, PropVariation.For(p.Item!.K, p.Item.E, p.Item.N,
                new PropContext(Palette, p.Item.B, p.Item.Rc, p.Item.Cons))))];
        }
        var ab = Chunk(E0, E0 + 300).Concat(Chunk(E0 + 300, E0 + 600)).ToList();
        var ba = Chunk(E0 + 300, E0 + 600).Concat(Chunk(E0, E0 + 300)).OrderBy(p => p.Item2).ThenBy(p => p.Item3).ToList();
        Assert.Equal(ab.Count, ba.Count);
        foreach (var (x, y) in ab.OrderBy(p => p.Item2).ThenBy(p => p.Item3).Zip(ba))
        {
            Assert.Equal((x.Item1, x.Item2, x.Item3), (y.Item1, y.Item2, y.Item3));
            Assert.Equivalent(x.Item4, y.Item4, strict: true);
        }
        Assert.True(ab.Count > 20);
        // the rules' candidates come from the edge alone: a road cut into pieces continues its pitch
        var whole = Edge("road", "a", "b", 7, (E0, N0), (E0 + 300, N0), (E0 + 600, N0));
        var first = Edge("road", "a", "m", 7, (E0, N0), (E0 + 300, N0));
        var second = Edge("road~2", "m", "b", 7, (E0 + 300, N0), (E0 + 600, N0)) with { BaseOffsetM = 300 };
        IReadOnlyList<StreetStretch> Ctx(GraphEdge g) => [new(0, 1000, "l", "residential", "residential"), new(0, 1000, "r", "residential", "residential")];
        var once = StreetRules.Edge(whole, Ctx(whole), StreetRules.Rules.All).Where(i => i.K == "lamp").Select(i => Math.Round(i.E, 6)).ToList();
        var cut = StreetRules.Edge(first, Ctx(first), StreetRules.Rules.All).Concat(StreetRules.Edge(second, Ctx(second), StreetRules.Rules.All))
            .Where(i => i.K == "lamp").Select(i => Math.Round(i.E, 6)).ToList();
        Assert.Equal(once, cut);
    }

    [Fact]
    public void LampsFollowThePitchAndLayoutOfTheRoad()
    {
        static List<StreetItem> Lamps(double width, string rc)
        {
            var e = Edge("r" + width + rc, "a", "b", width, (E0, N0), (E0, N0 + 1000));
            return [.. StreetRules.Edge(e, Shops(e, rc), StreetRules.Rules.Lamps)];
        }
        double Pitch(List<StreetItem> l) => l.Select(i => i.N).Order().Zip(l.Select(i => i.N).Order().Skip(1), (a, b) => b - a).Average();
        var narrow = Lamps(6, "residential");
        Assert.Single(narrow.Select(i => Math.Sign(i.E - E0)).Distinct());                     // under 8 m: one side
        Assert.InRange(Pitch(narrow), 28, 35);
        var mid = Lamps(10, "secondary");
        Assert.Equal(2, mid.Select(i => Math.Sign(i.E - E0)).Distinct().Count());              // 8-12 m: staggered
        Assert.InRange(Pitch(mid), 30, 35);
        var wide = Lamps(14, "trunk");
        Assert.Equal(wide.Count(i => i.E > E0), wide.Count(i => i.E < E0));                     // beyond 12 m: opposite pairs
        Assert.All(wide, i => Assert.InRange(Math.Abs(i.E - E0), 7.5, 7.8));                    // kerb + 0.5-0.8 m
        // no lamps on a park side, none without stretches
        var e = Edge("park", "a", "b", 7, (E0, N0), (E0, N0 + 500));
        Assert.Empty(StreetRules.Edge(e, [new(0, 600, "l", "park", "primary"), new(0, 600, "r", "park", "primary")], StreetRules.Rules.All));
        Assert.Empty(StreetRules.Edge(e, [], StreetRules.Rules.All));
    }

    [Fact]
    public void RulesHonourBoroughsAndTheSecurityStreets()
    {
        // R-EV: about 1 in 6 residential lamps in Kensington and Chelsea carry the socket; none in Camden
        var e = Edge("res", "a", "b", 14, (E0, N0), (E0, N0 + 6000));
        IReadOnlyList<StreetStretch> In(string b) => [new(0, 7000, "l", "residential", "residential", b), new(0, 7000, "r", "residential", "residential", b)];
        var rbkc = StreetRules.Edge(e, In("rbkc"), StreetRules.Rules.Lamps);
        Assert.InRange(rbkc.Count(i => i.St == "socket") / (double)rbkc.Count, 0.08, 0.28);
        Assert.DoesNotContain(StreetRules.Edge(e, In("cam"), StreetRules.Rules.Lamps), i => i.St == "socket");
        // R-POLE only in the outer boroughs
        Assert.Contains(StreetRules.Edge(e, In("eal"), StreetRules.Rules.Kit), i => i.K == "utility_pole");
        Assert.DoesNotContain(StreetRules.Edge(e, In("wcc"), StreetRules.Rules.Kit), i => i.K == "utility_pole");
        // R-HVM: Whitehall's kerbs are lined with bollards 1.4 m apart, broken by planters
        var whitehall = new GraphEdge("whitehall", "Whitehall", "a", "b", Edge("w", "a", "b", 12, (E0, N0), (E0, N0 + 200)).Points, 200, 12, true);
        var hvm = StreetRules.Edge(whitehall, Shops(whitehall), StreetRules.Rules.Kit);
        Assert.InRange(hvm.Count(i => i.K == "hvm_bollard"), 220, 290);
        Assert.InRange(hvm.Count(i => i.K == "hvm_planter"), 12, 40);
    }

    [Fact]
    public void ContextFallsBackOnTheOsmRoadClass()
    {
        var e = Edge("x", "a", "b", 7, (E0, N0), (E0, N0 + 100));
        var markings = MarkingsData.Parse("""
            {"ways":{"osm-1":{"hw":"trunk"},"osm-2":{"hw":"residential"},"osm-3":{"hw":"cycleway"}},
             "edges":{"x":[{"from":0,"to":40,"way":"osm-1"},{"from":40,"to":80,"way":"osm-2"},{"from":80,"to":100,"way":"osm-3"}]}}
            """);
        var ctx = StreetRules.Context(e, StreetFurnitureData.Empty, markings);
        Assert.Equal(4, ctx.Count);   // two ways, both sides; none on the cycle track
        Assert.Equal(("trunk", "shop", true), (StreetRules.At(ctx, 10, "l")!.Rc, StreetRules.At(ctx, 10, "l")!.Frontage, StreetRules.At(ctx, 10, "l")!.Tlrn));
        Assert.Equal("residential", StreetRules.At(ctx, 50, "r")!.Frontage);
        Assert.Equal("residential", StreetRules.At(ctx, 90, "r")!.Rc);   // the last street runs on over the cycle track to the edge's end
        // a gap between runs (a junction, no lane line drawn) takes the run before it; an edge with no runs is a residential street
        var gappy = MarkingsData.Parse("""{"ways":{"osm-1":{"hw":"primary"}},"edges":{"x":[{"from":20,"to":30,"way":"osm-1"},{"from":70,"to":75,"way":"osm-1"}]}}""");
        Assert.All(new[] { 0.0, 50, 99 }, s => Assert.Equal("primary", StreetRules.At(StreetRules.Context(e, StreetFurnitureData.Empty, gappy), s, "l")!.Rc));
        Assert.Equal("residential", StreetRules.At(StreetRules.Context(e, StreetFurnitureData.Empty, MarkingsData.Parse("{}")), 50, "l")!.Rc);
        // D's street_context wins, by the edge's id or its base road's (shifted)
        var data = StreetFurnitureData.Parse("""{"street_context":{"x":[{"s0":0,"s1":100,"side":"l","frontage":"civic","rc":"primary","b":"wcc"}]}}""");
        Assert.Equal("civic", Assert.Single(StreetRules.Context(e, data, markings)).Frontage);
        var piece = Edge("x~2", "m", "b", 7, (E0, N0 + 60), (E0, N0 + 100)) with { BaseOffsetM = 60 };
        Assert.Equal((-60, 40), (StreetRules.Context(piece, data, markings)[0].S0, StreetRules.Context(piece, data, markings)[0].S1));
    }

    [Fact]
    public void ModelsComeFromThePaletteTheVariantsOrAStandIn()
    {
        var lamp = new StreetItem("lamp", E0, N0, B: "wcc", Rc: "residential");
        var v = PropVariation.For("lamp", E0, N0, new PropContext(Palette, "wcc", "residential"));
        Assert.Equal("lamp-column-5", StreetRules.Model(lamp, v, _ => true));                       // the palette's pick
        Assert.Equal("modern-lamp", StreetRules.Model(lamp, v, m => m == "modern-lamp"));           // none of A's GLBs yet
        Assert.Null(StreetRules.Model(lamp, v, _ => false));                                         // nothing in the kit: left out
        Assert.Equal("pedestrian-signal", StreetRules.Model(new("signal", E0, N0, Role: "ped"), null, m => m == "pedestrian-signal"));
        Assert.Equal("sign-no-right-turn", StreetRules.Model(new("restriction", E0, N0, Sign: "no_right_turn"), null, _ => true));
        Assert.Equal("hvm-bollard-city", StreetRules.Model(new("hvm_bollard", E0, N0, B: "col"), null, _ => true));
        Assert.Null(StreetRules.Model(new("cctv", E0, N0, V: "wall"), null, _ => true));
        Assert.Null(StreetRules.Model(new("no_such_kind", E0, N0), null, _ => true));
        // a family's variants spread over the street by position
        var cabinets = Enumerable.Range(0, 60).Select(i => StreetRules.Model(new("cabinet", E0 + i * 13.7, N0), null, _ => true)).Distinct();
        Assert.Equal(3, cabinets.Count());
        Assert.All(StreetFurniture.Models, m => Assert.False(string.IsNullOrEmpty(m)));
        Assert.Contains("lamp-column-12", StreetFurniture.Models);
    }

    [Fact]
    public void OsmItemsWinAndExpand()
    {
        StreetItem[] osm = [new("waste_basket", E0, N0), new("supermarket", E0 + 50, N0, Parking: [E0 + 90, N0 + 40]),
            new("signal", E0, N0 + 20, Brg: 1.0)];
        var rule = new[] { new StreetItem("bin", E0 + 5, N0), new StreetItem("bin", E0 + 40, N0) };
        Assert.Equal(E0 + 40, Assert.Single(StreetRules.OsmWins(rule, osm)).E);
        var expanded = StreetRules.Expand(osm).ToList();
        Assert.Equal(["waste_basket", "trolley_row", "trolley_bay", "signal"], expanded.Select(i => i.K));
        Assert.Equal((E0 + 90, N0 + 40), (expanded[2].E, expanded[2].N));
        Assert.Equal(1.0 + Math.PI, expanded[3].Face);
    }

    [Fact]
    public void GuardRailRunsOnlyAtSignalisedPrimaryJunctions()
    {
        GraphEdge[] edges = [Edge("w", "w", "j", 8, (E0 - 100, N0), (E0, N0)), Edge("e", "j", "e", 8, (E0, N0), (E0 + 100, N0)),
            Edge("s", "j", "s", 7, (E0, N0), (E0, N0 - 100))];
        IReadOnlyList<StreetStretch> Ctx(GraphEdge g) => Shops(g);
        Assert.Empty(StreetRules.GuardRails(edges, [], Ctx));
        var runs = StreetRules.GuardRails(edges, [new StreetItem("signal", E0 + 6, N0 + 6)], Ctx);
        Assert.InRange(runs.Count, 1, 6);
        foreach (var r in runs)
        {
            Assert.Equal(("guard-rail", "rule:pgr"), (r.T, r.Src));
            var len = r.Pts.Zip(r.Pts.Skip(1), (a, b) => double.Hypot(b[0] - a[0], b[1] - a[1])).Sum();
            Assert.InRange(len, 5.99, 20.01);
            Assert.All(r.Pts, p => Assert.True(Math.Min(Math.Abs(p[1] - N0), Math.Abs(p[0] - E0)) is var d && (d > 3.9 && d < 4.6 || d > 3.4 && d < 4.0)));
        }
        Assert.Empty(StreetRules.GuardRails(edges, [new StreetItem("signal", E0 + 6, N0 + 6)], g => Shops(g, "residential")));
    }

    [Fact]
    public void EurobinsStandInSideStreetsOffShopStretches()
    {
        GraphEdge[] edges = [Edge("high", "a", "b", 10, (E0, N0), (E0 + 200, N0))];
        (double[][], double)[] side = [([[E0 + 100, N0 - 5], [E0 + 100, N0 - 80]], 3)];
        var bins = StreetRules.Eurobins(side, edges, g => Shops(g));
        Assert.InRange(bins.Count, 1, 3);
        // 4-10 m past the side street's own footway (its 3 m half and 2 m), beyond the main road's 5 m half: 14-20 m from the centreline
        Assert.All(bins, b => Assert.InRange(N0 - b.N, 14 - 0.01, 20 + 0.01));
        // the same when OSM starts the side street on the main road's centreline, not at its kerb
        Assert.All(StreetRules.Eurobins([([[E0 + 100, N0], [E0 + 100, N0 - 80]], 3)], edges, g => Shops(g)),
            b => Assert.InRange(N0 - b.N, 14 - 0.01, 20 + 0.01));
        Assert.All(bins, b => Assert.Equal(3.9, Math.Abs(b.E - E0 - 100), 6));
        Assert.Empty(StreetRules.Eurobins(side, edges, g => [new(0, 300, "r", "residential", "residential"), new(0, 300, "l", "residential", "residential")]));
    }

    [Fact]
    public void BoundaryRunsCutIntoSectionsPostsAndGates()
    {
        var run = new BoundaryRun("iron-rail", 0, [[0, 0, 5], [10, 0, 6]], "osm/way/1");
        var pieces = BoundarySections.Cut(run, (_, _) => true);
        Assert.Equal(5, pieces.Count(p => p.Kind == BoundaryPieceKind.Section));
        Assert.Equal(2, pieces.Count(p => p.Kind == BoundaryPieceKind.Post));
        Assert.Equal(5.5, pieces.Single(p => p.Kind == BoundaryPieceKind.Section && Math.Abs(p.E - 5) < 1e-6).H, 6);
        // a gate-wide gap: its sections go, posts close both sides, a gate stands in it
        var gated = BoundarySections.Cut(run with { Gaps = [[4.5, 5.5]] }, (_, _) => true);
        Assert.Equal(4, gated.Count(p => p.Kind == BoundaryPieceKind.Section));   // only the 4-6 section overlaps the gap
        Assert.Equal(4, gated.Count(p => p.Kind == BoundaryPieceKind.Post));
        Assert.Equal(5, Assert.Single(gated, p => p.Kind == BoundaryPieceKind.Gate).E, 6);
        // a run drawn across a ridden 4 m lane is cut 2.2 m either side of its centreline
        var guard = LaneGuard.For([Edge("lane", "a", "b", 4, (20, -50), (20, 50))]);
        var across = BoundarySections.Cut(new("dwarf-wall", 0.9, [[0, 0, 0], [40, 0, 0]], "osm/way/2"), (e, n) => !guard.Blocks(e, n, 0.15));
        Assert.All(across.Where(p => p.Kind == BoundaryPieceKind.Section), p => Assert.True(Math.Abs(p.E - 20) - 1 >= 2.2 - 1e-9));
        Assert.Equal(4, across.Count(p => p.Kind == BoundaryPieceKind.Post));
        // a corner post where the run turns; a Heras panel is 3.5 m
        Assert.Single(BoundarySections.Cut(new("iron-rail", 0, [[0, 0, 0], [10, 0, 0], [10, 10, 0]], "rule:front"), (_, _) => true),
            p => p.Kind == BoundaryPieceKind.Corner);
        Assert.Equal(2, BoundarySections.Cut(new("heras-panel", 0, [[0, 0, 0], [7, 0, 0]], "rule:front"), (_, _) => true)
            .Count(p => p.Kind == BoundaryPieceKind.Section));
    }
}

/// <summary>Plan section 1's audit on the built london_p1 world: about 73 of the 116 km of town roads had no furniture. Every Town road now
/// takes the rules: its context covers it end to end and it is lit at the rule's pitch.</summary>
public class LondonStreetRulesTests(Xunit.Abstractions.ITestOutputHelper output)
{
    [Fact]
    public void TownRoads_AreCoveredAndLitEndToEnd()
    {
        if (!London.Available) return;
        var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")));
        var edges = RoadGraph.Load(ix.World(File.ReadAllText(Path.Combine(London.Dir, "graph.json")),
            File.ReadAllText(Path.Combine(London.Dir, "routes.json")))).Edges.Values.ToArray();
        var markings = MarkingsData.Parse(File.ReadAllText(Path.Combine(London.Dir, "markings.json")));
        var data = StreetFurnitureData.Parse(File.ReadAllText(Path.Combine(London.Dir, "street_furniture.json")));
        double km = 0, lamps = 0;
        foreach (var e in edges.Where(e => RoadDressings.For(e.RoadName) == RoadDressing.Town))
        {
            var ctx = StreetRules.Context(e, data, markings);
            var covered = ctx.Where(c => c.Side == "l").Sum(c => Math.Min(c.S1, e.LengthM) - Math.Max(c.S0, 0));
            Assert.True(covered > e.LengthM * 0.95, $"{e.Id}: context covers {covered:0} of {e.LengthM:0} m");
            km += e.LengthM / 1000;
            lamps += StreetRules.Edge(e, ctx, StreetRules.Rules.All).Count(i => i.K == "lamp");
        }
        output.WriteLine($"town roads {km:0.0} km, {lamps} rule lamps ({lamps / km:0} per km)");
        Assert.True(km > 60, $"{km:0.0} km of town roads");
        Assert.InRange(lamps / km, 22, 60);   // 28-45 m pitch, one side to both
    }
}
