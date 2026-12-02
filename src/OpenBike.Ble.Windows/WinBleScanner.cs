using System.Runtime.CompilerServices;
using System.Threading.Channels;
using OpenBike.Core.Devices;
using OpenBike.Core.Sensors;
using Windows.Devices.Bluetooth.Advertisement;

namespace OpenBike.Ble.Windows;

public sealed class WinBleScanner : IDeviceScanner {
  public async IAsyncEnumerable<DiscoveredDevice> ScanAsync(TimeSpan duration, [EnumeratorCancellation] CancellationToken ct) {
    var ch = Channel.CreateUnbounded<DiscoveredDevice>();
    var seen = new Dictionary<ulong, DiscoveredDevice>();
    var watcher = new BluetoothLEAdvertisementWatcher { ScanningMode = BluetoothLEScanningMode.Active };
    watcher.Received += (_, a) => {
      var ad = a.Advertisement;
      var ftms = ad.ServiceUuids.Contains(GattIds.Ftms);
      var hr = ad.ServiceUuids.Contains(GattIds.HeartRate);
      lock (seen) {
        // Name and service UUIDs can arrive in separate packets (advert vs scan response): merge them.
        seen.TryGetValue(a.BluetoothAddress, out var prev);
        var name = ad.LocalName.Length > 0 ? ad.LocalName : prev?.Name ?? "";
        var d = new DiscoveredDevice(a.BluetoothAddress, name, ftms || prev?.AdvertisesFtms == true, hr || prev?.AdvertisesHeartRate == true, a.RawSignalStrengthInDBm);
        seen[a.BluetoothAddress] = d;
        if (name.Length > 0 && (prev is null || prev.Name != name || prev.AdvertisesFtms != d.AdvertisesFtms || prev.AdvertisesHeartRate != d.AdvertisesHeartRate))
          ch.Writer.TryWrite(d);
      }
    };
    watcher.Start();
    using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
    timeout.CancelAfter(duration);
    try {
      while (true) {
        try { if (!await ch.Reader.WaitToReadAsync(timeout.Token)) break; }
        catch (OperationCanceledException) { break; } // duration elapsed (or caller cancelled): end the scan quietly
        while (ch.Reader.TryRead(out var d)) yield return d;
      }
    } finally { watcher.Stop(); }
  }
}
