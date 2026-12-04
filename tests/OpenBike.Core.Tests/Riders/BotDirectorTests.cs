using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Physics;
using OpenBike.Core.Riders;
using OpenBike.Core.Rides;
using OpenBike.Core.Session;
using OpenBike.Core.Tests.World;
using OpenBike.Core.World;
using Xunit.Abstractions;

namespace OpenBike.Core.Tests.Riders;

public class BotDirectorTests(ITestOutputHelper output) : IDisposable {
  const double Dt = 0.05, Bike = DraftModel.BikeLengthM;
  readonly string _dir = Path.Combine(Path.GetTempPath(), "ob-bots-" + Guid.NewGuid().ToString("N"));
  public void Dispose() { try { Directory.Delete(_dir, true); } catch { } }

  // ---- Tracks: single-loop worlds round a closed path, a point every 5 m ----

  static RouteTrack Loop(double lengthM, Func<double, (double E, double N)> at, Func<double, double> height) {
    var pts = new StringBuilder();
    for (double s = 0; s < lengthM - 1e-9; s += 5) {
      var (e, n) = at(s);
      pts.Append(CultureInfo.InvariantCulture, $"[{e:R},{n:R},{height(s):R},51.5,-0.15],");
    }
    pts.Length--;
    var json = "{\"area\":\"t\",\"crs\":\"EPSG:27700\",\"origin\":{\"e\":0,\"n\":0},\"roads\":[{\"id\":\"t\",\"name\":\"Test Rd\",\"rideable\":true," +
      "\"closed\":true,\"width_m\":7.0,\"points\":[" + pts + "]}],\"routes\":[{\"id\":\"r\",\"name\":\"Test loop\",\"segments\":[{\"road\":\"t\",\"dir\":1}]," +
      "\"start_offset_m\":0.0}],\"terrain\":{\"file\":\"terrain.r32\",\"e0\":0,\"n0\":0,\"cell_m\":100,\"cols\":3,\"rows\":3},\"landcover\":{\"file\":" +
      "\"landcover.u8\",\"classes\":{\"0\":\"urban\"}},\"water\":[],\"buildings\":[],\"trees\":[],\"railings\":[],\"attribution\":[\"x\"]}";
    return RouteTrack.Build(WorldData.Parse(json), "r");
  }
  // Round a w x h rectangle, anticlockwise from the origin.
  static Func<double, (double, double)> Rect(double w, double h) =>
    s => s < w ? (s, 0) : s < w + h ? (w, s - w) : s < 2 * w + h ? (w - (s - w - h), h) : (0, h - (s - 2 * w - h));
  static Func<double, double> Rolling(double rise, double everyM) => s => rise * (1 - Math.Cos(2 * Math.PI * s / everyM)) / 2;

  // A flat circle, 4 km round.
  static readonly Lazy<RouteTrack> Flat = new(() => Loop(4000, s => {
    double a = s / 4000 * 2 * Math.PI, r = 4000 / (2 * Math.PI); return (r * Math.Sin(a), r * Math.Cos(a));
  }, _ => 0));
  // 10 km round a 3.5 x 1.5 km block over rolling hills (25 m up and down every 2.5 km, up to 3 %).
  static readonly Lazy<RouteTrack> Block = new(() => Loop(10000, Rect(3500, 1500), Rolling(25, 2500)));
  // 10 km round a 4.5 km x 500 m strip: the far side is in sight across it, so the road folds back within the draw distance.
  static readonly Lazy<RouteTrack> Strip = new(() => Loop(10000, Rect(4500, 500), Rolling(10, 2000)));
  // 5 km round a 1.5 x 1 km block with one hill: 30 m up over 1 km (3 %) and down again.
  static readonly Lazy<RouteTrack> Hill = new(() => Loop(5000, Rect(1500, 1000), s => s is > 1500 and < 3500 ? 30 * Math.Sin(Math.PI * (s - 1500) / 2000) : 0));

  // ---- The human, as RideSession rides them: own power, the pack's draft in the drag area, nothing else ----

  sealed class Human(double kg, PhysicsConstants pc) {
    readonly RiderPhysics _p = RiderPhysics.WithSpeed(kg, pc, 0);
    public double ProgressM; public int Dir = 1;
    public double SpeedMps => _p.SpeedMps;
    public RiderState State => new(0, ProgressM, 0, _p.SpeedMps, Dir);
    public void Ride(double watts, double gradePct, double saving) { _p.Step(watts, gradePct, Dt, 1 - saving); ProgressM += _p.SpeedMps * Dt; }
  }

  // One tick in RideSession's order: the human rides with the draft the pack gave them last tick, then the bots step.
  static void Tick(BotDirector d, RouteTrack t, Human h, double watts, RaceState? race = null) {
    h.Ride(watts, t.GradeAheadPct(h.ProgressM), d.Pack.HumanSaving);
    var at = t.Sample(h.ProgressM);
    d.Step(Dt, h.State, at.E, at.N, race);
  }

