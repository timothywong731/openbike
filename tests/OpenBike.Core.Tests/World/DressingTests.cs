using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>London world dressing: the ride-through arches cut from their footprints, and the landmarks placed by the area.</summary>
public class DressingTests
{
    // The three arches of london_p1's chunks as the pipeline writes them (chunk world.json "arches"; footprints from OSM).
    const string Wellington = """{"id":"osm-24923117","name":"Wellington Arch","footprint":[[528436.45,179806.58],[528436.43,179799.02],[528436.4,179790.83],[528438.7,179790.81],[528438.69,179787.55],[528450.87,179787.49],[528450.88,179790.11],[528453.63,179790.09],[528453.67,179799.03],[528453.68,179806.24],[528451.51,179806.24],[528451.51,179809.61],[528438.76,179809.64],[528438.75,179806.58]],"base_h":14.05,"height_m":16.0,"e":528445.05,"n":179799.05,"heading_rad":1.578506,"clear_opening_width_m":8.0}""";
    const string Apsley = """{"id":"osm-185548919","name":"Apsley Gate","footprint":[[528316.78,179867.6],[528317.15,179866.58],[528314.82,179865.72],[528315.54,179863.75],[528317.83,179864.59],[528318.06,179863.97],[528319.67,179864.56],[528326.08,179866.9],[528325.96,179867.21],[528334.93,179870.5],[528335.54,179868.8],[528345.61,179872.48],[528344.99,179874.18],[528353.35,179877.23],[528353.58,179876.58],[528362.12,179879.7],[528361.74,179880.74],[528363.27,179881.3],[528365.02,179881.94],[528364.41,179883.61],[528362.6,179882.95],[528361.06,179882.38],[528360.58,179883.67],[528351.9,179880.51],[528352.26,179879.52],[528344.08,179876.52],[528343.65,179877.7],[528333.77,179874.09],[528334.25,179872.77],[528325.19,179869.46],[528324.8,179870.53],[528318.17,179868.1]],"base_h":16.334,"height_m":7.29,"e":528321.14,"n":179867.14,"heading_rad":2.753242,"clear_opening_width_m":8.0}""";
    const string Admiralty = """{"id":"osm-17074208","name":"Admiralty Arch","footprint":[[529937.33,180313.03],[529938.31,180311.62],[529940.73,180312.39],[529943.1,180312.86],[529945.24,180313.08],[529947.56,180313.04],[529950.03,180312.83],[529952.35,180312.39],[529954.39,180311.82],[529954.16,180311.27],[529959.3,180308.75],[529959.86,180309.72],[529961.09,180309.05],[529963.01,180307.94],[529964.87,180306.35],[529965.11,180306.09],[529965.12,180305.76],[529965.24,180305.45],[529965.55,180305.27],[529965.95,180305.27],[529966.18,180305.03],[529968.03,180302.73],[529969.32,180300.67],[529969.49,180300.39],[529969.37,180300.0],[529969.46,180299.66],[529969.71,180299.46],[529970.03,180299.34],[529970.2,180299.05],[529971.4,180296.39],[529972.44,180292.93],[529972.51,180292.13],[529971.42,180292.06],[529971.67,180286.54],[529972.49,180286.47],[529972.46,180283.99],[529972.1,180281.57],[529971.51,180279.58],[529970.65,180277.64],[529969.53,180275.65],[529968.27,180273.94],[529966.46,180271.88],[529966.65,180271.61],[529966.23,180271.3],[529969.85,180266.31],[529970.09,180266.49],[529970.26,180266.27],[529970.44,180266.4],[529970.61,180266.19],[529980.49,180268.5],[529980.61,180268.07],[529981.45,180268.3],[529981.4,180268.49],[529983.58,180269.08],[529983.63,180268.9],[529984.43,180269.12],[529984.32,180269.55],[529989.29,180270.87],[529989.65,180270.47],[529990.13,180270.09],[529990.48,180269.88],[529990.79,180269.75],[529991.44,180269.59],[529992.12,180269.56],[529992.78,180269.68],[529993.52,180269.98],[529994.16,180270.46],[529994.51,180270.82],[529994.76,180271.25],[529995.0,180271.79],[529995.18,180272.41],[530001.16,180273.87],[530001.22,180273.41],[530002.86,180273.83],[530004.57,180274.26],[530004.41,180274.71],[530015.62,180277.38],[530016.08,180277.21],[530016.48,180277.97],[530016.29,180278.07],[530017.94,180281.09],[530018.16,180280.97],[530018.65,180281.71],[530018.02,180282.13],[530012.45,180301.38],[530012.63,180301.44],[530012.74,180302.19],[530012.01,180302.34],[530012.13,180302.71],[530006.42,180304.14],[530005.78,180304.33],[530005.56,180303.76],[530004.39,180302.96],[530002.62,180302.18],[530000.4,180301.51],[529998.23,180300.96],[529996.17,180300.66],[529993.91,180300.58],[529992.09,180300.67],[529990.46,180300.82],[529990.66,180301.82],[529985.65,180303.18],[529985.43,180302.86],[529984.69,180303.14],[529981.99,180304.24],[529979.66,180305.72],[529979.42,180305.88],[529979.4,180306.22],[529979.27,180306.52],[529978.96,180306.7],[529978.53,180306.67],[529978.25,180306.87],[529976.05,180308.5],[529974.02,180310.48],[529973.84,180310.71],[529973.92,180311.08],[529973.83,180311.42],[529973.57,180311.63],[529973.16,180311.65],[529972.97,180311.9],[529971.51,180313.78],[529970.28,180316.02],[529969.89,180316.78],[529970.71,180317.17],[529969.24,180322.2],[529968.77,180322.13],[529968.49,180324.7],[529968.39,180326.92],[529968.45,180329.42],[529968.69,180331.49],[529969.14,180333.49],[529969.98,180335.72],[529970.97,180338.16],[529969.9,180338.65],[529970.05,180339.45],[529965.82,180340.04],[529965.58,180338.78],[529958.33,180339.9],[529957.66,180340.0],[529957.56,180339.37],[529947.82,180341.1],[529947.93,180342.0],[529942.16,180342.94],[529942.04,180342.45],[529941.68,180342.53],[529941.49,180341.54],[529941.68,180341.5],[529941.57,180341.0],[529941.69,180340.98],[529936.88,180318.11],[529935.59,180317.14],[529935.73,180316.96],[529935.42,180316.73],[529935.25,180316.21],[529937.49,180313.14]],"base_h":5.189,"height_m":19.2,"e":529967.8,"n":180310.29,"heading_rad":1.084553,"clear_opening_width_m":9.0}""";

