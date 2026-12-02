using System.Diagnostics;
using OpenBike.Core.Devices;
using OpenBike.Core.Sensors;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;

namespace OpenBike.Ble.Windows;

/// <summary>
/// Holds the device + GATT session (MaintainConnection) for its whole lifetime so no other app can take the watch.
/// A drop only marks the link stale; when Windows re-attaches, services are rediscovered and the CCCD rewritten.
/// </summary>
public sealed class WinHeartRate(ulong address) : IHeartRateConnector {
  static readonly TimeSpan ConnectWait = TimeSpan.FromSeconds(10);

  readonly SemaphoreSlim _gate = new(1, 1); // serializes create / attach / dispose
  readonly object _stateLock = new();
  BluetoothLEDevice? _dev;
  GattSession? _session;
  GattDeviceService? _svc;
  GattCharacteristic? _hr;
  volatile bool _stale = true; // subscriptions don't reflect the current link
  volatile bool _disposed;
  LinkState _state;

  public LinkState State { get { lock (_stateLock) return _state; } }
  public event Action<HeartRateReading>? Reading;
  public event Action<LinkState>? StateChanged;

  void Set(LinkState s) { lock (_stateLock) { if (_state == s) return; _state = s; } StateChanged?.Invoke(s); }

  public async Task ConnectAsync(CancellationToken ct) {
    ObjectDisposedException.ThrowIf(_disposed, this);
    await _gate.WaitAsync(ct);
    try {
      if (_dev is null) {
        Set(LinkState.Connecting);
        try {
          _dev = await WinGatt.OpenAsync(address);
          _session = await WinGatt.OpenSessionAsync(_dev);
          _dev.ConnectionStatusChanged += OnConnectionStatus;
        } catch { Teardown(); Set(LinkState.Disconnected); throw; }
      }
    } finally { _gate.Release(); }

    try {
      await WinGatt.WaitConnectedAsync(_dev!, ConnectWait, ct);
      await EnsureAttachedAsync(ct);
    } catch { if (State == LinkState.Connecting) Set(LinkState.Disconnected); throw; }
  }

  async Task EnsureAttachedAsync(CancellationToken ct) {
    await _gate.WaitAsync(ct);
    try {
      if (_disposed || _dev is null) throw new ObjectDisposedException(nameof(WinHeartRate));
      if (State == LinkState.Connected && !_stale) return;
      Set(LinkState.Connecting);
      try {
        _stale = false;
        Detach();
        _svc = await WinGatt.GetServiceAsync(_dev, GattIds.HeartRate, ct) ?? throw new IOException("Heart Rate service not found.");
        _hr = await WinGatt.GetCharAsync(_svc, GattIds.HeartRateMeasurement) ?? throw new IOException("Heart Rate Measurement not found.");
        _hr.ValueChanged += OnHr;
        await WinGatt.SubscribeAsync(_hr, indicate: false);
        if (_stale) throw new IOException("Link dropped during attach.");
        Set(LinkState.Connected);
      } catch { _stale = true; Detach(); Set(LinkState.Disconnected); throw; }
    } finally { _gate.Release(); }
  }

  void OnConnectionStatus(BluetoothLEDevice d, object _) {
    if (_disposed) return;
    if (WinGatt.Map(d.ConnectionStatus) == LinkState.Disconnected) {
      _stale = true;
      if (State == LinkState.Connected) Set(LinkState.Disconnected); // the OS keeps retrying; objects are kept
    } else {
      _ = Task.Run(async () => { try { await EnsureAttachedAsync(CancellationToken.None); } catch (Exception e) { Debug.WriteLine($"HR re-attach failed: {e.Message}"); } });
    }
  }

  void OnHr(GattCharacteristic sender, GattValueChangedEventArgs e) {
    try { Reading?.Invoke(new(DateTime.UtcNow, HeartRateCodec.Parse(WinGatt.Bytes(e.CharacteristicValue)).Bpm)); }
    catch (FormatException ex) { Debug.WriteLine($"HR frame skipped: {ex.Message}"); }
  }

  /// <summary>Drops the service objects only; the device and session stay.</summary>
  void Detach() {
    if (_hr is not null) _hr.ValueChanged -= OnHr;
    _svc?.Dispose();
    _hr = null; _svc = null;
  }

  void Teardown() {
    Detach();
    if (_dev is not null) _dev.ConnectionStatusChanged -= OnConnectionStatus;
    _session?.Dispose(); _session = null;
    _dev?.Dispose(); _dev = null;
  }

  public async ValueTask DisposeAsync() {
    _disposed = true; // ponytail: an in-flight attach finishes (bounded) before teardown
    await _gate.WaitAsync();
    try { Teardown(); } finally { _gate.Release(); }
  }
}
