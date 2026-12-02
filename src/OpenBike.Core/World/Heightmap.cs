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