  static BotRider Last(BotDirector d) { var l = d.Pack.Bots[0]; foreach (var b in d.Pack.Bots) if (b.ProgressM < l.ProgressM) l = b; return l; }
  static BotRider Front(BotDirector d) { var f = d.Pack.Bots[0]; foreach (var b in d.Pack.Bots) if (b.ProgressM > f.ProgressM) f = b; return f; }

  // The human sits in at the back of the group: a hold on the last rider's wheel, about 3 m back.
  static double SitIn(BotDirector d, Human h, double levelW) {
    var last = Last(d);
    return Math.Clamp(0.75 * levelW + 25 * (last.ProgressM - h.ProgressM - Bike - 3) + 120 * (last.SpeedMps - h.SpeedMps), 0, 3 * levelW);
  }

  // An endurance ride: 70 % of FTP (or as given), with a minute at 95 % every ten minutes.
  static double Endurance(int tick, double ftpW, double x = 0.70) => tick * Dt % 600 < 60 ? 0.95 * ftpW : x * ftpW;

  static double SoloSpeed(double watts, PhysicsConstants pc) {
    var p = RiderPhysics.WithSpeed(PaceGroup.RiderKg, pc, 0);
    for (int i = 0; i < 20_000; i++) p.Step(watts, 0, Dt);
    return p.SpeedMps;
  }

  // ---- Pace groups ----

  [Fact] public void PaceGroup_HoldsLevel_Flat() {
    var pc = new PhysicsConstants(CdA: 0.36); // not the defaults: the bots ride the session's physics
    foreach (var level in new[] { 1.5, 2.5, 3.5, 5.0 }) {
      var t = Flat.Value; var d = new BotDirector(BotMode.Group, 3, groupLevelWkg: level); d.Start(t, new Profile(), pc);
      var g = d.Group!; var levelW = level * PaceGroup.RiderKg; var h = new Human(75, pc);
      Assert.Equal(PaceGroup.Riders, d.Pack.Bots.Count);
      Assert.All(d.Pack.Bots, b => Assert.Equal(PaceGroup.RiderKg, b.Spec.WeightKg));
      Assert.Equal(BotRole.Pacer, g.Pacer.Role);
      double sumP = 0, sumV = 0; int n = 0;
      for (int i = 0; i < 12_000; i++) { // 10 minutes sitting in
        Tick(d, t, h, SitIn(d, h, levelW));
        Assert.Same(g.Pacer, Front(d)); // nobody passes the pacer
        if (i < 1200) continue;          // the first minute rolls out
        Assert.Equal(GroupRange.WithTheGroup, g.State.Range);
        sumP += g.Pacer.PowerW; sumV += g.Pacer.SpeedMps; n++;
      }
      var solo = SoloSpeed(levelW, pc);
      output.WriteLine($"{level} W/kg: pacer {sumP / n:0.0} W (level {levelW} W), {sumV / n * 3.6:0.00} km/h (alone {solo * 3.6:0.00})");
      Assert.InRange(sumP / n, levelW * 0.97, levelW * 1.03);
      Assert.InRange(sumV / n, solo * 0.99, solo * 1.01); // its label is honest: a lone rider's speed at that power

      // The human comes past and rides off up the road: in the pacer's draft for a while, it takes nothing from it; and it never waits
      // for a human who is away ahead (easing off would only lose them further).
      double drafted = 0, awayS = 0;
      for (int i = 0; i < 2400; i++) {
        Tick(d, t, h, 2.5 * levelW);
        if (g.Pacer.Saving > 0.02) { drafted++; Assert.InRange(g.Pacer.SpeedMps, solo * 0.995, solo * 1.005); }
        Assert.False(g.State.Waiting);
        if (g.State.RangeFraction == 0) awayS += Dt;
      }
      Assert.True(drafted > 20, "the human was never in front of the pacer");
      Assert.True(awayS > 65, $"the human was away ahead only {awayS:0} s");
      Assert.Equal(GroupRange.LetThemCatchUp, g.State.Range); Assert.Equal(levelW, g.Pacer.PowerW, 9);
    }
  }

  [Fact] public void PaceGroup_NobodyPassesThePacer() {
    // The human drops in on the pacer's wheel, where its first rider was, and rides the group's level: that rider moves out a lane, beside
    // the next one with no room to slot back in, and the human rides on through. Out there, in the pacer's draft, it never passes it.
    var t = Flat.Value; var d = new BotDirector(BotMode.Group, 6, groupLevelWkg: 3.0); d.Start(t, new Profile(), new PhysicsConstants());
    var g = d.Group!; var h = new Human(75, new());
    for (int i = 0; i < 1200; i++) Tick(d, t, h, SitIn(d, h, 225));
    h.ProgressM = g.Pacer.ProgressM - Bike - 2;
    int wide = 0;
    for (int i = 0; i < 1800; i++) {
      Tick(d, t, h, 225);
      Assert.Same(g.Pacer, Front(d));
      if (d.Pack.Bots.Any(b => b.LateralM < 1.5)) wide++;
    }
    Assert.True(wide > 100, "nobody was out of the line"); // the case this pins
  }

