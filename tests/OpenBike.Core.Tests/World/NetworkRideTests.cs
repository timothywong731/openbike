using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Physics;
using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>The game's network riding logic: which chunks stream in and out, the junction prompt's view, and the route list.</summary>
public class NetworkRideTests : IDisposable
{
    readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-netride-" + Guid.NewGuid().ToString("N"));
    public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

    // A 3 x 1 row of 500 m chunks from (0, 0), plus one far away; the pipeline's shape, with keys the game doesn't read.
    const string Index = """
        {"area":"t","crs":"EPSG:27700","origin":{"e":250,"n":250},"chunk_m":500,"attribution":["OSM"],"future_key":1,
         "chunks":[{"id":"0_0","e0":0,"n0":0,"e1":500,"n1":500,"bytes":1},{"id":"1_0","e0":500,"n0":0,"e1":1000,"n1":500},
                   {"id":"2_0","e0":1000,"n0":0,"e1":1500,"n1":500},{"id":"9_0","e0":4500,"n0":0,"e1":5000,"n1":500}]}
        """;

    [Fact] public void ChunkIndex_ParsesAndIgnoresUnknownKeys()
    {
        var ix = ChunkIndex.Parse(Index);
        Assert.Equal(("t", 250.0, 500.0, 4), (ix.Area, ix.Origin.E, ix.ChunkM, ix.Chunks.Length));
        Assert.Equal(new ChunkInfo("1_0", 500, 0, 1000, 500), ix.Chunks[1]);
        Assert.Throws<System.Text.Json.JsonException>(() => ChunkIndex.Parse("""{"area":"t"}""")); // strict: required fields
    }

    [Fact] public void ChunkPlan_LoadsWithin1200_NearestFirst_UnloadsBeyond1600()
    {
        var ix = ChunkIndex.Parse(Index);
        Assert.Equal(0, ix.Chunks[0].DistanceM(100, 100));          // inside
        Assert.Equal(300, ix.Chunks[2].DistanceM(700, 250), 9);     // to the near side
        Assert.Equal(Math.Sqrt(500 * 500 + 400 * 400), ix.Chunks[1].DistanceM(1500, 900), 9); // to the corner (1000, 500)
        var p = ix.Plan(new HashSet<string>(), 1200, 250);
        Assert.Equal(["2_0", "1_0", "0_0"], p.Load.Select(c => c.Id));   // 0 m, 200 m, 700 m away; 9_0 is 3300 m away
        Assert.Empty(p.Unload);
    }

    [Fact] public void ChunkPlan_Hysteresis_KeepsChunksBetweenTheRadii()
    {
        var ix = ChunkIndex.Parse(Index);
        var present = new HashSet<string> { "0_0", "1_0", "2_0" };
        // 1400 m east of 0_0: too far to load it (1200) but not far enough to drop it (1600)
        var p = ix.Plan(present, 1900, 250);
        Assert.Empty(p.Load); Assert.Empty(p.Unload);
        Assert.DoesNotContain(ix.Plan(new HashSet<string> { "1_0", "2_0" }, 1900, 250).Load, c => c.Id == "0_0"); // and not loaded when absent
        // past 1600 m a chunk goes (2_0 is 1450 m away: it stays); 9_0 is 1550 m away: not yet
        p = ix.Plan(present, 2950, 250);
        Assert.Empty(p.Load); Assert.Equal(["0_0", "1_0"], p.Unload.Order());
        Assert.Equal(["9_0"], ix.Plan(present, 3300, 250).Load.Select(c => c.Id)); // 1200 m away: in
    }

    [Fact] public void ChunkPlan_SeveralCentres_LoadsNearAny_UnloadsOnlyFarFromAll()
    {
        var ix = ChunkIndex.Parse(Index);
        // the menu flyover: the shot's camera at 0_0 and the next shot's start at 9_0, both streamed; nearest to either first
        var p = ix.Plan(new HashSet<string>(), [(250, 250), (4750, 250)]);
        Assert.Equal(["0_0", "9_0", "1_0"], p.Load.Select(c => c.Id).Take(3));
        Assert.Equal(["0_0", "1_0", "2_0", "9_0"], p.Load.Select(c => c.Id).Order());
        var present = new HashSet<string> { "0_0", "1_0", "2_0", "9_0" };
        Assert.Empty(ix.Plan(present, [(250, 250), (4750, 250)]).Unload);             // 9_0 is 3250 m from the first: kept for the second
        Assert.Equal(["9_0"], ix.Plan(present, [(250, 250)]).Unload);                 // one centre: as Plan(e, n)
        Assert.Equal(ix.Plan(present, 250, 250).Unload, ix.Plan(present, [(250, 250)]).Unload);
    }

    [Fact] public void ChunkIndex_World_IsTheNetworkFrame()
    {
        var w = ChunkIndex.Parse(Index).World(NetworkCursorTests.Graph(), """[{"id":"square","name":"Square","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cd","dir":1},{"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}],"lengthM":4000,"loop":true}]""");
        Assert.Equal((250.0, 250.0, "OSM"), (w.Origin.E, w.Origin.N, w.Attribution[0]));
        Assert.Equal(4000, RouteTrack.Build(w, "square").LengthM, 6);
    }

