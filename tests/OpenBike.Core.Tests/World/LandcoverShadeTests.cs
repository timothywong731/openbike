using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class LandcoverShadeTests
{
    // 0 paving, 1 grass, 2 water, 3 wood, 4 road; row 0 = south, as the chunks' landcover.u8.
    [Fact] public void Shade_WaterCellsOnABankTakeTheBanksClass()
    {
        byte[] lc =
        [
            0, 0, 0, 0, 0,
            0, 2, 2, 2, 0,
            0, 2, 2, 2, 0,
            0, 2, 2, 2, 0,
            0, 0, 0, 0, 1,
        ];
        var got = LandcoverShade.Classes(lc, 5, 5);
        Assert.Equal(0, got[1 * 5 + 1]);                 // a basin in paving: paving to its outline, no grass staircase round it
        Assert.Equal(0, got[3 * 5 + 3]);                 // the corner by the one grass cell: still the commonest, paving
        Assert.Equal(1, got[2 * 5 + 2]);                 // no dry neighbour: grass under the water, as before
        Assert.Equal(lc.Where((c, i) => c != 2), got.Where((c, i) => lc[i] != 2));   // dry cells keep their class
        Assert.DoesNotContain((byte)2, got);
    }

    [Fact] public void Shade_LeavesALakeInGrassAsGrass()
    {
        byte[] lc = [1, 1, 1, 1, 2, 1, 1, 1, 3];
        Assert.Equal([1, 1, 1, 1, 1, 1, 1, 1, 3], LandcoverShade.Classes(lc, 3, 3));
    }
}