  [LondonData] public void PaceGroup_StaysTogether_OnHydePark() {
    var t = London.Track("hyde-park-loop");
    foreach (var level in new[] { 1.5, 2.5, 3.5, 5.0 }) {
      var d = new BotDirector(BotMode.Group, 5, groupLevelWkg: level); d.Start(t, new Profile(), new PhysicsConstants());
      var h = new Human(75, new()); var pacer = d.Group!.Pacer; var start = pacer.ProgressM;
      int ticks = 0, together = 0; double worst = 0;
      while (pacer.ProgressM < start + t.LengthM) { // one lap
        Tick(d, t, h, SitIn(d, h, level * PaceGroup.RiderKg)); ticks++;
        var spread = Front(d).ProgressM - Last(d).ProgressM;
        if (spread <= 30) together++;
        worst = Math.Max(worst, spread);
        Assert.True(ticks < 100_000, "the group never finished the lap");
      }
      output.WriteLine($"{level} W/kg: a lap in {ticks * Dt / 60:0.0} min, all six within 30 m {(double)together / ticks:P1} of it, widest {worst:0.0} m");
      Assert.True(together >= 0.95 * ticks, $"{level} W/kg: together only {(double)together / ticks:P1} (widest {worst:0.0} m)");
    }
  }

  [Fact] public void PaceGroup_Range_States() {
    var t = Flat.Value; var d = new BotDirector(BotMode.Group, 1, groupLevelWkg: 2.5); d.Start(t, new Profile(), new PhysicsConstants());
    var g = d.Group!; var bots = d.Pack.Bots;
    PaceGroupState At(double progressM, double speedMps = 8, int dir = 1) {
      var at = t.Sample(progressM); d.Step(Dt, new RiderState(0, progressM, 0, speedMps, dir), at.E, at.N); return g.State;
    }
    double Fraction(double p) => 1 - bots.Min(b => Math.Abs(b.ProgressM - p)) / PaceGroup.RangeM; // within the range bar's 50 m

    var s = At(0, speedMps: 0); // standing at the line: the group waits, its last rider 10 m up the road
    Assert.Equal(10, Last(d).ProgressM, 9);
    Assert.Equal((g.Pacer.Spec.Name, 2.5, GroupRange.WithTheGroup, 0.0, false), (s.Name, s.LevelWkg, s.Range, s.TimeWithGroupS, s.Waiting));
    Assert.Equal(0.8, s.RangeFraction, 12);

    for (int i = 0; i < 200; i++) s = At(Last(d).ProgressM - 10); // rolling with it: 10 s with the group
    Assert.Equal(GroupRange.WithTheGroup, s.Range); Assert.Equal(10, s.TimeWithGroupS, 6);

    var p = Last(d).ProgressM - 60; s = At(p);                // more than 50 m behind
    Assert.Equal((GroupRange.CatchUp, 0.0, false), (s.Range, s.RangeFraction, s.Waiting)); Assert.Equal(10, s.TimeWithGroupS, 6);
    p = Last(d).ProgressM - 40; s = At(p);                    // back within 50 m
    Assert.Equal(GroupRange.WithTheGroup, s.Range); Assert.Equal(Fraction(p), s.RangeFraction, 9); Assert.InRange(s.RangeFraction, 0.15, 0.25);
    Assert.Equal(10.05, s.TimeWithGroupS, 6);
    p = Front(d).ProgressM + 20; s = At(p);                   // more than 15 m ahead of the leader, still within 50 m
    Assert.Equal(GroupRange.LetThemCatchUp, s.Range); Assert.Equal(Fraction(p), s.RangeFraction, 9); Assert.Equal(10.1, s.TimeWithGroupS, 6);
    s = At(Front(d).ProgressM + 70);                          // and out of range ahead
    Assert.Equal((GroupRange.LetThemCatchUp, 0.0), (s.Range, s.RangeFraction)); Assert.Equal(10.1, s.TimeWithGroupS, 6);
    s = At(Last(d).ProgressM - 5, dir: 0);                    // off the route: out of range, whatever the progress says
    Assert.Equal((GroupRange.CatchUp, 0.0), (s.Range, s.RangeFraction)); Assert.Equal(10.1, s.TimeWithGroupS, 6);
  }

