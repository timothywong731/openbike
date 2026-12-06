namespace OpenBike.Core.Camera;

/// <summary>The rider's motion for the first-person view: the head's bob and the bike's rock with the pedal strokes (both grow with
/// power and ease in with cadence, so a stopped bike is still), and the lean into a turn. Crank 0 = right pedal at the top, increasing
/// forward then down (PackRender's angles). Roll is positive to the right.</summary>
public static class RideMotion {
  public const double MaxBobM = 0.009, MaxRockRad = 3 * Math.PI / 180, MaxLeanRad = 20 * Math.PI / 180;
  const double G = 9.81;

  // 0 at a standstill, full from 30 rpm.
  static double Pedalling(double cadenceRpm) => Math.Clamp(cadenceRpm / 30, 0, 1);
  // 1/3 at no power, full from 400 W.
  static double Effort(double powerW) => (1 + 2 * Math.Clamp(powerW / 400, 0, 1)) / 3;

  /// <summary>Metres up: twice a revolution (each leg's downstroke), 3 mm easy to 9 mm hard.</summary>
  public static double Bob(double crankRad, double cadenceRpm, double powerW) =>
    MaxBobM * Effort(powerW) * Pedalling(cadenceRpm) * Math.Sin(2 * crankRad);

  /// <summary>The bike's roll, radians: once a revolution, toward the leg pushing down, 1 to 3 degrees.</summary>
  public static double Rock(double crankRad, double cadenceRpm, double powerW) =>
    MaxRockRad * Effort(powerW) * Pedalling(cadenceRpm) * Math.Sin(crankRad);

  /// <summary>The lean that balances a turn: atan(v ω / g), into the turn (ω positive = clockwise = right), up to 20 degrees.</summary>
  public static double Lean(double speedMps, double yawRateRadS) => Math.Clamp(Math.Atan(speedMps * yawRateRadS / G), -MaxLeanRad, MaxLeanRad);
}
