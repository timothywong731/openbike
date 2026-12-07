using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class SideStreetClosureTests
{
    public static IEnumerable<object[]> Widths => new[] { 3.0, 4, 5, 6, 7, 7.5, 8, 10, 12, 16 }.Select(w => new object[] { w });

    [Theory, MemberData(nameof(Widths))]
    public void Bollards_SpanTheStreet(double width)
    {
        var o = SideStreetClosure.Bollards(width);
        Assert.True(o[0] + width / 2 <= 0.6 && width / 2 - o[^1] <= 0.6, $"{width}: {string.Join(",", o)}");
        Assert.All(o, x => Assert.InRange(x, -width / 2, width / 2));
    }

    [Theory, MemberData(nameof(Widths))]
    public void Bollards_Spacing(double width)
    {
        var o = SideStreetClosure.Bollards(width);
        for (var i = 1; i < o.Length; i++) Assert.InRange(o[i] - o[i - 1], 1.2 - 1e-9, 1.4 + 1e-9);
    }
}