  [Fact] public void PaceGroup_Waits_NeverTeleports() {
    var t = Flat.Value; var d = new BotDirector(BotMode.Group, 2, groupLevelWkg: 3.0); d.Start(t, new Profile(), new PhysicsConstants());
    var g = d.Group!; const double levelW = 225; var h = new Human(75, new());
    var ids = d.Pack.Bots.Select(b => b.Id).ToArray(); var was = d.Pack.Bots.Select(b => b.ProgressM).ToArray();
    void Step(double watts) {
      Tick(d, t, h, watts);
      Assert.Equal(ids, d.Pack.Bots.Select(b => b.Id)); // nobody comes or goes
      for (int k = 0; k < ids.Length; k++) {            // and nobody jumps: each moves its own speed for the tick, or less
        var b = d.Pack.Bots[k]; Assert.InRange(b.ProgressM - was[k], 0, b.SpeedMps * Dt + 1e-9); was[k] = b.ProgressM;
      }
    }
    for (int i = 0; i < 1200; i++) Step(SitIn(d, h, levelW)); // a minute with the group
    Assert.Equal(GroupRange.WithTheGroup, g.State.Range);

    int stopped = 0, outTicks = 0;
    while (outTicks <= 1200 + 600) {                          // the human stops pedalling: out of range for 90 s
      Step(0); stopped++;
      Assert.True(stopped < 20_000, "never left the group's range");
      if (g.State.Range == GroupRange.WithTheGroup) { Assert.False(g.State.Waiting); continue; }
      outTicks++;
      Assert.Equal(GroupRange.CatchUp, g.State.Range);
      if (outTicks < 1200) Assert.False(g.State.Waiting);     // it waits after 60 s out of range, not before
      if (outTicks > 1201) Assert.True(g.State.Waiting);
      if (outTicks > 1202) Assert.Equal(0.9 * levelW, g.Pacer.PowerW, 9); // by easing to 0.9 x its level
    }
    int back = 0;
    while (g.State.Range != GroupRange.WithTheGroup) { Step(450); Assert.True(++back < 20_000, "never caught the group"); }
    Assert.False(g.State.Waiting);                            // back in range: the wait is over
    Step(SitIn(d, h, levelW));
    Assert.Equal(levelW, g.Pacer.PowerW, 9);
  }

  // ---- Company ----

  [Theory, InlineData(0.55), InlineData(0.70), InlineData(0.85)] // an easy ride, an endurance ride, a tempo ride
  public void Company_TimeAlone_Under10Pct(double effort) {
    var t = Block.Value; var me = new Profile(75, 178, 220);
    var d = new BotDirector(BotMode.Company, 11); d.Start(t, me, new PhysicsConstants());
    var h = new Human(75, new()); var names = new HashSet<string>(); var ids = new HashSet<int>();
    const int ticks = 90 * 1200; int alone = 0, most = 0, longest = 0, run = 0; double near = 0;
    var sw = Stopwatch.StartNew();
    for (int i = 0; i < ticks; i++) {
      Tick(d, t, h, Endurance(i, me.FtpW, effort));
      int within = 0;
      foreach (var b in d.Pack.Bots) { if (ids.Add(b.Id)) names.Add(b.Spec.Name); if (Math.Abs(b.ProgressM - h.ProgressM) <= 200) within++; }
      if (within == 0) { alone++; longest = Math.Max(longest, ++run); } else run = 0;
      near += within; most = Math.Max(most, d.Pack.Bots.Count);
    }
    output.WriteLine($"90 min at {effort:P0} of FTP: alone (no bot within 200 m) {(double)alone / ticks:P1}, longest {longest * Dt:0} s; mean within 200 m {near / ticks:0.0};" +
      $" {ids.Count} bots in all ({names.Count} names), at most {most} at once; {h.ProgressM / 1000:0.0} km in {sw.ElapsedMilliseconds} ms");
    Assert.True(alone < 0.10 * ticks, $"alone {(double)alone / ticks:P1} of the ride");
    Assert.True(names.Count >= 20 && names.Count >= 0.9 * ids.Count, "the cast varies");
    Assert.True(most <= BotPack.MaxBots);
  }

  readonly record struct Event(bool Came, double PathM, double StraightM, double ClearM);

