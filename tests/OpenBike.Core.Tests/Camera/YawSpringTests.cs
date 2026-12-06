using OpenBike.Core.Camera;

namespace OpenBike.Core.Tests.Camera;

public class YawSpringTests {
  const double Deg = Math.PI / 180, SmoothS = YawSpring.ChaseSmoothS, MaxRate = 90 * Deg, MaxAccel = 240 * Deg, Speed = 9;

  // A synthetic road in BNG metres heading north, then turning by turnDeg (positive = right, clockwise) at d = 100 m: round an arc of
  // radiusM (0 = a polyline vertex, the sharpest an OSM corner gets), then straight on. Returns (E, N, heading) at distance d.
  static Func<double, (double E, double N, double H)> Road(double turnDeg, double radiusM) {
    var turn = turnDeg * Deg; var arc = Math.Abs(turn) * radiusM; var side = Math.Sign(turn);
    return d => {
      if (d <= 100) return (0, d, 0);
      if (d <= 100 + arc) { // centre to the right (a right turn) or left of the vertex
        var a = (d - 100) / radiusM * side;
        return (side * radiusM * (1 - Math.Cos(a)), 100 + radiusM * Math.Sin(Math.Abs(a)), a);
      }
      var (e0, n0) = (side * radiusM * (1 - Math.Cos(turn)), 100 + radiusM * Math.Sin(Math.Abs(turn)));
      var s = d - 100 - arc;
      return (e0 + s * Math.Sin(turn), n0 + s * Math.Cos(turn), turn);
    };
  }

  // Rides the road at Speed with these frame times; each frame the camera aims along the chord LookAhead.AheadM ahead (the rider's
  // heading when that chord is too short). Returns (time, yaw unwrapped from the start) per frame.
  static List<(double T, double Yaw)> Ride(Func<double, (double E, double N, double H)> road, IEnumerable<double> frames, double fromM = 60) {
    var spring = YawSpring.Chase();
    double d = fromM, t = 0, unwrapped = 0, last = 0; var log = new List<(double, double)>();
    foreach (var dt in frames.Prepend(0)) {
      d += Speed * dt; t += dt;
      var p = road(d); var a = road(d + LookAhead.AheadM(Speed, SmoothS));
      var yaw = spring.Step(LookAhead.Bearing(p.E, p.N, a.E, a.N, p.H), dt);
      unwrapped += Math.IEEERemainder(yaw - last, Math.Tau); last = yaw;
      log.Add((t, unwrapped));
    }
    return log;
  }

  static IEnumerable<double> Fps(double fps, double seconds = 12) => Enumerable.Repeat(1 / fps, (int)Math.Round(seconds * fps));

  static IEnumerable<double> Jittered(int seed, double seconds = 12) {
    var r = new Random(seed); var t = 0.0;
    while (t < seconds) { var dt = 1 / 200.0 + r.NextDouble() * (1 / 25.0 - 1 / 200.0); t += dt; yield return dt; }
  }

  static double At(List<(double T, double Yaw)> log, double t) {
    var i = log.FindIndex(x => x.T >= t);
    if (i <= 0) return log[Math.Max(i, 0)].Yaw;
    var (a, b) = (log[i - 1], log[i]);
    return a.Yaw + (b.Yaw - a.Yaw) * (t - a.T) / (b.T - a.T);
  }

  [Theory]
  [InlineData(90, 0)] [InlineData(90, 8)] [InlineData(-90, 0)] [InlineData(-77, 0)]
  public void NinetyDegreeTurn_NoOvershoot_Monotone(double turnDeg, double radiusM) {
    var log = Ride(Road(turnDeg, radiusM), Fps(60));
    var s = Math.Sign(turnDeg);
    for (var i = 1; i < log.Count; i++) Assert.True(s * (log[i].Yaw - log[i - 1].Yaw) >= -1e-9, $"turned back at {log[i].T:0.00} s");
    Assert.True(log.Max(x => s * x.Yaw) <= Math.Abs(turnDeg) * Deg + 1e-9, $"overshot to {log.Max(x => s * x.Yaw) / Deg:0.00} deg");
    Assert.Equal(turnDeg * Deg, log[^1].Yaw, 3);
  }

  [Theory]
  [InlineData(180, 4)] [InlineData(-174, 3)] [InlineData(180, 0)]
  public void HundredEightyDegreeTurn_ReachesTheNewHeading_NoOvershoot(double turnDeg, double radiusM) {
    var log = Ride(Road(turnDeg, radiusM), Fps(60));
    var s = Math.Sign(log[^1].Yaw); // a turn in place (radius 0) may swing either way
    Assert.Equal(Math.Abs(turnDeg) * Deg, Math.Abs(log[^1].Yaw), 3);
    for (var i = 1; i < log.Count; i++) Assert.True(s * (log[i].Yaw - log[i - 1].Yaw) >= -1e-9, $"turned back at {log[i].T:0.00} s");
    Assert.True(log.Max(x => s * x.Yaw) <= Math.Abs(turnDeg) * Deg + 1e-9);
  }

