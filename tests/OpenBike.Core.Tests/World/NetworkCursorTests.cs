using System.Text.Json;
using OpenBike.Core.World;
using static System.FormattableString;

namespace OpenBike.Core.Tests.World;

public class NetworkCursorTests
{
    // Synthetic network in BNG metres, as literal graph.json / routes.json text in the pipeline's camelCase shape.
    //
    //   D ----------- C -- G       Route "square" (4000 m): A>B 1000, B>C 1000, C>D 1000, D>J1 400, J1>J2 100, J2>A 500.
    //   |             |            B: East Rd straight on to E, where Loop Rd leaves E and comes back to it (a self-loop).
    //   J1 - W1       |            C: North Spur to the dead end G, 500 m north. D: marked for U-turns.
    //   J2 - W2, E2   |            J1 (West Spur to W1) and J2 (West Lane to W2, East Lane to E2) are 100 m apart.
    //   |             |            W2: Far West Rd and Up Rd (West Lane jogs into W2). E2: a fork, Upper and Lower Fork.
    //                              X2 (end of Up Rd): Bend Rd 45 right and Back Rd 120 right. B>C is Park Rd.
    //   |             |
    //   A ----------- B ------ E (Loop Rd)
    static readonly Dictionary<string, (double E, double N, double H)> At = new()
    {
        ["A"] = (0, 0, 0), ["B"] = (1000, 0, 5), ["C"] = (1000, 1000, 5), ["D"] = (0, 1000, 0), ["J1"] = (0, 600, 0), ["J2"] = (0, 500, 0),
        ["E"] = (2000, 0, 10), ["G"] = (1000, 1500, 5), ["W1"] = (-300, 600, 0), ["W2"] = (-300, 500, 0), ["E2"] = (300, 500, 0),
        ["X1"] = (-1000, 500, 0), ["X2"] = (-300, 1000, 0), ["Y1"] = (582, 603, 0), ["Y2"] = (572, 373, 0),
        ["Z1"] = (-159, 1141, 0), ["Z2"] = (-127, 900, 0),
    };
    static readonly double LoopM = 800 + 400 * Math.Sqrt(2); // E > (2400,0) > (2400,400) > E

    static string Edge(string id, string road, string from, string to, params (double E, double N, double H)[] via)
    {
        var pts = via.Prepend(At[from]).Append(At[to]).ToArray();
        double len = 0;
        for (int i = 1; i < pts.Length; i++) len += Math.Sqrt(Math.Pow(pts[i].E - pts[i - 1].E, 2) + Math.Pow(pts[i].N - pts[i - 1].N, 2));
        var json = string.Join(",", pts.Select(p => Invariant($"{{\"e\":{p.E},\"n\":{p.N},\"h\":{p.H},\"lat\":51.5,\"lon\":-0.15}}")));
        return Invariant($"{{\"id\":\"{id}\",\"roadName\":\"{road}\",\"from\":\"{from}\",\"to\":\"{to}\",\"points\":[{json}],\"lengthM\":{len},\"widthM\":7.0}}");
    }