  /// <summary>A company ride: every bot that came or went after the start, with where it was against the human (along the route and in a
  /// straight line) and, for one that came, how far along the route the nearest rider already there (and staying) was.</summary>
  static List<Event> CompanyEvents(RouteTrack t, double minutes, int seed, double effort = 0.70, double stopAfterS = double.PositiveInfinity) {
    var d = new BotDirector(BotMode.Company, seed); d.Start(t, new Profile(75, 178, 220), new PhysicsConstants());
    var h = new Human(75, new()); var events = new List<Event>();
    var was = d.Pack.Bots.ToDictionary(b => b.Id, b => b.ProgressM); // where each bot was at the end of the last tick
    for (int i = 0; i < minutes * 1200; i++) {
      Tick(d, t, h, i * Dt < stopAfterS ? Endurance(i, 220, effort) : 0);
      var me = t.Sample(h.ProgressM);
      double Straight(double p) { var s = t.Sample(p); return Math.Sqrt((s.E - me.E) * (s.E - me.E) + (s.N - me.N) * (s.N - me.N)); }
      var now = d.Pack.Bots.ToDictionary(b => b.Id, b => b.ProgressM);
      var stayed = now.Where(kv => was.ContainsKey(kv.Key)).Select(kv => kv.Value).ToList(); // the riders already there (and still there)
      foreach (var (id, p) in now)
        if (!was.ContainsKey(id)) events.Add(new(true, p - h.ProgressM, Straight(p), stayed.Count == 0 ? double.PositiveInfinity : stayed.Min(o => Math.Abs(o - p))));
      foreach (var (id, p) in was) if (!now.ContainsKey(id)) events.Add(new(false, p - h.ProgressM, Straight(p), 0));
      was = now;
    }
    return events;
  }
  // An hour on the strip, then 20 minutes with the human stopped: company keeps coming and going past them.
  static readonly Lazy<List<Event>> StripEvents = new(() => [.. CompanyEvents(Strip.Value, 60, 21), .. CompanyEvents(Strip.Value, 20, 22, stopAfterS: 60)]);

  static void AssertCameOutOfSight(IReadOnlyList<Event> events, string where) {
    var came = events.Where(e => e.Came).ToList();
    Assert.True(came.Count >= 10, $"{where}: only {came.Count} bots came");
    foreach (var e in came) {
      Assert.True(e.StraightM > 640, $"{where}: a bot appeared {e.StraightM:0} m away in a straight line");
      Assert.True(e.PathM is >= 650 and <= 1500 or >= -900 and <= -650, $"{where}: a bot appeared {e.PathM:0} m along the route");
      Assert.True(e.ClearM >= 30, $"{where}: a bot appeared {e.ClearM:0.0} m from another"); // no stacking
    }
  }
  static void AssertWentOutOfSight(IReadOnlyList<Event> events, string where) {
    var gone = events.Where(e => !e.Came).ToList();
    Assert.True(gone.Count >= 5, $"{where}: only {gone.Count} bots went");
    foreach (var e in gone) Assert.True(e.StraightM > 639, $"{where}: a bot vanished {e.StraightM:0} m away in a straight line"); // it moved < 1 m since
  }

  [Fact] public void Spawn_NeverInView() => AssertCameOutOfSight(StripEvents.Value, "strip");
  [Fact] public void Despawn_NeverInView() => AssertWentOutOfSight(StripEvents.Value, "strip");

  [LondonData] public void SpawnAndDespawn_NeverInView_RegentsHydePark() {
    var events = CompanyEvents(London.Track("regents-hyde-park"), 60, 4, effort: 0.85); // a harder ride passes more groups
    output.WriteLine($"regents-hyde-park, 60 min: {events.Count(e => e.Came)} came, {events.Count(e => !e.Came)} went");
    AssertCameOutOfSight(events, "regents-hyde-park"); AssertWentOutOfSight(events, "regents-hyde-park");
  }

  // ---- Sessions: off route, races, bots off ----

