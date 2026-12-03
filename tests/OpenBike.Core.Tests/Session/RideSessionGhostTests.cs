using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Physics;
using OpenBike.Core.Rides;
using OpenBike.Core.Session;
using OpenBike.Core.Tests.World;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.Session;

public class RideSessionGhostTests : IDisposable {
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-sessg-" + Guid.NewGuid().ToString("N"));
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  readonly FakeTimeProvider _t = new(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
  readonly RouteTrack _track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
  SimulatedBike Bike() { var b = new SimulatedBike(_t); b.SimulateLink(LinkState.Connected); return b; }
  GhostIndex EmptyIndex() => GhostIndex.Build(_dir, _track.RouteId, 1, _track.LengthM);
  static readonly GhostCurve Ghost = new([0, 50], [0, 400]); // 8 m/s over one 400 m lap

  RideSnapshot Run(SimulatedBike b, RideSession s, double seconds, int watts = 200) {
    b.Watts = watts; RideSnapshot r = null!;
    for (int i = 0; i < (int)(seconds * 20); i++) { _t.Advance(TimeSpan.FromMilliseconds(50)); b.Emit(); r = s.Tick(0.05); }
    return r;
  }

  [Fact] public void Session_Race_SnapshotCarriesRaceAndOneGhost() {
    var b = Bike(); var race = new GhostRace(1, _track.LengthM, Ghost, EmptyIndex(), "RIVAL");
    using var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    var r = Run(b, s, 0.5, watts: 0);
    Assert.Equal(RacePhase.Waiting, r.Race!.Phase); Assert.Empty(r.Ghosts!);
    r = Run(b, s, 3);
    Assert.Equal(RacePhase.Racing, r.Race!.Phase);
    var gv = Assert.Single(r.Ghosts!); Assert.Equal("RIVAL", gv.Label); Assert.Equal(r.Race.GhostDistanceM, gv.DistanceM); Assert.Equal(r.Race.GapS, gv.GapS);
    Assert.Equal(r.Race.ElapsedS, r.LapElapsedS, 6); Assert.Null(r.LapCompleted);
  }

  [Fact] public void Session_Race_LapCompletedOnFinishingFrameOnly() {
    var b = Bike(); var race = new GhostRace(1, _track.LengthM, Ghost, EmptyIndex());
    using var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    LapEvent? ev = null; RideSnapshot r = null!; int hits = 0;
    for (int i = 0; i < 20 * 300 && r?.Race?.Phase != RacePhase.Finished; i++) { r = Run(b, s, 0.05); if (r.LapCompleted != null) { ev = r.LapCompleted; hits++; } }
    Assert.Equal(1, hits); Assert.Equal(r.Race!.Result!.TimeS, ev!.TimeS, 6); Assert.Equal(1, ev.Lap); Assert.Empty(r.Ghosts!);
  }

  [Fact] public void Session_FreeRide_LapGhostsFlowIntoSnapshot() {
    var b = Bike(); var lg = new LapGhosts(GhostReplay.PersonalBest, _track.LengthM, EmptyIndex());
    using var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, lapGhosts: lg);
    var r = Run(b, s, 0.5, watts: 0); Assert.Equal(0, r.LapElapsedS); Assert.Null(r.Race);
    int events = 0;
    for (int i = 0; i < 20 * 400 && events == 0; i++) { r = Run(b, s, 0.05); if (r.LapCompleted != null) events++; }
    Assert.Equal(1, r.LapCompleted!.Lap); Assert.Null(r.LapCompleted.DeltaVsPbS);
    r = Run(b, s, 5); Assert.Single(r.Ghosts!); Assert.Null(r.LapCompleted); Assert.InRange(r.LapElapsedS, 4.9, 5.2);
  }

