using System.Text.Json;
using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Physics;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;
using OpenBike.Core.Tests.World;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.Riders;

public class DraftModelTests : IDisposable {
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-draft-" + Guid.NewGuid().ToString("N"));
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  const double Bike = DraftModel.BikeLengthM;
  static RiderState R(int id, double progressM, double lateralM = 1.5, int dir = 1) => new(id, progressM, lateralM, 10, dir);

  [Fact] public void Saving_OneRider_MatchesCurve() {
    Assert.Equal(0.33, DraftModel.Saving(0, 0), 4);
    Assert.Equal(0.1214, DraftModel.Saving(10, 0), 4);
    Assert.Equal(0, DraftModel.Saving(20, 0));
    Assert.Equal(0, DraftModel.Saving(-0.5, 0)); // overlapping wheels: alongside, not ahead
    Assert.Equal(0.6065, DraftModel.Saving(3, 0.5) / DraftModel.Saving(3, 0), 4);
    Assert.Equal(DraftModel.Saving(3, 0.5), DraftModel.Saving(3, -0.5));
    // One rider through the group formula is the same curve: gap = progress difference - bike length, offset = lateral difference.
    Assert.Equal(DraftModel.Saving(5, 0.5), DraftModel.Saving([R(2, 100 + Bike + 5, 2.0)], R(1, 100), 0), 12);
  }

  [Fact] public void Saving_Group_CapsAt46() {
    var me = R(0, 0);
    double Line(int n) => DraftModel.Saving(Enumerable.Range(1, n).Select(i => R(i, i * (Bike + 1.5))).ToArray(), me, 0); // 1.5 m gaps
    var s1 = DraftModel.Saving(1.5, 0);
    Assert.Equal(s1, Line(1), 12);
    Assert.Equal(0.46 - (0.46 - s1) * 0.6, Line(2), 12);  // about 35 %
    Assert.Equal(0.46 - (0.46 - s1) * 0.36, Line(3), 12); // about 40 %
    Assert.InRange(Line(30), 0.44, 0.46);                 // only the 6 within 20 m count
    var stack = Enumerable.Range(1, 50).Select(i => R(i, Bike + 1.5)).ToArray();
    Assert.InRange(DraftModel.Saving(stack, me, 0), 0.4599, 0.46);
    var twoLanesOver = Enumerable.Range(1, 6).Select(i => R(i, i * (Bike + 1.5), 0.0)).ToArray();
    Assert.True(DraftModel.Saving(twoLanesOver, me, 0) < 0.01); // a line 1.5 m to the side is no shelter
  }

  [Fact] public void Saving_Group_ContinuousAtRangeEdge() {
    var me = R(0, 0); var wheel = R(1, Bike + 1.5);
    double With(double gapM) => DraftModel.Saving([wheel, R(2, Bike + gapM)], me, 0); // the wheel at 1.5 m and a second rider at gapM
    var alone = DraftModel.Saving([wheel], me, 0);
    Assert.Equal(alone, With(DraftModel.RangeM + 0.01), 12);                 // beyond 20 m: just the wheel
    Assert.InRange(With(DraftModel.RangeM - 0.01) - alone, 0, 1e-3);          // a rider entering at 20 m doesn't step the saving
    double prev = With(DraftModel.RangeM + 1);
    for (var g = DraftModel.RangeM + 1; g >= 0; g -= 0.01) { var s = With(g); Assert.True(Math.Abs(s - prev) < 2e-3, $"step at {g:F2} m"); prev = s; }
    Assert.Equal(0.46 - (0.46 - DraftModel.Saving(1.5, 0)) * 0.6, With(10), 12); // well inside the range it counts in full
  }

  [Fact] public void Saving_WrapsLoop() {
    const double loop = 1000;
    var me = R(0, 2995); // lap 3, 5 m before the line
    var expected = DraftModel.Saving(8 - Bike, 0);
    Assert.Equal(expected, DraftModel.Saving([R(1, 3003)], me, loop), 9); // just past the line
    Assert.Equal(expected, DraftModel.Saving([R(1, 3)], me, loop), 9);    // the same spot, counted a lap earlier
    Assert.Equal(0, DraftModel.Saving([R(1, 2990)], me, loop));           // behind never wraps round to ahead
    Assert.Equal(0, DraftModel.Saving([me, R(1, 3003, dir: -1)], me, loop));  // itself, and a rider going the other way
    Assert.Equal(0, DraftModel.Saving([R(1, 3003, dir: 0)], me with { Dir = 0 }, loop)); // off the route: no draft
  }

