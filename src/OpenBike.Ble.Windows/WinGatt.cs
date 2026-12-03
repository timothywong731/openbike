using OpenBike.Core.Devices;
using OpenBike.Core.Diagnostics;
using System.Diagnostics;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;
using Windows.Foundation.Metadata;
using Windows.Storage.Streams;

namespace OpenBike.Ble.Windows;

/// <summary>Shared WinRT GATT plumbing for the connectors.</summary>
internal static class WinGatt {
  public static async Task<BluetoothLEDevice> OpenAsync(ulong address, string tag) {
    var t0 = Stopwatch.GetTimestamp();
    var d = await BluetoothLEDevice.FromBluetoothAddressAsync(address);
    DiagLog.Write($"{tag} FromBluetoothAddress {(d is null ? "returned null" : $"ok name='{d.Name}' status={d.ConnectionStatus} paired={d.DeviceInformation.Pairing.IsPaired}")} in {Stopwatch.GetElapsedTime(t0).TotalMilliseconds:F0}ms");
    if (d is not null) { LogPresets(); if (d.ConnectionStatus == BluetoothConnectionStatus.Connected) LogLinkParams(d, tag, "at open: link already up"); }
    return d ?? throw new IOException($"Device {address:X12} not found.");
  }

  /// <summary>
  /// Uncached discovery, retried up to 3x because Windows sometimes returns an empty/partial list.
  /// <paramref name="cachedFirst"/> (re-attach after a drop: services don't change) tries the Windows cache once first, which needs no radio traffic.
  /// </summary>
  public static async Task<GattDeviceService?> GetServiceAsync(BluetoothLEDevice dev, Guid id, bool cachedFirst, CancellationToken ct, string tag) {
    if (cachedFirst) {
      try {
        var c = await dev.GetGattServicesForUuidAsync(id, BluetoothCacheMode.Cached);
        DiagLog.Write($"{tag} service {id} cached discovery: status={c.Status} count={c.Services.Count}");
        if (c.Status == GattCommunicationStatus.Success && c.Services.Count > 0) return c.Services[0];
      } catch (Exception e) { DiagLog.Write($"{tag} service {id} cached discovery threw {e.GetType().Name} {e.Message}; going uncached"); }
    }
    for (var attempt = 0; attempt < 3; attempt++) {
      ct.ThrowIfCancellationRequested();
      var r = await dev.GetGattServicesForUuidAsync(id, BluetoothCacheMode.Uncached);
      DiagLog.Write($"{tag} service {id} discovery attempt {attempt + 1}/3: status={r.Status} count={r.Services.Count} protocolError={r.ProtocolError}");
      if (r.Status == GattCommunicationStatus.Success && r.Services.Count > 0) return r.Services[0];
      await Task.Delay(500, ct);
    }
    return null;
  }

  public static async Task<GattCharacteristic?> GetCharAsync(GattDeviceService svc, Guid id, string tag, bool cachedFirst = false) {
    static GattCharacteristic? First(GattCharacteristicsResult r) => r.Status == GattCommunicationStatus.Success && r.Characteristics.Count > 0 ? r.Characteristics[0] : null;
    if (cachedFirst) {
      try { if (First(await svc.GetCharacteristicsForUuidAsync(id, BluetoothCacheMode.Cached)) is { } c) return c; }
      catch (Exception e) { DiagLog.Write($"{tag} characteristic {id} cached lookup threw {e.GetType().Name} {e.Message}; going uncached"); }
    }
    var r = await svc.GetCharacteristicsForUuidAsync(id, BluetoothCacheMode.Uncached);
    if (First(r) is null) DiagLog.Write($"{tag} characteristic {id} not available: status={r.Status} count={r.Characteristics.Count} protocolError={r.ProtocolError}{(r.Status == GattCommunicationStatus.AccessDenied ? " (another app/process holds the service)" : "")}");
    return First(r);
  }

  public static async Task SubscribeAsync(GattCharacteristic c, bool indicate, string tag) {
    var st = await c.WriteClientCharacteristicConfigurationDescriptorAsync(
      indicate ? GattClientCharacteristicConfigurationDescriptorValue.Indicate : GattClientCharacteristicConfigurationDescriptorValue.Notify);
    DiagLog.Write($"{tag} CCCD write {c.Uuid} ({(indicate ? "indicate" : "notify")}): {st}");
    if (st != GattCommunicationStatus.Success) throw new IOException($"CCCD write failed for {c.Uuid}: {st}");
  }

