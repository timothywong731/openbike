using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;
using OpenBike.Core.Physics;

namespace OpenBike.Core.Tests.Physics;

public class TrainerControllerErgTests {
  static (FakeTimeProvider t, SimulatedBike b, TrainerController c) Make() { var t = new FakeTimeProvider(); var b = new SimulatedBike(t); return (t, b, new TrainerController(b, t)); }
  static readonly TimeSpan Ms300 = TimeSpan.FromMilliseconds(300);

  [Fact] public async Task Erg_ClampsToLimitsAndStep() {
    var (t, b, c) = Make();
    await c.UpdateErgAsync(36, default); Assert.Equal(40, b.LastTargetPowerW);
    t.Advance(TimeSpan.FromSeconds(2)); await c.UpdateErgAsync(203, default); Assert.Equal(205, b.LastTargetPowerW);
    t.Advance(TimeSpan.FromSeconds(2)); await c.UpdateErgAsync(2500, default); Assert.Equal(2000, b.LastTargetPowerW); Assert.Equal(2000, c.LastSentW);
  }
  [Fact] public async Task Erg_RateLimits_SmallChanges_FastLargeChanges() {
    var (t, b, c) = Make();
    await c.UpdateErgAsync(200, default);
    t.Advance(TimeSpan.FromMilliseconds(500)); await c.UpdateErgAsync(205, default); Assert.Equal(1, b.PowerCommands);
    t.Advance(TimeSpan.FromMilliseconds(500)); await c.UpdateErgAsync(205, default); Assert.Equal(2, b.PowerCommands);
    t.Advance(Ms300); await c.UpdateErgAsync(235, default); Assert.Equal(3, b.PowerCommands); Assert.Equal(235, b.LastTargetPowerW);
    t.Advance(Ms300); await c.UpdateErgAsync(240, default); Assert.Equal(3, b.PowerCommands); // +5 W only
    t.Advance(TimeSpan.FromMilliseconds(200)); await c.UpdateErgAsync(255, default); Assert.Equal(4, b.PowerCommands); // +20 W after 500 ms
  }
  [Fact] public async Task Erg_ResendsAfterReconnect() {
    var (t, b, c) = Make();
    await c.UpdateErgAsync(200, default); t.Advance(TimeSpan.FromSeconds(2)); await c.UpdateErgAsync(200, default); Assert.Equal(1, b.PowerCommands);
    b.SimulateLink(LinkState.Disconnected); b.SimulateLink(LinkState.Connected);
    await c.UpdateErgAsync(200, default); Assert.Equal(2, b.PowerCommands);
  }
  [Fact] public async Task ModeSwitch_SimToErg_And_Back_ForcesSends() {
    var (t, b, c) = Make();
    await c.UpdateSimAsync(4, default); await c.UpdateErgAsync(200, default); Assert.Equal(1, b.PowerCommands); Assert.Equal(200, c.LastSentW);
    await c.UpdateSimAsync(4, default); Assert.Equal(2, b.GradeCommands); Assert.Null(c.LastSentW);
    await c.UpdateErgAsync(200, default); Assert.Equal(2, b.PowerCommands);
  }
}
