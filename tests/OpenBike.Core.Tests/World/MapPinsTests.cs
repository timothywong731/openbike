using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class MapPinsTests
{
    // 1 px a metre, centred on (1000, 2000) in a 200 x 100 view: (e, n) is at (e - 900, 2050 - n) on screen.
    static readonly MapView View = new(1000, 2000, 1, 200, 100);
    static readonly Destination[] Pins = [
        new("a", "A", 1000, 2000, 3, null),  // (100, 50)
        new("b", "B", 1010, 2000, 1, null),  // (110, 50)
        new("c", "C", 900, 2040, 2, null),   // (0, 10)
    ];

    [Fact]
    public void HitTestPicksTheNearestPinInReach()
    {
        Assert.Equal(0, MapPins.HitTest(Pins, View, 102, 50));
        Assert.Equal(1, MapPins.HitTest(Pins, View, 108, 51));
        Assert.Equal(2, MapPins.HitTest(Pins, View, 3, 12));
    }

    [Fact]
    public void HitTestMissesBeyondTheRadiusAndSlop()
    {
        Assert.Equal(-1, MapPins.HitTest(Pins, View, 150, 90));
        Assert.Equal(-1, MapPins.HitTest(Pins, View, 110, 50 + MapPins.RadiusPx(1) + 6.5)); // B is small
        Assert.Equal(0, MapPins.HitTest(Pins, View, 100, 50 + MapPins.RadiusPx(3) + 5.5));  // A is large
    }

    [Fact]
    public void HitTestPrefersTheMoreImportantOnATie()
    {
        Destination[] same = [new("x", "X", 1000, 2000, 1, null), new("y", "Y", 1000, 2000, 3, null)];
        Assert.Equal(1, MapPins.HitTest(same, View, 100, 50));
    }

    [Fact]
    public void ImportantPinsAreLargerAndNamedSooner()
    {
        Assert.True(MapPins.RadiusPx(3) > MapPins.RadiusPx(2) && MapPins.RadiusPx(2) > MapPins.RadiusPx(1));
        Assert.True(MapPins.Named(3, 1));
        Assert.False(MapPins.Named(2, 1));
        Assert.True(MapPins.Named(2, 3));
        Assert.False(MapPins.Named(1, 6));
    }
}
