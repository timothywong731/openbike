using Microsoft.Extensions.Time.Testing;
using OpenBike.Core.Devices;

namespace OpenBike.Core.Tests.Devices;

public class ReconnectLoopTests {
  [Fact] public async Task ReconnectLoopTests_BackoffSchedule() { // 1,2,4,8,15,15 s; stops once Connected
    var t = new FakeTimeProvider(); var calls = new List<TimeSpan>(); var start = t.GetUtcNow();
    using var loop = new ReconnectLoop(_ => { calls.Add(t.GetUtcNow() - start); return Task.CompletedTask; }, t);
    loop.OnStateChanged(LinkState.Disconnected);
    foreach (var s in new[] { 1, 2, 4, 8, 15, 15 }) { t.Advance(TimeSpan.FromSeconds(s)); await Task.Yield(); }
    Assert.Equal(new[] { 1, 3, 7, 15, 30, 45 }, calls.Select(c => (int)c.TotalSeconds));
    loop.OnStateChanged(LinkState.Connected); t.Advance(TimeSpan.FromSeconds(60)); Assert.Equal(6, calls.Count);
  }
}
