namespace OpenBike.Core.World;

public sealed class Heightmap
{
    readonly float[] _h;
    readonly TerrainInfo _t;

    Heightmap(float[] h, TerrainInfo t) { _h = h; _t = t; }

    /// <summary>float32 LE, row-major, row 0 = southern edge, col 0 = western edge.</summary>
    public static Heightmap FromBytes(byte[] r32, TerrainInfo info)
    {
        if (info.Cols < 1 || info.Rows < 1 || r32.Length != info.Cols * info.Rows * 4)
            throw new ArgumentException("terrain size does not match cols*rows*4 bytes");
        var h = new float[info.Cols * info.Rows];
        for (int i = 0; i < h.Length; i++) h[i] = System.Buffers.Binary.BinaryPrimitives.ReadSingleLittleEndian(r32.AsSpan(i * 4));
        return new Heightmap(h, info);
    }

    /// <summary>Fill basement troughs in the 2 m London pavement grid before meshing and placing scenery.
    /// The road raster includes both sides of divided streets even where the graph rides only one carriageway.
    /// Stop at lawns, water and other roads, and blend back to the survey beyond the footway.</summary>
    public void LevelPavements(byte[] cover, LineIndex protectedRoads, byte[]? west, byte[]? south)
    {
        if (cover.Length != _h.Length) throw new ArgumentException("landcover size does not match terrain");
        var cols = _t.Cols;
        var rows = _t.Rows;
        // Road masks are clipped independently. Use one copy of each shared edge for both chunks.
        if (west?.Length == cover.Length)
            for (int y = 1; y < rows - 1; y++) cover[y * cols] = west[(y + 1) * cols - 1];
        if (cols > 2 && south?.Length == cover.Length)
            Array.Copy(south, (rows - 1) * cols + 1, cover, 1, cols - 2);
        const double reach = 16;
        for (int y = 0; y < rows; y++)
        {
            for (int x = 0; x < cols; x++)
            {
                int at = y * cols + x;
                if (cover[at] != RoadMarkings.Paving) continue;
                double distance = reach, level = _h[at];
                for (int dy = -1; dy <= 1; dy++)
                {
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        if (dx == 0 && dy == 0) continue;
                        // At chunk boundaries use only the shared row or column.
                        if (dx != 0 && (x == 0 || x == cols - 1) || dy != 0 && (y == 0 || y == rows - 1)) continue;
                        double step = _t.CellM * (dx * dy == 0 ? 1 : Math.Sqrt(2));
                        int i = x + dx, j = y + dy;
                        for (double d = step; d <= distance && i >= 0 && i < cols && j >= 0 && j < rows; d += step, i += dx, j += dy)
                        {
                            if ((i == 0 || i == cols - 1) && (j == 0 || j == rows - 1)) break;
                            int k = j * cols + i;
                            if (cover[k] == RoadMarkings.Paving) continue;
                            if (cover[k] == RoadMarkings.Asphalt)
                            {
                                level = d < distance ? _h[k] : Math.Min(level, _h[k]);
                                distance = d;
                            }
                            break;
                        }
                    }
                }
                // Leave ordinary crossfall, retaining walls and the terrain under road ribbons and decks alone.
                var rise = level - .025 * distance - _h[at];
                if (rise <= 0 || rise > 4.5 || protectedRoads.Near(_t.E0 + x * _t.CellM, _t.N0 + y * _t.CellM, 0)) continue;
                _h[at] += (float)(rise * Math.Min(1, (reach - distance) / 4));
            }
        }
    }

    // Test the crossfall as well as the direction of travel. A level contour can run along a cliff.
    public bool Walkable(double e, double n)
    {
        var h = HeightAt(e, n);
        return Math.Abs(HeightAt(e + 1, n) - h) <= .3 && Math.Abs(HeightAt(e - 1, n) - h) <= .3
            && Math.Abs(HeightAt(e, n + 1) - h) <= .3 && Math.Abs(HeightAt(e, n - 1) - h) <= .3;
    }

    public double HeightAt(double e, double n)
    {
        double x = Math.Clamp((e - _t.E0) / _t.CellM, 0, _t.Cols - 1);
        double y = Math.Clamp((n - _t.N0) / _t.CellM, 0, _t.Rows - 1);
        int x0 = (int)Math.Floor(x), y0 = (int)Math.Floor(y);
        int x1 = Math.Min(x0 + 1, _t.Cols - 1), y1 = Math.Min(y0 + 1, _t.Rows - 1);
        double fx = x - x0, fy = y - y0;
        double Z(int cx, int cy) => _h[cy * _t.Cols + cx];
        return Z(x0, y0) * (1 - fx) * (1 - fy) + Z(x1, y0) * fx * (1 - fy)
             + Z(x0, y1) * (1 - fx) * fy + Z(x1, y1) * fx * fy;
    }
}