    internal static string Graph()
    {
        var nodes = At.Select(kv => Invariant(
            $"{{\"id\":\"{kv.Key}\",\"e\":{kv.Value.E},\"n\":{kv.Value.N},\"h\":{kv.Value.H},\"lat\":51.5,\"lon\":-0.15{(kv.Key == "D" ? ",\"uTurn\":true" : "")}}}"));
        var edges = new[]
        {
            Edge("ab", "Route Rd", "A", "B"), Edge("bc", "Park Rd", "B", "C"), Edge("cd", "Route Rd", "C", "D"),
            Edge("dj1", "Route Rd", "D", "J1"), Edge("j1j2", "Route Rd", "J1", "J2"), Edge("j2a", "Route Rd", "J2", "A"),
            Edge("be", "East Rd", "B", "E"), Edge("loop", "Loop Rd", "E", "E", (2400, 0, 20), (2400, 400, 20)),
            Edge("cg", "North Spur", "C", "G"), Edge("j1w", "West Spur", "J1", "W1"),
            Edge("j2w", "West Lane", "J2", "W2", (-299, 499, 0)), Edge("j2e", "East Lane", "J2", "E2"),
            Edge("w2w", "Far West Rd", "W2", "X1"), Edge("w2n", "Up Rd", "W2", "X2"),
            Edge("e2a", "Upper Fork", "E2", "Y1"), Edge("e2b", "Lower Fork", "E2", "Y2"),
            Edge("x2a", "Bend Rd", "X2", "Z1"), Edge("x2b", "Back Rd", "X2", "Z2"),
        };
        return $"{{\"nodes\":[{string.Join(",", nodes)}],\"edges\":[{string.Join(",", edges)}]}}";
    }

    internal const string Routes = """
        [{"id":"square","name":"Square","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cd","dir":1},
          {"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}],"lengthM":4000,"loop":true}]
        """;

    [Fact]
    public void RoundaboutOnlyOffersClockwiseTravel()
    {
        RoadGraph WithDirection(int dir) => RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(
            Graph().Replace("\"id\":\"ab\"", $"\"id\":\"ab\",\"roundaboutDir\":{dir}"), Routes));
        var g = WithDirection(1);
        Assert.False(new NetworkCursor(g, g.Route("square"), false).UTurn());
        Assert.DoesNotContain(g.Exits("B", g.Edges["be"], -1), x => x.Edge.Id == "ab");
        Assert.Throws<ArgumentException>(() => WithDirection(-1));
    }

    static WorldData W() => WorldData.Parse(WorldFixture.Json()).WithNetwork(Graph(), Routes);
    static NetworkCursor Cursor(bool locked = false) { var g = RoadGraph.Load(W()); return new NetworkCursor(g, g.Route("square"), locked); }
    // The prompt's arrows without their destination cards (NetworkCursorRoamTests covers those).
    static IEnumerable<(TurnChoice, string, bool)> Arrows(JunctionPrompt p) => p.Options.Select(o => (o.Choice, o.RoadName, o.IsRoute));

    // A ride's junction cuts a configured edge into "regent-street", "regent-street~2"...: the dressing rules see the one road.
    [Fact] public void BaseId_IsTheEdgeBeforeARidesCut()
    {
        Assert.Equal("regent-street", RoadGraph.BaseId("regent-street~3"));
        Assert.Equal("the-mall", RoadGraph.BaseId("the-mall"));
        Assert.True(LondonFrontages.IsRoad("regent-street~2"));
        Assert.True(NearbySite.DressEdge("constitution-hill~2", 100, 400));
    }

    [Fact] public void Advance_FollowsRouteAcrossEdges()
    {
        var c = Cursor();
        Assert.Equal(("ab", 1, true, 0.0), (c.EdgeId, c.Dir, c.OnRoute, c.RouteProgressM));
        c.Advance(2500); // through B and C on the route's way: halfway along C>D
        Assert.Equal(("cd", 1, true), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(2500, c.RouteProgressM, 9);
        var p = c.Position;
        Assert.Equal(500, p.E, 9); Assert.Equal(1000, p.N, 9); Assert.Equal(2.5, p.H, 9);
        Assert.Equal(-Math.PI / 2, p.HeadingRad, 9); // west
        Assert.Equal(("cd", 1), (p.RoadId, p.Dir)); Assert.Equal(500, p.RoadOffsetM, 9);
        c.Advance(2000); // through D, J1, J2 and A into the second lap: progress counts on
        Assert.Equal(("ab", true), (c.EdgeId, c.OnRoute));
        Assert.Equal(4500, c.RouteProgressM, 9);
        Assert.Equal(500, c.Position.E, 9);

        // On the route the cursor is where the route's track puts that progress (ghosts and laps read the track).
        var t = RouteTrack.Build(W(), "square");
        Assert.Equal(4000, t.LengthM, 9);
        Assert.Equal(4000, RoadGraph.Load(W()).Route("square").LengthM, 9);
        var c2 = Cursor();
        for (int i = 0; i < 150; i++)
        {
            c2.Advance(53.7);
            var s = t.Sample(c2.RouteProgressM); var q = c2.Position;
            Assert.True(c2.OnRoute);
            Assert.Equal(s.E, q.E, 6); Assert.Equal(s.N, q.N, 6); Assert.Equal(s.H, q.H, 6); Assert.Equal(s.HeadingRad, q.HeadingRad, 6);
            Assert.Equal((s.RoadId, s.Dir), (q.RoadId, q.Dir)); Assert.Equal(s.RoadOffsetM, q.RoadOffsetM, 6);
        }
    }

    [Fact] public void Junction_PromptAt200m_DefaultStaysOnRoute()
    {
        var c = Cursor();
        c.Advance(799);
        Assert.Null(c.Prompt); // B is 201 m away
        c.Advance(1);
        var p = c.Prompt!;
        Assert.Equal("B", p.NodeId);
        Assert.Equal(200, p.DistanceM, 9);
        Assert.Equal(new[] { (TurnChoice.Left, "Park Rd", true), (TurnChoice.Straight, "East Rd", false) }, Arrows(p));
        Assert.Equal((TurnChoice.Left, false), (p.Default, p.Locked)); // no input: stay on the route, though it turns
        c.Advance(300);
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute));
        Assert.Equal(1100, c.RouteProgressM, 9);
    }

    [Fact] public void StepTurn_RequiresAnUnlockedJunction()
    {
        var c = Cursor();
        Assert.False(c.StepTurn(next: true));
        c.Advance(850);
        Assert.True(c.StepTurn(next: false));
        Assert.Equal(TurnChoice.Straight, c.Prompt!.Default);
        var race = Cursor(locked: true);
        race.Advance(850);
        Assert.False(race.StepTurn(next: true));
        Assert.Null(race.Chosen);
    }

    [Fact] public void Choose_BeyondPromptRange_IsNotApplied()
    {
        var c = Cursor();
        c.Advance(700); // B is 300 m away: no prompt showing
        c.Choose(TurnChoice.Straight);
        c.Advance(200); // within 200 m now: the earlier press doesn't count
        Assert.Equal(TurnChoice.Left, c.Prompt!.Default);
        c.Advance(200);
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute));
    }

    [Fact] public void Choose_TakesExit_GoesOffRoute()
    {
        var c = Cursor();
        c.Advance(850);
        Assert.Null(c.RejoinRoadName); // on route
        c.Choose(TurnChoice.Straight);
        Assert.Equal(TurnChoice.Straight, c.Prompt!.Default); // the prompt shows what will happen
        c.Advance(200);
        Assert.Equal(("be", 1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(1050, c.Position.E, 9);
        Assert.Equal(1000, c.RouteProgressM, 9); // frozen where the rider left the route
        Assert.Equal("Park Rd", c.RejoinRoadName); // the route's way on from B, where it was left
        c.Advance(500);
        Assert.Equal(1000, c.RouteProgressM, 9);
    }

    [Fact] public void OffRoute_DefaultIsStraightest()
    {
        var c = Cursor();
        c.Advance(900); c.Choose(TurnChoice.Straight); c.Advance(1000); // off route on East Rd, 100 m short of E
        var p = c.Prompt!;
        Assert.Equal("E", p.NodeId);
        Assert.Equal(new[] { (TurnChoice.Left, "Loop Rd", false), (TurnChoice.Straight, "Loop Rd", false) }, Arrows(p));
        Assert.Equal(TurnChoice.Straight, p.Default);
        c.Advance(200);
        Assert.Equal(("loop", 1), (c.EdgeId, c.Dir)); // straight on, round the loop
        c.Advance(LoopM - 150); // 50 m short of E again, arriving heading south-west
        p = c.Prompt!;
        // Neither way is within 30 degrees: back along East Rd is 45 right, round the loop again 135 left. The smaller turn wins.
        Assert.Equal(new[] { (TurnChoice.Left, "Loop Rd", false), (TurnChoice.Right, "East Rd", false) }, Arrows(p));
        Assert.Equal(TurnChoice.Right, p.Default);
        c.Advance(100);
        Assert.Equal(("be", -1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(1950, c.Position.E, 6);
    }

    [Fact] public void OffRoute_Rejoin_ResumesProgress()
    {
        var c = Cursor();
        c.Advance(900); c.Choose(TurnChoice.Straight);
        c.Advance(1150); // left the route at B; straight on at E onto the loop
        Assert.Equal(("loop", false), (c.EdgeId, c.OnRoute));
        Assert.Equal(1000, c.RouteProgressM, 9);
        c.Advance(LoopM - 100); c.Choose(TurnChoice.Left); c.Advance(100); // first side loop done: round again
        Assert.Equal(("loop", 1), (c.EdgeId, c.Dir));
        c.Advance(LoopM - 100); c.Advance(100); // second side loop done: the default is back along East Rd
        Assert.Equal(("be", -1), (c.EdgeId, c.Dir));
        c.Advance(900); // 50 m short of B, the leave point
        var p = c.Prompt!;
        Assert.Equal("B", p.NodeId);
        Assert.Equal(new[] { (TurnChoice.Straight, "Route Rd", false), (TurnChoice.Right, "Park Rd", true) }, Arrows(p));
        Assert.Equal(1000, c.RouteProgressM, 9); // still frozen
        c.Choose(TurnChoice.Right); c.Advance(100);
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute));
        Assert.Equal(1050, c.RouteProgressM, 9); // resumes exactly where it stopped
        Assert.Null(c.RejoinRoadName);
        c.Advance(3000);
        Assert.Equal(("ab", true), (c.EdgeId, c.OnRoute));
        Assert.Equal(4050, c.RouteProgressM, 9); // and laps on as normal

        // Riding a route edge the route's way is not rejoining: only the leave point is.
        var d = Cursor();
        d.Advance(3350); d.Choose(TurnChoice.Right); d.Advance(100); // left at J1 into the West Spur
        Assert.Equal(("j1w", false), (d.EdgeId, d.OnRoute));
        d.Advance(500); // turned round at the dead end W1: 50 m short of J1
        d.Choose(TurnChoice.Left); d.Advance(100); // up the route the wrong way, towards D
        Assert.Equal(("dj1", -1, false), (d.EdgeId, d.Dir, d.OnRoute));
        d.Advance(300); d.Choose(TurnChoice.UTurn); d.Advance(100); // U-turn at D, which the graph allows
        Assert.Equal(("dj1", 1, false), (d.EdgeId, d.Dir, d.OnRoute)); // the route's own edge and way, but not where it was left
        Assert.Equal(3400, d.RouteProgressM, 9);
        d.Advance(400); // J1, the leave point: straight on is the route's way
        Assert.Equal(("j1j2", true), (d.EdgeId, d.OnRoute));
        Assert.Equal(3450, d.RouteProgressM, 9);
    }

    [Fact] public void OffRoute_BackAtLeavePoint_DefaultRejoins()
    {
        var c = Cursor();
        c.Advance(900); c.Choose(TurnChoice.Straight); c.Advance(1150); // left at B; straight on at E onto the loop
        c.Advance(LoopM); // round the loop and, by default, back along East Rd: 50 m past E
        Assert.Equal(("be", -1, false), (c.EdgeId, c.Dir, c.OnRoute));
        c.Advance(900); // 50 m short of B, the leave point
        var p = c.Prompt!;
        // Straight on (back down the route the wrong way) is the straightest; with no input the rider drifts back onto the route.
        Assert.Equal(new[] { (TurnChoice.Straight, "Route Rd", false), (TurnChoice.Right, "Park Rd", true) }, Arrows(p));
        Assert.Equal(TurnChoice.Right, p.Default);
        c.Advance(100);
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute));
        Assert.Equal(1050, c.RouteProgressM, 9);
    }

    [Fact] public void CloseJunctions_ChoiceAppliesToNearest()
    {
        // J1 and J2 are 100 m apart. Within 200 m of both, the prompt is J1's and a pick goes to J1 only.
        var a = Cursor();
        a.Advance(3350);
        Assert.Equal("J1", a.Prompt!.NodeId);
        Assert.Equal(50, a.Prompt.DistanceM, 9);
        a.Choose(TurnChoice.Right); // J2 has a right turn too
        a.Choose(TurnChoice.Left); // J1 has no left: ignored, the right stands
        a.Advance(60);
        Assert.Equal(("j1w", false), (a.EdgeId, a.OnRoute));

        // A pick J1 doesn't offer is dropped, not carried on to J2.
        var b = Cursor();
        b.Advance(3250);
        Assert.Equal("J1", b.Prompt!.NodeId);
        b.Choose(TurnChoice.Left);
        Assert.Equal(TurnChoice.Straight, b.Prompt!.Default);
        b.Advance(160); // past J1 on the route
        var p = b.Prompt!;
        Assert.Equal(("J2", TurnChoice.Straight), (p.NodeId, p.Default));
        Assert.Equal(new[] { (TurnChoice.Left, "East Lane", false), (TurnChoice.Straight, "Route Rd", true), (TurnChoice.Right, "West Lane", false) },
            Arrows(p));
        b.Advance(100);
        Assert.Equal(("j2a", true), (b.EdgeId, b.OnRoute));
    }

    [Fact] public void Fork_TieGoesToSmallerAngle()
    {
        // At E2 both ways are within 30 degrees (20 left, 25 right): the smaller turn keeps Straight, the other takes the key on its side.
        var c = Cursor();
        c.Advance(3450); c.Choose(TurnChoice.Left); c.Advance(300); // East Lane, 50 m short of E2
        var p = c.Prompt!;
        Assert.Equal("E2", p.NodeId);
        Assert.Equal(new[] { (TurnChoice.Straight, "Upper Fork", false), (TurnChoice.Right, "Lower Fork", false) }, Arrows(p));
        Assert.Equal(TurnChoice.Straight, p.Default);
    }

    [Fact] public void SameSideExits_KeysKeepRoadOrder()
    {
        // At X2 both ways are right turns (45 and 120). Keys follow the roads left to right, moving as few ways as possible
        // out of their class: the gentler one is Straight, the sharper one Right.
        var c = Cursor();
        c.Advance(3450); c.Choose(TurnChoice.Right); c.Advance(RoadGraph.Load(W()).Edges["j2w"].LengthM); // West Lane, 50 m short of W2
        c.Choose(TurnChoice.Right); c.Advance(500); // Up Rd, 50 m short of X2
        var p = c.Prompt!;
        Assert.Equal("X2", p.NodeId);
        Assert.Equal(new[] { (TurnChoice.Straight, "Bend Rd", false), (TurnChoice.Right, "Back Rd", false) }, Arrows(p));
        Assert.Equal(TurnChoice.Straight, p.Default); // off route: the smaller turn
    }

    [Fact] public void JunctionHeading_IsTheRoadsLast20m()
    {
        // West Lane's last 1.4 m jogs north-west into W2. By that leg Far West Rd would be 45 left; by the road's last 20 m it is straight on.
        var c = Cursor();
        c.Advance(3450); c.Choose(TurnChoice.Right); c.Advance(RoadGraph.Load(W()).Edges["j2w"].LengthM); // West Lane, 50 m short of W2
        var p = c.Prompt!;
        Assert.Equal("W2", p.NodeId);
        Assert.Equal(new[] { (TurnChoice.Straight, "Far West Rd", false), (TurnChoice.Right, "Up Rd", false) }, Arrows(p));
    }

    [Fact] public void DeadEnd_ForcesUTurn()
    {
        var c = Cursor();
        c.Advance(1900); c.Choose(TurnChoice.Straight); c.Advance(400); // up the North Spur, 200 m short of the dead end G
        Assert.Equal(("cg", 1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Null(c.Prompt); // a dead end is no junction: there is nothing to choose
        c.Choose(TurnChoice.Straight);
        c.Advance(300); // reached G: turned round, whatever the input
        Assert.Equal(("cg", -1), (c.EdgeId, c.Dir));
        Assert.Equal(1400, c.Position.N, 6);
        Assert.Equal(Math.PI, Math.Abs(c.Position.HeadingRad), 6);
    }

    [Fact] public void UTurn_OnlyWhereGraphAllows()
    {
        var g = RoadGraph.Load(W());
        Assert.DoesNotContain(g.Exits("C", g.Edges["bc"], 1), x => x.Edge.Id == "bc"); // a junction: no turning back
        Assert.Equal(new[] { ("cg", -1) }, g.Exits("G", g.Edges["cg"], 1).Select(x => (x.Edge.Id, x.Dir))); // a dead end: only back
        Assert.Contains(g.Exits("D", g.Edges["cd"], 1), x => x.Edge.Id == "cd" && x.Dir == -1); // D is marked for U-turns

        var c = Cursor();
        c.Advance(1900);
        Assert.DoesNotContain(c.Prompt!.Options, o => o.Choice == TurnChoice.UTurn);
        c.Choose(TurnChoice.UTurn);
        Assert.Equal(TurnChoice.Left, c.Prompt!.Default);
        c.Advance(1000); // past C on the route, 100 m short of D
        var p = c.Prompt!;
        Assert.Equal("D", p.NodeId);
        Assert.Equal(new[] { (TurnChoice.Left, "Route Rd", true), (TurnChoice.UTurn, "Route Rd", false) }, Arrows(p));
        c.Choose(TurnChoice.UTurn); c.Advance(150);
        Assert.Equal(("cd", -1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(Math.PI / 2, c.Position.HeadingRad, 6); // back east
    }

    // The U-turn tile and the Down key: turn round where the rider is, on the road they are on, junction or not.
    [Fact] public void UTurn_LeavesTheRouteWhereTheRiderIs()
    {
        var c = Cursor();
        c.Advance(300);
        Assert.True(c.UTurn());
        Assert.Equal(("ab", -1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(300, c.Position.E, 9); Assert.Equal(0, c.Position.N, 9);
        Assert.Equal(-Math.PI / 2, c.Position.HeadingRad, 9); // west, back the way they came
        Assert.Equal(300, c.RouteProgressM, 9);                // route progress waits where they turned
        Assert.Equal("Route Rd", c.RejoinRoadName);
        c.Advance(100);
        Assert.Equal(200, c.Position.E, 9);
        Assert.Equal(300, c.RouteProgressM, 9);
    }

    [Fact] public void UTurn_LockedTurns_DoNothing()
    {
        var c = Cursor(locked: true);
        c.Advance(300);
        Assert.False(c.UTurn());
        Assert.Equal(("ab", 1, true), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(300, c.RouteProgressM, 9);
    }

    [Fact] public void UTurn_Twice_IsBackOnTheRoute()
    {
        var c = Cursor();
        c.Advance(300); c.UTurn(); c.UTurn();
        Assert.Equal(("ab", 1, true), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(300, c.RouteProgressM, 9); Assert.Equal(300, c.Position.E, 9);
        c.Advance(100);
        Assert.Equal(400, c.RouteProgressM, 9);
    }

    [Fact] public void UTurn_RideBackAndTurnAgain_RejoinsAtTheTurningPoint()
    {
        var c = Cursor();
        c.Advance(300); c.UTurn(); c.Advance(120); c.UTurn(); // turned again 120 m back
        Assert.Equal(("ab", 1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(180, c.Position.E, 9);
        c.Advance(100); // not yet back where they turned
        Assert.False(c.OnRoute); Assert.Equal(300, c.RouteProgressM, 9);
        c.Advance(50);  // 30 m past it: the route counts those 30 m only
        Assert.True(c.OnRoute); Assert.Equal(330, c.RouteProgressM, 9);
        c.Advance(4000);
        Assert.Equal(4330, c.RouteProgressM, 9);
    }

    [Fact] public void UTurn_RoundABlockAndBack_RejoinsAtTheTurningPoint()
    {
        var c = Cursor();
        c.Advance(2300); c.UTurn(); // 300 m along C > D: back east, towards C
        c.Advance(250); c.Choose(TurnChoice.Left); // up the North Spur at C
        c.Advance(50 + 500 + 500 + 100); // to its dead end G, round, back to C, and by default 100 m onto the route's road
        Assert.Equal(("cd", 1, false), (c.EdgeId, c.Dir, c.OnRoute)); // the route's road and way, short of where it was left
        Assert.Equal(2300, c.RouteProgressM, 9);
        c.Advance(250);
        Assert.Equal(("cd", true), (c.EdgeId, c.OnRoute));
        Assert.Equal(2350, c.RouteProgressM, 9);
    }

    [Fact] public void UTurn_DropsThePickAhead()
    {
        var c = Cursor();
        c.Advance(900); c.Choose(TurnChoice.Straight); // East Rd at B, 100 m on
        Assert.NotNull(c.Chosen);
        c.UTurn();
        Assert.Null(c.Chosen); // that junction is behind the rider now
        c.UTurn(); c.Advance(200);
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute)); // the route's way at B
        Assert.Equal(1100, c.RouteProgressM, 9);
    }

    [Fact] public void UTurn_OffRoute_KeepsTheJunctionRejoin()
    {
        var c = Cursor();
        c.Advance(900); c.Choose(TurnChoice.Straight); c.Advance(150); // left at B, 50 m along East Rd
        Assert.Equal(("be", 1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.True(c.UTurn());
        Assert.Equal(("be", -1, false), (c.EdgeId, c.Dir, c.OnRoute));
        Assert.Equal(1000, c.RouteProgressM, 9);
        c.Advance(60); // back at B, the leave point: the default rejoins
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute));
        Assert.Equal(1010, c.RouteProgressM, 9);
    }

    [Fact] public void Locked_IgnoresChoices()
    {
        var c = Cursor(locked: true);
        c.Advance(900);
        Assert.True(c.Prompt!.Locked);
        c.Choose(TurnChoice.Straight);
        Assert.Equal(TurnChoice.Left, c.Prompt!.Default);
        c.Advance(200);
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute));
    }

    [Fact] public void AheadProfile_FollowsDefaultPath()
    {
        var c = Cursor();
        var on = c.AheadProfile(1500);
        Assert.Equal(151, on.Count); // every 10 m from the rider
        Assert.Equal((1000.0, 200.0, "bc"), (on[120].E, on[120].N, on[120].RoadId)); // turns with the route at B
        Assert.Equal(0, c.RouteProgressM); // looking ahead doesn't move the rider

        c.Advance(900);
        Assert.Equal("bc", c.AheadProfile(200)[20].RoadId);
        c.Choose(TurnChoice.Straight);
        Assert.Equal("be", c.AheadProfile(200)[20].RoadId); // a pick shows at once
        c.Advance(200); // off route, 100 m along East Rd

        var off = c.AheadProfile(2500);
        Assert.Equal(2100, off[100].E, 6); Assert.Equal(12.5, off[100].H, 6); // straight on at E, climbing the loop
        // Back at E after the loop (2265.7 m ahead) the straightest way is East Rd west, not the loop again.
        Assert.Equal(("be", -1), (off[240].RoadId, off[240].Dir));
        Assert.Equal(2000 - (2400 - 900 - LoopM), off[240].E, 6);

        foreach (var m in new[] { 0, -5, double.NaN, double.PositiveInfinity }) Assert.Empty(c.AheadProfile(m));
    }

    [Fact] public void Ahead_IsTheCursorsWay_AndDoesNotMoveIt()
    {
        var c = Cursor();
        var profile = c.AheadProfile(1500);
        foreach (var m in new[] { 0, 10, 990, 1000, 1200 })
        {
            var (a, p) = (c.Ahead(m), profile[m / 10]);
            Assert.Equal((p.RoadId, p.Dir, p.HeadingRad), (a.RoadId, a.Dir, a.HeadingRad));
            Assert.Equal(p.E, a.E, 6); Assert.Equal(p.N, a.N, 6);
        }
        Assert.Equal(0, c.RouteProgressM); // looking ahead doesn't move the rider

        c.Advance(900);
        c.Choose(TurnChoice.Straight);
        Assert.Equal("be", c.Ahead(200).RoadId); // the rider's pick, not the route
        Assert.Equal("be", c.Ahead(300).RoadId); // and the pick still stands: looking past the junction didn't use it up
        foreach (var m in new[] { 0, -5, double.NaN }) Assert.Equal(c.Position, c.Ahead(m));
    }

    [Fact] public void LegacyLoop_AdapterUnchanged()
    {
        // The M1 single-loop world (no graph.json) is a one-edge graph: the closed road is a self-loop at its first point.
        var w = WorldData.Parse(WorldFixture.Json());
        var g = RoadGraph.Load(w);
        var e = Assert.Single(g.Edges.Values);
        Assert.Equal(("sq", "Square", e.From), (e.Id, e.RoadName, e.To));
        Assert.Equal(400, e.LengthM, 9);
        var plan = g.Route("r");
        Assert.Equal(new[] { ("sq", 1) }, plan.Segments);

        // RouteTrack rides it as before: rows captured from the pre-graph RouteTrack (d, E, N, H, heading, road offset).
        var t = RouteTrack.Build(w, "r");
        Assert.Equal(("r", "Square Route"), (t.RouteId, t.Name));
        Assert.Equal(400, t.LengthM, 9); Assert.Equal(2, t.TotalClimbM, 9); Assert.Equal(40, t.Profile(10).Count);
        var offset = RouteTrack.Build(WorldData.Parse(WorldFixture.Json().Replace("\"start_offset_m\":0.0", "\"start_offset_m\":100.0")), "r");
        foreach (var (track, d, en, nn, h, hd, off) in new[]
        {
            (t, -18.5, 0.0, 81.5, 0.0, 0.0, 381.5), (t, 37.0, 37.0, 100.0, 0.74, Math.PI / 2, 37.0),
            (t, 99.9, 99.9, 100.0, 1.998, Math.PI / 2, 99.9), (t, 140.6, 100.0, 59.4, 2.0, Math.PI, 140.6), (t, 399.6, 0.0, 99.6, 0.0, 0.0, 399.6),
            (offset, 0.0, 100.0, 100.0, 2.0, Math.PI, 100.0), (offset, 140.6, 59.4, 0.0, 1.188, -Math.PI / 2, 240.6),
            (offset, 351.5, 51.5, 100.0, 1.03, Math.PI / 2, 51.5),
        })
        {
            var s = track.Sample(d);
            Assert.Equal(en, s.E, 9); Assert.Equal(nn, s.N, 9); Assert.Equal(h, s.H, 9); Assert.Equal(hd, s.HeadingRad, 9); Assert.Equal(off, s.RoadOffsetM, 9);
            Assert.Equal(("sq", 1), (s.RoadId, s.Dir));
        }
        Assert.Equal(2.0, t.GradeAheadPct(37), 9); Assert.Equal(1.92, t.GradeAheadPct(399.6), 9);

        // The cursor on that graph is where the track is, lap after lap, with no junction on the loop.
        var c = new NetworkCursor(g, plan, false);
        for (int i = 1; i <= 120; i++)
        {
            c.Advance(7.3);
            var s = t.Sample(i * 7.3); var q = c.Position;
            Assert.Equal(s.E, q.E, 9); Assert.Equal(s.N, q.N, 9); Assert.Equal(s.H, q.H, 9); Assert.Equal(s.HeadingRad, q.HeadingRad, 9);
            Assert.Equal((s.RoadId, s.Dir), (q.RoadId, q.Dir)); Assert.Equal(s.RoadOffsetM, q.RoadOffsetM, 9);
            Assert.Equal(i * 7.3, c.RouteProgressM, 9);
            Assert.True(c.OnRoute); Assert.Null(c.Prompt);
        }
    }

    [Fact] public void Load_RejectsBrokenNetworks()
    {
        var w = W();
        Assert.Throws<ArgumentException>(() => RoadGraph.Load(w.WithNetwork(Graph(), Routes.Replace(",{\"edge\":\"j2a\",\"dir\":1}", "")))); // doesn't close
        Assert.Throws<ArgumentException>(() => RoadGraph.Load(w.WithNetwork(Graph(), Routes.Replace("\"edge\":\"bc\"", "\"edge\":\"nope\""))));
        // Five road ends at B: more ways out than left/straight/right can offer.
        var five = Graph().Replace("\"edges\":[", "\"edges\":[" + Edge("bx", "X Rd", "B", "G") + "," + Edge("by", "Y Rd", "B", "W1") + ",");
        Assert.Throws<ArgumentException>(() => RoadGraph.Load(w.WithNetwork(five, Routes)));
        Assert.Throws<JsonException>(() => w.WithNetwork(Graph().Replace("\"to\":\"B\",", ""), Routes)); // an edge without its end node
        // Each edge's points must start on its From node and end on its To node (within 0.5 m).
        var ab = Edge("ab", "Route Rd", "A", "B");
        var offset = Graph().Replace(ab, ab.Replace("{\"e\":1000,\"n\":0,", "{\"e\":1001,\"n\":0,")); // ends 1 m past B
        Assert.Contains("0.5 m", Assert.Throws<ArgumentException>(() => RoadGraph.Load(w.WithNetwork(offset, Routes))).Message);
        var reversed = Graph().Replace(ab, Edge("ab", "Route Rd", "B", "A").Replace("\"from\":\"B\",\"to\":\"A\"", "\"from\":\"A\",\"to\":\"B\""));
        Assert.Contains("0.5 m", Assert.Throws<ArgumentException>(() => RoadGraph.Load(w.WithNetwork(reversed, Routes))).Message);
        var snapped = Graph().Replace(ab, ab.Replace("{\"e\":1000,\"n\":0,", "{\"e\":1000.4,\"n\":0,")); // 0.4 m off: snapping noise, accepted
        var e = RoadGraph.Load(w.WithNetwork(snapped, Routes)).Edges["ab"];
        Assert.Equal((1000.0, 0.0, 1000.0), (e.Points[^1].E, e.Points[^1].N, e.LengthM)); // and snapped onto B
    }
}
