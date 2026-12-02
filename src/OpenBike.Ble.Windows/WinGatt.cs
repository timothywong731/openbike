using OpenBike.Core.Devices;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;
using Windows.Storage.Streams;

namespace OpenBike.Ble.Windows;

/// <summary>Shared WinRT GATT plumbing for the connectors.</summary>
internal static class WinGatt {
  public static async Task<BluetoothLEDevice> OpenAsync(ulong address) =>
    await BluetoothLEDevice.FromBluetoothAddressAsync(address) ?? throw new IOException($"Device {address:X12} not found.");

  /// <summary>Uncached discovery, retried up to 3x because Windows sometimes returns an empty/partial list.</summary>
  public static async Task<GattDeviceService?> GetServiceAsync(BluetoothLEDevice dev, Guid id, CancellationToken ct) {
    for (var attempt = 0; attempt < 3; attempt++) {
      ct.ThrowIfCancellationRequested();
      var r = await dev.GetGattServicesForUuidAsync(id, BluetoothCacheMode.Uncached);
      if (r.Status == GattCommunicationStatus.Success && r.Services.Count > 0) return r.Services[0];
      await Task.Delay(500, ct);
    }
    return null;
  }

  public static async Task<GattCharacteristic?> GetCharAsync(GattDeviceService svc, Guid id) {
    var r = await svc.GetCharacteristicsForUuidAsync(id, BluetoothCacheMode.Uncached);
    return r.Status == GattCommunicationStatus.Success && r.Characteristics.Count > 0 ? r.Characteristics[0] : null;
  }

  public static async Task SubscribeAsync(GattCharacteristic c, bool indicate) {
    var st = await c.WriteClientCharacteristicConfigurationDescriptorAsync(
      indicate ? GattClientCharacteristicConfigurationDescriptorValue.Indicate : GattClientCharacteristicConfigurationDescriptorValue.Notify);
    if (st != GattCommunicationStatus.Success) throw new IOException($"CCCD write failed for {c.Uuid}: {st}");
  }

  public static async Task<byte[]?> ReadAsync(GattCharacteristic c) {
    var r = await c.ReadValueAsync(BluetoothCacheMode.Uncached);
    return r.Status == GattCommunicationStatus.Success ? Bytes(r.Value) : null;
  }

  public static byte[] Bytes(IBuffer b) { var a = new byte[b.Length]; DataReader.FromBuffer(b).ReadBytes(a); return a; }

  public static IBuffer Buffer(byte[] data) { var w = new DataWriter(); w.WriteBytes(data); return w.DetachBuffer(); }

  /// <summary>Holding a session with MaintainConnection stops Windows idle-closing the link.</summary>
  public static async Task<GattSession> OpenSessionAsync(BluetoothLEDevice dev) {
    var s = await GattSession.FromDeviceIdAsync(dev.BluetoothDeviceId);
    s.MaintainConnection = true;
    return s;
  }

  /// <summary>Waits for the OS-maintained link to come (back) up; throws IOException on timeout.</summary>
  public static async Task WaitConnectedAsync(BluetoothLEDevice dev, TimeSpan timeout, CancellationToken ct) {
    var end = DateTime.UtcNow + timeout;
    while (dev.ConnectionStatus != BluetoothConnectionStatus.Connected) {
      if (DateTime.UtcNow >= end) throw new IOException("Device not connected (waiting for the OS to re-attach).");
      await Task.Delay(250, ct);
    }
  }

  public static LinkState Map(BluetoothConnectionStatus s) => s == BluetoothConnectionStatus.Connected ? LinkState.Connected : LinkState.Disconnected;
}
