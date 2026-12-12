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
  // An out-and-back: 2 km out along a straight road, round at its end and back down it to the start, so the road just behind the line
  // comes back the other way (the shape of hyde-park-corner-charing-cross).
  static readonly Lazy<RouteTrack> OutAndBack = new(() => Loop(4000, s => (s <= 2000 ? s : 4000 - s, 0), _ => 0));
  // 5 km round a 1.5 x 1 km block with one hill: 30 m up over 1 km (3 %) and down again.
  static readonly Lazy<RouteTrack> Hill = new(() => Loop(5000, Rect(1500, 1000), s => s is > 1500 and < 3500 ? 30 * Math.Sin(Math.PI * (s - 1500) / 2000) : 0));

  // ---- The human, as RideSession rides them: own power, the pack's draft in the drag area, nothing else ----

  sealed class Human(double kg, PhysicsConstants pc) {
    readonly RiderPhysics _p = RiderPhysics.WithSpeed(kg, pc, 0);
    public double ProgressM; public int Dir = 1;
    public double SpeedMps => _p.SpeedMps;
    public RiderState State => new(0, ProgressM, 0, _p.SpeedMps, Dir);
    public void Ride(double watts, double gradePct, double saving, double dt = Dt) { _p.Step(watts, gradePct, dt, 1 - saving); ProgressM += _p.SpeedMps * dt; }
  }

  // One tick in RideSession's order: the human rides with the draft the pack gave them last tick, then the bots step.
  static void Tick(BotDirector d, RouteTrack t, Human h, double watts, RaceState? race = null, double dt = Dt) {
    h.Ride(watts, t.GradeAheadPct(h.ProgressM), d.Pack.HumanSaving, dt);
    var at = t.Sample(h.ProgressM);
    d.Step(dt, h.State, at.E, at.N, race);
  }

  // Frames as the game gets them: 1/60 s with +-1 ms of jitter and now and then a 1/10 s hitch; or slow frames, 1/10 s +-5 ms.
  static double Frame(Random rng, int i, bool slow) =>
    slow ? 0.1 + (rng.NextDouble() * 2 - 1) * 0.005 : i % 120 == 119 ? 0.1 : 1 / 60.0 + (rng.NextDouble() * 2 - 1) * 0.001;

  static BotRider Last(BotDirector d) { var l = d.Pack.Bots[0]; foreach (var b in d.Pack.Bots) if (b.ProgressM < l.ProgressM) l = b; return l; }
  static BotRider Front(BotDirector d) { var f = d.Pack.Bots[0]; foreach (var b in d.Pack.Bots) if (b.ProgressM > f.ProgressM) f = b; return f; }

  static double Wrap(double d, double loopM) => d - loopM * Math.Floor(d / loopM + 0.5); // the nearer way round the loop

  // The human sits in at the back of the group: a hold on the last rider's wheel, about 3 m back (the nearer way round the loop).
  static double SitIn(BotDirector d, Human h, double levelW) {
    var L = d.Pack.LoopLengthM; var last = d.Pack.Bots.MinBy(b => Wrap(b.ProgressM - h.ProgressM, L))!;
    return Math.Clamp(0.75 * levelW + 25 * (Wrap(last.ProgressM - h.ProgressM, L) - Bike - 3) + 120 * (last.SpeedMps - h.SpeedMps), 0, 3 * levelW);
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
    // The human drops in on the pacer's wheel, just ahead of its first rider, and rides under the group's level: that rider goes round
    // them, out of the line, with no room to slot back in. Out there, in the pacer's draft, it never passes it.
    var t = Flat.Value; var d = new BotDirector(BotMode.Group, 6, groupLevelWkg: 3.0); d.Start(t, new Profile(), new PhysicsConstants());
    var g = d.Group!; var h = new Human(75, new());
    for (int i = 0; i < 1200; i++) Tick(d, t, h, SitIn(d, h, 225));
    h.ProgressM = g.Pacer.ProgressM - Bike - 1.5;
    int wide = 0;
    for (int i = 0; i < 1800; i++) {
      Tick(d, t, h, 0.6 * 225);
      Assert.Same(g.Pacer, Front(d));
      if (d.Pack.Bots.Any(b => b.LateralM < 1.5)) wide++;
    }
    Assert.True(wide > 100, "nobody was out of the line"); // the case this pins
  }

  [Theory, InlineData(0.5), InlineData(0.8)] public void PaceGroup_FollowersKeepTheirOrder(double x) {
    // The human cuts in behind the pacer and eases: riders go round the human, but no rider of the group goes round another.
    var t = Flat.Value; var d = new BotDirector(BotMode.Group, 6, groupLevelWkg: 3.0); d.Start(t, new Profile(), new PhysicsConstants());
    var g = d.Group!; var h = new Human(75, new());
    for (int i = 0; i < 1200; i++) Tick(d, t, h, SitIn(d, h, 225));
    var order = d.Pack.Bots.OrderByDescending(b => b.ProgressM).Select(b => b.Id).ToArray();
    h.ProgressM = Front(d).ProgressM - Bike - 1;
    for (int i = 0; i < 2400; i++) { Tick(d, t, h, x * 225); Assert.Equal(order, d.Pack.Bots.OrderByDescending(b => b.ProgressM).Select(b => b.Id)); }
  }

  [Theory, InlineData(false), InlineData(true)] public void PaceGroup_Followers_RideSmoothly_UnderFrameJitter(bool slowFrames) {
    // Frames are never quite even. Holding the wheel stays a steady effort all the same: from one frame to the next a follower's power
    // moves by under 0.1 FTP, and after ten minutes on the flat it has used none of its W' (the group's promise).
    var t = Flat.Value; var d = new BotDirector(BotMode.Group, 2, groupLevelWkg: 2.5); d.Start(t, new Profile(), new PhysicsConstants());
    var pacer = d.Group!.Pacer; var h = new Human(75, new()); var rng = new Random(42);
    var last = d.Pack.Bots.ToDictionary(b => b.Id, _ => double.NaN); double worst = 0, clock = 0;
    for (int i = 0; clock < 600; i++) {
      var dt = Frame(rng, i, slowFrames);
      Tick(d, t, h, SitIn(d, h, 187.5), dt: dt); clock += dt;
      foreach (var b in d.Pack.Bots) {
        if (b == pacer) continue;
        if (clock > 40 && !double.IsNaN(last[b.Id])) worst = Math.Max(worst, Math.Abs(b.PowerW - last[b.Id]) / b.Spec.FtpW); // rolled out
        last[b.Id] = b.PowerW;
      }
    }
    output.WriteLine($"largest change in a follower's power from one frame to the next: {worst:P1} of FTP; W' left: " +
      string.Join(", ", d.Pack.Bots.Where(b => b != pacer).Select(b => $"{b.WPrime.Fraction:P0}")));
    Assert.True(worst <= 0.1, $"{worst:P1} of FTP in a frame");
    Assert.All(d.Pack.Bots, b => Assert.True(b.WPrime.Fraction >= 0.95, $"{b.Spec.Name}: W' {b.WPrime.Fraction:P0}"));
  }

  [Fact] public void PaceGroup_StaysTogether_OnAHill() => StaysTogether(Hill.Value); // 30 m up and down, up to 4.7 %
  [LondonData] public void PaceGroup_StaysTogether_OnHydePark() => StaysTogether(London.Track("hyde-park-loop"));

  void StaysTogether(RouteTrack t) {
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

  [Fact] public void PaceGroup_LapsAStoppedHuman_AndTakesThemBack() {
    // The human stops until the group (waiting, then riding on) comes all the way round the 4 km loop to them; then sits in again.
    var t = Flat.Value; var d = new BotDirector(BotMode.Group, 2, groupLevelWkg: 3.0); d.Start(t, new Profile(), new PhysicsConstants());
    var g = d.Group!; const double levelW = 225; var h = new Human(75, new());
    for (int i = 0; i < 1200; i++) Tick(d, t, h, SitIn(d, h, levelW));
    bool waited = false, gone = false; int n = 0;
    for (; !(gone && g.State.Range == GroupRange.WithTheGroup); n++) {
      Tick(d, t, h, 0);
      Assert.True(n < 40_000, "the group never came round");
      waited |= g.State.Waiting; gone |= g.State.RangeFraction == 0;
    }
    Assert.True(waited, "it never waited");
    Assert.InRange(Last(d).ProgressM - h.ProgressM, t.LengthM - 100, t.LengthM + 100); // a lap up on them, by route progress
    Assert.False(g.State.Waiting);
    var with = g.State.TimeWithGroupS;
    for (int i = 0; i < 1200; i++) Tick(d, t, h, SitIn(d, h, levelW));
    Assert.Equal(GroupRange.WithTheGroup, g.State.Range); Assert.False(g.State.Waiting);
    Assert.InRange(g.State.TimeWithGroupS - with, 59, 60.01); // counting again
    Assert.Equal(levelW, g.Pacer.PowerW, 9);
  }

  // ---- Company ----

  readonly record struct Event(bool Came, double PathM, double StraightM, double ClearM);

  /// <param name="Events">Every bot that came or went after the start: where it was against the human, along the route and in a straight
  /// line, and for one that came, how far along the route the nearest rider already there (and staying) was.</param>
  /// <param name="Alone">The share of the ride with no bot within 200 m along the route.</param>
  /// <param name="Ahead">The share with a bot within 200 m ahead (in view); <paramref name="BehindOnly"/>, with company only behind.</param>
  /// <param name="GroupSize">The mean size of the groups that came after the start.</param>
  sealed record CompanyRide(List<Event> Events, double Alone, double Ahead, double BehindOnly, double LongestAloneS, double MeanNear, int Bots,
      int Names, int Most, double Km, double GroupSize) {
    public override string ToString() => $"alone {Alone:P1} (longest {LongestAloneS:0} s), a bot within 200 m ahead {Ahead:P0}, company only behind" +
      $" {BehindOnly:P0}; mean within 200 m {MeanNear:0.0}; {Bots} bots in all ({Names} names) in groups of {GroupSize:0.0}, at most {Most} at once; {Km:0.0} km";
  }

  /// <summary>A company ride for a 75 kg, 220 W FTP human at <paramref name="effort"/> (a minute at 95 % every 10 minutes), stopping after
  /// <paramref name="stopAfterS"/>. Every tick: a bot on its way never rides over 0.95 FTP nor into its W'; ahead, at 0.6 x its pace
  /// rising smoothly to 1 from 300 m to 50 m, behind at 1.35 x; a group meets the human as one; and nobody's pace scale changes faster
  /// than 5 % a second.</summary>
  static CompanyRide RideWithCompany(RouteTrack t, double minutes, int seed, double effort = 0.70, double stopAfterS = double.PositiveInfinity) {
    var d = new BotDirector(BotMode.Company, seed); d.Start(t, new Profile(75, 178, 220), new PhysicsConstants());
    var h = new Human(75, new()); var events = new List<Event>(); var ids = new HashSet<int>(); var names = new HashSet<string>();
    var was = d.Pack.Bots.ToDictionary(b => b.Id, b => b.ProgressM); var scale = d.Pack.Bots.ToDictionary(b => b.Id, b => b.PaceScale);
    int ticks = (int)(minutes * 1200), alone = 0, ahead = 0, behind = 0, most = 0, run = 0, longest = 0, groups = 0; double near = 0;
    var groupOf = new Dictionary<int, int>(); // after the start at most one group comes a tick: the bots new in a tick came together
    for (int i = 0; i < ticks; i++) {
      Tick(d, t, h, i * Dt < stopAfterS ? Endurance(i, 220, effort) : 0);
      var me = t.Sample(h.ProgressM);
      double Straight(double p) { var s = t.Sample(p); return Math.Sqrt((s.E - me.E) * (s.E - me.E) + (s.N - me.N) * (s.N - me.N)); }
      bool inFront = false, behindIt = false;
      foreach (var b in d.Pack.Bots) {
        if (ids.Add(b.Id)) names.Add(b.Spec.Name);
        var gap = b.ProgressM - h.ProgressM;
        if (gap is > 0 and <= 200) inFront = true; else if (gap is >= -200 and <= 0) behindIt = true;
        if (Math.Abs(gap) <= 200) near++;
        if (b.Arriving) {
          Assert.True(b.PowerW <= 0.95 * b.Spec.FtpW + 1e-9, $"a bot on its way rode {b.PowerW / b.Spec.FtpW:P0} of FTP");
          Assert.Equal(b.WPrime.CapacityJ, b.WPrime.BalanceJ);
          if (gap > 0) Assert.Equal(0.6 + 0.4 * Math.Clamp((300 - gap) / 250, 0, 1), b.PaceScale, 3); // ahead: 0.6 from 300 m, 1 at 50 m
          else Assert.Equal(1.35, b.PaceScale, 9);
        }
        if (scale.TryGetValue(b.Id, out var s0)) Assert.True(Math.Abs(b.PaceScale - s0) <= 0.05 * Dt + 1e-12, $"pace scale {s0:0.000} to {b.PaceScale:0.000} in a tick");
      }
      foreach (var together in d.Pack.Bots.Where(b => groupOf.ContainsKey(b.Id)).GroupBy(b => groupOf[b.Id]))
        Assert.Single(together.Select(b => b.Arriving).Distinct()); // a group meets the human as one
      if (inFront) ahead++; else if (behindIt) behind++;
      if (!inFront && !behindIt) { alone++; longest = Math.Max(longest, ++run); } else run = 0;
      most = Math.Max(most, d.Pack.Bots.Count);
      var now = d.Pack.Bots.ToDictionary(b => b.Id, b => b.ProgressM);
      var stayed = now.Where(kv => was.ContainsKey(kv.Key)).Select(kv => kv.Value).ToList(); // the riders already there (and still there)
      if (now.Keys.Any(id => !was.ContainsKey(id))) groups++;
      foreach (var (id, p) in now)
        if (!was.ContainsKey(id) && groupOf.TryAdd(id, groups)) events.Add(new(true, p - h.ProgressM, Straight(p), stayed.Count == 0 ? double.PositiveInfinity : stayed.Min(o => Math.Abs(o - p))));
      foreach (var (id, p) in was) if (!now.ContainsKey(id)) events.Add(new(false, p - h.ProgressM, Straight(p), 0));
      was = now; scale = d.Pack.Bots.ToDictionary(b => b.Id, b => b.PaceScale);
    }
    return new(events, (double)alone / ticks, (double)ahead / ticks, (double)behind / ticks, longest * Dt, near / ticks, ids.Count, names.Count, most,
      h.ProgressM / 1000, groups == 0 ? 0 : (double)groupOf.Count / groups);
  }

  static void AssertCameOutOfSight(IEnumerable<Event> events, string where) {
    var came = events.Where(e => e.Came).ToList();
    Assert.True(came.Count >= 10, $"{where}: only {came.Count} bots came");
    foreach (var e in came) {
      Assert.True(e.StraightM > 640, $"{where}: a bot appeared {e.StraightM:0} m away in a straight line");
      Assert.True(e.PathM is >= 650 and <= 1500 or >= -900 and <= -650, $"{where}: a bot appeared {e.PathM:0} m along the route");
      Assert.True(e.ClearM >= 30, $"{where}: a bot appeared {e.ClearM:0.0} m from another"); // no stacking
    }
  }
  static void AssertWentOutOfSight(IEnumerable<Event> events, string where) {
    var gone = events.Where(e => !e.Came).ToList();
    Assert.True(gone.Count >= 5, $"{where}: only {gone.Count} bots went");
    foreach (var e in gone) Assert.True(e.StraightM > 639, $"{where}: a bot vanished {e.StraightM:0} m away in a straight line"); // it moved < 1 m since
  }
  static void AssertGoodCompany(CompanyRide r, string where, double aloneBelow = 0.10) {
    Assert.True(r.Alone < aloneBelow, $"{where}: alone {r.Alone:P1} of the ride");
    Assert.True(r.Ahead > 0.5, $"{where}: a bot in view ahead only {r.Ahead:P0} of the ride"); // at least half the ride
    Assert.True(r.Names >= 20 && r.Names >= 0.9 * r.Bots, $"{where}: the cast doesn't vary");
    Assert.InRange(r.GroupSize, 2.3, 3.7); // groups of 2-5, a fifth of them alone: 3 on average
    Assert.True(r.Most <= BotPack.MaxBots);
  }

  // A company ride opens with someone in sight: the first group stands 40-200 m up the road (placed before the first frame, ruling R5),
  // and the human rides up to it. Before, the groups were spread over the whole band and most rides opened with nobody within 250 m.
  [Fact] public void Company_OpensWithAGroupInSight() {
    double sum = 0;
    for (int seed = 1; seed <= 50; seed++) {
      var t = seed % 2 == 0 ? Block.Value : Strip.Value; var d = new BotDirector(BotMode.Company, seed); d.Start(t, new Profile(75, 178, 220), new PhysicsConstants());
      var nearest = d.Pack.Bots.Where(b => b.ProgressM > 0).Min(b => b.ProgressM); sum += nearest;
      Assert.True(nearest <= 250, $"seed {seed}: the nearest bot ahead is {nearest:0} m up the road");
      Assert.True(d.Pack.Bots.Count(b => b.ProgressM is > 0 and <= 250) >= 1);
      var h = new Human(75, new()); double within = 0; // and the first two minutes of an endurance ride: company in sight most of it
      for (int i = 0; i < 2400; i++) { Tick(d, t, h, Endurance(i, 220)); if (d.Pack.Bots.Any(b => Math.Abs(b.ProgressM - h.ProgressM) <= 250)) within++; }
      Assert.True(within / 2400 > 0.9, $"seed {seed}: someone within 250 m only {within / 2400:P0} of the first two minutes");
    }
    output.WriteLine($"the nearest bot ahead at the start: {sum / 50:0} m on average");
  }

  // The 90-minute company rides run in their own classes, so alongside the rest.
  public class Company(ITestOutputHelper output) {
    // On the 10 km block.
    [Theory, InlineData(0.70, 0.10), InlineData(0.85, 0.10)] // an endurance ride, a tempo ride
    public void Company_TimeAlone_Under10Pct(double effort, double aloneBelow) {
      var r = RideWithCompany(Block.Value, 90, 11, effort);
      output.WriteLine($"block, 90 min at {effort:P0} of FTP: {r}");
      AssertGoodCompany(r, $"block at {effort:P0}", aloneBelow);
    }

    // An easy ride is emptier: below about 60 % of FTP the human is slower than the groups ahead once they ride their own pace. One seed's
    // alone time swings widely (any change to the opening reshuffles every group after it: 1-30 % over seeds, about 13 % on average
    // over 144), so it is held over 32 seeds: under 15 % on average, and no ride over the 32 % ruling R7 accepted.
    [Fact] public void Company_EasyRide_Under15PctOnAverage() {
      var rides = new CompanyRide[32];
      Parallel.For(0, rides.Length, i => rides[i] = RideWithCompany(Block.Value, 90, 1 + i, 0.55));
      for (int i = 0; i < rides.Length; i++) { output.WriteLine($"block, 90 min at 55% of FTP, seed {1 + i}: {rides[i]}"); AssertGoodCompany(rides[i], $"easy, seed {1 + i}", 0.32); }
      var mean = rides.Average(r => r.Alone);
      output.WriteLine($"alone {mean:P1} on average");
      Assert.True(mean < 0.15, $"an easy ride is alone {mean:P1} of the time on average");
    }

    // A very easy ride (45 % of FTP): groups ahead, easing as they come into view, end up no faster than the human and would hang there
    // on their way for ever. None stays on its way within 300 m for over 8 minutes: after 3 net minutes of nobody closing, it rides as it
    // likes (331 s at most here).
    [Fact] public void Company_NoGroupHangsInView() {
      var t = Block.Value; var d = new BotDirector(BotMode.Company, 3); d.Start(t, new Profile(75, 178, 220), new PhysicsConstants());
      var h = new Human(75, new()); var inView = new Dictionary<int, double>(); double longest = 0;
      for (int i = 0; i < 45 * 1200; i++) {
        Tick(d, t, h, 0.45 * 220);
        foreach (var b in d.Pack.Bots)
          if (b.Arriving && Math.Abs(b.ProgressM - h.ProgressM) <= 300) longest = Math.Max(longest, inView[b.Id] = inView.GetValueOrDefault(b.Id) + Dt);
      }
      output.WriteLine($"the longest a group stayed on its way within 300 m: {longest:0} s");
      Assert.True(longest < 480, $"a group hung in view on its way for {longest:0} s");
    }

    // On the strip the far side is in sight across it: an endurance ride for each of two seeds, then 20 minutes with the human stopped.
    static readonly Lazy<CompanyRide[]> Strip = new(() =>
      [RideWithCompany(BotDirectorTests.Strip.Value, 90, 21, 0.70), RideWithCompany(BotDirectorTests.Strip.Value, 90, 23, 0.70),
       RideWithCompany(BotDirectorTests.Strip.Value, 20, 22, stopAfterS: 60)]);

    [Fact] public void Company_TimeAlone_Strip() {
      foreach (var (r, i) in Strip.Value.Take(2).Select((r, i) => (r, i))) { output.WriteLine($"strip, seed {21 + 2 * i}: {r}"); AssertGoodCompany(r, "strip"); }
    }
    [Fact] public void Spawn_NeverInView() => AssertCameOutOfSight(Strip.Value.SelectMany(r => r.Events), "strip");
    [Fact] public void Despawn_NeverInView() => AssertWentOutOfSight(Strip.Value.SelectMany(r => r.Events), "strip");
  }

  public class CompanyInLondon(ITestOutputHelper output) {
    [LondonData] public void Company_RegentsHydePark_NeverInView_RarelyAlone() {
      var t = London.Track("regents-hyde-park");
      foreach (var (seed, effort) in new[] { (4, 0.70), (5, 0.70) }) { // an endurance ride; the sweep in the report has the rest
        var r = RideWithCompany(t, 90, seed, effort); var where = $"regents-hyde-park, seed {seed} at {effort:P0}";
        output.WriteLine($"{where}: {r}; {r.Events.Count(e => e.Came)} came, {r.Events.Count(e => !e.Came)} went");
        AssertCameOutOfSight(r.Events, where); AssertWentOutOfSight(r.Events, where); AssertGoodCompany(r, where);
      }
    }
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
    // On to the finish, with a hitch now and then (physics takes 0.1 s, the wall clock 0.5 s) and a frame that moves nobody: the bots are
    // timed on the race's wall clock, as the human is, so each crosses the line between the clock's last reading and this one.
    var go = _t.GetUtcNow() - TimeSpan.FromSeconds(s.Tick(0).Race!.ElapsedS); double was = 0; var timed = new HashSet<int>();
    RideSnapshot? fin = null;
    for (int n = 0; fin is null; n++) {
      Assert.True(n < 100_000, "the race never finished");
      _t.Advance(TimeSpan.FromMilliseconds(n % 50 == 49 ? 500 : 100)); b.Emit();
      var r = s.Tick(n % 37 == 36 ? 0 : 0.1); var clock = (_t.GetUtcNow() - go).TotalSeconds; // now and then a frame that moves nobody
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
      Assert.All(d.Pack.Bots, b => Assert.InRange(b.ProgressM, -10, 0));                          // on the grid, behind the line
      Assert.DoesNotContain(d.Pack.Bots, b => b.LateralM == 1.5 && b.ProgressM > -6);            // and none between the camera and the human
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

  // On an out-and-back the road behind the start line is the way back in: a grid there would stand across the turn, facing the human. It
  // goes ahead of the line, the same way as the human, the main line clear in front of them; everyone is level on race distance, and each
  // bot finishes only once it has ridden the race's distance from its own slot.
  [Fact] public void Race_Grid_OutAndBack_AheadOfTheLine_AndFair() {
    var t = OutAndBack.Value; var me = new Profile(75, 178, 240); var h0 = t.Sample(0).HeadingRad;
    foreach (var size in BotRace.FieldSizes) {
      var d = new BotDirector(BotMode.Race, size, fieldSize: size); d.Start(t, me, new PhysicsConstants());
      Assert.All(d.Pack.Bots, b => Assert.InRange(b.ProgressM, 0, 10));                                       // ahead of the line
      Assert.All(d.Pack.Bots, b => Assert.True(Math.Cos(t.Sample(b.ProgressM).HeadingRad - h0) > 0.99));    // facing the human's way
      Assert.DoesNotContain(d.Pack.Bots, b => b.LateralM == 1.5 && b.ProgressM is > -6 and < 6);              // nobody in front of or behind the human in their line
      Assert.Contains(d.Pack.Bots, b => b.ProgressM > 0);
      Assert.All(d.Race!.Standings, e => Assert.Equal(0, e.ProgressM));                                        // level on race distance
    }
    { // a 9-rider race to the line: each bot crosses its own finish, the lap plus its start ahead
      var d = new BotDirector(BotMode.Race, 9, fieldSize: 9); d.Start(t, me, new PhysicsConstants());
      var race = new GhostRace(1, t.LengthM, null, GhostIndex.Empty(), "BOTS"); var h = new Human(75, new());
      var start = d.Pack.Bots.ToDictionary(b => b.Id, b => b.ProgressM); var was = new Dictionary<int, double>(start); var done = new HashSet<int>();
      for (int i = 0; d.Race!.Standings.Any(e => e.FinishS is null); i++) {
        Assert.True(i < 60_000, "the race never finished");
        h.Ride(0.95 * me.FtpW, t.GradeAheadPct(h.ProgressM), d.Pack.HumanSaving);
        var rs = race.Tick(Dt, h.ProgressM, 90); var at = t.Sample(h.ProgressM);
        d.Step(Dt, h.State, at.E, at.N, rs);
        foreach (var e in d.Race!.Standings.Where(e => !e.IsHuman && e.FinishS is not null && done.Add(e.Id))) {
          var p = d.Pack.Bots.Single(b => b.Id == e.Id).ProgressM; var line = t.LengthM + start[e.Id];
          Assert.True(was[e.Id] < line && p >= line, $"{e.Name} started {start[e.Id]:0.0} m up and was timed between {was[e.Id]:0.0} and {p:0.0} m");
        }
        foreach (var b in d.Pack.Bots) was[b.Id] = b.ProgressM;
      }
    }
  }

  // The real routes: both out-and-backs need their grid ahead of the turnaround.
  [LondonData] public void Race_Grid_OnTheLondonRoutes() {
    foreach (var id in new[] { "regents-park-outer-circle", "hyde-park-loop", "regents-hyde-park", "hyde-park-corner-charing-cross", "ealing-broadway-trafalgar-square" }) {
      var t = London.Track(id); var d = new BotDirector(BotMode.Race, 1, fieldSize: 9); d.Start(t, new Profile(), new PhysicsConstants());
      var ahead = id is "hyde-park-corner-charing-cross" or "ealing-broadway-trafalgar-square";
      Assert.All(d.Pack.Bots, b => Assert.InRange(b.ProgressM, ahead ? 0 : -10, ahead ? 10 : 0));
    }
  }

  // Either side of a hairpin (the out-and-back's far end, 2 km in) riders are across the road from each other: a bot 4 m round the turn
  // gives a bot or the human coming up to it no draft, and doesn't steer the human out, though it is just ahead along the route. Without
  // the route's headings, it would.
  [Fact] public void Hairpin_NoDraftNoSteer_AcrossTheTurn() {
    var t = OutAndBack.Value; var rng = new Random(1);
    foreach (var headings in new[] { true, false }) {
      var pack = new BotPack(t.Plan, t.LengthM, 1) { HeadingAt = headings ? p => t.Sample(p).HeadingRad : null };
      pack.Add(BotCast.Make(rng, 3), 2004, 0, 8); // round the turn, coming back
      pack.Step(Dt, new RiderState(0, 1999, 1.5, 10, 1), _ => 0); // the human 1 m short of the turn, closing at 2 m/s
      Assert.Equal(headings, pack.HumanSaving == 0); Assert.Equal(headings, pack.HumanLateralM == 1.5);
      var bots = new BotPack(t.Plan, t.LengthM, 1) { HeadingAt = headings ? p => t.Sample(p).HeadingRad : null };
      bots.Add(BotCast.Make(rng, 3), 2004, 0, 8); var up = bots.Add(BotCast.Make(rng, 3), 1999, 0, 8);
      bots.Step(Dt, new RiderState(0, 0, 1.5, 0, 0), _ => 0); // the human away off the route
      Assert.Equal(headings, up.Saving == 0);
      // Coming up on a slower wheel short of the turn, the human steers out into the next lane: a bot in it round the turn doesn't block it.
      var round = new BotPack(t.Plan, t.LengthM, 1) { HeadingAt = headings ? p => t.Sample(p).HeadingRad : null };
      round.Add(BotCast.Make(rng, 3), 1994, 0, 8); round.Add(BotCast.Make(rng, 3), 2001, 1, 8);
      round.Step(Dt, new RiderState(0, 1990, 1.5, 10, 1), _ => 0);
      Assert.Equal(headings, round.HumanLateralM < 1.5);
      output.WriteLine($"headings {headings}: the human's saving {pack.HumanSaving:0.00}, steered to {pack.HumanLateralM:0.000} m; the bot's saving {up.Saving:0.00};" +
        $" out round a wheel to {round.HumanLateralM:0.000} m");
    }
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
    var partial = Directory.GetFiles(_dir, "*.partial.csv").Single(); var lines = File.ReadAllLines(partial);
    Assert.EndsWith(";bots=group", lines[0]);
    // Whatever the header says, the recovered flag is one of the four: "RACE" reads "race", anything unknown "off".
    foreach (var (header, flag) in new[] { ("group", "group"), ("RACE", "race"), ("nonsense", "off") }) {
      var dir = Directory.CreateDirectory(Path.Combine(_dir, header)).FullName;
      File.WriteAllLines(Path.Combine(dir, Path.GetFileName(partial)), [lines[0].Replace("bots=group", "bots=" + header), .. lines.Skip(1)]);
      var side = JsonSerializer.Deserialize<RideSidecar>(File.ReadAllBytes(RideRecorder.RecoverPartials(dir).Single().SidecarPath), Camel)!;
      Assert.Equal(flag, side.Bots);
    }
  }

  [Fact] public void Session_ReusedDirector_OpensNothing() {
    // A director runs one ride: a second session with it throws before it opens anything.
    var track = RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r"); var d = new BotDirector(BotMode.Company, 1);
    using (new RideSession(NewBike(), null, track, new Profile(), new PhysicsConstants(), Path.Combine(_dir, "first"), _t, bots: d)) { }
    var again = Path.Combine(_dir, "again");
    Assert.Throws<InvalidOperationException>(() => new RideSession(NewBike(), null, track, new Profile(), new PhysicsConstants(), again, _t, bots: d));
    Assert.False(Directory.Exists(again)); // no partial left open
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
      // A real allocation shows in every pass; the runtime (tiering, the tests running beside this one) can put a few KB on this thread
      // once (seen in a full run), so a pass that shows any is run again, up to twice (as RiderListTests and NetworkLifeTests do).
      long steady = 0; int counted = 0;
      for (var pass = 0; pass < 3 && (pass == 0 || steady != 0); pass++) {
        steady = 0; counted = 0;
        for (int i = 0; i < 1000; i++) {      // the ticks where nobody came or went
          var was = Cast(); var bytes = One();
          if (Cast() == was) { steady += bytes; counted++; }
        }
      }
      Assert.True(counted > 500, $"{mode}: too few steady ticks");
      Assert.Equal(0, steady);
    }
  }
}