  [Theory]
  [InlineData(90, 0)] [InlineData(180, 0)] [InlineData(180, 4)] [InlineData(-174, 3)]
  public void YawRate_NeverExceedsTheBound(double turnDeg, double radiusM) {
    foreach (var frames in new[] { Fps(60), Fps(20), Fps(144), Jittered(7) }) {
      var log = Ride(Road(turnDeg, radiusM), frames);
      for (var i = 1; i < log.Count; i++) {
        var rate = Math.Abs(log[i].Yaw - log[i - 1].Yaw) / (log[i].T - log[i - 1].T);
        Assert.True(rate <= MaxRate * (1 + 1e-9), $"{rate / Deg:0.0} deg/s at {log[i].T:0.00} s");
      }
    }
  }

  [Theory]
  [InlineData(90, 0)] [InlineData(-77, 0)] [InlineData(180, 4)]
  public void FrameRateIndependent(double turnDeg, double radiusM) {
    var road = Road(turnDeg, radiusM);
    var reference = Ride(road, Fps(240));
    foreach (var frames in new[] { Fps(20), Fps(30), Fps(60), Fps(144), Jittered(1), Jittered(2) }) {
      var log = Ride(road, frames);
      for (var t = 0.5; t < 11.9; t += 0.1)
        Assert.True(Math.Abs(At(log, t) - At(reference, t)) < 0.3 * Deg, $"{(At(log, t) - At(reference, t)) / Deg:0.00} deg off at {t:0.0} s");
    }
  }

  [Theory]
  [InlineData(180, 0)] [InlineData(90, 0)] [InlineData(-174, 3)]
  public void TurnRate_EasesIn_ButBrakingOnTheWayInIsFree(double turnDeg, double radiusM) {
    // A U-turn in place flips the target 180 degrees in one frame: the swing still starts gently. Every frame's change of rate away from
    // zero is within the bound (a change toward zero, braking on the way in, may be harder).
    foreach (var frames in new[] { Fps(60), Fps(20), Jittered(3) }) {
      var log = Ride(Road(turnDeg, radiusM), frames); double was = 0, dtWas = 0;
      for (var i = 1; i < log.Count; i++) {
        var dt = log[i].T - log[i - 1].T; var rate = (log[i].Yaw - log[i - 1].Yaw) / dt;
        // frame means: the rate at each frame's middle, (dtWas + dt) / 2 apart
        if (Math.Abs(rate) > Math.Abs(was)) Assert.True(Math.Abs(rate - was) <= MaxAccel * (dtWas + dt) / 2 * 1.0001 + 1e-9, $"{(rate - was) / dt / Deg:0} deg/s^2 at {log[i].T:0.00} s");
        (was, dtWas) = (rate, dt);
      }
    }
  }

  [Fact] public void WrapsTheShortWay() {
    var s = new YawSpring(SmoothS, MaxRate);
    s.Step(179 * Deg, 0);
    for (var i = 0; i < 300; i++) {
      var y = s.Step(-179 * Deg, 1 / 60.0);
      Assert.True(Math.Abs(y) > 178 * Deg, $"went the long way: {y / Deg:0.0} deg"); // never back through 0
    }
    Assert.Equal(-179, s.Yaw / Deg, 2);
  }

  [Fact] public void FirstStep_SnapsToTarget_ThenHoldsOnBadInput() {
    var s = new YawSpring(SmoothS, MaxRate);
    Assert.Equal(1.2, s.Step(1.2, 0.016), 12); // the ride's first frame: no swing in from 0
    Assert.Equal(0, s.Rate);
    Assert.Equal(1.2, s.Step(double.NaN, 0.016), 12);
    Assert.Equal(1.2, s.Step(0, 0), 12); // no time, no move
  }

  [Fact] public void SteadyArc_MatchesTheRoadHeading() {
    // A 30 m radius bend at 9 m/s: the chord's lead and the spring's lag cancel, so the camera looks along the road.
    const double R = 30; var spring = new YawSpring(SmoothS, MaxRate);
    (double E, double N, double H) P(double d) => (R - R * Math.Cos(d / R), R * Math.Sin(d / R), d / R);
    double d = 0, worst = 0;
    for (var i = 0; i < 600; i++) {
      d += Speed / 60; var p = P(d); var a = P(d + LookAhead.AheadM(Speed, SmoothS));
      var yaw = spring.Step(LookAhead.Bearing(p.E, p.N, a.E, a.N, p.H), 1 / 60.0);
      if (i > 240) worst = Math.Max(worst, Math.Abs(Math.IEEERemainder(yaw - p.H, Math.Tau)));
    }
    Assert.True(worst < 1 * Deg, $"{worst / Deg:0.00} deg off the road");
  }

  [Fact] public void Bearing_ClockwiseFromNorth_FallsBackWhenTooShort() {
    Assert.Equal(Math.PI / 2, LookAhead.Bearing(0, 0, 10, 0, 0), 12); // east
    Assert.Equal(Math.PI, Math.Abs(LookAhead.Bearing(0, 0, 0, -10, 0)), 12); // south
    Assert.Equal(0.7, LookAhead.Bearing(0, 0, 0.3, 0.2, 0.7), 12); // under a metre: the fallback
    Assert.Equal(6, LookAhead.AheadM(1, SmoothS)); // walking pace: the shortest look-ahead
    Assert.Equal(25, LookAhead.AheadM(40, SmoothS)); // downhill sprint: the longest
    Assert.Equal(2 * SmoothS * 12, LookAhead.AheadM(12, SmoothS), 12);
  }
}
