using OpenBike.Core.Physics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class RouteMapModelTests
{
    // NetworkCursorTests' synthetic network (A (0,0), B (1000,0), C (1000,1000), D (0,1000); a spur C > G (1000,1500), East Rd B > E
    // (2000,0) and Loop Rd round E > (2400,0) > (2400,400) > E). Three routes share A > B: 0 the square, 1 the square with an out-and-back
    // up the spur (a U-turn at its dead end G), 2 the square by way of East Rd and Loop Rd. A fourth, oab, rides D > C > G and straight back (U-turns at the dead end
    // G and at D, which allows them).
    const string Routes = """
        [{"id":"square","name":"Square","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cd","dir":1},
          {"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}]},
         {"id":"spur","name":"Spur","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cg","dir":1},{"edge":"cg","dir":-1},
          {"edge":"cd","dir":1},{"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}]},
         {"id":"east","name":"East","segments":[{"edge":"ab","dir":1},{"edge":"be","dir":1},{"edge":"loop","dir":1},{"edge":"be","dir":-1},
          {"edge":"bc","dir":1},{"edge":"cd","dir":1},{"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}]},
         {"id":"oab","name":"Out and back","segments":[{"edge":"cd","dir":-1},{"edge":"cg","dir":1},{"edge":"cg","dir":-1},{"edge":"cd","dir":1}]}]
        """;

    static readonly WorldData W = WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), Routes);
    static RouteTrack Track(string id) => RouteTrack.Build(W, id);
    static RouteMapModel Model() => new([Track("square"), Track("spur"), Track("east")]);

    [Fact] public void Project_RoundTrips()
    {
        var v = new MapView(528000, 181000, 0.25, 840, 480);
        foreach (var (e, n) in new[] { (528000.0, 181000.0), (526790.5, 179715.4), (530034.5, 183595.2) })
        {
            var (x, y) = v.ToScreen(e, n);
            var (e2, n2) = v.ToMap(x, y);
            Assert.Equal(e, e2, 6); Assert.Equal(n, n2, 6);
        }
        Assert.Equal((420.0, 240.0), v.ToScreen(528000, 181000)); // the centre at the middle
        Assert.True(v.ToScreen(528000, 181100).Y < 240); // north up: screen y runs south
        Assert.True(v.ToScreen(528100, 181000).X > 420);

        // Zooming about a point keeps the map point under it, within the limits.
        var z = v.ZoomAt(2, 100, 50, 0.1, 1);
        Assert.Equal(0.5, z.PxPerM, 9);
        var (ze, zn) = z.ToMap(100, 50); var (ve, vn) = v.ToMap(100, 50);
        Assert.Equal(ve, ze, 6); Assert.Equal(vn, zn, 6);
        Assert.Equal(1, v.ZoomAt(100, 0, 0, 0.1, 1).PxPerM);
        Assert.Equal(0.1, v.ZoomAt(0.01, 0, 0, 0.1, 1).PxPerM);
    }

    [Fact] public void Fit_KeepsAspect_AndMargins()
    {
        // Wide bounds: the width is the limit, so it spans the margins left to right and is centred top to bottom.
        var v = MapView.Fit(new MapBounds(0, 0, 1000, 500), 800, 600, 40);
        Assert.Equal(0.72, v.PxPerM, 9);
        var (x0, y0) = v.ToScreen(0, 500); var (x1, y1) = v.ToScreen(1000, 0);
        Assert.Equal(40, x0, 6); Assert.Equal(760, x1, 6); Assert.Equal(120, y0, 6); Assert.Equal(480, y1, 6);
        Assert.Equal(2, (x1 - x0) / (y1 - y0), 9); // one scale for both axes: the shape keeps its aspect

        // Tall bounds: the height is the limit.
        var t = MapView.Fit(new MapBounds(0, 0, 100, 1000), 800, 600, 40);
        Assert.Equal(0.52, t.PxPerM, 9);
        Assert.Equal((40.0, 560.0), (t.ToScreen(0, 1000).Y, t.ToScreen(0, 0).Y));

        // The whole network and each route fit inside the margins.
        var m = Model();
        foreach (var b in new[] { m.Network, m.RouteBounds(0), m.RouteBounds(1), m.RouteBounds(2) })
        {
            var f = MapView.Fit(b, 840, 480, 36);
            var (a, c) = (f.ToScreen(b.E0, b.N1), f.ToScreen(b.E1, b.N0));
            Assert.True(a.X >= 36 - 1e-6 && a.Y >= 36 - 1e-6 && c.X <= 804 + 1e-6 && c.Y <= 444 + 1e-6, $"{b} fits at {a}..{c}");
            Assert.True(Math.Abs(a.X - 36) < 1e-6 || Math.Abs(a.Y - 36) < 1e-6, "it fills one axis to the margins");
        }
        Assert.Equal(new MapBounds(-1000, 0, 2400, 1500), m.Network); // every road, on a route or not (Far West Rd runs to -1000)
        Assert.Equal(new MapBounds(0, 0, 1000, 1500), m.RouteBounds(1));
        Assert.Equal(new MapBounds(0, 0, 2400, 1000), m.RouteBounds(2));
    }

    [Fact] public void HitTest_NearestRoute_WithinTolerance()
    {
        var m = Model();
        Assert.Equal(1, m.HitTest(1000, 1020, 30, -1));  // on the spur; the square and East are 20 m off at C: the nearest wins, not the first
        Assert.Equal(1, m.HitTest(1010, 1200, 30, -1));  // 10 m off the spur
        Assert.Equal(-1, m.HitTest(1050, 1200, 30, -1)); // 50 m off: nothing
        Assert.Equal(2, m.HitTest(2390, 200, 30, 0));    // beside Loop Rd: East only, whatever is selected
        Assert.Equal(-1, m.HitTest(-299, 499, 30, -1));  // West Lane: a road on no route
        Assert.Equal(-1, m.HitTest(1500, 500, 30, -1));
    }

    [Fact] public void HitTest_SharedEdges_Cycles()
    {
        var m = Model();
        // A > B is on all three: the first tap takes the first, each tap after takes the next one there, round again.
        Assert.Equal(0, m.HitTest(500, 3, 20, -1));
        Assert.Equal(1, m.HitTest(500, 3, 20, 0));
        Assert.Equal(2, m.HitTest(500, 3, 20, 1));
        Assert.Equal(0, m.HitTest(500, -4, 20, 2));
        // B > C is on all three too, so a route selected elsewhere moves on; East Rd is East's alone, so taps there stay on it.
        Assert.Equal(2, m.HitTest(1003, 500, 20, 1));
        Assert.Equal(2, m.HitTest(1500, 2, 20, 2));
        Assert.Equal(2, m.HitTest(1500, 2, 20, 0));
    }

    [Fact] public void HitTest_Hover_LightsTheLineOnTop()
    {
        var m = Model();
        // A > B is on all three: a hover there stays on the selected route (its line is drawn on top), where a tap moves on to the next.
        Assert.Equal(1, m.HitTest(500, 3, 20, 1, cycle: false));
        Assert.Equal(2, m.HitTest(500, 3, 20, 1));
        Assert.Equal(0, m.HitTest(500, 3, 20, -1, cycle: false)); // nothing selected: the nearest
        Assert.Equal(2, m.HitTest(1500, 2, 20, 0, cycle: false)); // East Rd is East's alone
        Assert.Equal(-1, m.HitTest(1500, 500, 20, 0, cycle: false));
    }

    [Fact] public void OutAndBack_OnlyWhenEveryRoadIsRiddenBothWays()
    {
        Assert.True(RouteMapModel.IsOutAndBack(Track("oab")));
        Assert.False(RouteMapModel.IsOutAndBack(Track("square")));
        Assert.False(RouteMapModel.IsOutAndBack(Track("spur"))); // a loop with an out-and-back up a spur is still a loop
        Assert.False(RouteMapModel.IsOutAndBack(Track("east"))); // East Rd both ways, round Loop Rd between
        Assert.Single(RouteMapModel.UTurns(Track("spur")));      // (it does turn back once, at the spur's end)

        // Chevrons go beside the line (each way on its own side) only where the lap rides a road both ways: the spur's, not the square's.
        var c = RouteMapModel.Chevrons(Track("spur"), 100);
        Assert.Contains(c, x => x.BothWays);
        Assert.All(c, x => Assert.Equal(x.N > 1000.5, x.BothWays));
        Assert.All(RouteMapModel.Chevrons(Track("oab"), 100), x => Assert.True(x.BothWays));
    }

    [Fact] public void Profile_MatchesRouteTrack()
    {
        var t = Track("square");
        var p = RouteMapModel.Profile(t, 80);
        Assert.Equal(81, p.Count); // both ends: the lap's start and its finish
        Assert.Equal((0.0, t.LengthM), (p[0].DistanceM, p[^1].DistanceM));
        foreach (var (d, h) in p) Assert.Equal(t.Sample(d).H, h, 9);
        Assert.Equal(5, p.Max(x => x.H), 9); // B and C stand 5 m up
        Assert.Equal(p[0].H, p[^1].H, 9);    // a loop ends where it started
    }

    [Fact] public void Chevrons_PointAlongTravel()
    {
        var t = Track("square"); // 4000 m: east 1000, north 1000, west 1000, then south home
        var c = RouteMapModel.Chevrons(t, 500);
        Assert.Equal(8, c.Count); // midway through each 500 m, none on the start line
        Assert.Equal((250.0, 0.0), (c[0].E, c[0].N));
        double[] heading = [Math.PI / 2, Math.PI / 2, 0, 0, -Math.PI / 2, -Math.PI / 2, Math.PI, Math.PI];
        for (var i = 0; i < c.Count; i++)
        {
            Assert.Equal(Math.Abs(heading[i]), Math.Abs(c[i].HeadingRad), 9);
            var ahead = t.Sample(250 + 500 * i + 5); // a step on lies the way it points
            Assert.Equal(Math.Atan2(ahead.E - c[i].E, ahead.N - c[i].N), c[i].HeadingRad, 6);
        }
        Assert.Empty(RouteMapModel.UTurns(t));
        Assert.Equal(new[] { (1000.0, 1500.0) }, RouteMapModel.UTurns(Track("spur"))); // the out-and-back turns at the spur's dead end
    }

    [Fact] public void EstimateTime_RidesThePhysics()
    {
        var t = Track("square"); var pc = new PhysicsConstants();
        // The square climbs and drops 5 m (0.5%): about its length at the flat steady speed for that power.
        var flat = RiderPhysics.WithSpeed(75, pc, 0); double v = 0;
        for (var i = 0; i < 2000; i++) v = flat.Step(150, 0, 1);
        var s = RouteMapModel.EstimateTimeS(t, 75, 150, pc);
        Assert.InRange(s, t.LengthM / v, t.LengthM / v * 1.05); // a standing start and the climb cost a little
        Assert.True(RouteMapModel.EstimateTimeS(t, 75, 250, pc) < s);
        Assert.True(double.IsNaN(RouteMapModel.EstimateTimeS(t, 75, 0, pc)));
    }

    [Fact] public void Overview_ParsesSchema_MissingIsEmpty()
    {
        var o = MapOverview.Parse("""
            {"bbox":[-1500,-1500,3900,3000],
             "water":[[[0,0],[10,0],[10,10],[0,0]]],
             "parks":[[[100,100],[200,100],[200,200],[100,200],[100,100]]],
             "roads":[{"cls":"primary","pts":[[0,0],[50,50]]},{"cls":"tertiary","pts":[[5,5],[6,6],[7,7]]}],
             "labels":[{"text":"Square Gardens","e":40,"n":-30,"kind":"park"}]}
            """);
        Assert.Equal(new double[] { -1500, -1500, 3900, 3000 }, o.Bbox);
        Assert.Equal(new MapBounds(-1500, -1500, 3900, 3000), o.Bounds);
        Assert.Equal(4, o.Water[0].Length); Assert.Equal(new[] { 200.0, 100.0 }, o.Parks[0][1]);
        Assert.Equal(new[] { "primary", "tertiary" }, o.Roads.Select(r => r.Cls));
        Assert.Equal(3, o.Roads[1].Pts.Length);
        Assert.Equal(new MapLabel("Square Gardens", 40, -30, "park"), o.Labels[0]);

        foreach (var none in new[] { null, "", "{}" })
        {
            var e = MapOverview.Parse(none);
            Assert.Empty(e.Water); Assert.Empty(e.Parks); Assert.Empty(e.Roads); Assert.Empty(e.Labels);
            Assert.Null(e.Bounds);
        }

        // Valid JSON of the wrong shape: each bad item is skipped (the map draws the rest), never thrown on later.
        var bad = MapOverview.Parse("""
            {"bbox":[1,2,3],
             "water":[[[0,0],[10],[10,10],[0,0]], [[0,0],[5,0],[5,5],[0,0]], [], [[1,1]]],
             "parks":[[[0,0],[1,0]], [[0,0],[9,0],[9,9],[0,9],[0,0]]],
             "roads":[{"cls":"primary","pts":[[0,0]]}, {"pts":[[0,0],[1,1]]}, {"cls":"tertiary","pts":[[0,0],[1],[2,2]]}, {"cls":"secondary","pts":[[0,0],[3,3]]}],
             "labels":[{"e":1,"n":2,"kind":"park"}, {"text":"","e":1,"n":2}, {"text":"Kept","e":5,"n":6}]}
            """);
        Assert.Null(bad.Bounds);                                   // a bbox needs 4 numbers
        Assert.Equal(new[] { 5.0, 0.0 }, Assert.Single(bad.Water)[1]); // the ring with a 1-number point and the too-short ones dropped
        Assert.Equal(5, Assert.Single(bad.Parks).Length);
        Assert.Equal("secondary", Assert.Single(bad.Roads).Cls);   // one point, no class, a 1-number point: dropped
        Assert.Equal("Kept", Assert.Single(bad.Labels).Text);      // no text, empty text: dropped

        // A route's start takes the nearest label within 400 m, else its first road's name.
        var m = Model();
        Assert.Equal("Square Gardens", m.StartName(0, o.Labels));
        Assert.Equal("Route Rd", m.StartName(0, []));
        Assert.Equal("Route Rd", m.StartName(0, [new MapLabel("Far", 900, 900, "place")]));
    }

    [Fact] public void Overview_Within_KeepsWhatMeetsTheWindow()
    {
        var o = MapOverview.Parse("""
            {"bbox":[-9000,-9000,9000,9000],
             "water":[[[5000,5000],[5100,5000],[5100,5100],[5000,5000]], [[-50,-50],[50,-50],[50,50],[-50,-50]]],
             "parks":[[[-2000,-2000],[2000,-2000],[2000,2000],[-2000,2000],[-2000,-2000]], [[-8000,0],[-7000,0],[-7000,900],[-8000,0]]],
             "roads":[{"cls":"primary","pts":[[-6000,10],[6000,10]]}, {"cls":"secondary","pts":[[3000,3000],[4000,4000]]},
                      {"cls":"tertiary","pts":[[0,0],[10,10]]}],
             "labels":[{"text":"Far","e":8000,"n":8000}]}
            """);
        var near = o.Within(MapBounds.Around(0, 0, 1000));
        Assert.Equal(-50, Assert.Single(near.Water)[0][0]);          // the far lake left out
        Assert.Equal(-2000, Assert.Single(near.Parks)[0][0]);        // a park round the window, no corner in it, kept
        Assert.Equal(new[] { "primary", "tertiary" }, near.Roads.Select(r => r.Cls)); // a road across it with no point inside kept
        Assert.Equal(o.Labels, near.Labels); Assert.Equal(o.Bbox, near.Bbox);
        Assert.Equal(3, o.Within(MapBounds.Around(0, 0, 9000)).Roads.Length);
        Assert.Empty(o.Within(MapBounds.Around(-20000, 0, 100)).Roads);
        Assert.True(new MapBounds(0, 0, 1, 1).Overlaps(new MapBounds(1, 1, 2, 2)));  // touching counts
        Assert.False(new MapBounds(0, 0, 1, 1).Overlaps(new MapBounds(1.5, 0, 2, 1)));
    }

    [Fact] public void RideMap_ParkNameFitsBetweenGradeAndFlagWithoutCoveringRoute()
    {
        ScreenBox[] blocked = [new(126, 0, 224, 40), new(109, 64, 126, 89)];
        (double, double)[] side = [(155, 0), (155, 75)];
        var centre = LabelLayout.Place([(107, 27, 84, 17)], 224, 146, blocked, [side], 3, compact: true)[0];
        Assert.NotNull(centre);
        var (x, y) = centre.GetValueOrDefault();
        var box = new ScreenBox(x - 42, y - 8.5, x + 42, y + 8.5);
        Assert.DoesNotContain(blocked, box.Overlaps);
        Assert.False(box.Grow(3).Hits(side[0], side[1]));
    }

    [Fact] public void LabelLayout_ClearOfMarkersRouteEdgesAndEarlierLabels()
    {
        // A 400 x 300 view; each label is (centre, width, height) in priority order.
        (double, double, double, double)[] labels =
        [
            (200, 150, 100, 20), // A: free, at its centre
            (200, 150, 100, 20), // B: on A, so a line above it
            (10, 50, 60, 20),    // C: over the left edge wherever it goes: skipped
            (300, 250, 60, 20),  // D: on the flag, so a line above
            (100, 200, 40, 16),  // E: across the selected route, so a line above
            (300, 30, 60, 20),   // F: on the U-turn badge, and a line above is over the top edge: a line below
        ];
        ScreenBox flag = new(280, 240, 320, 262), uturn = new(270, 18, 330, 42);
        (double X, double Y)[] route = [(50, 200), (150, 200)];
        var at = LabelLayout.Place(labels, 400, 300, [flag, uturn], [route], 4);
        Assert.Equal((200.0, 150.0), at[0]);
        Assert.Equal((200.0, 126.0), at[1]);
        Assert.Null(at[2]);
        Assert.Equal((300.0, 226.0), at[3]);
        Assert.Equal(100.0, at[4]!.Value.X); Assert.Equal(200 - 16 * 1.2, at[4]!.Value.Y, 9);
        Assert.Equal((300.0, 54.0), at[5]);

        Assert.True(new ScreenBox(0, 0, 10, 10).Hits((-5, 5), (20, 5)));    // straight through
        Assert.True(new ScreenBox(0, 0, 10, 10).Hits((2, 2), (3, 3)));     // wholly inside
        Assert.False(new ScreenBox(0, 0, 10, 10).Hits((-5, -1), (20, -1))); // above it
        Assert.False(new ScreenBox(0, 0, 10, 10).Hits((11, 0), (20, 10)));
    }
}
