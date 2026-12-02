using System.Numerics;

namespace OpenBike.Core.World;

public static class WorldFrame
{
    /// <summary>BNG to Godot local frame: x = e - E0, y = h, z = -(n - N0) (Y up, -Z north).</summary>
    public static Vector3 ToLocal(double e, double n, double h, double originE, double originN) =>
        new((float)(e - originE), (float)h, (float)-(n - originN));
}
