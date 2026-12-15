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

    /// <summary>The pin under the screen point (x, y), or -1: of the pins whose radius plus <paramref name="slopPx"/> reaches it, the nearest
    /// to it, the more important on a tie (it is drawn on top).</summary>
    public static int HitTest(IReadOnlyList<Destination> pins, MapView view, double x, double y, double slopPx = 6)
    {
        int best = -1; double bestD = double.MaxValue;
        for (var i = 0; i < pins.Count; i++)
        {
            var (px, py) = view.ToScreen(pins[i].E, pins[i].N);
            var d = double.Hypot(px - x, py - y);
            if (d > RadiusPx(pins[i].Importance) + slopPx) continue;
            if (d < bestD || (d == bestD && pins[i].Importance > pins[best].Importance)) (best, bestD) = (i, d);
        }
        return best;
    }
}
