using OpenBike.Core.World;
using System.Numerics;

namespace OpenBike.Core.Tests.World;

public class PalaceSiteTests
{
    [Fact] public void ReplacementRequiresTheExactAreaBuildingAndAvailableAssets()
    {
        Assert.True(PalaceSite.ReplacesBuilding("london_p1", "osm-5208404", true));
        Assert.False(PalaceSite.ReplacesBuilding("regents_park", "osm-5208404", true));
        Assert.False(PalaceSite.ReplacesBuilding("london_p1", "osm-other", true));
        Assert.False(PalaceSite.ReplacesBuilding("london_p1", "osm-5208404", false));
        foreach (var id in new[] { "osm-374945234", "osm-554703202", "osm-554703205" })
            Assert.True(PalaceSite.ReplacesBuilding("london_p1", id, true));
    }

    [Fact] public void ForecourtAndFountainReplacementDoNotTouchThePublicRoadOrLake()
    {
        Assert.True(PalaceSite.InForecourt(529076, 179683));
        Assert.False(PalaceSite.InForecourt(529197.02, 179767.27));
        Assert.True(PalaceSite.InMemorial(529154, 179739));
        Assert.False(PalaceSite.InMemorial(529350, 179750));
    }

    [Fact] public void FrameMatchesTheEastFrontAndTheListedMemorialAnchor()
    {
        var (u, v) = PalaceSite.Local(529076, 179683);
        Assert.Equal(0, u); Assert.Equal(0, v);
        (u, v) = PalaceSite.Local(529045.47, 179727.79);
        Assert.InRange(u, -55, -53); Assert.InRange(v, 0, 2);
        (u, v) = PalaceSite.Local(529154, 179739);
        Assert.InRange(u, -2, 1); Assert.InRange(v, 95, 97);
    }

    [Fact] public void ReplacementMasksKeepTheNorthTrackAndUnrelatedScenery()
    {
        Assert.True(PalaceSite.ReplaceVegetation(529076, 179683));
        Assert.True(PalaceSite.ReplaceVegetation(529154, 179739));
        Assert.False(PalaceSite.ReplaceVegetation(528522.04, 179812.39));
        Assert.False(PalaceSite.ReplaceVegetation(529197.02, 179767.27));
        Assert.False(PalaceSite.ReplaceVegetation(529000, 180100));
        Assert.False(PalaceSite.ReplaceVegetation(double.NaN, 179739));
    }

    [Theory]
    [InlineData(0, 1)] [InlineData(250, 1)] [InlineData(275, 0.5)]
    [InlineData(300, 0)] [InlineData(500, 0)]
    public void MallSurfaceBlendIsContinuousAndLocal(double distance, double expected) =>
        Assert.Equal(expected, PalaceSite.MallBlend(distance), 6);

    [Theory]
    [InlineData(12, 4)] [InlineData(25, 8)] [InlineData(40, 12)] [InlineData(0, 0)]
    public void GateVisitorsComeFromTheExistingWalkerBudget(int walkers, int visitors)
    {
        Assert.Equal(visitors, PalaceSite.Visitors(walkers));
        Assert.InRange(walkers - PalaceSite.Visitors(walkers), 0, walkers);
    }

    [Fact] public void GardenColourFadesBeforeTheSiteBoundary()
    {
        var centre = PalaceSite.Bng(30, 240);
        var edge = PalaceSite.Bng(80, 240);
        var outside = PalaceSite.Bng(90, 240);
        Assert.Equal(1, PalaceSite.GardenBlend(centre.E, centre.N), 6);
        Assert.InRange(PalaceSite.GardenBlend(edge.E, edge.N), 0.01, 0.2);
        Assert.Equal(0, PalaceSite.GardenBlend(outside.E, outside.N));
        Assert.Equal(0, PalaceSite.GardenBlend(528522.04, 179812.39));
    }

    [Fact] public void GateVisitorsOnlyReserveWalkersNearThePalace()
    {
        var gate = PalaceSite.Bng(0, 47);
        Assert.Equal(12, PalaceSite.VisitorReserve(40, gate.E, gate.N));
        Assert.Equal(0, PalaceSite.VisitorReserve(40, 528238.4, 182184.65));
        Assert.Equal(0, PalaceSite.VisitorReserve(40, gate.E + 213, gate.N));
    }

