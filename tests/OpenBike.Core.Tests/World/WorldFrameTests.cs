using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class WorldFrameTests
{
    [Fact] public void Grid_PutsBatchCellEdgesOnTheBngGrid_SoA500mChunkHoldsWholeCells()
    {
        // The network's origin (528000, 183200) is not on the 250 m grid northwards: cells on the origin's grid cut every 500 m chunk
        // into six part cells (one batch each) where the BNG grid gives four whole ones.
        var (x0, z0) = WorldFrame.Grid(528000, 183200, 250);
        Assert.Equal((0f, 200f), (x0, z0));
        foreach (var (e, n) in new[] { (526500.0, 179500.0), (528250.0, 183250.0), (531000.0, 181000.0) })   // BNG cell corners
        {
            var v = WorldFrame.ToLocal(e, n, 0, 528000, 183200);
            foreach (var q in new[] { (v.X - x0) / 250.0, (v.Z - z0) / 250.0 }) Assert.Equal(Math.Round(q), q, 4);
        }
        Assert.Equal((0f, 0f), WorldFrame.Grid(528000, 183200, 50));   // already on the 50 m grid
        Assert.Equal((100f, 230f), WorldFrame.Grid(-100.0, 230.0, 250));   // e = 0 is 100 m east of a negative origin
    }
}