    static Arch Parse(string json) => WorldData.Parse("""{"arches":[""" + json + "]}").Arches![0];

    [Fact] public void OpeningKeepsTheWholeOffsetRoadClearButIgnoresDistantBends()
    {
        var a = Parse(Wellington);
        Assert.Equal(4, ArchGeometry.OpeningHalfM(a, [At(a, 0, 0), At(a, 80, 14)], 6));
        Assert.Equal(5.1, ArchGeometry.OpeningHalfM(a, [At(a, 0, 2), At(a, 80, 14)], 6), 6);
    }

    static bool In(double[][] poly, double e, double n)
    {
        var inside = false;
        for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
            if (poly[i][1] > n != poly[j][1] > n && e < (poly[j][0] - poly[i][0]) * (n - poly[i][1]) / (poly[j][1] - poly[i][1]) + poly[i][0]) inside = !inside;
        return inside;
    }
    static bool Solid(List<ArchBlock> blocks, double e, double n, double h) => blocks.Any(b => h >= b.Bottom && h <= b.Top && In(b.Polygon, e, n));
    static double Area(double[][] p) => Math.Abs(Enumerable.Range(0, p.Length).Sum(i => // about the first point: BNG metres are large
        (p[i][0] - p[0][0]) * (p[(i + 1) % p.Length][1] - p[0][1]) - (p[(i + 1) % p.Length][0] - p[0][0]) * (p[i][1] - p[0][1]))) / 2;

    /// <summary>A point u m along the passage and v m to its left of the arch's (e, n).</summary>
    static (double E, double N) At(Arch a, double u, double v) =>
        (a.E + Math.Sin(a.HeadingRad) * u - Math.Cos(a.HeadingRad) * v, a.N + Math.Cos(a.HeadingRad) * u + Math.Sin(a.HeadingRad) * v);

