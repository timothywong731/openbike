using OpenBike.Core.World;
using Xunit.Abstractions;

namespace OpenBike.Core.Tests.World;

/// <summary>Loose street kit: a wall fixture (a name plate, a hydrant plate, a wall lantern) hangs on the face of a wall the game draws,
/// and every piece stands on the ground or deck under it.</summary>
public class FloatingPropsTests(ITestOutputHelper output)
{
    const double E0 = 530000, N0 = 180000;
    static readonly double[][] Block = [[E0 + 6, N0 - 10], [E0 + 20, N0 - 10], [E0 + 20, N0 + 10], [E0 + 6, N0 + 10]];
    static LineIndex Road() => new LineIndex().Add([[E0, N0 - 50], [E0, N0 + 50]], 3);   // a 6 m carriageway running north

    [Fact]
    public void SignIsFlushWithAnObliqueWallOrStandsOnPostsAtACorner()
    {
        double[][] block = [[E0 + 5, N0 - 4], [E0 + 7, N0 + 4], [E0 + 14, N0 + 4], [E0 + 14, N0 - 4]];
        var clear = StreetFurniture.ClearOfBuildings([(block, 0)]);
        var walls = new LineIndex().Add([.. block, block[0]], 0);
        var plate = new StreetItem("name_plate", E0 + 3.6, N0, V: "wall", Txt: "Long London Street", Face: 0);
        var fitted = StreetFurniture.OnWall(plate, Road(), clear, walls);
        Assert.Equal("wall", fitted.V);
        Assert.Equal(Math.Atan2(-4, 1), fitted.Face!.Value, 6);
        Assert.Equal(.002, walls.Nearest(fitted.E, fitted.N, 1)!.Value.D, 5);
        var corner = StreetFurniture.OnWall(plate with { N = N0 - 3.9 }, Road(), clear, walls);
        Assert.Equal("posts", corner.V);
        var post = Assert.Single(StreetFurniture.Place([corner], Road(), new CrossingZones(MarkingsData.Empty),
            (_, _, _) => true, model: _ => "street-name-plate-posts"));
        Assert.Equal((-1d, 0d), (post.FaceE, post.FaceN));
    }

    [Fact] // a corner plate mapped 3 m off the building goes on its face, facing the road; with no face drawn there it goes on posts
    public void AWallPlateHangsOnTheDrawnFaceBehindIt_ElseGoesOnPosts()
    {
        var plate = new StreetItem("name_plate", E0 + 3, N0, V: "wall", Txt: "Test Street", Face: 0);
        var clear = StreetFurniture.ClearOfBuildings([(Block, 0)]);
        var walls = new LineIndex().Add([.. Block, Block[0]], 0);
        var on = StreetFurniture.OnWall(plate, Road(), clear, walls);
        Assert.Equal(("wall", E0 + 5.998, N0), (on.V, Math.Round(on.E, 3), on.N));
        Assert.Equal(-Math.PI / 2, on.Face!.Value, 6);   // facing west, to the road
        // the same outline under a landmark model (FaceM proud) or a building nothing draws: no wall to hang on
        var landmark = StreetFurniture.ClearOfBuildings([(Block, 2.0)]);
        var none = new LineIndex();
        Assert.Equal(("posts", E0 + 3), (StreetFurniture.OnWall(plate, Road(), landmark, none).V, StreetFurniture.OnWall(plate, Road(), landmark, none).E));
        Assert.Equal("posts", StreetFurniture.OnWall(plate, Road(), clear, none).V);
        // too far for a plate: posts; a wallable lamp stays a column, a hydrant a marker
        Assert.Equal("posts", StreetFurniture.OnWall(plate with { E = E0 + 1.5 }, Road(), clear, walls).V);
        Assert.Equal(("lamp", null), StreetFurniture.OnWall(new StreetItem("lamp", E0 + 4, N0, V: StreetRules.Wallable), Road(), landmark, none) is var l ? (l.K, l.V) : default);
        Assert.Equal("wall_lamp", StreetFurniture.OnWall(new StreetItem("lamp", E0 + 4, N0, V: StreetRules.Wallable), Road(), clear, walls).K);
        Assert.Null(StreetFurniture.OnWall(new StreetItem("hydrant", E0 + 4, N0), Road(), landmark, none).V);
    }

