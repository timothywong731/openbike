using System.Diagnostics;
using OpenBike.Core.Devices;
using OpenBike.Core.Sensors;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;

namespace OpenBike.Ble.Windows;

public sealed class WinHeartRate(ulong address) : IHeartRateConnector {
  BluetoothLEDevice? _dev;
  GattSession? _session;
  GattDeviceService? _svc;
  GattCharacteristic? _hr;

  public LinkState State { get; private set; }
  public event Action<HeartRateReading>? Reading;
  public event Action<LinkState>? StateChanged;

  void Set(LinkState s) { if (State == s) return; State = s; StateChanged?.Invoke(s); }

  public async Task ConnectAsync(CancellationToken ct) {
    Teardown();
    Set(LinkState.Connecting);
    try {
      _dev = await WinGatt.OpenAsync(address);
      _session = await WinGatt.OpenSessionAsync(_dev);
      _dev.ConnectionStatusChanged += OnConnectionStatus;
      _svc = await WinGatt.GetServiceAsync(_dev, GattIds.HeartRate, ct) ?? throw new IOException("Heart Rate service not found.");
      _hr = await WinGatt.GetCharAsync(_svc, GattIds.HeartRateMeasurement) ?? throw new IOException("Heart Rate Measurement not found.");
      _hr.ValueChanged += OnHr;
      await WinGatt.SubscribeAsync(_hr, indicate: false);
      Set(LinkState.Connected);
    } catch { Teardown(); Set(LinkState.Disconnected); throw; }
  }

  void OnConnectionStatus(BluetoothLEDevice d, object _) { var s = WinGatt.Map(d.ConnectionStatus); if (s == LinkState.Disconnected && State == LinkState.Connected) Set(s); } // ignore the transient pre-connect "Disconnected"

  void OnHr(GattCharacteristic sender, GattValueChangedEventArgs e) {
    try { Reading?.Invoke(new(DateTime.UtcNow, HeartRateCodec.Parse(WinGatt.Bytes(e.CharacteristicValue)).Bpm)); }
    catch (FormatException ex) { Debug.WriteLine($"HR frame skipped: {ex.Message}"); }
  }

  void Teardown() {
    if (_hr is not null) _hr.ValueChanged -= OnHr;
    if (_dev is not null) _dev.ConnectionStatusChanged -= OnConnectionStatus;
    _session?.Dispose(); _session = null;
    _svc?.Dispose(); _dev?.Dispose();
    _hr = null; _svc = null; _dev = null;
  }

  public ValueTask DisposeAsync() { Teardown(); return ValueTask.CompletedTask; }
}
