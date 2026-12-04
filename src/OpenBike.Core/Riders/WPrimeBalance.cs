namespace OpenBike.Core.Riders;

/// <summary>Skiba's W' balance: the store of work above critical power. Above CP it falls by (P - CP) dt; at or below CP the deficit
/// decays with Skiba's 2012 time constant, re-evaluated every step. It never goes below 0: <see cref="MaxPowerW"/> caps the power.</summary>
public sealed class WPrimeBalance(double cpW, double capacityJ) {
  public double CpW { get; } = cpW;
  public double CapacityJ { get; } = capacityJ;
  public double BalanceJ { get; private set; } = capacityJ;
  public double Fraction => BalanceJ / CapacityJ;

  /// <summary>Skiba 2012: tau = 546 e^(-0.01 (CP - P)) + 316 s.</summary>
  public static double TauS(double cpW, double powerW) => 546 * Math.Exp(-0.01 * (cpW - powerW)) + 316;

  /// <summary>The most power a step of <paramref name="dtS"/> can take without the balance going below 0.</summary>
  public double MaxPowerW(double dtS) => CpW + BalanceJ / dtS;

  public void Step(double powerW, double dtS) {
    if (powerW > CpW) BalanceJ = Math.Max(BalanceJ - (powerW - CpW) * dtS, 0);
    else BalanceJ = CapacityJ - (CapacityJ - BalanceJ) * Math.Exp(-dtS / TauS(CpW, powerW));
  }
}
