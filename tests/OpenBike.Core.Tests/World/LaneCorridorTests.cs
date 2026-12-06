using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

// The lane rule (owner, hard): from 0.4 m right of the route centreline to 1.9 m left of it, 0.15-2.3 m above the road, nothing static.
// Frame as the game's: x east, y up, z south (north = -z); the rider rides on the left of the centreline.
public class LaneCorridorTests
{
    // 40 m of road heading north (-z) on flat ground at y = 0.
    static readonly (double x, double z)[] North = [(0, 0), (0, -40)];

    // An axis-aligned block as 12 triangles.
    static Vector3[] Block(float x0, float x1, float y0, float y1, float z0, float z1)
    {
        Vector3 P(int i) => new((i & 1) == 0 ? x0 : x1, (i & 2) == 0 ? y0 : y1, (i & 4) == 0 ? z0 : z1);
        int[] q = [0, 1, 3, 2, 4, 5, 7, 6, 0, 1, 5, 4, 2, 3, 7, 6, 0, 2, 6, 4, 1, 3, 7, 5]; // six faces, four corners each
        var t = new List<Vector3>();
        for (var f = 0; f < 24; f += 4) t.AddRange([P(q[f]), P(q[f + 1]), P(q[f + 2]), P(q[f]), P(q[f + 2]), P(q[f + 3])]);
        return [.. t];
    }

    static bool Flagged(Vector3[] tris, IReadOnlyList<(double x, double z)>? line = null) =>
        LaneCorridor.Boxes(line ?? North).Any(b => LaneCorridor.Hits(b, tris));

    [Fact]
    public void LaneCorridor_FlagsRailingAcrossLane()
    {
        Assert.InRange(LaneCorridor.Boxes(North).Count(), 40, 41); // one a metre
        // A 1.1 m railing, 5 cm thick, right across the road 20 m along.
        Assert.True(Flagged(Block(-4, 4, 0, 1.1f, -20.03f, -19.98f)));
        // The same railing along the kerb 3 m left of the centreline is clear of the lane.
        Assert.False(Flagged(Block(-3.05f, -3f, 0, 1.1f, -30, -10)));
    }

    [Fact]
    public void LaneCorridor_LeftIsRiderSide()
    {
        // A 10 cm post 1.5 m left of a northbound centreline (west) is in the rider's line; 1.5 m right (east) is not, 0.3 m right is.
        Assert.True(Flagged(Block(-1.55f, -1.45f, 0, 1, -10.05f, -9.95f)));
        Assert.False(Flagged(Block(1.45f, 1.55f, 0, 1, -10.05f, -9.95f)));
        Assert.True(Flagged(Block(0.25f, 0.35f, 0, 1, -10.05f, -9.95f)));
        // Heading east (+x), left is north (-z).
        (double, double)[] east = [(0, 0), (40, 0)];
        Assert.True(Flagged(Block(9.95f, 10.05f, 0, 1, -1.55f, -1.45f), east));
        Assert.False(Flagged(Block(9.95f, 10.05f, 0, 1, 1.45f, 1.55f), east));
    }

    [Fact]
    public void LaneCorridor_IgnoresAbove2_3m()
    {
        // A canopy at 3 m over the whole lane is legal; a low branch at 2.2 m is not.
        Assert.False(Flagged(Block(-6, 6, 3, 3.4f, -25, -15)));
        Assert.True(Flagged(Block(-1.2f, -0.8f, 2.2f, 2.25f, -21, -19)));
    }

    [Fact]
    public void LaneCorridor_SlantedGeometryPastTheCornerIsClear()
    {
        // A big sheet sloping across the lane (along + left + up = k in one box's frame): its bounds cover the box, so only the sheet's own
        // plane tells whether it passes beyond the box's far top corner (along 0.75, left 1.9, up 2.3: k = 4.95) or cuts it.
        var box = LaneCorridor.Boxes(North).Single(b => Math.Abs(b.AtM - 20.5) < 1e-9);
        Vector3 W(double u, double v, double w) => new((float)(box.X + u * box.DirX + v * box.DirZ), (float)w, (float)(box.Z + u * box.DirZ - v * box.DirX));
        Vector3[] Sheet(double k) => [W(30, -12, k - 18), W(-18, 30, k - 12), W(-12, -18, k + 30)];
        Assert.False(LaneCorridor.Hits(box, Sheet(5.2)));
        Assert.True(LaneCorridor.Hits(box, Sheet(4.7)));
        // A thin branch slanting over the box's top-left edge (left + up = k + 1.975 along it; the edge itself is at 4.2): only the
        // crosses of its edges with the box's axes tell it misses the corridor or clips it.
        Vector3[] Branch(double k) => [W(-5, k + 1.725, 0.25), W(5, k - 2.275, 4.25), W(-5, k + 1.715, 0.25)];
        Assert.False(LaneCorridor.Hits(box, Branch(2.525)));
        Assert.True(LaneCorridor.Hits(box, Branch(1.9)));
    }