  [Fact] public void Physics_CdaFactor_RaisesSpeed() {
    static double SteadyKmh(double f) { var r = RiderPhysics.WithSpeed(75, new(), 0); for (int i = 0; i < 6000; i++) r.Step(250, 0, 0.05, f); return r.SpeedMps * 3.6; }
    Assert.InRange(SteadyKmh(0.7) - SteadyKmh(1), 4, 5);
    foreach (var bad in new[] { double.NaN, double.PositiveInfinity, -0.1 }) Assert.Equal(5, RiderPhysics.WithSpeed(75, new(), 5).Step(200, 0, 0.05, bad));
  }

  [Fact] public async Task DraftFeel_IsSmoothAndLimited() {
    var pc = new PhysicsConstants();
    Assert.Equal(0.50, DraftModel.FeltGradePct(0.3, 30 / 3.6, 83, pc), 2); // 75 kg rider + 8 kg bike behind a 30 % draft
    Assert.Equal(0.89, DraftModel.FeltGradePct(0.3, 40 / 3.6, 83, pc), 2);

    // The largest feel there is (a full group at 50 km/h): into the wheel for 10 s, out for 10 s, then a gap flickering at 2.5 Hz.
    const double dt = 0.05; var full = DraftModel.FeltGradePct(0.46, 50 / 3.6, 83, pc);
    var t = new FakeTimeProvider(); var b = new SimulatedBike(t); var c = new TrainerController(b, t) { DifficultyPct = 100 };
    double felt = 0, lastSent = 0, lastSentAt = 0; var trace = new List<double>();
    for (int i = 0; i < 600; i++) {
      var target = i < 200 ? full : i < 400 ? 0 : i / 4 % 2 == 0 ? full : 0;
      var next = DraftModel.SmoothFelt(felt, target, dt);
      Assert.True(Math.Abs(next - felt) <= 0.5 * dt + 1e-12, $"step {i}: {felt} -> {next}"); // at most 0.5 % grade per second
      trace.Add(felt = next);
      // Through the trainer's grade path on a flat road: each send moves at most 0.5 %/s since the last, plus the 0.1 % rounding.
      t.Advance(TimeSpan.FromMilliseconds(50)); c.DraftOffsetPct = felt; await c.UpdateSimAsync(0, default);
      if (b.LastGradePct is double sent && sent != lastSent) {
        Assert.True(Math.Abs(sent - lastSent) <= 0.5 * ((i + 1) * dt - lastSentAt) + 0.1 + 1e-9, $"send at step {i}: {lastSent} -> {sent}");
        lastSent = sent; lastSentAt = (i + 1) * dt;
      }
    }
    Assert.InRange(trace[199], full - 0.05, full); // settled in the wheel
    Assert.InRange(trace[399], 0, 0.05);           // and out of it
    Assert.True(trace.Skip(540).Max() - trace.Skip(540).Min() < 0.25, "flicker"); // a flickering gap settles to a steady, part-way feel

    double f = 0; for (int i = 0; i < 20; i++) f = DraftModel.SmoothFelt(f, 0.2, dt); // a small step, below the rate cap
    Assert.InRange(f, 0.01, 0.2 * (1 - Math.Exp(-1))); // time constant of at least 1 s
    Assert.Equal(0.3, DraftModel.SmoothFelt(0.3, double.NaN, dt));
  }

  [Fact] public async Task Trainer_SimSubtractsFeel_Clamped() {
    var t = new FakeTimeProvider(); var b = new SimulatedBike(t); var c = new TrainerController(b, t) { DifficultyPct = 50, DraftOffsetPct = 0.9 };
    await c.UpdateSimAsync(4, default); Assert.Equal(1.1, b.LastGradePct!.Value, 9); // 4 % at 50 % difficulty, less the feel
    t.Advance(TimeSpan.FromSeconds(1)); c.DraftOffsetPct = 30; await c.UpdateSimAsync(0, default);
    Assert.Equal(b.Limits.MinGradePct, b.LastGradePct);
  }

