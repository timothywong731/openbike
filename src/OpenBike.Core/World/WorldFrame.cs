using System.Numerics;

namespace OpenBike.Core.World;

public static class WorldFrame
{
    /// <summary>BNG to Godot local frame: x = e - E0, y = h, z = -(n - N0) (Y up, -Z north).</summary>
    public static Vector3 ToLocal(double e, double n, double h, double originE, double originN) =>
        new((float)(e - originE), (float)h, (float)-(n - originN));

    /// <summary>Where a grid of <paramref name="cellM"/> cells starts in the local frame so its edges fall on BNG multiples of cellM:
    /// a batch cell is then floor((x - X0) / cellM), floor((z - Z0) / cellM). Streamed chunks are BNG-aligned 500 m squares, so on this
    /// grid a chunk holds whole 250 m cells, not parts of up to nine (each part another batch, another draw call).</summary>
    public static (float X0, float Z0) Grid(double originE, double originN, double cellM) =>
        ((float)(((-originE % cellM) + cellM) % cellM), (float)(((originN % cellM) + cellM) % cellM));
}
