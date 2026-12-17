using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>Furniture plan §4.4.7: StreetRules and LaneGuard on synthetic streets, through StreetFurniture.Place as the game runs them.
/// Whatever survives stands clear of every ridden centreline and junction turn by the corridor's 1.9 m plus its own radius, measured
/// here straight from the lines, not through the guard's boxes.</summary>
public class StreetRulesLaneTests
{
    internal static GraphEdge Edge(string id, string from, string to, double widthM, params (double E, double N)[] pts)
    {
        var len = pts.Zip(pts.Skip(1), (a, b) => double.Hypot(b.E - a.E, b.N - a.N)).Sum();
        return new(id, id, from, to, [.. pts.Select(p => new TrackSample(p.E, p.N, 10, 0, 0, 0, id, 0, 1))], len, widthM, Cars: true);
    }

    internal static IReadOnlyList<StreetStretch> Shops(GraphEdge e, string rc = "primary", string? b = "wcc") =>
        [new(0, e.LengthM + 1, "l", "shop", rc, b), new(0, e.LengthM + 1, "r", "shop", rc, b)];

    internal static List<StreetPlacement> Run(GraphEdge[] edges, params StreetItem[] extra)
    {
        var roads = new LineIndex();
        foreach (var e in edges) roads.Add([.. e.Points.Select(p => new[] { p.E, p.N })], e.WidthM / 2);
        var items = extra.Concat(edges.SelectMany(e => StreetRules.Edge(e, Shops(e), StreetRules.Rules.All)));   // OSM's first, as the game
        return StreetFurniture.Place(items, roads, new CrossingZones(MarkingsData.Empty), (_, _, _) => true, ridden: roads, model: i => i.K,
            lane: LaneGuard.For(edges));
    }