  /// <summary>A ride on the test square at a varying effort; every snapshot with the grade last sent to the bike.</summary>
  List<(RideSnapshot R, double? Sent, int? ErgW)> Ride(Func<double>? draft, double feelPct = 100, int ticks = 1200, WorkoutPlayer? workout = null,
      Func<int, int>? watts = null) {
    var t = new FakeTimeProvider(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
    var b = new SimulatedBike(t); b.SimulateLink(LinkState.Connected);
    var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
    using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), Path.Combine(_dir, Guid.NewGuid().ToString("N")), t, workout, draft: draft) { DraftFeelPct = feelPct };
    var list = new List<(RideSnapshot, double?, int?)>();
    for (int i = 0; i < ticks; i++) {
      b.Watts = watts?.Invoke(i) ?? (i < 30 ? 0 : 220 + i * 7 % 160);
      t.Advance(TimeSpan.FromMilliseconds(50)); b.Emit();
      list.Add((s.Tick(0.05), b.LastGradePct, b.LastTargetPowerW));
    }
    return list;
  }

  // No provider is pinned to the M1-M5 session by RideSessionNetworkTests.LegacyLoop_SessionUnchanged. A provider at zero saving
  // must match no provider bit for bit: drag area x 1 and a zero feel change nothing.
  [Fact] public void NoDraft_ByteIdentical() => Assert.Equal(Ride(null), Ride(() => 0));

  [Fact] public void Session_DraftSpeedsUp_FeelOnlyLightensSim() {
    var solo = Ride(null); var noFeel = Ride(() => 0.3, feelPct: 0); var feel = Ride(() => 0.3);
    Assert.True(noFeel[^1].R.DistanceM > solo[^1].R.DistanceM + 30); // the draft reaches the physics
    Assert.Equal(noFeel.Select(x => x.R), feel.Select(x => x.R));     // the feel never changes the ride itself
    var lighter = noFeel.Zip(feel, (a, z) => a.Sent!.Value - z.Sent!.Value).Skip(800).Average();
    var expected = DraftModel.FeltGradePct(0.3, feel.Skip(800).Average(x => x.R.SpeedKmh) / 3.6, 83, new());
    Assert.InRange(lighter, expected - 0.15, expected + 0.15); // the trainer is lighter by the felt grade
  }

  [Fact] public void Erg_NeverFeelsDraft() {
    WorkoutPlayer Erg() => new(new Workout("w", "", [new(0, 600, SegmentKind.Erg, 0.5, 0.5, TargetUnit.FtpFraction, null, [])]), 200);
    var ride = Ride(() => 0.3, ticks: 400, workout: Erg());
    Assert.All(ride.Where(x => x.ErgW == null), x => Assert.Equal(0, x.Sent ?? 0)); // the neutral grade before ERG takes over
    Assert.All(ride.Where(x => x.ErgW != null), x => Assert.Equal(100, x.ErgW));    // then the target, whatever the draft
  }

  [Fact] public void Erg_Bailout_IsNeutral_AfterSimDraft() {
    // A free (SIM) block builds the draft feel up. The rider stops at 36 s on the workout clock (it pauses at 39 s, which re-arms the
    // bailout) and restarts 5 s later; a second on, the ERG block starts on its neutral bailout grade: exactly 0, none of the feel left.
    WorkoutPlayer W() => new(new Workout("w", "", [new(0, 40, SegmentKind.Free, 0, 0, TargetUnit.FtpFraction, null, []),
      new(40, 600, SegmentKind.Erg, 0.5, 0.5, TargetUnit.FtpFraction, null, [])]), 200);
    var ride = Ride(() => 0.3, ticks: 1100, workout: W(), watts: i => i < 30 || i is >= 750 and < 850 ? 0 : 250);
    Assert.True(ride[740].Sent <= -0.2, $"the feel built up in SIM: {ride[740].Sent}");
    double? prev = null; var bailoutSends = 0;
    foreach (var (r, sent, erg) in ride) {
      if (sent != prev && r.Workout is { Kind: SegmentKind.Erg, Complete: false } && erg == null) { Assert.Equal(0, sent); bailoutSends++; }
      prev = sent;
    }
    Assert.True(bailoutSends > 0, "the bailout grade was sent");
  }

  [Fact] public void Session_ClampsProviderSaving() {
    Assert.Equal(Ride(() => DraftModel.GroupCap), Ride(() => 0.9));
    Assert.Equal(Ride(() => 0), Ride(() => -0.5));
    Assert.Equal(Ride(() => 0), Ride(() => double.NaN));
  }

  [Fact] public void Settings_OldFilesLoad() {
    var p = Path.Combine(_dir, "settings.json"); Directory.CreateDirectory(_dir);
    File.WriteAllText(p, JsonSerializer.Serialize(new { Profile = new Profile(), UseSimulatedBike = false })); // written before M6
    var s = SettingsStore.Load(p, out var reset);
    Assert.False(reset); Assert.Equal(100, s.DraftFeelPct); Assert.Equal("Off", s.BotMode);
    SettingsStore.Save(p, s with { DraftFeelPct = 40, BotMode = "Company" });
    var r = SettingsStore.Load(p); Assert.Equal(40, r.DraftFeelPct); Assert.Equal("Company", r.BotMode);
  }
}
