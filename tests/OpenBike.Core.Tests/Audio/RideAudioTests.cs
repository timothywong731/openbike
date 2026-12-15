using OpenBike.Core.Audio;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Session;
using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Audio;

public class RideAudioTests {
  // ---------- bike and wind loops ----------
  [Fact] public void BikeLoops_FollowSpeedCadence() {
    Assert.Equal(new BikeLoopLevels(0, 0.9, 0, 0), BikeLoops.For(0, 0, false));        // stopped: no wind, no chain, no freewheel
    Assert.Equal(0, BikeLoops.For(7.9, 80, false).Wind);
    Assert.Equal(0, BikeLoops.For(8, 80, false).Wind);                                   // silent up to 8 km/h
    Assert.Equal(0.5, BikeLoops.For(29, 80, false).Wind, 6);
    Assert.Equal(1.0, BikeLoops.For(29, 80, false).WindPitch, 6);
    Assert.Equal(new BikeLoopLevels(1, 1.1, 1, 0), BikeLoops.For(50, 90, false));      // loudest at 50 km/h
    Assert.Equal(new BikeLoopLevels(1, 1.1, 1, 0), BikeLoops.For(72, 90, false));      // and no louder beyond
    Assert.Equal(1, BikeLoops.For(3, 40, false).Chain);                                  // chain whenever the pedals turn
    Assert.Equal(1, BikeLoops.For(20, 0, false).Freewheel);                              // coasting above 6 km/h
    Assert.Equal(0, BikeLoops.For(6, 0, false).Freewheel);
    Assert.Equal(new BikeLoopLevels(0, 0.9, 0, 0), BikeLoops.For(35, 90, true));       // ride menu open: all silent
    Assert.Equal(new BikeLoopLevels(0, 0.9, 0, 0), BikeLoops.For(35, 0, true));
    Assert.Equal(new BikeLoopLevels(0, 0.9, 0, 0), BikeLoops.For(double.NaN, 90, false));
  }

  [Fact] public void Wind_DropsInTheDraft() {
    Assert.Equal(0, BikeLoops.DraftWindDb(0));
    Assert.Equal(-4, BikeLoops.DraftWindDb(0.2), 9);
    Assert.Equal(-8, BikeLoops.DraftWindDb(0.4), 9);       // -8 dB at a 40 % saving
    Assert.Equal(-8, BikeLoops.DraftWindDb(0.46), 9);      // and no further (the group cap)
    Assert.Equal(0, BikeLoops.DraftWindDb(-0.1));
    Assert.Equal(0, BikeLoops.DraftWindDb(double.NaN));
  }

  [Fact] public void WeatherLoops_FollowTheRig() {
    Assert.Equal(new WeatherLoopLevels(0, 0, 0, 0), WeatherLoops.For(0, 0, 1, 30));            // Clear: no beds, no wind lift
    Assert.Equal(new WeatherLoopLevels(0, 0, 0, 0), WeatherLoops.For(0, 0, 0.5, 30));          // Fog's still air
    var rain = WeatherLoops.For(1, 0, 1.8, 0);
    Assert.Equal(0.7, rain.Rain, 9);                                                           // standing in the rain
    Assert.Equal(1.0, WeatherLoops.For(1, 0, 1.8, 50).Rain, 9);                                // full at 50 km/h
    Assert.Equal(0.15, rain.Gusts, 9);                                                         // a little wind with the rain
    var windy = WeatherLoops.For(0, 0, 3.5, 0);
    Assert.Equal(1, windy.Gusts); Assert.Equal(4, windy.WindBoostDb);                          // Windy: gusts full, speed wind +4 dB
    Assert.Equal(1, WeatherLoops.For(0, 1, 1, 20).Snow);
    Assert.Equal(new WeatherLoopLevels(0, 0, 0, 0), WeatherLoops.For(double.NaN, double.NaN, double.NaN, double.NaN));
  }

  // ---------- ambient one-shots ----------
  static List<(double T, string Id)> Ride(OneShotScheduler s, double seconds, Func<string, bool>? eligible = null) {
    var plays = new List<(double, string)>();
    for (double t = 0; t <= seconds; t += 0.5) if (s.Next(t, eligible) is { } r) plays.Add((t, r.Id)); // AmbientField asks at 2 Hz
    return plays;
  }

