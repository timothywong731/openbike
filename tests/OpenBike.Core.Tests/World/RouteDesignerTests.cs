using System.Text.Json;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class RouteDesignerTests
{
    static RoadGraph Network() => RoadGraph.Load(WorldData.Parse(WorldFixture.Json()).WithNetwork(
        NetworkCursorTests.Graph().Replace("\"id\":\"ab\"", "\"id\":\"ab\",\"roundaboutDir\":1"),
        NetworkCursorTests.Routes));

    [Fact]
    public void ViaductHasNoTurnAtFarringdon()
    {
        const string west = "holborn-viaduct", east = "holborn-viaduct~2";
        var ride = new NetworkRoute("custom-1", "Holborn", [new(west, 1), new(east, 1), new(east, -1), new(west, -1)]) { MapRevision = 1 };
        Assert.Equal([new(west, 1), new(west, -1)], ride.ForLondon().Segments);
        var legacy = ride with { MapRevision = 0, Segments = [new(west, 1)] };
        Assert.Equal(legacy.Segments, legacy.ForLondon().Segments);
    }

    [Theory]
    [InlineData("new-oxford-street")]
    [InlineData("the-tamsin-trail")]
    public void SavedRoundTripKeepsBothHalvesInTravelOrder(string road)
    {
        var old = new NetworkRoute("custom-1", "Return", [new(road, 1), new(road, -1)]);
        var current = old.ForLondon();
        Assert.Equal([new(road, 1), new(road + "~2", 1), new(road + "~2", -1), new(road, -1)], current.Segments);
        Assert.Same(current, current.ForLondon());
    }

    [Fact]
    public void WaypointsChooseLegalConnectionsAndUndoAsOneEdit()
    {
        var graph = Network();
        var d = new RouteDesigner(graph);
        Assert.False(d.Connect("missing"));
        Assert.True(d.Connect("B"));
        Assert.False(d.Add(new("ab", -1)));
        Assert.True(d.Connect("A"));
        Assert.Equal(["bc", "cd", "dj1", "j1j2", "j2a"], d.Steps.Select(s => s.Edge));
        Assert.True(d.Add(new("ab", 1)));
        Assert.True(graph.Plan(d.Route("test", "Round trip")).Loop);
        d.Undo();
        Assert.Equal("A", d.End);
        d.Undo();
        Assert.Equal("B", d.End);
        Assert.Empty(d.Steps);
        d.Undo();
        Assert.Null(d.Start);
    }

    [Fact]
    public void OpenRouteSurvivesReloadAndStopsOnTheLastSample()
    {
        var graph = Network();
        var d = new RouteDesigner(graph);
        Assert.True(d.Connect("G"));
        Assert.True(d.Connect("B"));
        var route = d.Route("custom-1", "Down Park Road");
        Assert.Same(route, route.ForLondon());
        var json = JsonSerializer.Serialize(route);
        var plan = graph.Plan(JsonSerializer.Deserialize<NetworkRoute>(json)!);
        var track = RouteTrack.Build(graph, plan);
        Assert.False(plan.Loop);
        Assert.Equal(1500, track.LengthM);
        Assert.Equal(track.Sample(0), track.Sample(-15));
        Assert.Equal(track.Sample(1500), track.Sample(1600));
        Assert.Equal((1000d, 0d), (track.Sample(1500).E, track.Sample(1500).N));
        var cursor = new NetworkCursor(graph, plan, false);
        cursor.Advance(1490);
        Assert.Null(cursor.Prompt);
        Assert.Single(cursor.EdgesAhead(500));
        Assert.Equal(0, cursor.Ahead(100).N);
        Assert.False(cursor.Finished);
        cursor.Advance(30);
        Assert.True(cursor.Finished);
        Assert.True(cursor.OnRoute);
        Assert.Equal(track.LengthM, cursor.RouteProgressM);
        Assert.Equal(0, cursor.Position.N);
    }

    [Fact]
    public void FinalDirectionAndConnectionsAreCheckedEvenForOpenRoutes()
    {
        var g = Network();
        Assert.Throws<ArgumentException>(() => g.Plan(new("bad", "reverse", [new("ab", -1)], false)));
        Assert.Throws<ArgumentException>(() => g.Plan(new("bad", "gap", [new("ab", 1), new("cd", 1)], false)));
        Assert.Throws<ArgumentException>(() => g.Plan(new("bad", "u-turn", [new("bc", 1), new("bc", -1)], false)));
        var d = new RouteDesigner(g);
        d.Connect("A");
        d.Connect("B");
        Assert.Equal(1000, RouteTrack.Build(g, g.Plan(d.Route("short", "one edge"))).LengthM);
    }
}