  public static async Task<byte[]?> ReadAsync(GattCharacteristic c) {
    var r = await c.ReadValueAsync(BluetoothCacheMode.Uncached);
    return r.Status == GattCommunicationStatus.Success ? Bytes(r.Value) : null;
  }

  public static byte[] Bytes(IBuffer b) { var a = new byte[b.Length]; DataReader.FromBuffer(b).ReadBytes(a); return a; }

  public static IBuffer Buffer(byte[] data) { var w = new DataWriter(); w.WriteBytes(data); return w.DetachBuffer(); }

  /// <summary>Holding a session with MaintainConnection stops Windows idle-closing the link.</summary>
  public static async Task<GattSession> OpenSessionAsync(BluetoothLEDevice dev, string tag) {
    var s = await GattSession.FromDeviceIdAsync(dev.BluetoothDeviceId);
    s.SessionStatusChanged += (_, a) => DiagLog.Write($"{tag} GattSession.SessionStatusChanged status={a.Status} error={a.Error}");
    s.MaintainConnection = true;
    DiagLog.Write($"{tag} MaintainConnection set (={s.MaintainConnection}) sessionStatus={s.SessionStatus} canMaintain={s.CanMaintainConnection}");
    return s;
  }

  /// <summary>Waits for the OS-maintained link to come (back) up; throws IOException on timeout.</summary>
  public static async Task WaitConnectedAsync(BluetoothLEDevice dev, TimeSpan timeout, CancellationToken ct, string tag) {
    var t0 = Stopwatch.GetTimestamp(); var end = DateTime.UtcNow + timeout;
    while (dev.ConnectionStatus != BluetoothConnectionStatus.Connected) {
      if (DateTime.UtcNow >= end) { DiagLog.Write($"{tag} WaitConnected timed out after {timeout.TotalSeconds}s (status={dev.ConnectionStatus})"); throw new IOException("Device not connected (waiting for the OS to re-attach)."); }
      await Task.Delay(250, ct);
    }
    DiagLog.Write($"{tag} WaitConnected ok after {Stopwatch.GetElapsedTime(t0).TotalMilliseconds:F0}ms");
  }

  // Windows 11 link-parameter APIs (UniversalApiContract 14). Units: interval 1.25 ms, link (supervision) timeout 10 ms.
  public static readonly bool HasLinkParams = ApiInformation.IsMethodPresent("Windows.Devices.Bluetooth.BluetoothLEDevice", "RequestPreferredConnectionParameters");
  static int _presetsLogged;

  static string Fmt(BluetoothLEPreferredConnectionParameters p) =>
    $"interval {p.MinConnectionInterval * 1.25:0.##}-{p.MaxConnectionInterval * 1.25:0.##}ms latency {p.ConnectionLatency} linkTimeout {p.LinkTimeout * 10}ms (raw {p.MinConnectionInterval}/{p.MaxConnectionInterval}/{p.ConnectionLatency}/{p.LinkTimeout})";

  static void LogPresets() {
    if (!HasLinkParams) { if (Interlocked.Exchange(ref _presetsLogged, 1) == 0) DiagLog.Write("link-parameter APIs not present (needs Windows 11)"); return; }
    if (Interlocked.Exchange(ref _presetsLogged, 1) != 0) return;
    try {
      DiagLog.Write($"preset Balanced: {Fmt(BluetoothLEPreferredConnectionParameters.Balanced)}");
      DiagLog.Write($"preset PowerOptimized: {Fmt(BluetoothLEPreferredConnectionParameters.PowerOptimized)}");
      DiagLog.Write($"preset ThroughputOptimized: {Fmt(BluetoothLEPreferredConnectionParameters.ThroughputOptimized)}");
    } catch (Exception e) { DiagLog.Write($"presets unavailable: {e.GetType().Name} {e.Message}"); }
  }

  static string Phy(BluetoothLEConnectionPhyInfo i) => i.IsUncoded2MPhy ? "2M" : i.IsUncoded1MPhy ? "1M" : i.IsCodedPhy ? "coded" : "?";

  /// <summary>Diagnostics only: the link's current interval / latency / supervision timeout and PHY. Never throws.</summary>
  public static void LogLinkParams(BluetoothLEDevice dev, string tag, string when) {
    if (!HasLinkParams) return;
    try {
      var p = dev.GetConnectionParameters(); var phy = dev.GetConnectionPhy();
      DiagLog.Write($"{tag} link params ({when}): interval {p.ConnectionInterval * 1.25:0.##}ms latency {p.ConnectionLatency} linkTimeout {p.LinkTimeout * 10}ms (raw {p.ConnectionInterval}/{p.ConnectionLatency}/{p.LinkTimeout}) phy tx={Phy(phy.TransmitInfo)} rx={Phy(phy.ReceiveInfo)}");
    } catch (Exception e) { DiagLog.Write($"{tag} link params ({when}) unavailable: {e.GetType().Name} {e.Message}"); }
  }

