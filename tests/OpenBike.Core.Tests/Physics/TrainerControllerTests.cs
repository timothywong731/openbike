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

  static (FakeTimeProvider t, SimulatedBike b, TrainerController c) Make(double diff = 100) { var t = new FakeTimeProvider(); var b = new SimulatedBike(t); return (t, b, new TrainerController(b, t) { DifficultyPct = diff }); }
  [Fact] public async Task Interval_499NotSent_500Sent() { var (t, b, c) = Make();
    await c.UpdateSimAsync(1, default); t.Advance(TimeSpan.FromMilliseconds(499)); await c.UpdateSimAsync(5, default); Assert.Equal(1, b.GradeCommands);
    t.Advance(TimeSpan.FromMilliseconds(1)); await c.UpdateSimAsync(5, default); Assert.Equal(2, b.GradeCommands); Assert.Equal(5.0, b.LastGradePct); }
  [Fact] public async Task Delta_ExactlyPoint1_Sent() { var (t, b, c) = Make();
    await c.UpdateSimAsync(3.0, default); t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(3.1, default); Assert.Equal(2, b.GradeCommands); Assert.Equal(3.1, b.LastGradePct); }
  [Fact] public async Task NaN_SendsNothing() { var (t, b, c) = Make();
    await c.UpdateSimAsync(double.NaN, default); Assert.Equal(0, b.GradeCommands);
    await c.UpdateSimAsync(2, default); t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(double.NaN, default); Assert.Equal(1, b.GradeCommands); }
  [Fact] public async Task DifficultyChange_AppliesOnNextSend() { var (t, b, c) = Make(50);
    await c.UpdateSimAsync(8, default); c.DifficultyPct = 100; t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(8, default); Assert.Equal(8.0, b.LastGradePct); }

  sealed class FailingBike : IBikeConnector {
    public bool Ok, Throw, Cancel; public int Calls;
    public LinkState State => LinkState.Connected; public BikeLimits Limits { get; } = new();
    public event Action<BikeReading>? Reading { add { } remove { } }
    public event Action<LinkState>? StateChanged { add { } remove { } }
    public Task ConnectAsync(CancellationToken ct) => Task.CompletedTask;
    public Task<bool> SetGradeAsync(double g, CancellationToken ct) { Calls++; if (Cancel) throw new OperationCanceledException(); if (Throw) throw new IOException(); return Task.FromResult(Ok); }
    public Task<bool> SetTargetPowerAsync(int w, CancellationToken ct) => Task.FromResult(true);
    public ValueTask DisposeAsync() => ValueTask.CompletedTask;
  }
  [Theory] [InlineData(false)] [InlineData(true)]
  public async Task FailedSend_RetriesOnlyAfterInterval(bool throws) {
    var t = new FakeTimeProvider(); var b = new FailingBike { Throw = throws }; var c = new TrainerController(b, t);
    await c.UpdateSimAsync(4, default); Assert.Equal(1, b.Calls); Assert.Null(c.LastSentPct);
    t.Advance(TimeSpan.FromMilliseconds(499)); await c.UpdateSimAsync(4, default); Assert.Equal(1, b.Calls);
    t.Advance(TimeSpan.FromMilliseconds(1)); b.Throw = false; b.Ok = true; await c.UpdateSimAsync(4, default); Assert.Equal(2, b.Calls); Assert.Equal(2.0, c.LastSentPct);
    t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(4, default); Assert.Equal(2, b.Calls); }
  [Fact] public async Task Cancellation_Propagates_AndRetriesAfterInterval() {
    var t = new FakeTimeProvider(); var b = new FailingBike { Cancel = true }; var c = new TrainerController(b, t);
    await Assert.ThrowsAsync<OperationCanceledException>(() => c.UpdateSimAsync(4, default)); Assert.Null(c.LastSentPct);
    t.Advance(TimeSpan.FromMilliseconds(500)); b.Cancel = false; b.Ok = true; await c.UpdateSimAsync(4, default); Assert.Equal(2.0, c.LastSentPct); }
  [Fact] public async Task Dispose_StopsReconnectResend() { var (t, b, c) = Make();
    await c.UpdateSimAsync(4, default); t.Advance(TimeSpan.FromSeconds(1)); c.Dispose();
    b.SimulateLink(LinkState.Disconnected); b.SimulateLink(LinkState.Connected);
    await c.UpdateSimAsync(4, default); Assert.Equal(1, b.GradeCommands); }

  sealed class SlowBike : IBikeConnector {
    public TaskCompletionSource<bool> Gate = new(); public int Calls, Concurrent, MaxConcurrent;
    public LinkState State => LinkState.Connected; public BikeLimits Limits { get; } = new();
    public event Action<BikeReading>? Reading { add { } remove { } }
    public event Action<LinkState>? StateChanged { add { } remove { } }
    public Task ConnectAsync(CancellationToken ct) => Task.CompletedTask;
    public async Task<bool> SetGradeAsync(double g, CancellationToken ct) { Calls++; MaxConcurrent = Math.Max(MaxConcurrent, ++Concurrent); try { return await Gate.Task; } finally { Concurrent--; } }
    public Task<bool> SetTargetPowerAsync(int w, CancellationToken ct) => Task.FromResult(true);
    public ValueTask DisposeAsync() => ValueTask.CompletedTask;
  }
  [Fact] public async Task OverlappingCalls_OnlyOneInFlight_NoException() {
    var t = new FakeTimeProvider(); var b = new SlowBike(); var c = new TrainerController(b, t);
    var first = c.UpdateSimAsync(4, default);
    for (int i = 0; i < 5; i++) { t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(8 + i, default); }
    Assert.Equal(1, b.Calls); b.Gate.SetResult(true); await first;
    Assert.Equal(1, b.MaxConcurrent); Assert.Equal(2.0, c.LastSentPct);
    t.Advance(TimeSpan.FromSeconds(1)); await c.UpdateSimAsync(10, default); Assert.Equal(2, b.Calls); }
}
