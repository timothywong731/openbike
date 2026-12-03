using OpenBike.Ble.Windows;
using OpenBike.Core.Devices;

namespace OpenBike;

/// <summary>Composition root for platform types: the only game file that references OpenBike.Ble.Windows.</summary>
public static class Platform {
  public static IDeviceScanner CreateScanner() => new WinBleScanner();
  public static IBikeConnector CreateBike(ulong address) => new WinFtmsBike(address);
  public static IHeartRateConnector CreateHeartRate(ulong address, LinkPreset linkPreset) => new WinHeartRate(address, linkPreset);
}
