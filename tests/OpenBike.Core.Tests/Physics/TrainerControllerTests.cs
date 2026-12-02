using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Physics;

namespace OpenBike.Core.Tests.Physics;

public class TrainerControllerTests {
  [Fact] public async Task Sim_FirstCallSends_SmallChangesSkipped_RateLimited() {
    var t = new FakeTimeProvider(); var b = new SimulatedBike(t); var c = new TrainerController(b, t) { DifficultyPct = 50 };
    await c.UpdateSimAsync(6, default); Assert.Equal(3.0, b.LastGradePct);
    t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(6.1, default); Assert.Equal(3.0, b.LastGradePct); // Δ 0.05 < 0.1
    await c.UpdateSimAsync(8, default); Assert.Equal(4.0, b.LastGradePct);
    t.Advance(TimeSpan.FromMilliseconds(200)); await c.UpdateSimAsync(10, default); Assert.Equal(4.0, b.LastGradePct); // < 500 ms
  }
  [Fact] public async Task Grade_ClampedToBikeLimits() { var t = new FakeTimeProvider(); var b = new SimulatedBike(t);
    var c = new TrainerController(b, t) { DifficultyPct = 100 };
    await c.UpdateSimAsync(30, default); Assert.Equal(25.0, b.LastGradePct);
    t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(-20, default); Assert.Equal(-10.0, b.LastGradePct); }
  [Fact] public async Task Resends_AfterReconnect() { var t = new FakeTimeProvider(); var b = new SimulatedBike(t); var c = new TrainerController(b, t);
    await c.UpdateSimAsync(4, default); t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(4, default); Assert.Equal(1, b.GradeCommands);
    b.SimulateLink(LinkState.Disconnected); b.SimulateLink(LinkState.Connected); await c.UpdateSimAsync(4, default); Assert.Equal(2, b.GradeCommands); }
}