    [Theory]
    [InlineData(Wellington, 14.25)]
    [InlineData(Apsley, 16.4)]
    [InlineData(Admiralty, 7.42)]
    public void Arch_PassageIsClear_TheRestStands(string json, double roadH)
    {
        var a = Parse(json);
        var blocks = ArchGeometry.Blocks(a, roadH, 1.5);
        var half = a.ClearOpeningWidthM / 2;
        // The opening: its full width, 6 m up from the road, straight through (well past both faces), is empty.
        for (var u = -40.0; u <= 40; u += 0.5)
            for (var v = -half + 0.05; v <= half - 0.05; v += 0.25)
                foreach (var h in new[] { roadH + 0.05, roadH + 3, roadH + 5.95 }) // the brief's 6 m clearance
                {
                    var (e, n) = At(a, u, v);
                    Assert.False(Solid(blocks, e, n, h), $"{a.Name}: blocked at u {u}, v {v:0.00}, {h - roadH:0.00} m up");
                }
        // Nothing is lost: the full-height pieces and the lintel tile the footprint (the head's bands sit under the lintel).
        var top = blocks.Max(b => b.Top);
        Assert.Equal(Area(a.Footprint), blocks.Where(b => b.Top == top).Sum(b => Area(b.Polygon)), 6);
        Assert.Equal(a.BaseH + a.HeightM, top, 9); // tall enough for a lintel over 6 m: the real height
        // Over the road: solid at the top of the building in the middle of the passage, open just under the head (the arch is real).
        Assert.True(Solid(blocks, a.E, a.N, top - 0.1));
        Assert.Contains(blocks, b => b.Overhead && b.Bottom >= roadH + 6);
        Assert.All(blocks.Where(b => !b.Overhead), b => Assert.Equal(a.BaseH - 1.5, b.Bottom, 9)); // the piers stand on the ground
    }

    [LondonData] public void Arch_TheRealRoadsRunClearThroughEveryArch() // the built london_p1 data (gitignored): skipped, visibly, without it
    {
        var dir = London.Dir;
        var graph = ChunkIndex.Parse(File.ReadAllText(Path.Combine(dir, "chunks", "index.json")))
            .World(File.ReadAllText(Path.Combine(dir, "graph.json")), File.ReadAllText(Path.Combine(dir, "routes.json"))).Graph!;
        var arches = Directory.GetFiles(Path.Combine(dir, "chunks"), "world.json", SearchOption.AllDirectories).Select(File.ReadAllText)
            .Where(j => j.Contains("\"arches\":[{")).SelectMany(j => WorldData.Parse(j).Arches!).ToList();
        Assert.Equal(["Admiralty Arch", "Apsley Gate", "Wellington Arch"], arches.Where(a => a.Piers is null).Select(a => a.Name).Order());
        Assert.Contains(arches, a => a.Name == "City of London School" && a.Piers?.Length == 2);
        foreach (var a in arches)
        {
            // the edge through it, and its points either side of the passage
            var edge = graph.Edges.MinBy(e => e.Points.Min(p => double.Hypot(p.E - a.E, p.N - a.N)))!;
            var pts = edge.Points.Where(p => double.Hypot(p.E - a.E, p.N - a.N) < 40).ToList();
            var roadH = pts.MinBy(p => double.Hypot(p.E - a.E, p.N - a.N))!.H + 0.15; // the road ribbon's lift, as the game builds it
            var half = ArchGeometry.OpeningHalfM(a, edge.Points.Select(p => (p.E, p.N)), edge.WidthM); // as the game cuts it
            if (a.Piers is null) Assert.InRange(half, a.ClearOpeningWidthM / 2, a.ClearOpeningWidthM / 2 + 1); // the road strays little off the axis (Admiralty: +0.92 m)
            var blocks = ArchGeometry.Blocks(a, roadH, 1.5, half);
            for (var i = 0; i + 1 < pts.Count; i++)
                foreach (var dir1 in new[] { 1, -1 })   // ridden both ways: the rider 1.5 m left of the centreline, the camera 4.5 m behind, 1.8 m up
                {
                    var (p, q) = dir1 > 0 ? (pts[i], pts[i + 1]) : (pts[i + 1], pts[i]);
                    var len = double.Hypot(q.E - p.E, q.N - p.N); if (len < 1e-6) continue;
                    double fe = (q.E - p.E) / len, fn = (q.N - p.N) / len, le = -fn, ln = fe; // forward, and left of it
                    double re = p.E + le * TrafficPlan.RiderLeftM, rn = p.N + ln * TrafficPlan.RiderLeftM, rh = p.H + 0.15;
                    double ce = re - fe * 4.5, cn = rn - fn * 4.5, ch = rh + 1.8;
                    foreach (var up in new[] { 0.1, 1.0, 1.9 }) Assert.False(Solid(blocks, re, rn, rh + up), $"{a.Name}: the rider is blocked at {re:0.0},{rn:0.0}");
                    for (var t = 0.0; t <= 1; t += 0.1)   // the camera and its line of sight to the rider
                        Assert.False(Solid(blocks, ce + (re - ce) * t, cn + (rn - cn) * t, ch + (rh + 1 - ch) * t), $"{a.Name}: the camera's view is blocked ({t:0.0})");
                    for (var w = -edge.WidthM / 2 + 0.1; w <= edge.WidthM / 2 - 0.1; w += 0.5)   // the road's full width runs through, 2 m up
                        Assert.False(Solid(blocks, p.E + le * w, p.N + ln * w, rh + 2), $"{a.Name}: the road is blocked {w:0.0} m off its centre");
                }
        }
    }

