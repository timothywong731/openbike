namespace OpenBike.Core.World;

/// <summary>The class the terrain shader paints each landcover cell as (WorldLoader's landcover weights). A water cell lies under its
/// water's surface, but the shader filters the 2 m cells bilinearly, so a bank cell's colour shows past the water's outline: painted
/// as grass, a basin in paving had a grass staircase round it. A water cell takes the commonest class of its dry neighbours instead
/// (ties to the lowest class), and grass where it has none (under open water).</summary>
public static class LandcoverShade
{
    public const byte Grass = 1, Water = 2;

    /// <summary>lc: a chunk's landcover classes, cols x rows (row 0 = south). The result never holds Water.</summary>
    public static byte[] Classes(byte[] lc, int cols, int rows)
    {
        var o = (byte[])lc.Clone();
        Span<int> count = stackalloc int[256];
        for (var r = 0; r < rows; r++)
            for (var c = 0; c < cols; c++)
            {
                if (lc[r * cols + c] != Water) continue;
                count.Clear();
                var best = -1;
                for (var dr = -1; dr <= 1; dr++)
                    for (var dc = -1; dc <= 1; dc++)
                    {
                        int rr = r + dr, cc = c + dc;
                        if (rr < 0 || cc < 0 || rr >= rows || cc >= cols) continue;
                        var k = lc[rr * cols + cc];
                        if (k == Water) continue;
                        count[k]++;
                        if (best < 0 || count[k] > count[best] || count[k] == count[best] && k < best) best = k;
                    }
                o[r * cols + c] = best < 0 ? Grass : (byte)best;
            }
        return o;
    }
}
