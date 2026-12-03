using System.Globalization;
using System.Text;
using System.Xml;

namespace OpenBike.Core.Export;

/// <summary>GPX 1.1 route writer (no timestamps) for Strava, Garmin and Komoot imports.</summary>
public static class GpxExporter
{
    const string Ns = "http://www.topografix.com/GPX/1/1";
    const double EarthR = 6371000.0;

    public static void Write(Stream output, string name, IReadOnlyList<(double Lat, double Lon, double EleM)> points, int maxPoints = 3000)
    {
        var pts = points.ToList();
        // Loop routes must not repeat the first point.
        if (pts.Count > 2 && Dist(pts[0], pts[^1]) <= 0.5) pts.RemoveAt(pts.Count - 1);
        if (pts.Count > maxPoints) pts = Simplify(pts, Math.Max(2, maxPoints));

        var inv = CultureInfo.InvariantCulture;
        using var w = XmlWriter.Create(output, new XmlWriterSettings { Encoding = new UTF8Encoding(false), Indent = true });
        w.WriteStartDocument();
        w.WriteStartElement("gpx", Ns);
        w.WriteAttributeString("version", "1.1");
        w.WriteAttributeString("creator", "OpenBike");
        w.WriteStartElement("metadata"); w.WriteElementString("name", name); w.WriteEndElement();
        w.WriteStartElement("trk");
        w.WriteElementString("name", name);
        w.WriteStartElement("trkseg");
        foreach (var p in pts)
        {
            w.WriteStartElement("trkpt");
            w.WriteAttributeString("lat", p.Lat.ToString("F6", inv));
            w.WriteAttributeString("lon", p.Lon.ToString("F6", inv));
            w.WriteElementString("ele", p.EleM.ToString("F1", inv));
            w.WriteEndElement();
        }
        w.WriteEndElement(); w.WriteEndElement(); w.WriteEndElement();
        w.WriteEndDocument();
    }

    static double Dist((double Lat, double Lon, double EleM) a, (double Lat, double Lon, double EleM) b)
    {
        var (ax, ay) = Proj(a, a.Lat); var (bx, by) = Proj(b, a.Lat);
        return Math.Sqrt((ax - bx) * (ax - bx) + (ay - by) * (ay - by));
    }

    static (double X, double Y) Proj((double Lat, double Lon, double EleM) p, double lat0) =>
        (p.Lon * Math.PI / 180 * Math.Cos(lat0 * Math.PI / 180) * EarthR, p.Lat * Math.PI / 180 * EarthR);

    // Bisect the Douglas-Peucker tolerance (metres) until <= max points remain.
    static List<(double Lat, double Lon, double EleM)> Simplify(List<(double Lat, double Lon, double EleM)> pts, int max)
    {
        var lat0 = pts.Average(p => p.Lat);
        var xy = pts.Select(p => Proj(p, lat0)).ToArray();
        double lo = 0, hi = 1;
        while (Keep(xy, hi).Count(k => k) > max) hi *= 2; // ponytail: terminates; hi >= extent keeps only the ends
        for (var i = 0; i < 30; i++)
        {
            var mid = (lo + hi) / 2;
            if (Keep(xy, mid).Count(k => k) > max) lo = mid; else hi = mid;
        }
        var keep = Keep(xy, hi);
        return pts.Where((_, i) => keep[i]).ToList();
    }

    static bool[] Keep((double X, double Y)[] xy, double tol)
    {
        var keep = new bool[xy.Length];
        keep[0] = keep[^1] = true;
        var stack = new Stack<(int, int)>();
        stack.Push((0, xy.Length - 1));
        while (stack.Count > 0)
        {
            var (s, e) = stack.Pop();
            double best = -1; var idx = -1;
            for (var i = s + 1; i < e; i++)
            {
                var d = PerpDist(xy[i], xy[s], xy[e]);
                if (d > best) { best = d; idx = i; }
            }
            if (idx >= 0 && best > tol) { keep[idx] = true; stack.Push((s, idx)); stack.Push((idx, e)); }
        }
        return keep;
    }

    static double PerpDist((double X, double Y) p, (double X, double Y) a, (double X, double Y) b)
    {
        double dx = b.X - a.X, dy = b.Y - a.Y, len2 = dx * dx + dy * dy;
        if (len2 == 0) return Math.Sqrt((p.X - a.X) * (p.X - a.X) + (p.Y - a.Y) * (p.Y - a.Y));
        return Math.Abs(dy * (p.X - a.X) - dx * (p.Y - a.Y)) / Math.Sqrt(len2);
    }
}
