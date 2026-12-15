namespace OpenBike.Core.World;

/// <summary>The roam start map's destination pins: their size by importance, which carry a name at a zoom, and which a tap or the pointer
/// is on. Positions go through the map's <see cref="MapView"/> (BNG to screen pixels, north up).</summary>
public static class MapPins
{
    /// <summary>A pin's radius in pixels: a world-famous place (3) the largest.</summary>
    public static double RadiusPx(int importance) => importance switch { >= 3 => 7, 2 => 5, _ => 3.5 };

    /// <summary>Importance 3 is named at every zoom; importance 2 once the view is <paramref name="zoom"/> 2.5x the whole map or closer;
    /// importance 1 only by hovering it.</summary>
    public static bool Named(int importance, double zoom) => importance >= 3 || (importance == 2 && zoom >= 2.5);

    /// <summary>Whether a pin is on the map at <paramref name="zoom"/> (1 is the whole map): importance 3 always, 2 from 2x, 1 from 4x,
    /// so the whole map keeps the Thames and the parks clear.</summary>
    public static bool Shown(int importance, double zoom) => importance >= 3 || (importance == 2 && zoom >= 2) || zoom >= 4;

    /// <summary>Groups screen points that would crowd: the most important point not yet taken (the first on a tie) leads a group of every
    /// point not yet taken within <paramref name="radiusPx"/> of it. Each group: its lead and its members (the lead first).</summary>
    public static (int Lead, int[] Members)[] Cluster(IReadOnlyList<(double X, double Y, int Importance)> pts, double radiusPx)
    {
        var taken = new bool[pts.Count];
        var groups = new List<(int, int[])>();
        foreach (var i in Enumerable.Range(0, pts.Count).OrderByDescending(i => pts[i].Importance))
        {
            if (taken[i]) continue;
            var members = new List<int> { i }; taken[i] = true;
            for (var j = 0; j < pts.Count; j++)
                if (!taken[j] && double.Hypot(pts[j].X - pts[i].X, pts[j].Y - pts[i].Y) <= radiusPx) { members.Add(j); taken[j] = true; }
            groups.Add((i, [.. members]));
        }
        return [.. groups];
    }

    /// <summary>The mark under the screen point (x, y), or -1: of the marks (centre, radius) that reach it within <paramref name="slopPx"/>,
    /// the nearest; the later on a tie (it is drawn on top).</summary>
    public static int HitTest(IReadOnlyList<(double X, double Y, double R)> marks, double x, double y, double slopPx = 6)
    {
        int best = -1; double bestD = double.MaxValue;
        for (var i = 0; i < marks.Count; i++)
        {
            var d = double.Hypot(marks[i].X - x, marks[i].Y - y);
            if (d <= marks[i].R + slopPx && d <= bestD) (best, bestD) = (i, d);
        }
        return best;
    }

    /// <summary>The next pin east (<paramref name="dir"/> +1) or west (-1) of pin <paramref name="from"/> among those
    /// <paramref name="allowed"/>: the nearest that way, a pin off to the north or south counting three times its offset; -1 when none.
    /// With no pin picked (-1), the westernmost (east) or easternmost (west).</summary>
    public static int Step(IReadOnlyList<Destination> pins, int from, int dir, Func<int, bool> allowed)
    {
        var ok = Enumerable.Range(0, pins.Count).Where(i => i != from && allowed(i)).ToList();
        if (from < 0) return ok.Count == 0 ? -1 : dir > 0 ? ok.MinBy(i => pins[i].E) : ok.MaxBy(i => pins[i].E);
        var (e, n) = (pins[from].E, pins[from].N);
        var ahead = ok.Where(i => (pins[i].E - e) * dir > 0).ToList();
        return ahead.Count == 0 ? -1 : ahead.MinBy(i => Math.Abs(pins[i].E - e) + 3 * Math.Abs(pins[i].N - n));
    }
}
