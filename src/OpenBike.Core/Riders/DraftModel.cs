using OpenBike.Core.Physics;

namespace OpenBike.Core.Riders;

/// <summary>Drafting: the share of air drag (CdA) a rider saves from the riders ahead, and how much of it the trainer feels in SIM.
/// The saving only ever applies as CdA x (1 - s) inside the rider physics: no speed or gradient terms.</summary>
public static class DraftModel {
  // The tunable constants, all in one place.
  const double MaxSaving = 0.33;    // straight behind one rider, wheels touching
  const double DecayM = 10;         // the saving falls by e every 10 m of gap
  public const double RangeM = 20;  // no draft from 20 m back
  const double WidthM = 0.5;        // lateral bell width: a gameplay width, wider than the physics
  public const double GroupCap = 0.46; const double GroupRatio = 0.6;
  const double CountTaperM = 5;     // a rider counts towards the group's n in full up to 15 m, fading to nothing at 20 m
  public const double BikeLengthM = 1.8; // wheel to wheel: the gap is the progress difference less this
  const double FeelTauS = 2, FeelRatePctPerS = 0.5;

  /// <summary>Saving behind one rider: 0.33 e^(-gap/10 m) for a wheel-to-wheel gap from 0 to 20 m, times the lateral bell
  /// e^(-(dy/0.5 m)^2 / 2). Overlapping wheels (gap below 0) are alongside, not ahead: no saving.</summary>
  public static double Saving(double gapM, double lateralM) =>
    gapM is >= 0 and < RangeM ? MaxSaving * Math.Exp(-gapM / DecayM) * Lateral(lateralM) : 0;

  static double Lateral(double dy) => Math.Exp(-(dy / WidthM) * (dy / WidthM) / 2);

  /// <summary>Saving for <paramref name="me"/> from riders going the same way within 20 m ahead (others in the span, and
  /// <paramref name="me"/> itself, are ignored): s = s1 with one rider in line, else 0.46 - (0.46 - s1) 0.6^(n-1), where s1 is the
  /// best single saving and each rider counts towards n by its lateral bell (1 in line, 0.32 one lane over) times a taper over its
  /// last 5 m of range, so a rider coming into range never steps the saving. The formula never passes 0.46. Progress differences wrap on a loop of <paramref name="loopLengthM"/> (0 = no wrap); no draft off the route.</summary>
  public static double Saving(ReadOnlySpan<RiderState> ahead, in RiderState me, double loopLengthM) {
    if (me.Dir == 0) return 0;
    double s1 = 0, n = 0;
    foreach (ref readonly var o in ahead) {
      if (o.Dir != me.Dir) continue;
      var d = (o.ProgressM - me.ProgressM) * me.Dir;
      if (loopLengthM > 0) d -= loopLengthM * Math.Floor(d / loopLengthM);
      var gap = d - BikeLengthM; var dy = o.LateralM - me.LateralM;
      if (gap is >= 0 and < RangeM) { var lat = Lateral(dy); s1 = Math.Max(s1, MaxSaving * Math.Exp(-gap / DecayM) * lat); n += lat * Math.Min(1, (RangeM - gap) / CountTaperM); }
    }
    return n <= 1 ? s1 : GroupCap - (GroupCap - s1) * Math.Pow(GroupRatio, n - 1);
  }

  /// <summary>The grade the saving takes off in SIM, in percent (positive): s ½ρ CdA v² / (m g) x 100. About 0.5 % at 30 km/h and
  /// 0.9 % at 40 km/h with s = 0.3 for 83 kg.</summary>
  /// <param name="massKg">System mass: the rider's weight plus the bike.</param>
  public static double FeltGradePct(double saving, double speedMps, double massKg, PhysicsConstants c) =>
    saving * 0.5 * c.AirDensity * c.CdA * speedMps * speedMps / (massKg * c.Gravity) * 100;

  /// <summary>One step of the felt grade towards <paramref name="targetPct"/>: a first-order lag (2 s) moving at most 0.5 % grade per
  /// second, so entering or leaving a wheel, or a flickering gap, never steps the trainer. Bad inputs hold the current value.</summary>
  public static double SmoothFelt(double currentPct, double targetPct, double dtS) {
    if (!double.IsFinite(targetPct) || !(dtS > 0) || !double.IsFinite(dtS)) return currentPct;
    var cap = FeelRatePctPerS * dtS;
    return currentPct + Math.Clamp((targetPct - currentPct) * (1 - Math.Exp(-dtS / FeelTauS)), -cap, cap);
  }
}
