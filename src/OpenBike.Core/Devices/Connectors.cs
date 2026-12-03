namespace OpenBike.Core.Devices;

public enum LinkState { Disconnected, Connecting, Connected }
public readonly record struct BikeReading(DateTime Utc, int PowerW, double CadenceRpm, double? BalanceLeftPct);
public readonly record struct HeartRateReading(DateTime Utc, int Bpm);
public sealed record BikeLimits(int MinPowerW = 40, int MaxPowerW = 2000, double MinGradePct = -10, double MaxGradePct = 25);
/// <summary>Windows 11 preferred BLE link parameters a connector requests; None = leave the link as Windows and the device negotiated it.</summary>
public enum LinkPreset { None, Balanced, PowerOptimized, ThroughputOptimized }

public static class LinkPresets {
  /// <summary>Lenient: case-insensitive name only; null, empty, numeric or unknown values give None.</summary>
  public static LinkPreset Parse(string? s) =>
    Enum.GetValues<LinkPreset>().FirstOrDefault(p => p.ToString().Equals(s?.Trim(), StringComparison.OrdinalIgnoreCase));
}

public sealed record DiscoveredDevice(ulong Address, string Name, bool AdvertisesFtms, bool AdvertisesHeartRate, short Rssi);

public interface IBikeConnector : IAsyncDisposable {
  LinkState State { get; }
  BikeLimits Limits { get; }
  event Action<BikeReading>? Reading;
  event Action<LinkState>? StateChanged;
  Task ConnectAsync(CancellationToken ct);
  Task<bool> SetGradeAsync(double gradePct, CancellationToken ct);
  Task<bool> SetTargetPowerAsync(int watts, CancellationToken ct);
}

public interface IHeartRateConnector : IAsyncDisposable {
  LinkState State { get; }
  event Action<HeartRateReading>? Reading;
  event Action<LinkState>? StateChanged;
  Task ConnectAsync(CancellationToken ct);
}

public interface IDeviceScanner {
  IAsyncEnumerable<DiscoveredDevice> ScanAsync(TimeSpan duration, CancellationToken ct);
}
