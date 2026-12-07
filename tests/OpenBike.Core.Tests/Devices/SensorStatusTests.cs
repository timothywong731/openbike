using OpenBike.Core.Devices;

namespace OpenBike.Core.Tests.Devices;

public class SensorStatusTests {
  [Fact] public void NoDeviceChosen_IsSearch() => Assert.Equal(SensorState.Search, SensorStatus.Of(null, false));

  [Fact] public void FollowsTheLink() {
    Assert.Equal(SensorState.Connected, SensorStatus.Of(LinkState.Connected, false));
    Assert.Equal(SensorState.Connecting, SensorStatus.Of(LinkState.Connecting, false));
    Assert.Equal(SensorState.Retrying, SensorStatus.Of(LinkState.Disconnected, false));
  }

  [Fact] public void NotFoundOnlyWhileDown() {
    Assert.Equal(SensorState.NotFound, SensorStatus.Of(LinkState.Disconnected, true));
    Assert.Equal(SensorState.NotFound, SensorStatus.Of(LinkState.Connecting, true));
    Assert.Equal(SensorState.Connected, SensorStatus.Of(LinkState.Connected, true));
  }

  [Fact] public void ReadingsGoStale() {
    var now = new DateTime(2026, 1, 1, 8, 0, 10, DateTimeKind.Utc);
    Assert.True(SensorStatus.Fresh(now.AddSeconds(-SensorStatus.StaleAfterS), now));
    Assert.False(SensorStatus.Fresh(now.AddSeconds(-SensorStatus.StaleAfterS - 0.1), now));
    Assert.False(SensorStatus.Fresh(default, now)); // never read
  }

  [Fact] public void Labels() {
    Assert.Equal("Connected", SensorStatus.Label(SensorState.Connected));
    Assert.Equal("Search", SensorStatus.Label(SensorState.Search));
    Assert.Equal("Connecting…", SensorStatus.Label(SensorState.Connecting));
    Assert.Equal("Not connected — retrying", SensorStatus.Label(SensorState.Retrying));
    Assert.Equal("Not found", SensorStatus.Label(SensorState.NotFound));
  }
}
