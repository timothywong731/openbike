namespace OpenBike.Core.Camera;

/// <summary>A yaw (radians; a heading, clockwise from north, as TrackSample.HeadingRad) that follows a target as a critically damped
/// spring, so it never overshoots a turn and never snaps: each frame is split into sub-steps of at most 1/120 s, each solved exactly
/// (the target moving linearly from the last frame's to this one's across the frame), so the result hardly depends on the frame rate.
/// The yaw rate is bounded by <paramref name="maxRateRadS"/> (a U-turn swings round at that rate), and it changes by at most
/// <paramref name="maxAccelRadS2"/> (a U-turn's target flips in one frame: the swing eases in, and a camera turning the other way eases
/// out first), except slowing down on the way in to the target, which is never limited: so neither bound can add an overshoot. Angles wrap at ±π; the spring goes the short way round.</summary>
/// <param name="smoothS">The spring's time scale: critically damped at ω = 2 / smoothS (a step is ~90 % done after 2 × smoothS).</param>
public sealed class YawSpring(double smoothS, double maxRateRadS, double maxAccelRadS2 = double.PositiveInfinity) {
  const double StepS = 1.0 / 120, Deg = Math.PI / 180;
  double _target; bool _init;

  /// <summary>The chase camera's: smoothS 0.6 s (LookAhead.AheadM's), at most 90 deg/s, speeding up by at most 240 deg/s².</summary>
  public static YawSpring Chase() => new(ChaseSmoothS, 90 * Deg, 240 * Deg);
  public const double ChaseSmoothS = 0.6;
  /// <summary>The first-person view's: quicker (0.3 s, 120 deg/s, 480 deg/s²), aimed AheadM(speed, 0.3) ahead.</summary>
  public static YawSpring FirstPerson() => new(FirstPersonSmoothS, 120 * Deg, 480 * Deg);
  public const double FirstPersonSmoothS = 0.3;
  /// <summary>The rider's (and the bike's) drawn heading: 0.15 s toward the chord RiderAheadM ahead, 240 deg/s, 1200 deg/s², so the
  /// avatar rounds a polyline corner instead of snapping round it (and 2 m sideways with its lane).</summary>
  public static YawSpring Rider() => new(0.15, 240 * Deg, 1200 * Deg);
  public const double RiderAheadM = 3;

  public double Yaw { get; private set; }
  /// <summary>Radians per second (positive = clockwise).</summary>
  public double Rate { get; private set; }

  /// <summary>Moves toward <paramref name="target"/> over <paramref name="dtS"/> and returns the yaw. The first call snaps to the target
  /// (a ride starts looking down the road); a non-finite target or no time holds still.</summary>
  public double Step(double target, double dtS) {
    if (!double.IsFinite(target)) return Yaw;
    if (!_init) { (Yaw, _target, Rate, _init) = (Wrap(target), Wrap(target), 0, true); return Yaw; }
    if (!(dtS > 0) || !double.IsFinite(dtS)) return Yaw;
    var moved = Wrap(target - _target);
    int n = (int)Math.Ceiling(dtS / StepS); double h = dtS / n, w = 2 / smoothS, e = Math.Exp(-w * h), maxStep = maxRateRadS * h;
    for (var i = 1; i <= n; i++) {
      // x(t) = goal + (c1 + c2 t) e^(-wt), the exact critically damped motion toward a goal held over the sub-step
      double goal = _target + moved * i / n, c1 = Wrap(Yaw - goal), c2 = Rate + w * c1;
      double x = (c1 + c2 * h) * e, v = (c2 - w * (c1 + c2 * h)) * e, step = x - c1;
      var braking = Rate * c1 < 0 && v * Rate >= 0 && Math.Abs(v) < Math.Abs(Rate); // slowing down on the way in: never limited
      if (!braking && Math.Abs(v - Rate) > maxAccelRadS2 * h) { v = Rate + Math.CopySign(maxAccelRadS2 * h, v - Rate); step = (Rate + v) / 2 * h; }
      Yaw = Wrap(Yaw + Math.Clamp(step, -maxStep, maxStep)); // the bounds only slow the swing: they can't add an overshoot
      Rate = Math.Clamp(v, -maxRateRadS, maxRateRadS);
    }
    _target = Wrap(target);
    return Yaw;
  }

  /// <summary>An angle in (-π, π].</summary>
  public static double Wrap(double rad) => Math.IEEERemainder(rad, Math.Tau);
}

/// <summary>Where the chase camera aims: along the chord to a point ahead on the rider's way, which turns before the road does.</summary>
public static class LookAhead {
  /// <summary>How far ahead to aim: 2 × smoothS × speed (6–25 m). On a steady bend the chord leads the road's heading by half the bend
  /// over it, which is just what the spring lags (smoothS × the turn rate), so the camera looks straight down the road; into a corner
  /// it starts turning about 2 × smoothS before the rider does.</summary>
  public static double AheadM(double speedMps, double smoothS) => Math.Clamp(2 * smoothS * speedMps, 6, 25);

  /// <summary>The bearing (clockwise from north) from (e0, n0) to (e1, n1); <paramref name="fallback"/> when they are under
  /// <paramref name="minM"/> apart (a U-turn in place folds the chord back on itself).</summary>
  public static double Bearing(double e0, double n0, double e1, double n1, double fallback, double minM = 1) {
    double de = e1 - e0, dn = n1 - n0;
    return de * de + dn * dn < minM * minM ? fallback : Math.Atan2(de, dn);
  }
}