    [Fact] public void ABuildingOverTheCyclewayKeepsItsWingsAndOneContinuousUpperFloor()
    {
        var a = Parse(Wellington) with { Piers = [[[0, 0], [0, 4], [2, 0]], [[10, 0], [10, 4], [12, 0]]] };
        var parts = ArchGeometry.Blocks(a, 6, 1.5);
        var floor = Assert.Single(parts, b => b.Overhead);
        Assert.Equal(a.Footprint, floor.Polygon);
        Assert.Equal(11, floor.Bottom);
        Assert.Equal(a.BaseH + a.HeightM, floor.Top);
        Assert.True(Solid(parts, 1, 1, 6));
        Assert.False(Solid(parts, 5, 1, 6));
    }

    [Fact] public void Arch_TallEnough_GetsARoundHead_AShortOneASquareOpening()
    {
        var w = Parse(Wellington); var spring = 14.25 + ArchGeometry.ClearanceM;
        var blocks = ArchGeometry.Blocks(w, 14.25, 1.5);
        var (ke, kn) = At(w, 0, 3.8);  // near the side of the opening
        Assert.True(Solid(blocks, ke, kn, spring + 3.5));    // the head closes in at the sides...
        Assert.False(Solid(blocks, w.E, w.N, spring + 3.0)); // ...and is open in the middle up to near its crown (4 m up)
        Assert.False(Solid(blocks, ke, kn, spring - 0.1));   // never below 6 m
        // Apsley Gate is 7.3 m tall: a 6 m opening and a lintel, no room for a head.
        var ap = ArchGeometry.Blocks(Parse(Apsley), 16.4, 1.5);
        Assert.DoesNotContain(ap, b => b.Overhead && b.Top < ap.Max(x => x.Top));
        // A building too short for 6 m and a lintel is raised to hold them: the opening is never lower.
        var low = Parse(Apsley) with { HeightM = 4 };
        Assert.Equal(16.4 + ArchGeometry.ClearanceM + ArchGeometry.LintelM, ArchGeometry.Blocks(low, 16.4, 1.5).Max(b => b.Top), 9);
    }

