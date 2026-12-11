using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class NearCameraTests {
  // A car's box: 1.8 m wide (x), 1.5 m tall (y), 4.5 m long (z), centred over the road.
  static readonly Vector3 Min = new(-0.9f, 0, -2.25f), Max = new(0.9f, 1.5f, 2.25f);

  [Fact] public void Clearance_IsTheDistanceToTheBox() {
    Assert.Equal(0, NearCamera.Clearance(new(0, 1, 0), Min, Max));              // inside
    Assert.Equal(0.6, NearCamera.Clearance(new(1.5f, 1, 0), Min, Max), 5);       // beside it, level with its side
    Assert.Equal(0.3, NearCamera.Clearance(new(0, 1.8f, 1), Min, Max), 5);       // over its roof
    Assert.Equal(0.5, NearCamera.Clearance(new(1.2f, 1, -2.65f), Min, Max), 5);  // off a corner: 0.3 and 0.4 m
  }

  [Fact] public void Transparency_FadesAVehicleTheCameraComesUpAgainst() {
    Assert.Equal(0f, NearCamera.Transparency(5));
    Assert.Equal(0f, NearCamera.Transparency(NearCamera.FadeM));
    Assert.Equal(NearCamera.MaxTransparency, NearCamera.Transparency(NearCamera.SeeThroughM), 3);
    Assert.Equal(NearCamera.MaxTransparency, NearCamera.Transparency(0), 3);   // the camera inside it
    // the chase camera passing a parked car on the straight: its line 0.6 m from the car's side (TrafficPlan.ParkM)
    var parked = TrafficPlan.ParkM - TrafficPlan.CarHalfM - TrafficPlan.RiderLeftM;
    Assert.InRange(NearCamera.Transparency(parked), 0.5f, NearCamera.MaxTransparency);
    float was = 1;
    for (double d = 0; d < 3; d += 0.01) {
      var t = NearCamera.Transparency(d);
      Assert.True(t <= was, $"{d}: {t} after {was}"); was = t;
      Assert.True(Math.Abs(t * 20 - Math.Round(t * 20)) < 1e-4, $"{d}: {t}");   // 0.05 steps
    }
  }
}
