using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class RouteTrackTests
{
    static RouteTrack Track() => RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "r");
    static Heightmap Hm() => Heightmap.FromBytes(WorldFixture.TerrainBytes(), WorldData.Parse(WorldFixture.Json()).Terrain);

    [Fact] public void Length_And_Wrap() { var t = Track(); Assert.InRange(t.LengthM, 399.9, 400.1);
      Assert.Equal(t.Sample(50).E, t.Sample(450).E, 6); Assert.Equal(t.Sample(50).N, t.Sample(-350).N, 6); }
    [Fact] public void GradeAhead_OnClimbingSide() => Assert.Equal(2.0, Track().GradeAheadPct(40), 1);
    [Fact] public void TotalClimb_PositiveOnly() => Assert.Equal(2.0, Track().TotalClimbM, 1);
    [Fact] public void Heightmap_Bilinear() { var hm = Hm(); Assert.Equal(5.0, hm.HeightAt(100, 100), 6); Assert.Equal(3.0, hm.HeightAt(150, 100), 6); }
    [Fact] public void LocalFrame() => Assert.Equal(new Vector3(10, 3, -20), WorldFrame.ToLocal(110, 220, 3, 100, 200));

    [Fact] public void Heightmap_ClampsAtEdges() { Assert.Equal(1.0, Hm().HeightAt(-50, -50), 6); Assert.Equal(1.0, Hm().HeightAt(900, 0), 6); }
    [Fact] public void Sample_AtLengthWrapsToStart() { var t = Track(); Assert.Equal(t.Sample(0).E, t.Sample(t.LengthM).E, 6); }
    [Fact] public void Heading_EastOnFirstSide() => Assert.Equal(Math.PI / 2, Track().Sample(20).HeadingRad, 6);
    [Fact] public void Unknown_Route_Throws() => Assert.Throws<ArgumentException>(() => RouteTrack.Build(WorldData.Parse(WorldFixture.Json()), "nope"));
    [Fact] public void NonClosed_Road_Throws() => Assert.Throws<ArgumentException>(() => RouteTrack.Build(WorldData.Parse(WorldFixture.Json(closed: false)), "r"));
    [Fact] public void Profile_CoversLoop() { var p = Track().Profile(10); Assert.Equal(0, p[0].DistanceM); Assert.Equal(40, p.Count); Assert.Equal(2.0, p[10].H, 6); }
    [Fact] public void Reverse_Dir_Flips_Heading()
    {
        var w = WorldData.Parse(WorldFixture.Json().Replace("\"dir\":1", "\"dir\":-1"));
        var s = RouteTrack.Build(w, "r").Sample(10);
        Assert.Equal(-1, s.Dir);
        Assert.Equal(Math.PI, Math.Abs(s.HeadingRad), 6); // reversed: starts on the west side heading south
    }
    [Fact] public void StartOffset_Rotates()
    {
        var w = WorldData.Parse(WorldFixture.Json().Replace("\"start_offset_m\":0.0", "\"start_offset_m\":100.0"));
        Assert.Equal(100.0, RouteTrack.Build(w, "r").Sample(0).E, 6);
    }
}