    [Fact] public void Clip_CutsANonConvexShapeIntoItsParts()
    {
        // A U (prongs up): a cut across both prongs keeps two parts; an upside-down U keeps one, notched.
        (double, double)[] u = [(-3, -2), (3, -2), (3, 3), (1, 3), (1, 0.5), (-1, 0.5), (-1, 3), (-3, 3)];
        var up = ArchGeometry.Clip(u, (0, 0), (0, 1), 1);
        Assert.Equal(2, up.Count);
        Assert.All(up, p => Assert.Equal(4.0, Area([.. p.Select(q => new[] { q.Item1, q.Item2 })]), 9));
        var arch = ArchGeometry.Clip([.. u.Select(p => (p.Item1, -p.Item2))], (0, 0), (0, 1), -1);  // the U flipped, cut 1 m below its notch
        Assert.Single(arch);
        Assert.Equal(6 * 3 - 2 * 0.5, Area([.. arch[0].Select(q => new[] { q.Item1, q.Item2 })]), 9);
        Assert.Empty(ArchGeometry.Clip(u, (0, 0), (0, 1), 10));
        Assert.Single(ArchGeometry.Clip(u, (0, 0), (0, 1), -10));
        Assert.Equal(2, ArchGeometry.Clip(u, (0, 0), (0, 1), 0.5).Count); // a cut exactly through vertices
        // A thick spiral: its outline crosses the cut at x 0, 5, 2, 3, 4, 1 in turn, so the parts pair up along the line, not in that
        // order (two parts above y = 0, of 9 and 1 m², as shapely makes them).
        (double, double)[] spiral = [(0, -3), (0, 3), (5, 3), (5, -3), (2, -3), (2, 1), (3, 1), (3, -2), (4, -2), (4, 2), (1, 2), (1, -3)];
        Assert.Equal([1.0, 9.0], ArchGeometry.Clip(spiral, (0, 0), (0, 1), 0).Select(p => Math.Round(Area([.. p.Select(q => new[] { q.Item1, q.Item2 })]), 9)).Order());
    }

    [Fact] public void Landmarks_ShowWithinTheirRange_TheBtTowerFromTheWholeOuterCircle()
    {
        var bt = Landmarks.London.Single(l => l.Name == "BTTower");
        // The Outer Circle's corners and Clarence Gate (as legacy, where the tower stands over the terraces), and Charing Cross
        foreach (var (e, n) in new[] { (528238.4, 182184.65), (527837.98, 182274.19), (527330.0, 183020.0), (528730.0, 183300.0), (530034.5, 180399.2) })
            Assert.True(Landmarks.InView(bt, e, n));
        var mosque = Landmarks.London.Single(l => l.Name == "LondonCentralMosque");
        Assert.True(Landmarks.InView(mosque, 527837.98, 182274.19));     // from Clarence Gate, 690 m
        Assert.False(Landmarks.InView(mosque, 528302.57, 179900.42));    // not from Hyde Park Corner, 3 km
        Assert.Equal(["BTTower", "LondonCentralMosque", "SnowdonAviary"], Landmarks.London.Select(l => l.Name));
    }

    [Fact] public void Landmarks_StandOnTheirChunkGround_OrOnTheFarGroundWhereNoChunkIs()
    {
        var mosque = Landmarks.London.Single(l => l.Name == "LondonCentralMosque");
        var bt = Landmarks.London.Single(l => l.Name == "BTTower");
        ChunkInfo[] chunks = [new("1054_365", 527000, 182500, 527500, 183000)];        // the mosque's chunk; none covers the BT Tower
        double Far(double e, double n) => 22 + (e - bt.E) * 0.1;                        // a far ground sloping down to the west
        Assert.Equal(mosque.H, Landmarks.Base(mosque, chunks, Far));                    // its chunk's ground is there: its own base
        Assert.Equal(22 - 0.6, Landmarks.Base(bt, chunks, Far), 9);                     // on the far ground's lowest point under it, not 4 m over it
        Assert.Equal(bt.H, Landmarks.Base(bt, chunks, null));                           // no far ground (an older build): its own base
    }

    static double Dist(double[][] line, double e, double n) => Enumerable.Range(0, line.Length - 1).Min(i =>
    {
        double[] a = line[i], b = line[i + 1]; double de = b[0] - a[0], dn = b[1] - a[1];
        var t = Math.Clamp(((e - a[0]) * de + (n - a[1]) * dn) / (de * de + dn * dn), 0, 1);
        return double.Hypot(e - a[0] - de * t, n - a[1] - dn * t);
    });

