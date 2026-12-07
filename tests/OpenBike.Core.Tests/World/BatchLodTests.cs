using OpenBike.Core.World;
using System.Numerics;

namespace OpenBike.Core.Tests.World;

public class BatchLodTests
{
    /// <summary>A batch's LOD switch is measured from one point of its cell (the node origin at the cell centre, or the AABB centre of
    /// what it holds, both inside the cell). Wherever its props stand in the cell, a rider within reach of one must see it at LOD0,
    /// before the cross-fade starts.</summary>
    [Theory]
    [InlineData(250f, 20f)]
    [InlineData(150f, 10f)]
    [InlineData(100f, 20f)]
    public void ARiderBesideAPropNeverSeesItsFarLodWhereverItStandsInTheCell(float cellM, float fadeM)
    {
        var fadeStarts = BatchLod.SwitchM(cellM, fadeM) - fadeM;
        var rng = new Random(7);
        for (var trial = 0; trial < 2000; trial++)
        {
            var props = Enumerable.Range(0, 1 + rng.Next(6)).Select(_ => new Vector2(rng.NextSingle() * cellM, rng.NextSingle() * cellM)).ToList();
            var (min, max) = (props.Aggregate(Vector2.Min), props.Aggregate(Vector2.Max));
            foreach (var measuredFrom in new[] { new Vector2(cellM / 2), (min + max) / 2 })
                foreach (var prop in props)
                    for (var a = 0; a < 16; a++)
                    {
                        var rider = prop + BatchLod.ReachM * new Vector2(MathF.Cos(a * MathF.Tau / 16), MathF.Sin(a * MathF.Tau / 16));
                        Assert.True(Vector2.Distance(rider, measuredFrom) < fadeStarts, $"{cellM} m cell: a prop at {prop} fades at {rider}");
                    }
        }
    }
}