    [Fact]
    public void LaneCorridor_IgnoresKerbBelow0_15m()
    {
        // A 12 cm kerb 1.7 m left of the centreline (inside the corridor's edge) is not an obstacle; a 20 cm one is.
        Assert.False(Flagged(Block(-1.85f, -1.6f, 0, 0.12f, -30, -10)));
        Assert.True(Flagged(Block(-1.85f, -1.6f, 0, 0.2f, -30, -10)));
    }

    [Fact]
    public void LaneCorridor_ArchOpeningClear()
    {
        // A synthetic arch over the road 20 m along: piers 3-4 m out on both sides, a 1 m soffit from 5 m up, spanning the corridor.
        var arch = Block(-4, -3, 0, 6, -21, -19).Concat(Block(3, 4, 0, 6, -21, -19)).Concat(Block(-4, 4, 5, 6, -21, -19)).ToArray();
        Assert.False(Flagged(arch));
        // An opening too narrow (its left pier 1.5 m from the centreline) is flagged.
        var narrow = Block(-2, -1.5f, 0, 6, -21, -19).Concat(Block(3, 4, 0, 6, -21, -19)).Concat(Block(-2, 4, 5, 6, -21, -19)).ToArray();
        Assert.True(Flagged(narrow));
    }

    [Fact]
    public void LaneCorridor_FollowsTheRoadGrade()
    {
        // The road climbs 10 % northwards: the corridor's floor rises with it. A 10 cm kerb on the slope stays legal, a 2.2 m branch
        // over the slope is flagged, and a 3 m canopy over it is not.
        Func<double, double> roadY = z => -z * 0.1;
        IEnumerable<OrientedBox> Boxes() => LaneCorridor.Boxes(North).Select(b => b with { Y = roadY(b.Z), Grade = 0.1 });
        Vector3[] OnSlope(float yAbove, float h) => [.. Block(-1.85f, -1.6f, 0, 1, -30, -10).Select(v => v with { Y = (float)roadY(v.Z) + yAbove + v.Y * h })];
        Assert.DoesNotContain(Boxes(), b => LaneCorridor.Hits(b, OnSlope(0, 0.1f)));
        Assert.Contains(Boxes(), b => LaneCorridor.Hits(b, OnSlope(2.2f, 0.05f)));
        Assert.DoesNotContain(Boxes(), b => LaneCorridor.Hits(b, OnSlope(3, 0.3f)));
    }

    [Fact]
    public void LaneCheck_SkipsDynamicGroups()
    {
        // The rider, the bots, ghosts, cars, walkers and the crowd move: the check reads static scenery only.
        foreach (var path in new[] {
            "/root/Main/RideScene/Rider/Body", "/root/Main/RideScene/BotRiders/Pose3", "/root/Main/RideScene/Ghost_PB/Mesh",
            "/root/Main/RideScene/Traffic/Car12", "/root/Main/RideScene/NetworkLife/Walkers/Figure", "/root/Main/RideScene/Crowd/Barriers",
            "/root/Main/LaneCheck/World/Chunks/TheMall/walker-a/Skeleton3D/Body" })
            Assert.True(LaneCorridor.IsDynamic(path), path);
        foreach (var path in new[] {
            "/root/Main/LaneCheck/World/Chunks/1053_359/Rail_2_-3_", "/root/Main/LaneCheck/World/Chunks/1056_360/Urban_crowd-barrier_3_-2",
            "/root/Main/LaneCheck/World/Chunks/HydePark/wellington-arch/Arch", "/root/Main/LaneCheck/World/Gantry/Arch",
            "/root/Main/LaneCheck/World/Chunks/1054_361/Tr_4_5_tree-lime-1" })
            Assert.False(LaneCorridor.IsDynamic(path), path);
    }
}
