using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class MapPinsTests
{
    [Fact]
    public void ImportantPinsAreLargerAndNamedSooner()
    {
        Assert.True(MapPins.RadiusPx(3) > MapPins.RadiusPx(2) && MapPins.RadiusPx(2) > MapPins.RadiusPx(1));
        Assert.True(MapPins.Named(3, 1));
        Assert.False(MapPins.Named(2, 1));
        Assert.True(MapPins.Named(2, 3));
        Assert.False(MapPins.Named(1, 6));
    }

    [Fact]
    public void OnlyThePrincipalPinsShowOnTheWholeMap()
    {
        Assert.True(MapPins.Shown(3, 1));
        Assert.False(MapPins.Shown(2, 1.5));
        Assert.True(MapPins.Shown(2, 2));
        Assert.False(MapPins.Shown(1, 3));
        Assert.True(MapPins.Shown(1, 4));
    }

    [Fact]
    public void ClusterGroupsCrowdedPointsUnderTheMostImportant()
    {
        (double, double, int)[] pts = [(0, 0, 1), (10, 0, 3), (100, 0, 2), (25, 0, 2)];
        var g = MapPins.Cluster(pts, 18);
        Assert.Equal(2, g.Length);
        Assert.Equal(1, g[0].Lead);
        Assert.Equal([1, 0, 3], g[0].Members); // 25 is 15 from the lead
        Assert.Equal(2, g[1].Lead);
        Assert.Equal([2], g[1].Members);
    }

    [Fact]
    public void ScreenHitTestPicksTheNearestMarkInReach()
    {
        (double, double, double)[] marks = [(0, 0, 5), (20, 0, 11)];
        Assert.Equal(1, MapPins.HitTest(marks, 14, 0));
        Assert.Equal(0, MapPins.HitTest(marks, 4, 0));
        Assert.Equal(-1, MapPins.HitTest(marks, 0, 40));
    }

    [Fact]
    public void StepGoesToTheNearestPinThatWay()
    {
        Destination[] p = [new("w", "W", 0, 0, 3, null), new("o", "O", 100, 0, 3, null), new("e", "E", 300, 0, 3, null),
            new("ne", "NE", 150, 200, 3, null), new("x", "X", 120, 0, 1, null)];
        bool All(int i) => i != 4;
        Assert.Equal(2, MapPins.Step(p, 1, 1, All));   // NE is nearer but 200 north: 50 + 600 > 200
        Assert.Equal(0, MapPins.Step(p, 1, -1, All));
        Assert.Equal(-1, MapPins.Step(p, 2, 1, All));  // nothing further east
        Assert.Equal(4, MapPins.Step(p, 1, 1, _ => true));
        Assert.Equal(0, MapPins.Step(p, -1, 1, All));
        Assert.Equal(2, MapPins.Step(p, -1, -1, All));
    }
}
