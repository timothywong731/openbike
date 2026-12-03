using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Physics;
using OpenBike.Core.Session;
using OpenBike.Core.Tests.World;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.Session;

public class RideSessionWorkoutTests : IDisposable {
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-sessw-" + Guid.NewGuid().ToString("N"));
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  static WorkoutSegment Seg(SegmentKind k, double start, double dur, double f = 0.5) => new(start, dur, k, f, f, TargetUnit.FtpFraction, null, []);
  (FakeTimeProvider t, SimulatedBike b, RideSession s) Make(params WorkoutSegment[] segs) {
    var t = new FakeTimeProvider(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
    var b = new SimulatedBike(t); b.SimulateLink(LinkState.Connected);
    var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
    var p = new WorkoutPlayer(new Workout("w", "", segs), 200);
    return (t, b, new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, t, p));
  }
  static RideSnapshot Run(FakeTimeProvider t, SimulatedBike b, RideSession s, double seconds, int watts = 150) {
    b.Watts = watts; RideSnapshot r = null!;
    for (int i = 0; i < (int)(seconds * 20); i++) { t.Advance(TimeSpan.FromMilliseconds(50)); b.Emit(); r = s.Tick(0.05); }
    return r;
  }

  [Fact] public void Session_Workout_SendsErg_NotSim() {
    var (t, b, s) = Make(Seg(SegmentKind.Erg, 0, 600));
    var r = Run(t, b, s, 8);
    Assert.Equal(100, b.LastTargetPowerW); Assert.Equal(100, r.ErgTargetW); Assert.NotNull(r.Workout);
    var g = b.GradeCommands; Run(t, b, s, 3); Assert.Equal(g, b.GradeCommands);
  }
  [Fact] public void Session_FreeBlock_UsesSim() {
    var (t, b, s) = Make(Seg(SegmentKind.Free, 0, 600));
    var r = Run(t, b, s, 3);
    Assert.Null(b.LastTargetPowerW); Assert.Null(r.ErgTargetW); Assert.True(b.GradeCommands >= 1);
  }
  [Fact] public void WorkoutComplete_SwitchesBackToSim() {
    var (t, b, s) = Make(Seg(SegmentKind.Erg, 0, 8));
    Run(t, b, s, 7); Assert.NotNull(b.LastTargetPowerW);
    var g = b.GradeCommands; var r = Run(t, b, s, 5);
    Assert.True(r.Workout!.Complete); Assert.True(b.GradeCommands > g); Assert.Null(r.ErgTargetW);
  }
  [Fact] public void Session_NoWorkout_BehavesAsM1() {
    var t = new FakeTimeProvider(); var b = new SimulatedBike(t); b.SimulateLink(LinkState.Connected);
    var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
    using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, t);
    t.Advance(TimeSpan.FromMilliseconds(50)); var r = s.Tick(0.05);
    Assert.Null(s.Workout); Assert.Null(r.Workout); Assert.Null(r.ErgTargetW); Assert.Equal(0, b.PowerCommands); Assert.Equal(1, b.GradeCommands);
  }
  [Fact] public void Bailout_PausedSendsNeutralSim_ErgReturnsAfterFiveSecondsOfPedalling() {
    var (t, b, s) = Make(Seg(SegmentKind.Erg, 0, 600));
    var r = Run(t, b, s, 4); // pedalling < 5 s since the start
    Assert.Null(b.LastTargetPowerW); Assert.Equal(0.0, b.LastGradePct); Assert.Null(r.ErgTargetW);
    r = Run(t, b, s, 2); Assert.Equal(100, b.LastTargetPowerW); Assert.Equal(100, r.ErgTargetW);
    Run(t, b, s, 5, watts: 0); // stop: auto-pause after 3 s
    var n = b.PowerCommands; r = Run(t, b, s, 1, watts: 0);
    Assert.True(r.Workout!.Paused); Assert.Null(r.ErgTargetW); Assert.Equal(0.0, b.LastGradePct);
    r = Run(t, b, s, 4); Assert.Null(r.ErgTargetW); Assert.Equal(n, b.PowerCommands);
    r = Run(t, b, s, 2); Assert.Equal(100, r.ErgTargetW); Assert.Equal(n + 1, b.PowerCommands);
  }
  [Fact] public void ErgDisabled_UsesRoadGradeSim() {
    var (t, b, s) = Make(Seg(SegmentKind.Erg, 0, 600));
    s.ErgEnabled = false;
    var r = Run(t, b, s, 8);
    Assert.Equal(0, b.PowerCommands); Assert.True(b.GradeCommands >= 1); Assert.Null(r.ErgTargetW); Assert.False(r.ErgEnabled);
  }
  [Fact] public void EndWorkout_SwitchesToSim() {
    var (t, b, s) = Make(Seg(SegmentKind.Erg, 0, 600));
    Run(t, b, s, 8); Assert.Equal(100, b.LastTargetPowerW);
    s.EndWorkout(); var g = b.GradeCommands; var r = Run(t, b, s, 2);
    Assert.True(r.Workout!.Complete); Assert.True(b.GradeCommands > g); Assert.Null(r.ErgTargetW);
  }

  [Fact] public void Finish_MidErg_ReturnsTrainerToNeutralGrade() {
    var (t, b, s) = Make(Seg(SegmentKind.Erg, 0, 600));
    Run(t, b, s, 8); Assert.Equal(100, b.LastTargetPowerW);
    var g = b.GradeCommands; s.Finish();
    Assert.Equal(0.0, b.LastGradePct); Assert.True(b.GradeCommands > g);
  }
  [Fact] public void BikeDisconnected_FreezesWorkoutClock_ReconnectResendsErgAtOnce() {
    var (t, b, s) = Make(Seg(SegmentKind.Erg, 0, 600));
    var r = Run(t, b, s, 8); var el = r.Workout!.ElapsedS; Assert.Equal(100, b.LastTargetPowerW);
    b.SimulateLink(LinkState.Disconnected);
    r = Run(t, b, s, 10);
    Assert.Equal(el, r.Workout!.ElapsedS); Assert.False(r.Workout.Complete); Assert.False(r.Workout.Paused);
    b.SimulateLink(LinkState.Connected); var n = b.PowerCommands;
    r = Run(t, b, s, 0.1, watts: 150);
    Assert.False(r.Workout!.Paused); Assert.Equal(100, r.ErgTargetW); Assert.True(b.PowerCommands > n);
  }
}