  [Fact] public void OneShotCooldowns() {
    var plays = Ride(new OneShotScheduler(OneShotScheduler.Ambient, new Random(42)), 90 * 60); // a 90-minute workout
    Assert.Equal(plays, Ride(new OneShotScheduler(OneShotScheduler.Ambient, new Random(42)), 90 * 60)); // deterministic for a seed
    Assert.Equal(["bus_brakes", "car_horn", "church_bells_far", "clock_chime_far", "dog_bark", "ducks", "pigeons"], plays.Select(p => p.Id).Distinct().Order());
    Assert.DoesNotContain(plays, p => p.Id is "car_pass" or "bus_pass" or "cab_pass");  // event-only: never on their own
    Assert.True(plays[0].T >= 45);
    foreach (var g in plays.GroupBy(p => p.Id)) {
      var gaps = g.Zip(g.Skip(1), (a, b) => b.T - a.T).ToList();
      Assert.True(gaps.Count >= (g.Key == "clock_chime_far" ? 4 : 5), g.Key);          // the far clock: every 7-14 min
      Assert.All(gaps, x => Assert.True(x >= (g.Key == "car_horn" ? 180 : 45), $"{g.Key} gap {x}"));
      Assert.True(gaps.Distinct().Count() > gaps.Count / 2, $"{g.Key}: jitter, not a fixed period");
    }
    Assert.All(plays.Zip(plays.Skip(1), (a, b) => b.T - a.T), x => Assert.True(x >= OneShotScheduler.SpacingS)); // never piled up
    Assert.Equal(-8, OneShotScheduler.Ambient.Single(r => r.Id == "car_horn").VolumeDb);
    Assert.All(OneShotScheduler.Ambient, r => Assert.True(r.MinGapS >= 45 && r.JitterS > 0, r.Id));
  }

  [Fact] public void OneShotCooldowns_EligibleAndEvents() {
    var s = new OneShotScheduler([new("ducks", 45, 10, 0)], new Random(1));
    Assert.Empty(Ride(s, 300, _ => false));                                              // no lake near: held back
    Assert.NotNull(s.Next(301));                                                          // first time near one: plays
    Assert.Null(s.Next(302));
    var e = new OneShotScheduler(OneShotScheduler.Ambient, new Random(3), nowS: 10);
    Assert.Equal("car_pass", e.TryFire("car_pass", 10)?.Id);                              // a car passes: plays at once
    Assert.Null(e.TryFire("car_pass", 54));                                               // the next car inside 45 s: silent
    Assert.NotNull(e.TryFire("car_pass", 10 + 45 + 30));                                  // after gap + max jitter
    Assert.Null(e.TryFire("no_such_id", 1000));
  }

  // ---------- gameplay stings ----------
  static RideSnapshot Snap(WorkoutState? w = null, RaceState? r = null, LapEvent? lap = null) =>
    new(0, 0, null, 0, 0, 0, TimeSpan.Zero, 0, 0, "", 1, 0, default, LinkState.Connected, LinkState.Connected, Workout: w, Race: r, LapCompleted: lap);

  [Theory]
  [InlineData(null, 1, "lap")]          // the first lap ever: rank 1, but there was no PB to beat
  [InlineData(-3.2, 1, "pb_fanfare")]
  [InlineData(1.5, 2, "medal")]
  [InlineData(2.5, 3, "medal")]
  [InlineData(9.0, 4, "lap")]
  public void StingFor_LapEvent(double? deltaVsPb, int rank, string id) {
    Assert.Equal(id, RideStings.ForLap(new LapEvent(2, 400, deltaVsPb, rank)));
    Assert.Equal([id, "crowd_cheer"], new RideStings(null).Tick(Snap(lap: new LapEvent(2, 400, deltaVsPb, rank)))); // crossing the gantry
  }

