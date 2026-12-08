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

    /// <summary>The other way round: for a switch already set, the cell a batch must fit so a prop up to <c>aheadM</c> from the rider
    /// (ahead, beside or behind) is still at LOD0, wherever it stands in the cell.</summary>
    [Theory]
    [InlineData(216.8f, 20f, 100f)]
    [InlineData(216.8f, 20f, 60f)]
    [InlineData(136f, 10f, 20f)]
    public void APropWithinAheadOfTheRiderStaysAtLod0InACellOfCellM(float switchM, float fadeM, float aheadM)
    {
        var cellM = BatchLod.CellM(switchM, fadeM, aheadM);
        Assert.True(cellM > 0);
        var rng = new Random(11);
        for (var trial = 0; trial < 2000; trial++)
        {
            var props = Enumerable.Range(0, 1 + rng.Next(6)).Select(_ => new Vector2(rng.NextSingle() * cellM, rng.NextSingle() * cellM)).ToList();
            var (min, max) = (props.Aggregate(Vector2.Min), props.Aggregate(Vector2.Max));
            foreach (var measuredFrom in new[] { new Vector2(cellM / 2), (min + max) / 2 })
                foreach (var prop in props)
                {
                    var angle = rng.NextSingle() * MathF.Tau;
                    var rider = prop + aheadM * new Vector2(MathF.Cos(angle), MathF.Sin(angle));
                    Assert.True(Vector2.Distance(rider, measuredFrom) <= switchM - fadeM + 1e-3f, $"{cellM:0} m cell: a prop at {prop} fades for a rider at {rider}");
                }
        }
    }

    [Fact]
    public void CellMIsSwitchMTurnedRound() => Assert.Equal(250f, BatchLod.CellM(BatchLod.SwitchM(250, 20), 20, BatchLod.ReachM), 3);

    /// <summary>The Mall's ship-topped lamps (SceneryBuilder): half a 250 m tile at the tile's prop switch keeps every lamp within 100 m of
    /// the rider at LOD0 (a whole tile only keeps the 20 m reach: a lamp 40-60 m ahead could cross-fade near a tile's corner).</summary>
    [Fact]
    public void MallLampsInHalfTileCellsStayAtLod0To100MAhead()
    {
        var propSwitch = BatchLod.SwitchM(250, 20);
        Assert.True(125 <= BatchLod.CellM(propSwitch, 20, 100));
        Assert.True(250 > BatchLod.CellM(propSwitch, 20, 60), "a whole tile does not keep a lamp 60 m ahead at LOD0");
    }
}
