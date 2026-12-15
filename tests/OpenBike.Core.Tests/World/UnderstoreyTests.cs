using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class UnderstoreyTests
{
    static double[][] Line(params (double E, double N)[] pts) => [.. pts.Select(p => new[] { p.E, p.N })];

    [Fact] public void Sections_CutTheLineIntoButtingTwoMetrePieces()
    {
        var s = Understorey.Sections(Line((0, 0), (10, 0)), (_, _) => true).ToList();
        Assert.Equal([1.0, 3, 5, 7, 9], s.Select(x => Math.Round(x.E, 6)));
        Assert.All(s, x => { Assert.Equal(2, x.LenM, 6); Assert.Equal((1.0, 0.0), (x.Te, x.Tn)); Assert.Equal(0, x.N, 6); });
        var odd = Understorey.Sections(Line((0, 0), (0, 9)), (_, _) => true).ToList();   // 9 m: five sections of 1.8 m, no gap at the end
        Assert.Equal(5, odd.Count);
        Assert.All(odd, x => Assert.Equal(1.8, x.LenM, 6));
        Assert.Equal(9 - 0.9, odd[^1].N, 6);
    }

    [Fact] public void Sections_LeaveOutAnyPieceWithAnEndOrMiddleWhereNotOk()
    {
        // A road crosses at 4 < e < 6: the two sections reaching into it go, their neighbours stay.
        var s = Understorey.Sections(Line((0, 0), (10, 0)), (e, _) => e is <= 4 or >= 6).Select(x => x.E).ToList();
        Assert.Equal([1.0, 3, 7, 9], s.Select(e => Math.Round(e, 6)));
    }

    [Fact] public void Sections_ReachPastACornerToCloseItsOutside()
    {
        // A right-angle corner at (10, 0): the last section before it and the first after reach 0.45 m past it (tan 45 deg x 0.45).
        var s = Understorey.Sections(Line((0, 0), (10, 0), (10, 10)), (_, _) => true, halfDepthM: 0.45).ToList();
        Assert.Equal(10, s.Count);
        Assert.Equal(2.45, s[4].LenM, 6); Assert.Equal(9 + 0.225, s[4].E, 6);
        Assert.Equal(2.45, s[5].LenM, 6); Assert.Equal(1 - 0.225, s[5].N, 6);
        Assert.All(s.Where((_, i) => i is not 4 and not 5), x => Assert.Equal(2, x.LenM, 6));
        // Straight on, nothing reaches past anything.
        Assert.All(Understorey.Sections(Line((0, 0), (5, 0), (10, 0)), (_, _) => true, halfDepthM: 0.45), x => Assert.True(x.LenM <= 2 + 1e-9));
    }

    [Theory] [InlineData(0.8)] [InlineData(0.95)] [InlineData(1.1)]
    public void Sections_StayOffAWalkerLineAPairWide(double offM)
    {
        // A hedge mapped along a footpath (or a pavement's walker line) 0.8-1.1 m away: walking pairs would brush it, so none of it stands.
        var walks = new LineIndex().Add(Line((528000, 183000), (528030, 183000)), 0);
        bool Ok(double e, double n) => !walks.Near(e, n, Understorey.WalkClearM(Understorey.HedgeReachM));
        Assert.Empty(Understorey.Sections(Line((528000, 183000 + offM), (528030, 183000 + offM)), Ok));
        Assert.Equal(15, Understorey.Sections(Line((528000, 183002), (528030, 183002)), Ok).Count()); // 2 m off: it all stands
        Assert.True(Understorey.WalkClearM(0) >= 0.45 + Pedestrians.PairSideM); // a body's half width beyond the outer walker of a pair
    }

    [Theory] [InlineData(false)] [InlineData(true)]
    public void InsetEdges_RunInsideTheRingAtTheInset(bool clockwise)
    {
        (double, double)[] corners = [(0, 0), (60, 0), (60, 40), (0, 40), (0, 0)];
        var ring = Line(clockwise ? [.. corners.Reverse()] : corners);
        var edges = Understorey.InsetEdges(ring, 1).ToList();
        Assert.Equal(4, edges.Count);
        Assert.Equal([38.0, 38, 58, 58], edges.Select(l => Math.Round(double.Hypot(l[1][0] - l[0][0], l[1][1] - l[0][1]), 6)).Order());
        foreach (var p in edges.SelectMany(l => l))
        {
            Assert.True(VegetationData.Inside(ring, p[0], p[1]));
            Assert.Equal(1, Math.Min(Math.Min(p[0], 60 - p[0]), Math.Min(p[1], 40 - p[1])), 6);
        }
    }

    [Fact] public void BedTiles_FillThePolygonAlongItsLongSide()
    {
        // A 10 x 4 m bed turned 30 degrees: five by two 2 m tiles, square to it, every corner inside.
        double c = Math.Cos(Math.PI / 6), s = Math.Sin(Math.PI / 6);
        (double, double) R(double x, double y) => (528000 + x * c - y * s, 183000 + x * s + y * c);
        var ring = Line(R(0, 0), R(10, 0), R(10, 4), R(0, 4), R(0, 0));
        var tiles = Understorey.BedTiles(ring).ToList();
        Assert.Equal(10, tiles.Count);
        foreach (var t in tiles)
        {
            Assert.Equal(1, t.Scale);
            Assert.Equal(0, Math.Sin(2 * (t.YawRad - Math.PI / 6)), 6);   // square to the long side (either way round)
            foreach (var (dx, dy) in new[] { (-0.99, -0.99), (0.99, -0.99), (0.99, 0.99), (-0.99, 0.99) })
                Assert.True(VegetationData.Inside(ring, t.E + dx * Math.Cos(t.YawRad) - dy * Math.Sin(t.YawRad), t.N + dx * Math.Sin(t.YawRad) + dy * Math.Cos(t.YawRad)));
        }
        var small = Understorey.BedTiles(Line((0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5), (0, 0))).Single(); // too small for a tile: one, scaled down
        Assert.Equal((0.75, 0.75), (Math.Round(small.E, 6), Math.Round(small.N, 6)));
        Assert.Equal(0.75, small.Scale, 6);
    }

    [Fact] public void BedTiles_LeaveAHoleBare()
    {
        // a 10 x 4 m bed round a 2 x 2 m plinth at its middle: the two tiles over the plinth go, the rest stay
        var ring = Line((0, 0), (10, 0), (10, 4), (0, 4), (0, 0));
        var tiles = Understorey.BedTiles(ring, [Line((4, 1), (6, 1), (6, 3), (4, 3), (4, 1))]).ToList();
        Assert.Equal(8, tiles.Count);
        Assert.DoesNotContain(tiles, t => t.E > 3.5 && t.E < 6.5);
        var speck = Understorey.BedTiles(ring, [Line((1.4, 0.4), (1.7, 0.4), (1.7, 0.7), (1.4, 0.7), (1.4, 0.4))]).ToList();   // a post off every test point
        Assert.Equal(9, speck.Count);
    }

    [Fact] public void Tufts_BothSidesOfThePathOnOkGroundOnly()
    {
        var path = Line((528000, 183000), (528100, 183000));
        var tufts = Understorey.Tufts(path, 1.5, (_, _) => true).ToList();
        Assert.InRange(tufts.Count, 120, 134);   // two per 1.5 m
        Assert.All(tufts, t => Assert.InRange(Math.Abs(t.N - 183000), Understorey.TuftNearM, Understorey.TuftFarM));
        Assert.Contains(tufts, t => t.N > 183000);
        Assert.Contains(tufts, t => t.N < 183000);
        Assert.Equal(tufts, Understorey.Tufts(path, 1.5, (_, _) => true).ToList());   // the same every build
        Assert.Empty(Understorey.Tufts(path, 1.5, (_, n) => n < 182000));
    }

    [Fact] public void CellPick_PlantsTwoOfTheGroupPerCell_AndEveryOneSomewhere()
    {
        // A cell draws one batch per model it holds: six shrubs a cell were six batches, two are two. Across cells every model is used.
        var seen = new HashSet<int>();
        for (var x = -20; x < 20; x++)
            for (var z = -20; z < 20; z++)
            {
                var picks = Enumerable.Range(0, 400).Select(i => Understorey.CellPick(6, x, z, TreeSizing.Seed(x * 250 + i * 1.7, z * 250 - i * 2.3))).ToHashSet();
                Assert.Equal(2, picks.Count);
                Assert.All(picks, k => Assert.InRange(k, 0, 5));
                Assert.Equal(picks, Enumerable.Range(0, 400).Select(i => Understorey.CellPick(6, x, z, TreeSizing.Seed(x * 250 + i * 1.7, z * 250 - i * 2.3))).ToHashSet());
                seen.UnionWith(picks);
            }
        Assert.Equal(6, seen.Count);
        Assert.Single(Enumerable.Range(0, 100).Select(i => Understorey.CellPick(3, 4, -7, i * 977, keep: 1)).Distinct());   // one tuft variant a cell
        Assert.Equal(2, Enumerable.Range(0, 100).Select(i => Understorey.CellPick(2, 4, -7, i * 977)).Distinct().Count());   // a group no bigger than keep: all of it
    }

    [Fact] public void Fill_OnePointASquare_InTheRingOutOfItsHoles_AndChunksAgree()
    {
        double[][] ring = [[521800, 175500], [521900, 175500], [521900, 175600], [521800, 175600], [521800, 175500]];
        double[][][] holes = [[[521840, 175540], [521860, 175540], [521860, 175560], [521840, 175560], [521840, 175540]]];
        var all = Understorey.Fill(ring, holes, 5, 521000, 175000, 522000, 176000).ToList();
        Assert.InRange(all.Count, 370, 385);   // 400 squares, less the hole's 16 (and the odd edge square's point outside)
        Assert.All(all, p => Assert.True(VegetationData.Inside(ring, p.E, p.N) && !VegetationData.Inside(holes[0], p.E, p.N)));
        Assert.All(all, p => Assert.Equal(TreeSizing.Seed(p.E, p.N), p.Hash));
        // two chunks split at 521850: together they give exactly the whole ring's points
        var west = Understorey.Fill(ring, holes, 5, 521000, 175000, 521850, 176000).Where(p => p.E < 521850);
        var east = Understorey.Fill(ring, holes, 5, 521850, 175000, 522000, 176000).Where(p => p.E >= 521850);
        Assert.Equal(all.OrderBy(p => p.E).ThenBy(p => p.N), west.Concat(east).OrderBy(p => p.E).ThenBy(p => p.N));
    }
}
