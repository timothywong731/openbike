namespace OpenBike.Core.Devices;

public sealed class SimulatedHeartRate(SimulatedBike bike, TimeProvider time) : IHeartRateConnector {
  ITimer? _timer;

  public LinkState State { get; private set; }
  public event Action<HeartRateReading>? Reading;
  public event Action<LinkState>? StateChanged;

  public void Emit() => Reading?.Invoke(new(time.GetUtcNow().UtcDateTime, 90 + bike.Watts / 4));

  public Task ConnectAsync(CancellationToken ct) {
    _timer ??= time.CreateTimer(_ => Emit(), null, TimeSpan.FromSeconds(1), TimeSpan.FromSeconds(1));
    State = LinkState.Connected; StateChanged?.Invoke(State);
    return Task.CompletedTask;
  }

  public ValueTask DisposeAsync() { _timer?.Dispose(); return ValueTask.CompletedTask; }
}
