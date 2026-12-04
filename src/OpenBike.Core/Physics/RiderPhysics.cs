namespace OpenBike.Core.Physics;

public sealed class RiderPhysics {
  readonly double _m; readonly PhysicsConstants _c;
  double _slopeGradePct = double.NaN, _slope; // the grade's trigonometry, kept while the grade holds (bots ask several times a tick)
  RiderPhysics(double riderMassKg, PhysicsConstants c, double v0) { _m = riderMassKg + c.BikeMassKg; _c = c; SpeedMps = v0; }

  public static RiderPhysics WithSpeed(double riderMassKg, PhysicsConstants c, double v0) => new(riderMassKg, c, v0);
  public double SpeedMps { get; private set; }

  /// <summary>Energy update (no division by speed, so stable at v=0). Returns the new speed.</summary>
  /// <param name="cdaFactor">Multiplies the drag area: 1 - the draft saving (1 = clear air, as before drafting existed).</param>
  public double Step(double powerW, double gradePct, double dtS, double cdaFactor = 1) {
    if (!double.IsFinite(powerW) || !double.IsFinite(gradePct) || !(dtS > 0) || !double.IsFinite(dtS) || !(cdaFactor >= 0) || !double.IsFinite(cdaFactor)) return SpeedMps;
    var e = Math.Max(0.5 * _m * SpeedMps * SpeedMps + ((1 - _c.DrivetrainLoss) * powerW - Resist(SpeedMps, gradePct, cdaFactor)) * dtS, 0);
    return SpeedMps = Math.Sqrt(2 * e / _m);
  }

  /// <summary>The power that takes the rider from <paramref name="fromMps"/> to <paramref name="toMps"/> in one <see cref="Step"/> of
  /// <paramref name="dtS"/>: its inverse, negative for braking. From = to gives the steady power at that speed.</summary>
  public double PowerFor(double fromMps, double toMps, double gradePct, double dtS, double cdaFactor = 1) =>
    (0.5 * _m * (toMps * toMps - fromMps * fromMps) / dtS + Resist(fromMps, gradePct, cdaFactor)) / (1 - _c.DrivetrainLoss);

  // Resistance power. Floor on v here only: resist is proportional to v, so from rest gravity would never start a downhill roll.
  double Resist(double speedMps, double gradePct, double cdaFactor) {
    if (gradePct != _slopeGradePct) { var th = Math.Atan(gradePct / 100); _slope = Math.Sin(th) + _c.Crr * Math.Cos(th); _slopeGradePct = gradePct; }
    var v = Math.Max(speedMps, 0.01);
    return v * (_m * _c.Gravity * _slope + 0.5 * _c.AirDensity * _c.CdA * cdaFactor * v * v);
  }
}
