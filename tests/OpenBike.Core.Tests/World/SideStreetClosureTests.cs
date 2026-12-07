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

    [Theory]
    [InlineData(1.0), InlineData(1.5), InlineData(2.0), InlineData(2.5), InlineData(2.59)]
    public void Bollards_OneInTheMiddleOfANarrowPath(double width) => Assert.Equal([0.0], SideStreetClosure.Bollards(width));

    [Fact]
    public void Row_EachBollardStandsOnTheHigherOfGroundAndRibbon()
    {
        // A 6 m street heading east: its bollards stand along north-south. The ground rises 20 % to the north across it; the ribbon is
        // drawn flat across at 10.1 m. The south bollards stand on the ribbon, the north ones on the bank above it.
        double Ground(double e, double n) => 10 + 0.2 * (n - 183000);
        var row = SideStreetClosure.Row(528000, 183000, Math.PI / 2, 6, 10.1, Ground);
        Assert.Equal(SideStreetClosure.Bollards(6), row.Select(r => r.Offset));
        foreach (var (o, foot) in row) Assert.Equal(Math.Max(10 + 0.2 * o, 10.1), foot, 9);
        Assert.Contains(row, r => r.FootH > 10.4);
        Assert.All(SideStreetClosure.Row(528000, 183000, Math.PI / 2, 6, null, Ground), r => Assert.Equal(10 + 0.2 * r.Offset, r.FootH, 9));
        // Heading north, offsets run east-west (+ = west): the same ground slope no longer tilts the row.
        Assert.All(SideStreetClosure.Row(528000, 183000, 0, 6, null, Ground), r => Assert.Equal(10, r.FootH, 9));
        Assert.All(SideStreetClosure.Row(528000, 183000, 0, 6, null, (e, n) => 10 + 0.1 * (528000 - e)), r => Assert.Equal(10 + 0.1 * r.Offset, r.FootH, 9));
    }

    [Fact]
    public void HeightNear_InterpolatesTheNearestLine()
    {
        double[][] a = [[0, 0, 1], [10, 0, 3]], b = [[0, 5, 9], [10, 5, 9]];
        Assert.Equal(2.0, SideStreetClosure.HeightNear([a, b], 5, 1, 3)!.Value, 9);
        Assert.Equal(1.0, SideStreetClosure.HeightNear([a, b], -2, 0.5, 3)!.Value, 9);   // past the end: the end's height
        Assert.Equal(9.0, SideStreetClosure.HeightNear([a, b], 5, 4, 3)!.Value, 9);
        Assert.Null(SideStreetClosure.HeightNear([a, b], 5, 20, 3));
    }
}
