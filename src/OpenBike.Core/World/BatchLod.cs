namespace OpenBike.Core.World;

/// <summary>Where a MultiMesh batch's near LOD may hand over to its far one (art bible section 5). Godot measures a batch's visibility
/// range from one point of it (its AABB centre, inside the batch's cell), so every prop of the cell switches together: the switch has to
/// stand beyond the cell's half-diagonal, the reach and the fade, or a prop beside the rider shows its far LOD (or dithers) at a cell's
/// corner.</summary>
public static class BatchLod
{
    /// <summary>How far a rider can be from a kerbside prop she passes: the widest ridden road (The Mall) puts its lamps 10.5 m from the
    /// centreline; the rest covers a rider on the far lane and the camera's height over the measured point.</summary>
    public const float ReachM = 20;

    /// <summary>The nearest LOD switch (its cross-fade spanning ±<paramref name="fadeM"/>) for a batch of a <paramref name="cellM"/> m
    /// square cell.</summary>
    public static float SwitchM(float cellM, float fadeM) => cellM / MathF.Sqrt(2) + ReachM + fadeM;

    /// <summary>SwitchM turned round: the largest square cell whose props all stay at LOD0 within <paramref name="aheadM"/> of a rider,
    /// wherever they stand in it, for a switch at <paramref name="switchM"/> cross-fading over ±<paramref name="fadeM"/>. A family that
    /// must stay sharp further ahead than ReachM batches in cells this small (more draw calls) rather than moving its switch.</summary>
    public static float CellM(float switchM, float fadeM, float aheadM) => (switchM - fadeM - aheadM) * MathF.Sqrt(2);
}
