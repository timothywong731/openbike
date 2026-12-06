using OpenBike.Core.Camera;

namespace OpenBike.Core.Tests.Camera;

public class RideMotionTests {
  const double Deg = Math.PI / 180;
  static IEnumerable<double> Cranks => Enumerable.Range(0, 72).Select(i => i * 5 * Deg);

  [Fact] public void NoPedalling_NoBobOrRock() {
    foreach (var c in Cranks) {
      Assert.Equal(0, RideMotion.Bob(c, 0, 300));
      Assert.Equal(0, RideMotion.Rock(c, 0, 300)); // stopped with a crank at 3 o'clock: the bike stands upright
    }
  }

  [Fact] public void Bob_TwiceAPedalRevolution_GrowsWithPower_Bounded() {
    Assert.Equal(RideMotion.Bob(0.3, 90, 200), RideMotion.Bob(0.3 + Math.PI, 90, 200), 12); // each leg's stroke alike
    double Amp(double w) => Cranks.Max(c => Math.Abs(RideMotion.Bob(c, 90, w)));
    Assert.True(Amp(100) > 0.001);
    Assert.True(Amp(400) > Amp(100) * 1.5);
    Assert.Equal(Amp(400), Amp(1200), 12); // a sprint doesn't shake the view any further
    Assert.True(Amp(1200) <= RideMotion.MaxBobM + 1e-12);
    Assert.True(Cranks.Max(c => Math.Abs(RideMotion.Bob(c, 10, 300))) < Amp(300) / 2); // turning the pedals over slowly: it eases in
  }

  [Fact] public void Rock_FollowsTheCrank_Bounded() {
    // Once a revolution, toward the leg pushing down (crank 0 = right pedal at the top: at a quarter turn the right leg is pushing).
    Assert.True(RideMotion.Rock(Math.PI / 2, 90, 300) > 0);
    Assert.True(RideMotion.Rock(3 * Math.PI / 2, 90, 300) < 0);
    Assert.Equal(0, RideMotion.Rock(0, 90, 300), 12);
    Assert.True(RideMotion.Rock(Math.PI / 2, 90, 600) > RideMotion.Rock(Math.PI / 2, 90, 150));
    Assert.True(Cranks.Max(c => Math.Abs(RideMotion.Rock(c, 120, 2000))) <= RideMotion.MaxRockRad + 1e-12);
  }

  [Fact] public void Lean_IntoTheTurn_Bounded_ZeroOnStraight() {
    Assert.Equal(0, RideMotion.Lean(10, 0));
    Assert.True(RideMotion.Lean(10, 0.3) > 0); // a right turn (clockwise) leans right
    Assert.True(RideMotion.Lean(10, -0.3) < 0);
    Assert.Equal(Math.Atan(10 * 0.2 / 9.81), RideMotion.Lean(10, 0.2), 12); // the bike's real lean, a = v ω
    Assert.Equal(RideMotion.MaxLeanRad, RideMotion.Lean(15, 3)); // a U-turn at speed: capped
    Assert.Equal(-RideMotion.MaxLeanRad, RideMotion.Lean(15, -3));
    Assert.Equal(0, RideMotion.Lean(0, 1)); // turning on the spot: upright
  }
}