  public static LinkState Map(BluetoothConnectionStatus s) => s == BluetoothConnectionStatus.Connected ? LinkState.Connected : LinkState.Disconnected;
}

/// <summary>
/// One connector's preferred-link-parameters request (Windows 11; presets logged once per run: Balanced 30-60 ms / latency 0 / 4 s,
/// PowerOptimized 90-180 ms / 0 / 6 s, ThroughputOptimized 15 ms / 0 / 2 s). <see cref="Request"/> runs on every attach: the request is per
/// connection (DeviceNotAvailable without one), and the new one is made before the old is disposed so the preference never lapses.
/// <see cref="OnChanged"/> re-issues it when the device moves the interval above the preset's max (the Instinct goes to 480 ms ~10 s after
/// connecting when nothing holds it), at most once per 10 s. Never throws: a refusal is logged and the connector carries on.
/// Locked: attach runs under the connector's gate, ConnectionParametersChanged doesn't.
/// </summary>
internal sealed class LinkPrefs(LinkPreset preset, string tag) {
  static readonly TimeSpan ReissueEvery = TimeSpan.FromSeconds(10);
  readonly object _lock = new();
  BluetoothLEPreferredConnectionParametersRequest? _req;
  long _lastReissue; // Stopwatch ticks, 0 = never

  static BluetoothLEPreferredConnectionParameters? Params(LinkPreset p) => p switch {
    LinkPreset.Balanced => BluetoothLEPreferredConnectionParameters.Balanced,
    LinkPreset.PowerOptimized => BluetoothLEPreferredConnectionParameters.PowerOptimized,
    LinkPreset.ThroughputOptimized => BluetoothLEPreferredConnectionParameters.ThroughputOptimized,
    _ => null,
  };

  /// <summary>Logs the baseline parameters, requests the preset (unless None), logs the status and the parameters right after.</summary>
  public void Request(BluetoothLEDevice dev) {
    if (!WinGatt.HasLinkParams) return;
    WinGatt.LogLinkParams(dev, tag, preset == LinkPreset.None ? "baseline; preset None, no request" : $"baseline, before {preset} request");
    if (Params(preset) is not { } p) return;
    lock (_lock) Issue(dev, p, releaseFirst: false, "requested");
    WinGatt.LogLinkParams(dev, tag, $"right after {preset} request");
  }

  /// <summary>ConnectionParametersChanged: logs, and re-issues the request (rate-limited) when the interval went above the preset's max.</summary>
  public void OnChanged(BluetoothLEDevice dev) {
    WinGatt.LogLinkParams(dev, tag, "changed");
    if (!WinGatt.HasLinkParams || Params(preset) is not { } p) return;
    try {
      var interval = dev.GetConnectionParameters().ConnectionInterval;
      if (interval <= p.MaxConnectionInterval) return;
      var what = $"interval {interval * 1.25:0.##}ms > {preset} max {p.MaxConnectionInterval * 1.25:0.##}ms";
      lock (_lock) {
        if (_lastReissue != 0 && Stopwatch.GetElapsedTime(_lastReissue) < ReissueEvery) {
          DiagLog.Write($"{tag} {what}: not re-requesting, last re-request {Stopwatch.GetElapsedTime(_lastReissue).TotalSeconds:F1}s ago"); return;
        }
        _lastReissue = Stopwatch.GetTimestamp();
        DiagLog.Write($"{tag} {what}: the device renegotiated, re-requesting");
        Issue(dev, p, releaseFirst: true, "re-requested"); // a fresh preference rather than a duplicate of the one just overridden
      }
    } catch (Exception e) { DiagLog.Write($"{tag} link params check failed: {e.GetType().Name} {e.Message}"); }
  }

  void Issue(BluetoothLEDevice dev, BluetoothLEPreferredConnectionParameters p, bool releaseFirst, string verb) { // under _lock
    try {
      if (releaseFirst) { _req?.Dispose(); _req = null; }
      var next = dev.RequestPreferredConnectionParameters(p);
      DiagLog.Write($"{tag} {verb} {preset} link params: {next.Status}");
      _req?.Dispose(); _req = next;
    } catch (Exception e) { DiagLog.Write($"{tag} {verb} {preset} link params failed: {e.GetType().Name} {e.Message}"); }
  }

  public void Release() { lock (_lock) { _req?.Dispose(); _req = null; } }
}
