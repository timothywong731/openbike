using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;

namespace OpenBike.Core.Tests.Devices;

public class SimulatedBikeTests {
  [Fact] public void Simulated_EmitsWattsAndCadence() {
    var t = new FakeTimeProvider(); var b = new SimulatedBike(t); BikeReading? r = null;
    b.Reading += x => r = x; b.Watts = 210; b.Emit();
    Assert.Equal(210, r!.Value.PowerW); Assert.Equal(85, r.Value.CadenceRpm);
    b.Watts = 0; b.Emit(); Assert.Equal(0, r.Value.CadenceRpm);
  }

  [Fact] public async Task Simulated_RecordsCommands() {
    var b = new SimulatedBike(new FakeTimeProvider());
    Assert.True(await b.SetGradeAsync(3.1, default)); Assert.Equal(3.1, b.LastGradePct); Assert.Equal(1, b.GradeCommands);
    Assert.True(await b.SetTargetPowerAsync(150, default)); Assert.Equal(150, b.LastTargetPowerW);
  }

  [Fact] public void SimulatedHr_FollowsWatts() {
    var t = new FakeTimeProvider(); var b = new SimulatedBike(t) { Watts = 200 };
    var h = new SimulatedHeartRate(b, t); int bpm = 0; h.Reading += x => bpm = x.Bpm; h.Emit();
    Assert.Equal(140, bpm);
  }
}