  [Fact] public void Stings_WorkoutCountdown() {
    static WorkoutSegment Seg(double start, double dur, SegmentKind k = SegmentKind.Erg) => new(start, dur, k, 0.7, 0.7, TargetUnit.FtpFraction, null, []);
    // 10 s interval, 10 s free ride, a 2 s block, 10 s interval
    var wk = new Workout("t", "", [Seg(0, 10), Seg(10, 10, SegmentKind.Free), Seg(20, 2), Seg(22, 10)]);
    var p = new WorkoutPlayer(wk, 200); var st = new RideStings(wk);
    var heard = new List<(double T, string Id)>();
    for (var i = 0; i < 400; i++) { var w = p.Tick(0.1, 90, 140); foreach (var id in st.Tick(Snap(w))) heard.Add((w.ElapsedS, id)); }
    Assert.Equal(["countdown_beep", "countdown_beep", "countdown_beep", "interval_tone", "countdown_beep", "countdown_beep", "countdown_beep", "workout_complete"],
      heard.Select(h => h.Id));
    Assert.Equal([7, 8, 9, 10, 29, 30, 31], heard.Take(7).Select(h => Math.Round(h.T)));  // the last 3 s of a block, then the change
    var ramp = new RideStings(RampTest.Create());
    WorkoutState Ws(bool done) => new(1, SegmentKind.Erg, 200, 30, 600, 1200, null, null, null, false, done, 100, null, done ? new RampResult(300, 225) : null, []);
    Assert.Empty(ramp.Tick(Snap(Ws(false))));
    Assert.Equal(["ramp_result"], ramp.Tick(Snap(Ws(true))));
    Assert.Empty(ramp.Tick(Snap(Ws(true))));                                              // once
  }

  [Fact] public void StingIds_AreExactlyWhatTheTicksPlay() { // the game preloads Ids at the ride start: none may load mid-ride
    var heard = new HashSet<string>();
    foreach (var (d, rank) in new (double?, int)[] { (null, 1), (-3, 1), (2, 2), (9, 4) }) heard.UnionWith(new RideStings(null).Tick(Snap(lap: new LapEvent(2, 400, d, rank))));
    RaceState Rs(RacePhase ph, RaceResult? res = null) => new(ph, 1, 1, 0, null, null, res);
    foreach (var res in new[] { new RaceResult(770, 790, true, 1, []), new RaceResult(800, 790, false, 3, []) }) {
      var st = new RideStings(null); st.Tick(Snap(r: Rs(RacePhase.Waiting)));
      heard.UnionWith(st.Tick(Snap(r: Rs(RacePhase.Racing)))); heard.UnionWith(st.Tick(Snap(r: Rs(RacePhase.Finished, res))));
    }
    var wk = new Workout("t", "", [new(0, 10, SegmentKind.Erg, 0.7, 0.7, TargetUnit.FtpFraction, null, []), new(10, 10, SegmentKind.Erg, 0.7, 0.7, TargetUnit.FtpFraction, null, [])]);
    var p = new WorkoutPlayer(wk, 200); var ws = new RideStings(wk);
    for (var i = 0; i < 300; i++) heard.UnionWith(ws.Tick(Snap(p.Tick(0.1, 90, 140))));
    var ramp = new RideStings(RampTest.Create());
    heard.UnionWith(ramp.Tick(Snap(new WorkoutState(1, SegmentKind.Erg, 200, 30, 600, 1200, null, null, null, false, true, 100, null, new RampResult(300, 225), []))));
    Assert.Equal(RideStings.Ids.Order(), heard.Order());
  }

  [Fact] public void Stings_RaceGoLapsFinish() {
    var st = new RideStings(null);
    RaceState Rs(RacePhase ph, RaceResult? res = null) => new(ph, 2, 1, 0, null, null, res);
    Assert.Empty(st.Tick(Snap(r: Rs(RacePhase.Waiting))));
    Assert.Equal(["go"], st.Tick(Snap(r: Rs(RacePhase.Racing))));                        // no countdown exists: go on the first pedal stroke
    Assert.Empty(st.Tick(Snap(r: Rs(RacePhase.Racing))));
    Assert.Equal(["pb_fanfare", "crowd_cheer"], st.Tick(Snap(r: Rs(RacePhase.Racing), lap: new LapEvent(1, 380, -4, 1))));
    var win = new RaceResult(770, 790, true, 1, []);
    Assert.Equal(["finish_win", "crowd_cheer"], st.Tick(Snap(r: Rs(RacePhase.Finished, win), lap: new LapEvent(2, 390, 10, 2)))); // the finish wins over the lap
    Assert.Empty(st.Tick(Snap(r: Rs(RacePhase.Finished, win))));
    var lose = new RideStings(null); lose.Tick(Snap(r: Rs(RacePhase.Racing)));
    Assert.Equal(["finish_lose", "crowd_cheer"], lose.Tick(Snap(r: Rs(RacePhase.Finished, new RaceResult(800, 790, false, 3, [])))));
    var solo = new RideStings(null); solo.Tick(Snap(r: Rs(RacePhase.Racing)));            // a time trial with nothing to beat yet
    Assert.Equal(["finish_win", "crowd_cheer"], solo.Tick(Snap(r: Rs(RacePhase.Finished, new RaceResult(800, null, true, 1, [])))));
  }
}
