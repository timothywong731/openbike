using System.Globalization;
using System.Text;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

/// <summary>Synthetic world: 400 m clockwise square, 2 m points, plus a 3x3 terrain with a 5 m centre.</summary>
static class WorldFixture
{
    public static string Json(bool closed = true)
    {
        var pts = new List<string>();
        void Side(double e0, double n0, double e1, double n1, double h0, double h1)
        {
            for (int i = 0; i < 50; i++)
            {
                double t = i / 50.0;
                pts.Add(string.Create(CultureInfo.InvariantCulture,
                    $"[{e0 + (e1 - e0) * t},{n0 + (n1 - n0) * t},{h0 + (h1 - h0) * t},51.5,-0.15]"));
            }
        }
        Side(0, 100, 100, 100, 0, 2);    // east, climbs
        Side(100, 100, 100, 0, 2, 2);    // south
        Side(100, 0, 0, 0, 2, 0);        // west, descends
        Side(0, 0, 0, 100, 0, 0);        // north
        var sb = new StringBuilder();
        sb.Append("{\"area\":\"sq\",\"crs\":\"EPSG:27700\",\"origin\":{\"e\":0,\"n\":0},");
        sb.Append($"\"roads\":[{{\"id\":\"sq\",\"name\":\"Square\",\"rideable\":true,\"closed\":{(closed ? "true" : "false")},\"width_m\":7.0,\"points\":[{string.Join(",", pts)}]}}],");
        sb.Append("\"routes\":[{\"id\":\"r\",\"name\":\"Square Route\",\"segments\":[{\"road\":\"sq\",\"dir\":1}],\"start_offset_m\":0.0}],");
        sb.Append("\"terrain\":{\"file\":\"terrain.r32\",\"e0\":0,\"n0\":0,\"cell_m\":100,\"cols\":3,\"rows\":3},");
        sb.Append("\"landcover\":{\"file\":\"landcover.u8\",\"classes\":{\"0\":\"urban\"}},\"water\":[],\"buildings\":[],\"trees\":[],\"railings\":[],\"attribution\":[\"x\"]}");
        return sb.ToString();
    }

    public static byte[] TerrainBytes()
    {
        var b = new byte[9 * 4];
        for (int i = 0; i < 9; i++) BitConverter.GetBytes(i == 4 ? 5f : 1f).CopyTo(b, i * 4);
        return b;
    }
}