    [Fact] public void ForecourtRoadMaskRetainsOriginalBendJoinsAndMarkingUvs()
    {
        Vector3 At(double u, double v) { var p = PalaceSite.Bng(u, v); return WorldFrame.ToLocal(p.E, p.N, 6, 528000, 183200); }
        var ribbon = MeshBuilders.RoadRibbon([At(-100, 10), At(-90, 15), At(-80, 20), At(-70, 25), At(-60, 30)], 6, false);
        var cut = PalaceSite.ClearAuthoredGround(ribbon, 528000, 183200);
        Assert.Same(ribbon.Positions, cut.Positions);
        Assert.Same(ribbon.Uvs, cut.Uvs);
        Assert.Same(ribbon.Normals, cut.Normals);
        Assert.Equal(ribbon.Indices[..18], cut.Indices);
        var closed = MeshBuilders.RoadRibbon([At(-100, 10), At(-90, 20), At(-100, 30)], 6, true);
        Assert.Equal(closed.Indices, PalaceSite.ClearAuthoredGround(closed, 528000, 183200).Indices);
    }

    [Fact] public void MemorialPathQuadsAreClearedOverTheBasin()
    {
        Vector3 At(double de, double dn) => WorldFrame.ToLocal(529154 + de, 179739 + dn, 6, 528000, 183200);
        var ribbon = MeshBuilders.RoadRibbon([At(29, -60), At(29, -20), At(29, 0), At(29, 20), At(29, 60)], 4, false);
        Assert.Equal([.. ribbon.Indices[..6], .. ribbon.Indices[18..]], PalaceSite.ClearAuthoredGround(ribbon, 528000, 183200).Indices);
    }

    [Fact] public void MemorialGround_ClampsInsideFootprint_LeavesOutsideAlone()
    {
        const double e = 529154, n = 179739;
        Assert.Equal(PalaceSite.MemorialBase, PalaceSite.MemorialGround(e, n, 8.39));              // the mound under the monument
        Assert.Equal(PalaceSite.MemorialBase, PalaceSite.MemorialGround(e + 25.8, n, 6.18));       // the high side of the rim
        Assert.Equal(PalaceSite.MemorialBase, PalaceSite.MemorialGround(e, n - 33.9, 5.8));        // under the basin lip
        Assert.Equal(4.2, PalaceSite.MemorialGround(e - 20, n, 4.2));                              // already lower: kept
        Assert.Equal(5.8, PalaceSite.MemorialGround(e, n + 34.1, 5.8));                            // the plaza beyond
        Assert.Equal(9.0, PalaceSite.MemorialGround(529076, 179683, 9.0));                         // the Palace forecourt
        Assert.True(PalaceSite.MemorialBase + 0.24 - 0.02 >= PalaceSite.MemorialGround(e + 10, n + 10, 7.6)); // under the lowest step's top
    }

    [Fact] public void TheRedRingRoundTheMemorialKeepsOffItsGroundAndTheForecourt()
    {
        Assert.True(PalaceSite.InRedRing(529197, 179767 - 3));        // the Mall's mouth into the roundabout
        Assert.True(PalaceSite.InRedRing(529154, 179739 + 45));       // Queen's Gardens north of the Memorial
        Assert.False(PalaceSite.InRedRing(529154, 179739 + 20));      // the Memorial's own ground
        Assert.False(PalaceSite.InRedRing(529154, 179739 + 70));      // beyond the ring
        var (fe, fn) = PalaceSite.Bng(0, 45);                         // the forecourt's edge nearest the Memorial
        Assert.True(double.Hypot(fe - 529154, fn - 179739) < PalaceSite.RedRingM);
        Assert.False(PalaceSite.InRedRing(fe, fn));
    }

    [Fact] public void WalkersKeepOffTheMemorial()
    {
        var roads = new FootpathNet.Roads([PalaceSite.MemorialWalkClearing], 528000, 183200);
        Vector2 At(double de, double dn) { var v = WorldFrame.ToLocal(529154 + de, 179739 + dn, 0, 528000, 183200); return new(v.X, v.Z); }
        Assert.False(roads.Clear(At(0, 12)));    // the OSM path over the top step
        Assert.False(roads.Clear(At(-29, 4)));   // the path round the basin
        Assert.True(roads.Clear(At(0, 37)));     // the plaza beyond the kerb
    }
}
