using System.Globalization;
using System.Text;
using System.Xml.Linq;
using OpenBike.Core.Export;

namespace OpenBike.Core.Tests.Export;

public class GpxExporterTests
{
    static readonly XNamespace Ns = "http://www.topografix.com/GPX/1/1";

    static string Gpx(IReadOnlyList<(double Lat, double Lon, double EleM)> pts, int max = 3000, string name = "Regent's Park")
    {
        using var ms = new MemoryStream();
        GpxExporter.Write(ms, name, pts, max);
        Assert.NotEqual(0xEF, ms.ToArray()[0]); // no BOM
        return Encoding.UTF8.GetString(ms.ToArray());
    }

    static List<(double Lat, double Lon, double EleM)> Wiggle(int n) =>
        Enumerable.Range(0, n).Select(i => (51.5 + i * 0.00001, -0.15 + Math.Sin(i / 20.0) * 0.0005, 30.0 + i % 7)).ToList();

    [Fact]
    public void Gpx_IsValid11_WithNameAndEle_NoTime()
    {
        var doc = XDocument.Parse(Gpx([(51.5, -0.15, 30.04), (51.501, -0.151, 31.0), (51.502, -0.152, 32.0)]));
        var root = doc.Root!;
        Assert.Equal(Ns + "gpx", root.Name);
        Assert.Equal("1.1", root.Attribute("version")!.Value);
        Assert.Equal("OpenBike", root.Attribute("creator")!.Value);
        Assert.Equal("Regent's Park", root.Element(Ns + "metadata")!.Element(Ns + "name")!.Value);
        var trk = Assert.Single(root.Elements(Ns + "trk"));
        Assert.Equal("Regent's Park", trk.Element(Ns + "name")!.Value);
        var pts = Assert.Single(trk.Elements(Ns + "trkseg")).Elements(Ns + "trkpt").ToList();
        Assert.Equal(3, pts.Count);
        Assert.Equal("30.0", pts[0].Element(Ns + "ele")!.Value);
        Assert.Empty(doc.Descendants(Ns + "time"));
    }

    [Fact]
    public void Gpx_SimplifiesToMaxPoints_KeepsEnds()
    {
        var src = Wiggle(2000);
        var doc = XDocument.Parse(Gpx(src, 100));
        var pts = doc.Descendants(Ns + "trkpt").ToList();
        Assert.InRange(pts.Count, 3, 100);
        Assert.Equal(src[0].Lat.ToString("F6", CultureInfo.InvariantCulture), pts[0].Attribute("lat")!.Value);
        Assert.Equal(src[^1].Lon.ToString("F6", CultureInfo.InvariantCulture), pts[^1].Attribute("lon")!.Value);
    }

    [Fact]
    public void Gpx_LoopDoesNotRepeatFirstPoint()
    {
        var doc = XDocument.Parse(Gpx([(51.5, -0.15, 30), (51.51, -0.15, 30), (51.51, -0.14, 30), (51.5000001, -0.15, 30)]));
        Assert.Equal(3, doc.Descendants(Ns + "trkpt").Count());
    }

    [Fact]
    public void Gpx_InvariantCulture()
    {
        var old = CultureInfo.CurrentCulture;
        CultureInfo.CurrentCulture = new CultureInfo("de-DE");
        try
        {
            var xml = Gpx([(51.5, -0.15, 30.5), (51.6, -0.16, 31.5)]);
            Assert.Contains("lat=\"51.500000\"", xml);
            Assert.Contains("lon=\"-0.150000\"", xml);
            Assert.Contains("<ele>30.5</ele>", xml);
        }
        finally { CultureInfo.CurrentCulture = old; }
    }
}