    /// <summary>The detector: every OSM and rule item of london_p1 the street kit mounts or stands, placed as StreetKit.Chunk does (its
    /// Core part, as LondonStreetKitTests), then measured: a wall fixture more than LooseM off the nearest outline the game draws, and a
    /// piece whose foot stands more than LooseM over the ground, a road ribbon or a deck under it.</summary>
    [LondonData]
    public void NoStreetPieceHangsOffAWallOrOverTheGround()
    {
        const double LooseM = 0.3;
        var root = Path.GetFullPath(Path.Combine(London.Dir, "..", "..", ".."));
        var heroes = HeritageSite.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/heritage.json"))).Sites.Select(s => s.Name).ToHashSet();
        var regents = RegentsSet.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/regents.json")), _ => true);
        var parkKit = ParkKitData.Parse(File.ReadAllText(Path.Combine(London.Dir, "park_kit.json")));
        var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")));
        var markings = MarkingsData.Parse(File.ReadAllText(Path.Combine(London.Dir, "markings.json")));
        var data = StreetFurnitureData.Parse(File.ReadAllText(Path.Combine(London.Dir, "street_furniture.json")));
        var structures = RoadStructuresData.Parse(File.ReadAllText(Path.Combine(London.Dir, "road_structures.json")));
        var edges = RoadGraph.Load(London.Data.Value.World).Edges.Values.ToList();
        var decks = new LineIndex();   // what stands over the terrain: a ridden bridge's deck to its drawn half, footways and all
        foreach (var d in structures.Decks) decks.Add(d.Line, d.Half);
        var found = new List<(string Kind, string Where, double E, double N, double Gap, string What)>();
        var placedCount = 0;
        foreach (var c in ix.Chunks)
        {
            bool Inside(double e, double n) => e >= c.E0 && e < c.E1 && n >= c.N0 && n < c.N1;
            bool Near(double e, double n, double m) => e >= c.E0 - m && e < c.E1 + m && n >= c.N0 - m && n < c.N1 + m;
            var close = edges.Where(e => e.Points.Any(p => Near(p.E, p.N, 30))).ToList();
            var osm = StreetRules.Expand(data.Items.Where(i => Near(i.E, i.N, 50))).ToList();
            var items = osm.Where(i => Inside(i.E, i.N)).ToList();
            var rules = close.SelectMany(e => StreetRules.Edge(e, StreetRules.Context(e, data, markings), RoadDressings.For(e.RoadName) switch {
                RoadDressing.Town => StreetRules.Rules.All, RoadDressing.Street or RoadDressing.Mall => StreetRules.Rules.Kit, _ => StreetRules.Rules.None,
            })).Where(i => Inside(i.E, i.N));
            items.AddRange(StreetRules.OsmWins(rules, osm));
            if (items.Count == 0) continue;
            var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", c.Id, "world.json")));
            var hm = Heightmap.FromBytes(File.ReadAllBytes(Path.Combine(London.Dir, "chunks", c.Id, chunk.Terrain.File)), chunk.Terrain);
            var cover = File.ReadAllBytes(Path.Combine(London.Dir, "chunks", c.Id, chunk.Landcover.File));
            bool Land(double e, double n)   // SceneryBuilder.Landcover's isLand(e, n, [0, 1, 3, 4]): not water nor what the kit keeps off
            {
                var t = chunk.Terrain; int col = (int)((e - t.E0) / t.CellM + 0.5), row = (int)((n - t.N0) / t.CellM + 0.5);
                return col >= 0 && row >= 0 && col < t.Cols && row < t.Rows && cover[row * t.Cols + col] is 0 or 1 or 3 or 4;
            }
            LineIndex carriageways = new(), all = new(), ridden = new(), paved = new(), ribbons = new();
            foreach (var e in close)
            {
                var half = (e.BaseId == "the-mall" ? NearbySite.MallWidth(e.WidthM, 400) : e.WidthM) / 2;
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
            var buildings = StreetFurniture.ClearOfBuildings(chunk.Buildings.Select(b => (b.Footprint, StreetFurniture.FaceM("london_p1", b.Id, heroes, regents))));
            var drawn = chunk.Buildings.Where(b => !StreetFurniture.ModelStandsIn("london_p1", b.Id, heroes, regents, true, parkKit)).ToArray();
            var walls = StreetFurniture.DrawnWalls(drawn);
            var outlines = new LineIndex();
            foreach (var b in drawn.Where(b => b.Footprint.Length > 2)) outlines.Add([.. b.Footprint, b.Footprint[0]], 0);
            var mounted = items.Select(i => StreetFurniture.OnWall(i, carriageways, buildings, walls)).ToList();
            var bridges = structures.Decks.Where(d => d.Line.Any(p => Near(p[0], p[1], 30))).ToList();
            bool Off(double e, double n, double r) =>   // water, or the air beside a drawn deck
                !Land(e, n) || StreetRules.OverVoid(close, bridges, hm.HeightAt, e, n, r, 0.15);
            var placed = StreetFurniture.Place(mounted, carriageways, new CrossingZones(markings), (e, n, r) => Inside(e, n) && !all.Near(e, n, r) && buildings(e, n, r) && !Off(e, n, r),
                ridden, null, paved, i => StreetRules.Model(i, null, _ => true) ?? StreetFurniture.DefaultModel(i), LaneGuard.For(close),
                (e, n, r) => Inside(e, n) && buildings(e, n, r) && !Off(e, n, r));
            placedCount += placed.Count;
            foreach (var p in placed)
            {
                var i = p.Item!;
                var where = i.B ?? "-";
                if (i.K == "wall_lamp" || i.V == "wall")
                {   // hung on a face: the nearest outline the game draws is right behind it
                    double Gap(double s) => outlines.Nearest(p.E + s * p.FaceN, p.N - s * p.FaceE, 10)?.D ?? 10;
                    var half = i.K == "name_plate" ? .46 * StreetRules.PlateScale(i.Txt) : .08;
                    var gap = Math.Max(Gap(0), Math.Max(Gap(-half), Gap(half)));
                    if (gap > .015) found.Add(("wall:" + i.K, where, p.E, p.N, gap, p.Model));
                    continue;
                }
                // the foot as StreetKit sets it, against what is drawn under it: the terrain, a ridden road's ribbon, a bridge's deck
                var foot = i.H ?? StreetRules.Ground(close, hm.HeightAt, p.E, p.N, 0.15);
                var under = hm.HeightAt(p.E, p.N);
                if (foot - under <= LooseM) continue;
                foreach (var e in close)
                    if (Along(e, p.E, p.N) is var (d, h) && d <= e.WidthM / 2) under = Math.Max(under, h + 0.15);
                foreach (var d in structures.Decks)
                    if (Along(d.Line, p.E, p.N) is var (dd, dh) && dd <= d.Half) under = Math.Max(under, dh + 0.15);
                if (foot - under <= LooseM) continue;
                var beside = decks.Nearest(p.E, p.N, 40) is { } k && k.D <= k.Reach + 8;
                found.Add(((beside ? "over:" : "lifted:") + i.K, where, p.E, p.N, foot - under, p.Model));
            }
        }
        output.WriteLine($"{placedCount} pieces placed; {found.Count} loose");
        foreach (var g in found.GroupBy(f => f.Kind).OrderByDescending(g => g.Count()))
            output.WriteLine($"{g.Key}: {g.Count()} ({string.Join(", ", g.GroupBy(f => f.Where).OrderByDescending(a => a.Count()).Select(a => $"{a.Key} {a.Count()}"))})");
        foreach (var f in found.OrderBy(f => f.Kind.StartsWith("lifted:")).ThenByDescending(f => f.Gap).Take(40))
            output.WriteLine($"  {f.Kind} {f.What} at ({f.E:0.00}, {f.N:0.00}) {f.Where}: {f.Gap:0.00} m");
        Assert.True(placedCount > 10000, $"{placedCount}");
        Assert.Empty(found);
    }

    static (double D, double H)? Along(GraphEdge e, double pe, double pn) =>
        Along([.. e.Points.Select(p => new[] { p.E, p.N, p.H })], pe, pn);

    /// <summary>The nearest point of a 3D polyline (e, n, h) in plan: its distance and height.</summary>
    static (double D, double H)? Along(double[][] l, double pe, double pn)
    {
        (double, double)? best = null;
        for (var i = 0; i + 1 < l.Length; i++)
        {
            double[] a = l[i], b = l[i + 1];
            double de = b[0] - a[0], dn = b[1] - a[1], len2 = de * de + dn * dn;
            var t = len2 < 1e-12 ? 0 : Math.Clamp(((pe - a[0]) * de + (pn - a[1]) * dn) / len2, 0, 1);
            var d = double.Hypot(a[0] + de * t - pe, a[1] + dn * t - pn);
            if (best is null || d < best.Value.Item1) best = (d, a[2] + t * (b[2] - a[2]));
        }
        return best;
    }
}