  readonly FakeTimeProvider _t = new(new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero));
  SimulatedBike NewBike() { var b = new SimulatedBike(_t); b.SimulateLink(LinkState.Connected); return b; }
  const string Routes = """
    [{"id":"square","name":"Square","segments":[{"edge":"ab","dir":1},{"edge":"bc","dir":1},{"edge":"cd","dir":1},{"edge":"dj1","dir":1},{"edge":"j1j2","dir":1},{"edge":"j2a","dir":1}]}]
    """;
  // The NetworkCursorTests network: the 4 km "square" route, with East Rd leaving it at B (1000 m in) for Loop Rd and back.
  static RouteTrack Square() => RouteTrack.Build(WorldData.Parse(WorldFixture.Json()).WithNetwork(NetworkCursorTests.Graph(), Routes), "square");
  static readonly HashSet<string> SquareEdges = ["ab", "bc", "cd", "dj1", "j1j2", "j2a"];

  RideSnapshot Ride(SimulatedBike b, RideSession s, Func<RideSnapshot, bool> done, Action<RideSnapshot>? each = null) {
    for (int n = 0; ; n++) {
      Assert.True(n < 100_000, "the ride never got there");
      _t.Advance(TimeSpan.FromMilliseconds(100)); b.Emit();
      var r = s.Tick(0.1); each?.Invoke(r);
      if (done(r)) return r;
    }
  }

  [Fact] public void OffRoute_NoDraft_BotsStayOnRoute() {
    var track = Square();
    { // A pace group: the human turns off at B. No draft from that moment; the group rides on along the route, and waits for nobody it can see.
      var b = NewBike(); b.Watts = 230;
      using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), Path.Combine(_dir, "group"), _t, bots: new BotDirector(BotMode.Group, 4, groupLevelWkg: 3.0));
      double drafted = 0;
      Ride(b, s, r => r.RouteProgressM >= 850, r => drafted = Math.Max(drafted, r.DraftSaving));
      Assert.True(drafted > 0.1, $"never drafted the group ({drafted:P0})");
      s.Cursor.Choose(TurnChoice.Straight); // East Rd
      var off = Ride(b, s, _ => !s.Cursor.OnRoute);
      var ids = off.Bots!.Select(v => v.Id).ToArray(); var was = off.Bots!.ToDictionary(v => v.Id, v => v.ProgressM);
      int ticks = 0;
      Ride(b, s, _ => ++ticks >= 600, r => { // a minute off the route
        Assert.False(s.Cursor.OnRoute); Assert.Equal("be", r.Position.RoadId);
        Assert.Equal(0, r.DraftSaving);
        Assert.Equal(GroupRange.CatchUp, r.PaceGroup!.Value.Range);
        Assert.Equal(ids, r.Bots!.Select(v => v.Id));
        foreach (var v in r.Bots!) {
          Assert.True(v.ProgressM > was[v.Id], "a bot stopped"); was[v.Id] = v.ProgressM;
          Assert.Contains(track.Sample(v.ProgressM).RoadId, SquareEdges); // on the route, not after the human
        }
      });
      Assert.All(was.Values, p => Assert.True(p > 1100)); // past B, up Park Rd
    }
    { // Company: nobody new while off the route; back on it, the company comes back.
      var b = NewBike(); b.Watts = 180;
      using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), Path.Combine(_dir, "company"), _t, bots: new BotDirector(BotMode.Company, 9));
      var seen = new HashSet<int>(); void See(RideSnapshot r) { foreach (var v in r.Bots!) seen.Add(v.Id); }
      Ride(b, s, r => r.RouteProgressM >= 850, See);
      s.Cursor.Choose(TurnChoice.Straight);
      Ride(b, s, _ => !s.Cursor.OnRoute, See);
      var before = seen.ToHashSet(); var offTicks = 0;
      Ride(b, s, _ => s.Cursor.OnRoute, r => {
        Assert.Equal(0, r.DraftSaving);
        if (s.Cursor.OnRoute) return;                            // the tick it rejoined
        offTicks++;
        Assert.All(r.Bots!, v => Assert.Contains(v.Id, before)); // spawning waits
      });
      Assert.True(offTicks > 2000, "the detour was too short to tell");
      int after = 0; // back on the route, newcomers again
      Ride(b, s, r => r.Bots!.Any(v => !before.Contains(v.Id)) || ++after > 1200);
      Assert.True(after <= 1200, "nobody new came in the 2 minutes after rejoining");
    }
  }

  [Fact] public void Race_TurnsLocked() {
    var track = Square(); var b = NewBike();
    Assert.Throws<ArgumentException>(() => new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t,
      bots: new BotDirector(BotMode.Race, 1, fieldSize: 5))); // the bots race the session's race: without one the turns aren't locked
    var race = new GhostRace(1, track.LengthM, null, GhostIndex.Empty(), "BOTS");
    Assert.Throws<ArgumentException>(() => new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t, race: race,
      bots: new BotDirector(BotMode.Company, 1))); // and a ghost race runs without bots
    using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t, race: race, bots: new BotDirector(BotMode.Race, 3, fieldSize: 5));
    b.Watts = 0;
    var grid = s.Tick(0.1).Bots!.ToDictionary(v => v.Id, v => v.ProgressM);
    Assert.Equal(5, grid.Count);
    for (int i = 0; i < 20; i++) { _t.Advance(TimeSpan.FromMilliseconds(100)); b.Emit(); var r = s.Tick(0.1); // the field waits for GO
      Assert.Equal(RacePhase.Waiting, r.Race!.Phase); Assert.All(r.Bots!, v => Assert.Equal(grid[v.Id], v.ProgressM)); Assert.Equal(6, r.RaceStandings!.Count); }
    b.Watts = 280;
    Ride(b, s, r => r.RouteProgressM >= 850);
    s.Cursor.Choose(TurnChoice.Straight); // ignored: a race locks the turns
    Assert.True(s.Cursor.Prompt!.Locked);
    // On to the finish, with a hitch now and then (physics takes 0.1 s, the wall clock 0.5 s): the bots are timed on the race's wall clock,
    // as the human is, so each crosses the line between the clock's last reading and this one.
    var go = _t.GetUtcNow() - TimeSpan.FromSeconds(s.Tick(0).Race!.ElapsedS); double was = 0; var timed = new HashSet<int>();
    RideSnapshot? fin = null;
    for (int n = 0; fin is null; n++) {
      Assert.True(n < 100_000, "the race never finished");
      _t.Advance(TimeSpan.FromMilliseconds(n % 50 == 49 ? 500 : 100)); b.Emit();
      var r = s.Tick(0.1); var clock = (_t.GetUtcNow() - go).TotalSeconds;
      Assert.True(s.Cursor.OnRoute);
      foreach (var e in r.RaceStandings!) if (!e.IsHuman && e.FinishS is double f && timed.Add(e.Id)) Assert.InRange(f, was - 1e-6, clock + 1e-6);
      was = clock;
      if (r.RaceStandings!.All(e => e.FinishS is not null)) fin = r;
    }
    var order = fin.RaceStandings!;
    Assert.Equal(order.OrderBy(e => e.FinishS).Select(e => e.Id), order.Select(e => e.Id)); // the finish order, by time
    Assert.Equal(fin.Race!.Result!.TimeS, order.Single(e => e.IsHuman).FinishS);
    Assert.Equal(5, order.Count(e => !e.IsHuman));
    var side = JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(s.Finish().SidecarPath), Camel)!;
    Assert.Equal("race", side.Bots);
  }

  [Fact] public void Race_OrderSane_StrongerUsuallyWins() {
    var t = Hill.Value; var me = new Profile(75, 178, 240);
    int races = 12, strongBeatsWeak = 0, strongTopThird = 0, beatTheHuman = 0; double rho = 0;
    var sw = Stopwatch.StartNew();
    for (int seed = 1; seed <= races; seed++) {
      var d = new BotDirector(BotMode.Race, seed, fieldSize: 9); d.Start(t, me, new PhysicsConstants());
      var race = new GhostRace(1, t.LengthM, null, GhostIndex.Empty(), "BOTS"); var h = new Human(75, new());
      var ftp = d.Pack.Bots.ToDictionary(b => b.Id, b => b.Spec.FtpW);
      Assert.Equal(9, ftp.Count);
      Assert.InRange(ftp.Values.Min(), 0.85 * me.FtpW - 1e-9, 0.85 * me.FtpW + 1e-9); Assert.InRange(ftp.Values.Max(), 1.15 * me.FtpW - 1e-9, 1.15 * me.FtpW + 1e-9);
      Assert.True(d.Pack.Bots.Select(b => b.Spec.Type).Distinct().Count() >= 4, "a mixed field");
      for (int i = 0; d.Race!.Standings.Any(e => e.FinishS is null); i++) {
        Assert.True(i < 60_000, "the race never finished");
        h.Ride(0.95 * me.FtpW, t.GradeAheadPct(h.ProgressM), d.Pack.HumanSaving);
        var rs = race.Tick(Dt, h.ProgressM, 90); var at = t.Sample(h.ProgressM);
        d.Step(Dt, h.State, at.E, at.N, rs);
      }
      var place = d.Race!.Standings.ToList().FindIndex(e => e.IsHuman) + 1; var times = d.Race!.Standings.Where(e => !e.IsHuman).Select(e => e.FinishS!.Value).ToList();
      var human = d.Race!.Standings.Single(e => e.IsHuman).FinishS!.Value;
      Assert.InRange(times[times.Count / 2], human * 0.9, human * 1.1); // it is a race: the bunch rides with a human at 95 % of FTP, give or take
      if (times[0] < human) beatTheHuman++;                              // and racing it, a field round your FTP beats a steady ride
      var bots = d.Race!.Standings.Where(e => !e.IsHuman).Select(e => e.Id).ToList();    // the finish order
      var byFtp = ftp.OrderByDescending(kv => kv.Value).Select(kv => kv.Key).ToList();  // strongest first
      double sum = 0; for (int r = 0; r < bots.Count; r++) sum += Math.Pow(r - byFtp.IndexOf(bots[r]), 2);
      var rs1 = 1 - 6 * sum / (9 * (81 - 1)); rho += rs1;
      if (bots.IndexOf(byFtp[0]) < bots.IndexOf(byFtp[^1])) strongBeatsWeak++;
      if (byFtp.IndexOf(bots[0]) < 3) strongTopThird++;
      output.WriteLine($"seed {seed}: rank correlation {rs1:0.00}; FTP of the winner {ftp[bots[0]]:0} W, the finishers in order {string.Join(" ", bots.Select(id => ftp[id].ToString("0", CultureInfo.InvariantCulture)))};" +
        $" the human (240 W FTP at 95 %) {place}th in {human:0.0} s, the winner {times[0]:0.0} s, the median bot {times[times.Count / 2]:0.0} s");
    }
    output.WriteLine($"{races} races in {sw.ElapsedMilliseconds} ms: mean rank correlation {rho / races:0.00}; strongest beat weakest {strongBeatsWeak}; winner in the top third {strongTopThird}; a bot won {beatTheHuman}");
    Assert.True(rho / races > 0.5, $"mean rank correlation {rho / races:0.00}");
    Assert.True(strongBeatsWeak >= races - 1, $"the strongest beat the weakest in only {strongBeatsWeak} of {races}");
    Assert.True(strongTopThird >= races * 2 / 3, $"the winner was in the top third by FTP in only {strongTopThird} of {races}");
    Assert.True(beatTheHuman >= races - 1, $"the bots beat a steady 95 % FTP ride in only {beatTheHuman} of {races}");
  }

  static readonly JsonSerializerOptions Camel = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

  [Fact] public void BotsOff_SessionByteIdentical() {
    // With no director the session is the one from before computer riders: RideSessionNetworkTests.LegacyLoop_SessionUnchanged pins every
    // snapshot field, the FIT bytes and the sidecar's laps and path. Here: the new snapshot fields stay empty, the partial is as before
    // and the sidecar says "off".
    var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r"); var b = NewBike(); b.Watts = 200;
    using var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t);
    Ride(b, s, r => r.Elapsed.TotalSeconds >= 30, r => { Assert.Null(r.Bots); Assert.Equal(0, r.DraftSaving); Assert.Null(r.PaceGroup); Assert.Null(r.RaceStandings); });
    using (var f = new FileStream(Directory.GetFiles(_dir, "*.partial.csv").Single(), FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
      Assert.Equal(string.Create(CultureInfo.InvariantCulture, $"#route=r;length={track.LengthM:R}"), new StreamReader(f).ReadLine());
    var side = s.Finish().SidecarPath;
    Assert.Equal("off", JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(side), Camel)!.Bots);
    var old = """{"routeId":"r","dir":1,"laps":[],"path":[],"recovered":false}"""; // a sidecar from before: no bots
    Assert.Equal("off", JsonSerializer.Deserialize<RideSidecar>(old, Camel)!.Bots);
  }

  [Fact] public void Sidecar_RecordsBotMode_ThroughACrash() {
    var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r"); var b = NewBike(); b.Watts = 200;
    var s = new RideSession(b, null, track, new Profile(), new PhysicsConstants(), _dir, _t, bots: new BotDirector(BotMode.Group, 1, groupLevelWkg: 2.0));
    Ride(b, s, r => r.Elapsed.TotalSeconds >= 30, r => { Assert.Equal(6, r.Bots!.Count); Assert.NotNull(r.PaceGroup); Assert.Null(r.RaceStandings); });
    s.Dispose(); // a crash: no Finish
    var side = JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(RideRecorder.RecoverPartials(_dir).Single().SidecarPath), Camel)!;
    Assert.Equal("group", side.Bots);
  }

  [Fact] public void BotMode_ParsesDefensively() {
    Assert.Equal(BotMode.Off, BotModes.Parse(null));
    Assert.Equal(BotMode.Off, BotModes.Parse(""));
    Assert.Equal(BotMode.Off, BotModes.Parse("bogus"));
    Assert.Equal(BotMode.Off, BotModes.Parse("2")); // not an enum number
    Assert.Equal(BotMode.Group, BotModes.Parse("Group"));
    Assert.Equal(BotMode.Company, BotModes.Parse("company"));
    Assert.Equal(BotMode.Race, BotModes.Parse(" RACE "));
    Assert.Equal(new[] { "off", "group", "company", "race" }, Enum.GetValues<BotMode>().Select(BotModes.Flag));
    Assert.Throws<ArgumentException>(() => new BotDirector(BotMode.Off, 1));
    Assert.Throws<ArgumentException>(() => new BotDirector(BotMode.Group, 1, groupLevelWkg: 2.2));
    Assert.Throws<ArgumentException>(() => new BotDirector(BotMode.Race, 1, fieldSize: 6));
  }

  [Fact] public void Director_Step_AllocatesNothing() {
    foreach (var mode in new[] { BotMode.Group, BotMode.Race, BotMode.Company }) {
      var t = Block.Value; var d = new BotDirector(mode, 7); d.Start(t, new Profile(75, 178, 220), new PhysicsConstants());
      var race = new GhostRace(3, t.LengthM, null, GhostIndex.Empty()); var h = new Human(75, new());
      RaceState? rs = null;
      long One() { // the director's step alone: the human and the ghost race (which allocates its state) aren't the bots' business
        h.Ride(160, t.GradeAheadPct(h.ProgressM), d.Pack.HumanSaving);
        if (mode == BotMode.Race) rs = race.Tick(Dt, h.ProgressM, 90);
        var at = t.Sample(h.ProgressM); var state = h.State;
        var a0 = GC.GetAllocatedBytesForCurrentThread(); d.Step(Dt, state, at.E, at.N, rs); return GC.GetAllocatedBytesForCurrentThread() - a0;
      }
      (int, int) Cast() { int sum = 0; foreach (var b in d.Pack.Bots) sum += b.Id; return (d.Pack.Bots.Count, sum); } // ids only grow
      for (int i = 0; i < 3000; i++) One(); // warm up
      long steady = 0; int counted = 0;
      for (int i = 0; i < 1000; i++) {      // the ticks where nobody came or went
        var was = Cast(); var bytes = One();
        if (Cast() == was) { steady += bytes; counted++; }
      }
      Assert.True(counted > 500, $"{mode}: too few steady ticks");
      Assert.Equal(0, steady);
    }
  }
}