    [Fact] public void Barriers_ParseThePipelineShape()
    {
        var b = ChunkIndex.Barriers("""{"barriers":[{"e":1,"n":2,"z":3,"heading_rad":-1.5,"width_m":6,"road":"Park Rd","gate":true,"new":0}]}""");
        Assert.Equal([new ChunkBarrier(1, 2, 3, -1.5, 6, "Park Rd", true)], b);
        Assert.Empty(ChunkIndex.Barriers(null));
    }

    // ---------- junction prompt ----------
    static readonly (TurnChoice, string, bool, IReadOnlyList<Card>)[] AtB = [(TurnChoice.Left, "Park Rd", true, []), (TurnChoice.Straight, "East Rd", false, [])];

    [Fact] public void JunctionView_ArrowsCountdownAndSelection()
    {
        Assert.Null(JunctionView.For(null, onRoute: true, null)); // nothing within 200 m: hidden
        var v = JunctionView.For(new JunctionPrompt("B", 150, AtB, TurnChoice.Straight, false), true, null)!;
        Assert.Null(v.Status);
        Assert.Equal([new JunctionOption(TurnChoice.Left, "Park Rd", true, false, []), new JunctionOption(TurnChoice.Straight, "East Rd", false, true, [])], v.Options);
        Assert.Equal((0.75, "150 m"), (v.Fraction, v.Distance));
        Assert.True(v.Accepts(TurnChoice.Left)); Assert.False(v.Accepts(TurnChoice.Right)); // no road to the right
        Assert.Equal("10 m", JunctionView.For(new JunctionPrompt("B", 0.4, AtB, TurnChoice.Left, false), true, null)!.Distance);
        Assert.Equal(1.0, JunctionView.For(new JunctionPrompt("B", 230, AtB, TurnChoice.Left, false), true, null)!.Fraction); // clamped
    }

    [Fact] public void JunctionView_OffRoute_ShowsWhereToRejoin()
    {
        var v = JunctionView.For(null, onRoute: false, "Outer Circle")!;
        Assert.Equal(("Off route — rejoin at Outer Circle", 0), (v.Status, v.Options.Count)); // shown between junctions too
        v = JunctionView.For(new JunctionPrompt("B", 90, AtB, TurnChoice.Left, false), false, "Outer Circle")!;
        Assert.Equal(("Off route — rejoin at Outer Circle", 2), (v.Status, v.Options.Count));
    }

    [Fact] public void Race_LocksTurns()
    {
        var t = new FakeTimeProvider(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
        var bike = new SimulatedBike(t) { Watts = 500 }; bike.SimulateLink(LinkState.Connected);
        var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), """[{"id":"square","name":"Square","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cd","dir":1},{"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}]}]"""), "square");
        var race = new GhostRace(1, track.LengthM, null, GhostIndex.Build(_dir, "square", 1, track.LengthM), "PB");
        using var s = new RideSession(bike, null, track, new Profile(), new PhysicsConstants(), _dir, t, race: race);
        RideSnapshot r;
        do { t.Advance(TimeSpan.FromMilliseconds(100)); bike.Emit(); r = s.Tick(0.1); } while (r.RouteProgressM < 900); // B within 200 m
        var v = JunctionView.For(s.Cursor.Prompt, s.Cursor.OnRoute, s.Cursor.RejoinRoadName)!;
        Assert.Equal(("Turns locked", true), (v.Status, v.Locked));
        Assert.Contains(v.Options, o => o is { RoadName: "Park Rd", IsRoute: true, Selected: true }); // the route's way stays highlighted
        Assert.False(v.Accepts(TurnChoice.Straight));
        s.Cursor.Choose(TurnChoice.Straight); // pressed anyway: ignored
        do { t.Advance(TimeSpan.FromMilliseconds(100)); bike.Emit(); r = s.Tick(0.1); } while (r.RouteProgressM < 1100);
        Assert.True(s.Cursor.OnRoute); Assert.Equal("bc", s.Cursor.EdgeId); // the same edges as the ghost: the route's
    }

    // ---------- route list ----------
    [Fact] public void RouteList_PicksSavedThenRegentsParkThenFirst()
    {
        string[] ids = ["hyde-park-loop", "regents-park-outer-circle", "regents-hyde-park"];
        Assert.Equal(2, RouteList.Pick(ids, "regents-hyde-park"));
        Assert.Equal(1, RouteList.Pick(ids, null));
        Assert.Equal(1, RouteList.Pick(ids, "gone-route")); // a saved route this world no longer has
        Assert.Equal(0, RouteList.Pick(["hyde-park-loop"], null));
    }

    [Fact] public void RouteList_LineShowsLengthAndClimb()
    {
        Assert.Equal("4.4 km · 26 m climb", RouteList.Stats(4446.67, 25.6));
        Assert.Equal("Regent's Park to Hyde Park · 13.0 km · 61 m climb", RouteList.Line("Regent's Park to Hyde Park", 12997.81, 61.2));
    }
}
