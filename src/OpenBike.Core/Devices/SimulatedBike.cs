namespace OpenBike.Core.Devices;

public sealed class SimulatedBike(TimeProvider time) : IBikeConnector {
  ITimer? _timer;

  public LinkState State { get; private set; }
  public BikeLimits Limits { get; } = new();
  public int Watts { get; set; }
  public double? LastGradePct { get; private set; }
  public int GradeCommands { get; private set; }
  public int? LastTargetPowerW { get; private set; }
  public int PowerCommands { get; private set; }
  /// <summary>Opt-in (e2e): each ERG target also becomes <see cref="Watts"/>, as a rider holding ERG would.</summary>
  public bool FollowTarget { get; set; }
  public event Action<BikeReading>? Reading;
  public event Action<LinkState>? StateChanged;

  public void Emit() => Reading?.Invoke(new(time.GetUtcNow().UtcDateTime, Watts, Watts > 0 ? 85 : 0, 50));

  public void SimulateLink(LinkState s) { State = s; StateChanged?.Invoke(s); }

  public Task ConnectAsync(CancellationToken ct) {
    _timer ??= time.CreateTimer(_ => Emit(), null, TimeSpan.FromMilliseconds(500), TimeSpan.FromMilliseconds(500));
    SimulateLink(LinkState.Connected);
    return Task.CompletedTask;
  }

  public Task<bool> SetGradeAsync(double gradePct, CancellationToken ct) { LastGradePct = gradePct; GradeCommands++; return Task.FromResult(true); }
  public Task<bool> SetTargetPowerAsync(int watts, CancellationToken ct) {
    LastTargetPowerW = watts; PowerCommands++;
    if (FollowTarget) Watts = watts;
    return Task.FromResult(true);
  }

  public ValueTask DisposeAsync() { _timer?.Dispose(); return ValueTask.CompletedTask; }
}
