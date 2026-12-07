using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class VehicleFleetTests {
  [Theory]
  [InlineData(3, 0)]   // Low
  [InlineData(5, 1)]   // Medium
  [InlineData(8, 2)]   // High, Ultra
  public void Buses_ByDetail(int oncoming, int buses) => Assert.Equal(buses, VehicleFleet.Buses(oncoming));

  [Theory]
  [InlineData(8, 2)]
  [InlineData(5, 1)]
  [InlineData(3, 0)]
  [InlineData(0, 0)]
  public void Oncoming_BusesFirst_ThenACabInFour_TheRestCars(int n, int buses) {
    // RiderTraffic's bus slots are the first ones; the cabs mix in with the cars, the same pool every time for the same rng
    var models = VehicleFleet.Oncoming(n, buses, new Random(3));
    Assert.Equal(n, models.Length);
    Assert.All(models.Take(buses), m => Assert.Equal(VehicleFleet.Bus, m));
    var rest = models.Skip(buses).ToArray();
    Assert.Equal((rest.Length + 2) / 4, rest.Count(m => m == VehicleFleet.Cab));
    Assert.All(rest, m => Assert.True(m == VehicleFleet.Cab || VehicleFleet.Cars.Contains(m), m));
    Assert.Equal(models, VehicleFleet.Oncoming(n, buses, new Random(3)));
  }

  [Fact] public void Parked_CabsButNeverABus_Distant_Both() {
    Assert.Contains(VehicleFleet.Cab, VehicleFleet.Parked);
    Assert.DoesNotContain(VehicleFleet.Bus, VehicleFleet.Parked);
    Assert.Contains(VehicleFleet.Cab, VehicleFleet.Distant);
    Assert.Contains(VehicleFleet.Bus, VehicleFleet.Distant);
    Assert.All(VehicleFleet.Cars, c => Assert.Contains(c, VehicleFleet.Parked));
  }
}