    static double SegDist((double E, double N) a, (double E, double N) b, double e, double n)
    {
        double de = b.E - a.E, dn = b.N - a.N, len2 = de * de + dn * dn;
        var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - a.E) * de + (n - a.N) * dn) / len2, 0, 1);
        return double.Hypot(e - a.E - de * t, n - a.N - dn * t);
    }

    /// <summary>No placed piece within 1.9 m plus its radius of any edge's or turn's centreline.</summary>
    static void AssertClear(GraphEdge[] edges, List<StreetPlacement> placed)
    {
        var lines = edges.Select(e => e.Points.Select(p => (p.E, p.N)).ToArray())
            .Concat(LaneCorridor.Turns(edges).Select(t => t.Points.Select(p => (p.E, p.N)).ToArray())).ToList();
        foreach (var p in placed)
        {
            var r = StreetFurniture.Spec(p.Item!.K).RadiusM;
            var d = lines.Min(l => l.Zip(l.Skip(1), (a, b) => SegDist(a, b, p.E, p.N)).DefaultIfEmpty(double.MaxValue).Min());
            Assert.True(d >= LaneGuard.HalfM + r, $"{p.Item.K} at ({p.E:0.00}, {p.N:0.00}) stands {d:0.00} m from a ridden centreline");
        }
    }

    [Fact]
    public void AFourMetreLane_KeepsItsKerbLampsAndKitOutsideTheCorridor()
    {
        GraphEdge[] edges = [Edge("lane", "a", "b", 4, (0, 0), (0, 240))];
        var placed = Run(edges);
        AssertClear(edges, placed);
        // a 4 m lane's kerb lamps stand 2.5-2.8 m out, past the corridor's 1.9 m, their 0.35 m and the guard's margin: they stay
        Assert.True(placed.Count(p => p.Item!.K == "lamp") >= 5, $"{placed.Count(p => p.Item!.K == "lamp")} lamps on 240 m");
        Assert.Contains(placed, p => p.Item!.K == "hydrant");
    }

    [Fact]
    public void ATJunctionWithAThreeMetreCornerRadius_KeepsTheTurnsClear()
    {
        // an 8 m main road east-west through J, a 6 m side road leaving it south round a 3 m radius bend
        var arc = Enumerable.Range(0, 7).Select(i => i * Math.PI / 12).Select(t => (3 * Math.Sin(t), -3 + 3 * Math.Cos(t)));
        GraphEdge[] edges =
        [
            Edge("west", "w", "j", 8, (-150, 0), (0, 0)), Edge("east", "j", "e", 8, (0, 0), (150, 0)),
            Edge("side", "j", "s", 6, [.. arc, (3, -150)]),
        ];
        var placed = Run(edges);
        AssertClear(edges, placed);
        Assert.Contains(placed, p => p.Item!.K == "lamp" && double.Hypot(p.E, p.N) < 40);   // the corners still have kit near them
    }

    [Fact]
    public void ADualCarriagewayWithAnIsland_KeepsTheReserveIslandAndDropsOneOnTheRoad()
    {
        // two 6 m one-way carriageways, centrelines 10 m apart: a 4 m reserve between their kerbs
        GraphEdge[] edges = [Edge("eastbound", "a", "b", 6, (0, 5), (200, 5)), Edge("westbound", "c", "d", 6, (200, -5), (0, -5))];
        var placed = Run(edges, new StreetItem("island", 100, 0), new StreetItem("island", 150, 5.5));
        AssertClear(edges, placed);
        Assert.Contains(placed, p => p.Item!.K == "island" && Math.Abs(p.E - 100) < 1e-6);
        Assert.DoesNotContain(placed, p => p.Item!.K == "island" && Math.Abs(p.E - 150) < 1e-6);
        Assert.Contains(placed, p => p.Item!.K == "lamp" && p.N > 5);   // each 6 m carriageway lit on one side
        Assert.Contains(placed, p => p.Item!.K == "lamp" && p.N < -5);
        Assert.Contains(placed, p => Math.Abs(p.N) < 2);                  // and the reserve has kit: 3-4 m from either line
    }

    [Fact]
    public void TheLaneRule_TakesAModelsOwnFootprint()
    {   // a traffic island's nose 2.9 m off a 3 m road: inside the corridor by its spec's 1 m, clear by its model's 0.3 m foot
        var road = new[] { Edge("x", "a", "b", 3, (0, 0), (0, 100)) };
        var roads = new LineIndex();
        roads.Add([[0, 0], [0, 100]], 1.5);
        var island = new StreetItem("island", 2.9, 50);
        List<StreetPlacement> With(Func<string, double?>? foot) => StreetFurniture.Place([island], roads, new CrossingZones(MarkingsData.Empty),
            (_, _, _) => true, ridden: roads, model: i => i.K, lane: LaneGuard.For(road), foot: foot);
        Assert.Empty(With(null));
        Assert.Single(With(m => m == "island" ? 0.3 : null));
    }

    [Fact]
    public void AWallPlate_FacingAlongTheRoad_KeepsItsEndsOutOfTheLane()
    {   // a corner building's end wall 2.2 m off a 5 m road's centreline, its plate facing along the road: its 0.5 m half length reaches
        // 1.7 m from the line, so it goes; turned to face the road (its length along the kerb) it stays
        var road = new[] { Edge("x", "a", "b", 5, (0, 0), (0, 100)) };
        var roads = new LineIndex();
        roads.Add([[0, 0], [0, 100]], 2.5);
        List<StreetPlacement> Plate(double face) => StreetFurniture.Place([new StreetItem("name_plate", 2.2, 50, V: "wall", Face: face)], roads,
            new CrossingZones(MarkingsData.Empty), (_, _, _) => true, ridden: roads, model: i => i.K, lane: LaneGuard.For(road), foot: _ => 0.045);
        Assert.Empty(Plate(0));             // facing north, along the road
        Assert.Single(Plate(-Math.PI / 2));   // facing west, at the road
    }

    [Fact]
    public void ANarrowBend_LosesWhatWouldStandInItsCorridor()
    {
        // a 3 m path round a hairpin of 4 m radius: kerb lamps would stand 2.0-2.3 m out, inside the corridor and its margin
        var top = Enumerable.Range(0, 13).Select(i => Math.PI - i * Math.PI / 12).Select(t => (4 + 4 * Math.Cos(t), 56 + 4 * Math.Sin(t)));
        GraphEdge[] edges = [Edge("bend", "a", "b", 3, [(0.0, 0.0), .. top, (8.0, 0.0)])];
        var placed = Run(edges);
        AssertClear(edges, placed);
        Assert.DoesNotContain(placed, p => p.Item!.K == "lamp" && p.N is > 3 and < 63);   // none along it (past its ends is clear)
    }

    [Fact]
    public void LaneGuard_BlocksOnlyWhatOverlapsTheCorridorsHeight()
    {
        var guard = LaneGuard.For([Edge("x", "a", "b", 4, (0, 0), (0, 100))]);
        Assert.True(guard.Blocks(2.0, 50, 0.2));
        Assert.False(guard.Blocks(2.5, 50, 0.2));
        Assert.False(guard.Blocks(0, 50, 0.2, z1: 0.1));      // a ground-flush cover
        Assert.False(guard.Blocks(0, 50, 0.2, z0: 2.4));      // an overhang above 2.3 m
        Assert.False(guard.Blocks(500, 500, 0.2));
    }
}
