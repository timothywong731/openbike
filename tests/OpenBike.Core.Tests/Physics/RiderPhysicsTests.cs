using OpenBike.Core.Physics;

namespace OpenBike.Core.Tests.Physics;

public class RiderPhysicsTests {
  static double Run(double w, double g, double v0, double secs) {
    var r = RiderPhysics.WithSpeed(75, new(), v0); for (int i = 0; i < secs * 20; i++) r.Step(w, g, 0.05); return r.SpeedMps; }
  [Fact] public void Flat_200W_SteadyState() => Assert.InRange(Run(200, 0, 0, 300), 9.40, 9.50);
  [Fact] public void Climb5_300W_SteadyState() => Assert.InRange(Run(300, 5, 0, 300), 5.77, 5.87);
  [Fact] public void ZeroPower_Uphill_StopsWithoutRollingBack() { var v = Run(0, 5, 5, 30); Assert.Equal(0, v); Assert.False(double.IsNaN(v)); }
  [Fact] public void ZeroPower_Downhill_TerminalSpeed() => Assert.InRange(Run(0, -5, 0, 400), 13.7, 13.9);
  [Fact] public void Parse_NullOrInvalid_GivesDefaults() {
    Assert.Equal(new PhysicsConstants(), PhysicsConstants.Parse(null));
    Assert.Equal(new PhysicsConstants(), PhysicsConstants.Parse("{nope"));
    Assert.Equal(10, PhysicsConstants.Parse("{\"BikeMassKg\":10}").BikeMassKg);
  }
  [Fact] public void Step_BadInputs_LeaveSpeedUnchanged() {
    var r = RiderPhysics.WithSpeed(75, new(), 5);
    foreach (var (p, g, dt) in new (double, double, double)[] { (double.NaN, 0, 0.05), (200, double.NaN, 0.05), (200, 0, double.NaN), (200, 0, -0.05), (200, 0, 0), (double.PositiveInfinity, 0, 0.05) })
      Assert.Equal(5, r.Step(p, g, dt));
  }
}
