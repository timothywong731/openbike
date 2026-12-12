using OpenBike.Core.Devices;

namespace OpenBike.Core.Tests.Devices;

public class DeviceFilterTests {
  static readonly DiscoveredDevice Atom = new(1, "Wattbike Atom", AdvertisesFtms: true, AdvertisesHeartRate: false, Rssi: -60);
  static readonly DiscoveredDevice Tv = new(2, "Master TV", false, false, -40); // the owner's log: picked as the trainer, "FTMS service not found"
  static readonly DiscoveredDevice Strap = new(3, "HRM-Pro", false, true, -70);
  static readonly DiscoveredDevice Watch = new(4, "Instinct", false, true, -50);
  static readonly DiscoveredDevice Both = new(5, "Combo trainer", true, true, -80);
  static readonly DiscoveredDevice[] Found = [Atom, Tv, Strap, Watch, Both];

  [Fact]
  public void TrainerListHasOnlyFtmsDevicesStrongestFirst() =>
    Assert.Equal([Atom, Both], DeviceFilter.Visible(Found, bike: true, showAll: false));

  [Fact]
  public void HeartRateListHasOnlyHeartRateDevicesStrongestFirst() =>
    Assert.Equal([Watch, Strap, Both], DeviceFilter.Visible(Found, bike: false, showAll: false));

  [Fact]
  public void ShowAllListsEveryDeviceTheWantedKindFirst() {
    Assert.Equal([Atom, Both, Tv, Watch, Strap], DeviceFilter.Visible(Found, bike: true, showAll: true));
    Assert.Equal([Watch, Strap, Both, Tv, Atom], DeviceFilter.Visible(Found, bike: false, showAll: true));
  }

  [Fact]
  public void HiddenCountsWhatTheFilterLeftOut() {
    Assert.Equal(3, DeviceFilter.Hidden(Found, bike: true));
    Assert.Equal(2, DeviceFilter.Hidden(Found, bike: false));
  }
}
