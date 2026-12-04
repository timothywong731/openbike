namespace OpenBike.Core.Physics;

public sealed class RiderPhysics {
  readonly double _m; readonly PhysicsConstants _c;
  RiderPhysics(double riderMassKg, PhysicsConstants c, double v0) { _m = riderMassKg + c.BikeMassKg; _c = c; SpeedMps = v0; }

  public static RiderPhysics WithSpeed(double riderMassKg, PhysicsConstants c, double v0) => new(riderMassKg, c, v0);
  public double SpeedMps { get; private set; }

  /// <summary>Energy update (no division by speed, so stable at v=0). Returns the new speed.</summary>
  /// <param name="cdaFactor">Multiplies the drag area: 1 - the draft saving (1 = clear air, as before drafting existed).</param>
  public double Step(double powerW, double gradePct, double dtS, double cdaFactor = 1) {
    if (!double.IsFinite(powerW) || !double.IsFinite(gradePct) || !(dtS > 0) || !double.IsFinite(dtS) || !(cdaFactor >= 0) || !double.IsFinite(cdaFactor)) return SpeedMps;
    // Floor on v in the resistance term only: resist is proportional to v, so from rest gravity would never start a downhill roll.
    var v = Math.Max(SpeedMps, 0.01); var th = Math.Atan(gradePct / 100);
    var resist = v * (_m * _c.Gravity * (Math.Sin(th) + _c.Crr * Math.Cos(th)) + 0.5 * _c.AirDensity * _c.CdA * cdaFactor * v * v);
    var e = Math.Max(0.5 * _m * SpeedMps * SpeedMps + ((1 - _c.DrivetrainLoss) * powerW - resist) * dtS, 0);
    return SpeedMps = Math.Sqrt(2 * e / _m);
  }
}
