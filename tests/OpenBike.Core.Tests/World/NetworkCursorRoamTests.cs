using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

// Roam mode on the NetworkCursorTests fixture (see its map). Destinations, by anchor: "near" on A>B 900 m along, "lane" on
// East Lane 250 m from J2, "east-end" at E.
public class NetworkCursorRoamTests
{
    static readonly RoadGraph G = RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), NetworkCursorTests.Routes));
    static readonly DestinationRanking R = new(G, [D("near", 900, 20, 1), D("lane", 250, 480, 2), D("east-end", 2000, -20, 3)]);

    static Destination D(string id, double e, double n, int imp) => new(id, id, e, n, imp, null);
    static Destination Dest(string id) => R.Reachable.Single(d => d.Id == id);
    static NetworkCursor Roam(string edge, int dir, double s) => new(G, G.Edges[edge], dir, s, R);

    [Fact] public void Ahead_RunsFromTheRiderToTheNextJunction()
    {
        var c = Roam("ab", 1, 850);
        var a = c.CommittedAhead(20);
        Assert.Equal((c.Position.E, c.Position.N), (a[0].E, a[0].N));
        var end = NetworkCursor.Sample(G.Edges["ab"], 1, G.Edges["ab"].LengthM);
        Assert.Equal((end.E, end.N), (a[^1].E, a[^1].N));
        Assert.True(a.Count >= 2);
    }

    [Fact] public void Roam_NoGoal_DefaultIsStraightest()
    {
        var c = Roam("ab", 1, 850);
        Assert.True(c.Roaming);
        Assert.Null(c.Goal); Assert.Null(c.GoalDistanceM);
        var p = c.Prompt!;
        Assert.Equal("B", p.NodeId);
        Assert.Equal(TurnChoice.Straight, p.Default); // East Rd, though Park Rd turns left
        Assert.All(p.Options, o => Assert.False(o.IsRoute));
        // "near", 100 m back, is soonest up Park Rd, round the North Spur's dead end and back down (3100 m).
        Assert.Equal([["lane", "near"], ["east-end"]], p.Options.Select(o => o.Cards.Select(k => k.Destination.Id)));
        c.Advance(200);
        Assert.Equal(("be", 1), (c.EdgeId, c.Dir));
    }

    [Fact] public void Roam_Goal_DefaultTurnsTowardIt()
    {
        var c = Roam("ab", 1, 0);
        c.SetGoal(Dest("lane"));
        Assert.Equal(3750, c.GoalDistanceM!.Value, 6); // B, C, D, J1, J2, then 250 m along East Lane
        var defaults = new List<(string, TurnChoice)>();
        double travelled = 0;
        while (c.Arrived is null && travelled < 5000)
        {
            if (c.Prompt is { DistanceM: <= 10 } p) defaults.Add((p.NodeId, p.Default));
            Assert.Equal(3750 - travelled, c.GoalDistanceM!.Value, 6);
            c.Advance(10); travelled += 10;
        }
        // Straightest would be East Rd at B, the North Spur at C and Route Rd at J2: the goal turns each time.
        Assert.Equal([("B", TurnChoice.Left), ("C", TurnChoice.Left), ("D", TurnChoice.Left), ("J1", TurnChoice.Straight), ("J2", TurnChoice.Left)], defaults);
        Assert.Equal(("lane", "j2e"), (c.Arrived!.Id, c.EdgeId));
        Assert.Equal(200, c.Position.E, 6); // within 50 m of the anchor at (250, 500)
    }

    [Fact] public void Roam_Arrival_FiresOnceAndClearsGoal()
    {
        var c = Roam("ab", 1, 0);
        c.SetGoal(Dest("near"));
        var arrivals = new List<(double E, string Id)>();
        for (int i = 0; i < 100; i++) { c.Advance(10); if (c.Arrived is { } a) arrivals.Add((c.Position.E, a.Id)); }
        Assert.Equal([(850.0, "near")], arrivals);
        Assert.Null(c.Goal); Assert.Null(c.GoalDistanceM);
    }

    [Fact] public void StepTurn_CyclesOfferedWaysWithoutChangingGoalUntilCardPick()
    {
        var c = Roam("j1j2", 1, 50);
        Assert.Equal(TurnChoice.Straight, c.Prompt!.Default);
        Assert.True(c.StepTurn(next: true));
        Assert.Equal(TurnChoice.Right, c.Prompt!.Default);
        c.StepTurn(next: true);
        Assert.Equal(TurnChoice.Left, c.Prompt!.Default);
        c.StepTurn(next: false);
        Assert.Equal(TurnChoice.Right, c.Prompt!.Default);
        Assert.Null(c.Goal);
        c.StepTurn(next: true);
        var p = c.Prompt!;
        c.Choose(p.Default, p.Options.First().Cards.First().Destination.Id);
        Assert.Equal("lane", c.Goal!.Id);
        c.Advance(60);
        Assert.Equal("j2e", c.EdgeId);
    }

    [Fact] public void Roam_CardPick_SetsWayAndGoal()
    {
        var c = Roam("dj1", 1, 350); // J1 50 m ahead
        c.Choose(TurnChoice.Right, "east-end");
        Assert.Equal((TurnChoice.Right, "J1"), c.Chosen);
        Assert.Equal("east-end", c.Goal!.Id);

        var b = Roam("ab", 1, 850);
        b.Choose(TurnChoice.Straight); // no card named: the way's first card
        Assert.Equal("east-end", b.Goal!.Id);
        b.Choose(TurnChoice.Left, "nope"); // an unknown destination: the way is picked, the goal stands
        Assert.Equal((TurnChoice.Left, "B"), b.Chosen);
        Assert.Equal("east-end", b.Goal!.Id);
    }

    [Fact] public void Roam_ChoosingTheGoalsWayKeepsTheGoal()
    {
        var c = Roam("ab", 1, 800);
        c.SetGoal(Dest("near")); // up Park Rd (Left), where "lane" is the way's first card
        Assert.Equal(TurnChoice.Left, c.Prompt!.Default);
        c.Choose(TurnChoice.Left);
        Assert.Equal((TurnChoice.Left, "B"), c.Chosen);
        Assert.Equal("near", c.Goal!.Id);

        c.Choose(TurnChoice.Straight); // another way with a card: it becomes the goal
        Assert.Equal("east-end", c.Goal!.Id);
    }

    [Fact] public void Roam_PickAppliesToNearestJunctionOnly()
    {
        // J1 and J2 are 100 m apart; "lane" lies beyond J2. A card pick at J1 goes to J1, over the goal's way there.
        var a = Roam("dj1", 1, 350);
        a.Choose(TurnChoice.Right, "lane");
        Assert.Equal(((TurnChoice.Right, "J1"), "lane"), (a.Chosen, a.Goal!.Id));
        a.Advance(60);
        Assert.Equal("j1w", a.EdgeId);

        // A way J1 doesn't offer: neither the pick nor the goal applies, and nothing carries on to J2 (which has a left).
        var b = Roam("dj1", 1, 250);
        Assert.Equal("J1", b.Prompt!.NodeId);
        b.Choose(TurnChoice.Left, "lane");
        Assert.Null(b.Chosen); Assert.Null(b.Goal);
        b.Advance(160);
        Assert.Equal(("J2", TurnChoice.Straight), (b.Prompt!.NodeId, b.Prompt.Default));
        b.Advance(100);
        Assert.Equal("j2a", b.EdgeId);
    }

    [Fact] public void Roam_PendingPickSurvivesArrival()
    {
        var c = Roam("ab", 1, 800);
        c.Choose(TurnChoice.Left, "near"); // the goal is 100 m on, short of B
        c.Advance(60);
        Assert.Equal("near", c.Arrived!.Id);
        Assert.Null(c.Goal);
        Assert.Equal((TurnChoice.Left, "B"), c.Chosen); // the pick at B still stands
        c.Advance(200);
        Assert.Null(c.Arrived);
        Assert.Equal("bc", c.EdgeId); // straightest would have been East Rd
    }

    [Fact] public void Roam_IsNeverOffRoute()
    {
        var c = Roam("ab", 1, 0);
        int junctions = 0;
        for (int i = 0; i < 500; i++)
        {
            c.Advance(10);
            if (i == 250) Assert.True(c.UTurn());
            Assert.False(c.OnRoute); Assert.Null(c.RejoinRoadName);
            var v = JunctionView.For(c.Prompt, c.OnRoute, c.RejoinRoadName);
            if (v is null) continue;
            Assert.Null(v.Status); Assert.NotEmpty(v.Options);
            junctions++;
        }
        Assert.True(junctions > 0);
    }

    [Fact] public void Roam_UTurnAllowedWhereGraphAllows()
    {
        Assert.DoesNotContain(Roam("bc", 1, 900).Prompt!.Options, o => o.Choice == TurnChoice.UTurn); // C: no turning back
        var c = Roam("cd", 1, 900); // D, marked for U-turns, 100 m ahead
        Assert.Contains(c.Prompt!.Options, o => o.Choice == TurnChoice.UTurn);
        c.Choose(TurnChoice.UTurn); c.Advance(150);
        Assert.Equal(("cd", -1), (c.EdgeId, c.Dir));
        Assert.Equal(50, c.Position.E, 6);
    }

    [Fact] public void RouteRide_CardsAreDisplayOnly()
    {
        var plain = new NetworkCursor(G, G.Route("square"), false);
        plain.Advance(850);
        Assert.All(plain.Prompt!.Options, o => Assert.Empty(o.Cards)); // no ranking, no cards

        var c = new NetworkCursor(G, G.Route("square"), false, R);
        Assert.False(c.Roaming);
        c.Advance(850);
        var p = c.Prompt!;
        Assert.Equal("east-end", p.Options.Single(o => o.Choice == TurnChoice.Straight).Cards[0].Destination.Id);
        Assert.Equal(p.Options.Select(o => o.Cards), JunctionView.For(p, c.OnRoute, c.RejoinRoadName)!.Options.Select(o => o.Cards));
        c.Choose(TurnChoice.Left, "east-end");
        c.SetGoal(Dest("east-end"));
        Assert.Null(c.Goal);
        Assert.Equal(TurnChoice.Left, c.Prompt!.Default); // the route's way
        c.Advance(200);
        Assert.Equal(("bc", true), (c.EdgeId, c.OnRoute));
        Assert.Null(c.Arrived);
    }
}
