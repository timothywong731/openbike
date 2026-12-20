using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class MeshBuildersTests
{
    [Fact] public void SlopedPavementAndClosedPlinthKeepTheirOwnVerticesWhenMerged()
    {
        var strip = MeshBuilders.PavementQuad(Vector3.Zero, Vector3.UnitX, new(0, .1f, 2), new(1, .1f, 2), 0, 1, 0, 2);
        var plinth = MeshBuilders.Extrude([new(0,0), new(1,0), new(1,1), new(0,1)], -1, 1, bottom: true);
        var mesh = MeshBuilders.Merge([strip, plinth]);
        Assert.Equal(6, strip.Indices.Length);
        Assert.Equal(36, plinth.Indices.Length);
        Assert.Equal(strip.Indices.Concat(plinth.Indices.Select(i => i + 4)), mesh.Indices);
        Assert.Equal(strip.Uvs.Concat(plinth.Uvs), mesh.Uvs);
        Assert.Equal(.1f, mesh.Positions[7]);
        Assert.Equal(-1, mesh.Normals[^2]);
    }

    // n points on a square of side 100 m, clockwise seen from above (north = -Z): east along the north edge first.
    static List<Vector3> Square(int n, bool clockwise = true)
    {
        var pts = new List<Vector3>();
        int per = n / 4;
        for (int i = 0; i < n; i++)
        {
            int side = i / per; float t = (i % per) * 100f / per;
            var (x, z) = side switch { 0 => (t, 0f), 1 => (100f, t), 2 => (100f - t, 100f), _ => (0f, 100f - t) };
            pts.Add(new Vector3(x, 0, z));
        }
        if (!clockwise) pts.Reverse();
        return pts;
    }

    static float Dist(MeshData m, int a, int b)
    {
        Vector3 P(int i) => new(m.Positions[i * 3], m.Positions[i * 3 + 1], m.Positions[i * 3 + 2]);
        return Vector3.Distance(P(a), P(b));
    }

    static IEnumerable<float> FaceNormalYs(MeshData m)
    {
        Vector3 P(int i) => new(m.Positions[i * 3], m.Positions[i * 3 + 1], m.Positions[i * 3 + 2]);
        for (int t = 0; t < m.Indices.Length; t += 3)
        {
            Vector3 a = P(m.Indices[t]), b = P(m.Indices[t + 1]), c = P(m.Indices[t + 2]);
            // Godot front face = clockwise, so the visible normal is cross(c-a, b-a).
            yield return Vector3.Normalize(Vector3.Cross(c - a, b - a)).Y;
        }
    }

    [Fact]
    public void RoadRibbon_Closed_HasTwoVertsPerPoint_AndWidth()
    {
        var m = MeshBuilders.RoadRibbon(Square(200), 7f, true);
        Assert.Equal(201 * 2 * 3, m.Positions.Length); // closed loops carry a duplicate end pair so v does not wrap
        Assert.InRange(Dist(m, 0, 1), 6.99f, 7.01f);
        Assert.Equal(200 * 6, m.Indices.Length);
    }

    [Fact]
    public void RoadRibbon_Closed_VIsMonotonicToFullLength()
    {
        var m = MeshBuilders.RoadRibbon(Square(200), 7f, true);
        for (int i = 1; i < m.Uvs.Length / 4; i++) Assert.True(m.Uvs[i * 4 + 1] >= m.Uvs[(i - 1) * 4 + 1]);
        Assert.InRange(m.Uvs[^1], 399f, 401f);
        Assert.Equal(m.Positions[0], m.Positions[^6], 3); // end pair coincides with the start pair
    }

    [Fact]
    public void FlatPolygon_ConcaveWithDuplicateAndCollinear_AreaMatches()
    {
        var l = new List<Vector2> { new(0, 0), new(10, 0), new(20, 0), new(20, 10), new(20, 10), new(10, 10), new(10, 20), new(0, 20) };
        var m = MeshBuilders.FlatPolygon(l, 0);
        float area = 0;
        Vector2 P(int i) => new(m.Positions[i * 3], m.Positions[i * 3 + 2]);
        for (int t = 0; t < m.Indices.Length; t += 3)
        {
            Vector2 a = P(m.Indices[t]), b = P(m.Indices[t + 1]), c = P(m.Indices[t + 2]);
            area += Math.Abs((b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X)) / 2;
        }
        Assert.Equal(300f, area, 1); // L shape: 20x10 + 10x10
        Assert.All(FaceNormalYs(m), y => Assert.True(y > 0.99f));
    }

    [Fact]
    public void TerrainTile_Skirt_AddsDownwardEdgeVerts()
    {
        var info = new TerrainInfo("t.r32", 1000, 2000, 2, 40, 40);
        var hm = Heightmap.FromBytes(new byte[40 * 40 * 4], info);
        var m = MeshBuilders.TerrainTile(hm, new byte[40 * 40], info, 0, 0, 16, 4, 1000, 2080, _ => (0, 0, 0), 2f);
        Assert.Equal((25 + 4 * 5) * 3, m.Positions.Length);
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void RoadRibbon_FacesPointUp_ForEitherWinding(bool clockwise)
    {
        var m = MeshBuilders.RoadRibbon(Square(200, clockwise), 7f, true);
        Assert.All(FaceNormalYs(m), y => Assert.True(y > 0.99f));
    }

    static MeshData Tile(int size, int stride)
    {
        var info = new TerrainInfo("t.r32", 1000, 2000, 2, 40, 40);
        var bytes = new byte[40 * 40 * 4];
        for (int i = 0; i < 40 * 40; i++) BitConverter.TryWriteBytes(bytes.AsSpan(i * 4), (i % 40) * 0.1f);
        var hm = Heightmap.FromBytes(bytes, info);
        return MeshBuilders.TerrainTile(hm, new byte[40 * 40], info, 0, 0, size, stride, 1000, 2080, _ => (0.4f, 0.7f, 0.3f));
    }

    [Fact]
    public void TerrainTile_Stride_ReducesVerts()
    {
        Assert.Equal(17 * 17 * 3, Tile(16, 1).Positions.Length);
        Assert.Equal(5 * 5 * 3, Tile(16, 4).Positions.Length);
    }

    [Fact]
    public void TerrainTile_FacesPointUp() => Assert.All(FaceNormalYs(Tile(16, 1)), y => Assert.True(y > 0.9f));

    [Fact]
    public void TerrainTile_GroundFilterSetsTheDrawnHeight()
    {
        var info = new TerrainInfo("t.r32", 1000, 2000, 2, 40, 40);
        var hm = Heightmap.FromBytes(new byte[40 * 40 * 4], info);
        var m = MeshBuilders.TerrainTile(hm, new byte[40 * 40], info, 0, 0, 16, 1, 1000, 2080, _ => (0, 0, 0),
            ground: (e, n, h) => e < 1010 ? h - 1 : h);   // a 10 m strip on the west edge drawn 1 m down
        var ys = Enumerable.Range(0, m.Positions.Length / 3).Select(i => (x: m.Positions[i * 3], y: m.Positions[i * 3 + 1])).ToList();
        Assert.All(ys, p => Assert.Equal(p.x < 10 ? -1f : 0f, p.y));
    }

    static List<Vector2> Rect(float w, float d) => new() { new(0, 0), new(w, 0), new(w, d), new(0, d) };

    [Fact]
    public void Extrude_ClosedWithRoof()
    {
        var m = MeshBuilders.Extrude(Rect(10, 20), 0, 9);
        Assert.Equal(4 * 6 + 2 * 3, m.Indices.Length);
    }

    [Fact]
    public void Extrude_NonConvexRoof_EarClips()
    {
        var l = new List<Vector2> { new(0, 0), new(20, 0), new(20, 10), new(10, 10), new(10, 20), new(0, 20) };
        var m = MeshBuilders.Extrude(l, 0, 5);
        Assert.Equal(6 * 6 + 4 * 3, m.Indices.Length);
    }
}