    [Fact] public void KerbRailings_LeaveAGapAtEveryFootpath()
    {
        var road = Enumerable.Range(0, 101).Select(i => new[] { i * 2.0, 0 }).ToArray(); // a 7 m drive, 200 m east; the kerb rail 4.5 m out
        double[][][] paths =
        [
            [[60, -30], [60, 30]],                    // crosses at right angles
            [[110, -17.32], [140, 0], [170, 17.32]],  // crosses at 30°
            [[80, -20], [80, -4.5]],                  // meets the right-hand kerb line and stops there
        ];
        var ix = new LineIndex(); foreach (var p in paths) ix.Add(p, 0);
        foreach (var s in new[] { 1, -1 })
        {
            var sec = KerbRailings.Sections(road, 4.5, s, (_, _) => true, ix).ToList();
            foreach (var (e, n, te, tn) in sec)          // every point of every 2 m section keeps 1.5 m off every path
                for (var t = -KerbRailings.SectionM / 2; t <= KerbRailings.SectionM / 2 + 1e-9; t += 0.05)
                    foreach (var p in paths) Assert.True(Dist(p, e + te * t, n + tn * t) >= KerbRailings.GapM - 1e-9, $"side {s}: section at {e:0.0} is {Dist(p, e, n):0.00} m from a path");
            Assert.Contains(sec, x => x.E is > 50 and < 58); Assert.Contains(sec, x => x.E is > 62 and < 70);   // the railing runs on up to each gap
            Assert.Equal(s < 0, sec.Any(x => Math.Abs(x.E - 80) < 1.1));                                       // the path that stops at the right kerb
        }
        Assert.Equal(85, KerbRailings.Sections(road, 4.5, 1, (_, _) => true, null).Count()); // no paths: unbroken from 15 m in to 15 m short of the end
    }

    [Fact] public void LineIndex_LampsStayOutOfOtherCarriageways()
    {
        // A 10 m main road (Oxford Street) with a 9 m street joining it from the south at e = 50.
        var roads = new LineIndex().Add([[0, 0], [100, 0]], 5, 0).Add([[50, 0], [50, -100]], 4.5, 1);
        Assert.True(roads.Near(70, -4.7, 0.5, except: 1));   // the reviewer's lamp, 0.3 m inside the main road
        Assert.False(roads.Near(70, -5.6, 0.5, except: 1));  // 0.6 m beyond its kerb
        // the side street's kerb lamps (4.5 + 0.6 m out) stand in the main road's mouth near the junction: skipped there, kept further down
        for (var n = 0.0; n >= -60; n -= 2) Assert.Equal(n > -5.5, roads.Near(55.1, n, 0.5, except: 1));
        Assert.True(roads.Near(54, -50, 0.5));               // its own road counts unless excepted...
        Assert.False(roads.Near(54, -50, 0.5, except: 1));   // ...and is skipped when it is (a road's own lamps)
    }

    [Fact] public void RoadDressing_PerRoute()
    {
        Assert.Equal(RoadDressing.Loop, RoadDressings.For("Outer Circle"));          // M1's dressing, unchanged
        Assert.Equal(RoadDressing.Street, RoadDressings.For("Baker Street"));        // the connector
        Assert.Equal(RoadDressing.Street, RoadDressings.For("Oxford Street"));
        Assert.Equal(RoadDressing.Park, RoadDressings.For("West Carriage Drive"));   // Hyde Park
        Assert.Equal(RoadDressing.Park, RoadDressings.For("Constitution Hill"));
        Assert.Equal(RoadDressing.Mall, RoadDressings.For("The Mall"));              // the extension
        Assert.Equal(RoadDressing.Town, RoadDressings.For("Chiswick High Road"));    // furniture 1.4: no longer bare by default
        Assert.Equal(RoadDressing.Town, RoadDressings.For("Whitehall"));
    }

    [Fact] public void WorldData_ArchesAreOptional()
    {
        var a = Parse(Admiralty);
        Assert.Equal(("osm-17074208", "Admiralty Arch", 9.0, 155), (a.Id, a.Name, a.ClearOpeningWidthM, a.Footprint.Length));
        Assert.Null(WorldData.Parse("""{"area":"regents_park"}""").Arches); // M1's world.json: none
    }
}
