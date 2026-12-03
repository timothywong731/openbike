using OpenBike.Core.Diagnostics;

namespace OpenBike.Core.Devices;

public enum LinkState { Disconnected, Connecting, Connected }
public readonly record struct BikeReading(DateTime Utc, int PowerW, double CadenceRpm, double? BalanceLeftPct);
public readonly record struct HeartRateReading(DateTime Utc, int Bpm);
public sealed record BikeLimits(int MinPowerW = 40, int MaxPowerW = 2000, double MinGradePct = -10, double MaxGradePct = 25, int PowerStepW = 5);
/// <summary>Windows 11 preferred BLE link parameters a connector requests; None = leave the link as Windows and the device negotiated it.</summary>
public enum LinkPreset { None, Balanced, PowerOptimized, ThroughputOptimized }

public static class LinkPresets {
  /// <summary>
  /// HR default (task-17a A/B rides): with no request the Instinct renegotiated to a 480 ms interval ~10 s after connecting and dropped 10x
  /// in ~4.75 min; with PowerOptimized it held 180 ms / 6 s with no gaps.
  /// </summary>
  public const LinkPreset HrDefault = LinkPreset.PowerOptimized;

  /// <summary>Case-insensitive name ("None" = no request). Null/blank gives <paramref name="fallback"/>; anything else unknown (incl. numbers) too, with a logged warning.</summary>
  public static LinkPreset Parse(string? s, LinkPreset fallback) {
    if (string.IsNullOrWhiteSpace(s)) return fallback;
    foreach (var p in Enum.GetValues<LinkPreset>()) if (p.ToString().Equals(s.Trim(), StringComparison.OrdinalIgnoreCase)) return p;
    DiagLog.Write($"unknown link preset '{s}', using {fallback}");
    return fallback;
  }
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