  [Fact] public void Session_Workout_NoGhosts() {
    var b = Bike();
    var seg = new WorkoutSegment(0, 600, SegmentKind.Free, 0.5, 0.5, TargetUnit.FtpFraction, null, []);
    var p = new WorkoutPlayer(new Workout("w", "", [seg]), 200);
    var race = new GhostRace(1, _track.LengthM, Ghost, EmptyIndex());
    using var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, p, race, new LapGhosts(GhostReplay.Both, _track.LengthM, EmptyIndex()));
    var r = Run(b, s, 3);
    Assert.Null(r.Ghosts); Assert.Null(r.LapCompleted); Assert.Null(r.Race); Assert.NotNull(r.Workout);
  }

  // Standing 1.95 s: the first pedal stroke is just before a whole second, the worst case for a grid anchored at the session start.
  // 1.5 s: the pedal-start sample falls in the same whole second as the last standing one. 0: moving from the first tick.
  [Theory, InlineData(1.95), InlineData(1.5), InlineData(0.0)]
  public void RaceResult_MatchesIndexAfterSave(double standS) {
    var b = Bike(); var race = new GhostRace(1, _track.LengthM, Ghost, EmptyIndex());
    var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    Run(b, s, standS, watts: 0); // stand at the start line until the first pedal stroke
    RideSnapshot r = null!;
    for (int i = 0; i < 20 * 300 && r?.Race?.Phase != RacePhase.Finished; i++) r = Run(b, s, 0.05);
    Run(b, s, 3); // keep riding so a recorded sample lies past the line
    var fit = s.Finish().FitPath; s.Dispose();
    var best = GhostIndex.Build(_dir, _track.RouteId, 1, _track.LengthM).Best(1);
    Assert.NotNull(best); Assert.Equal(r.Race!.Result!.TimeS, best!.TimeS, 0.2);
    using var fs = File.OpenRead(fit);
    var ts = FitRecordReader.ReadDistance(fs).Select(x => x.TimestampS).ToList();
    Assert.All(ts.Zip(ts.Skip(1)), p => Assert.True(p.Second > p.First, $"FIT timestamps must strictly increase: {p.First} then {p.Second}"));
  }

  // A frame longer than the game's 0.1 s cap: the wall clock moves 0.5 s, the session gets dt 0.1 (as RideScene passes it).
  RideSnapshot Hitch(SimulatedBike b, RideSession s) { _t.Advance(TimeSpan.FromMilliseconds(500)); b.Emit(); return s.Tick(0.1); }

  [Fact] public void LongFrame_RaceClockFollowsWallTime() {
    var b = Bike(); var race = new GhostRace(1, _track.LengthM, Ghost, EmptyIndex());
    using var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    var before = Run(b, s, 2).Race!.ElapsedS;
    var after = Hitch(b, s).Race!.ElapsedS;
    Assert.Equal(0.5, after - before, 6);
  }

  [Fact] public void LongFrame_LapClockFollowsWallTime() {
    var b = Bike(); var lg = new LapGhosts(GhostReplay.PersonalBest, _track.LengthM, EmptyIndex());
    using var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, lapGhosts: lg);
    var before = Run(b, s, 2).LapElapsedS;
    Assert.Equal(0.5, Hitch(b, s).LapElapsedS - before, 6);
  }

  [Fact] public void RaceResult_MatchesIndexAfterSave_WithHitches() {
    var b = Bike(); var race = new GhostRace(1, _track.LengthM, Ghost, EmptyIndex());
    var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    Run(b, s, 1, watts: 0);
    RideSnapshot r = null!;
    for (int i = 0; i < 20 * 300 && r?.Race?.Phase != RacePhase.Finished; i++) r = i % 10 == 9 ? Hitch(b, s) : Run(b, s, 0.05); // a hitch every 0.95 s
    Run(b, s, 3);
    s.Finish(); s.Dispose();
    var best = GhostIndex.Build(_dir, _track.RouteId, 1, _track.LengthM).Best(1);
    Assert.NotNull(best); Assert.Equal(r.Race!.Result!.TimeS, best!.TimeS, 0.2);
  }

  [Fact] public void Session_Race_LapEventsMatchResultLaps() {
    var b = Bike(); var race = new GhostRace(3, _track.LengthM, null, EmptyIndex());
    using var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, race: race);
    var evs = new List<LapEvent>(); RideSnapshot r = null!;
    for (int i = 0; i < 20 * 600 && r?.Race?.Phase != RacePhase.Finished; i++) {
      r = Run(b, s, 0.05, watts: 150 + i % 200); if (r.LapCompleted != null) evs.Add(r.LapCompleted);
    }
    var laps = r.Race!.Result!.Laps; Assert.Equal(3, evs.Count);
    for (int i = 0; i < 3; i++) { Assert.Equal(laps[i].TimeS, evs[i].TimeS); Assert.Equal(laps[i].Rank, evs[i].Rank); Assert.Equal(i + 1, evs[i].Lap); }
  }

  [Fact] public void SimulatedRide_IsAGhostOnlyForSimulatedRides() {
    var b = Bike(); var race = new GhostRace(1, _track.LengthM, null, EmptyIndex());
    var s = new RideSession(b, null, _track, new Profile(), new PhysicsConstants(), _dir, _t, race: race, simulated: true);
    RideSnapshot r = null!;
    for (int i = 0; i < 20 * 300 && r?.Race?.Phase != RacePhase.Finished; i++) r = Run(b, s, 0.05);
    Run(b, s, 3); s.Finish(); s.Dispose();
    Assert.Null(GhostIndex.Build(_dir, _track.RouteId, 1, _track.LengthM).Best(1));
    Assert.NotNull(GhostIndex.Build(_dir, _track.RouteId, 1, _track.LengthM, simulated: true).Best(1));
  }
}
