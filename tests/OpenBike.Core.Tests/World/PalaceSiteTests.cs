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
        // The forecourt runs to the railings' pavement islands (OSM 374946373 etc., 50 m out), not into the red plaza beyond.
        var (pe, pn) = PalaceSite.Bng(0, 49.5); Assert.True(PalaceSite.InForecourt(pe, pn));
        (pe, pn) = PalaceSite.Bng(0, 50.5); Assert.False(PalaceSite.InForecourt(pe, pn));
    }

    [Fact] public void TheMemorialIsCentredOnItsSurveyedFootprint()
    {
        // OSM 374945234 / the crescent pools 374945230 and 374945232: centre (0.45, 98.7) in the east-front frame.
        var (u, v) = PalaceSite.Local(PalaceSite.MemorialE, PalaceSite.MemorialN);
        Assert.InRange(u, 0.35, 0.55); Assert.InRange(v, 98.6, 98.8);
        Assert.True(PalaceSite.InMemorial(PalaceSite.MemorialE + 36.5, PalaceSite.MemorialN));   // the paved surround to the kerb
        Assert.False(PalaceSite.InMemorial(PalaceSite.MemorialE + 37.5, PalaceSite.MemorialN));  // the roundabout carriageway
    }

    [Fact] public void ThePlazaBeforeThePalaceIsTheRedRoadNotTheForecourtOrTheMemorial()
    {
        bool At(double u, double v) { var (e, n) = PalaceSite.Bng(u, v); return PalaceSite.InRedPlaza(e, n); }
        Assert.True(At(0, 55));       // between the railings' islands and the Memorial
        Assert.True(At(-60, 52));     // towards the Constitution Hill mouth
        Assert.True(At(60, 70));      // towards Spur Road
        Assert.False(At(0, 45));      // the forecourt's pavement islands
        Assert.False(At(0, 70));      // the Memorial's surround (its kerb is 37 m from the centre, at v 61.7)
        Assert.False(At(-80, 70));    // the lawn panel west of Constitution Hill's mouth
        Assert.True(At(-45, 85));     // beside the Memorial on the Palace's side of the ring, before Constitution Hill's carriageway
        Assert.True(At(45, 85));      // and before Queen's Gardens
        Assert.False(At(-45, 110));   // the Mall's side of the ring: its pavements stay stone
        Assert.False(At(0, 140));     // The Mall's mouth: the ring's road cells, not the whole ground
    }

    [Fact] public void FrameMatchesTheEastFrontAndTheListedMemorialAnchor()
    {
        var (u, v) = PalaceSite.Local(529076, 179683);
        Assert.Equal(0, u); Assert.Equal(0, v);
        (u, v) = PalaceSite.Local(529045.47, 179727.79);
        Assert.InRange(u, -55, -53); Assert.InRange(v, 0, 2);
        (u, v) = PalaceSite.Local(529154, 179739);
        Assert.InRange(u, -2, 1); Assert.InRange(v, 95, 97);
        var (e, n) = PalaceSite.Bng(u, v);
        Assert.Equal(529154, e, 6); Assert.Equal(179739, n, 6);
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

    [Fact] public void TheCanadaGateMouthIsClearOfTrees()
    {
        // OSM trees on the service way through the central portal (570086237), in front of and just behind the screen (u -93.5).
        Assert.True(PalaceSite.ReplaceVegetation(529105.68, 179809.15));
        Assert.True(PalaceSite.ReplaceVegetation(529104.06, 179798.81));
        Assert.True(PalaceSite.ReplaceVegetation(529101.34, 179817.01));
        foreach (var (u, v) in new[] { (-115.0, 97.0), (-93.5, 125.0), (-60.0, 97.0) })   // Green Park, along the screen, the plaza
        {
            var (e, n) = PalaceSite.Bng(u, v);
            Assert.False(PalaceSite.ReplaceVegetation(e, n));
        }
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
        Vector3 At(double de, double dn) => WorldFrame.ToLocal(PalaceSite.MemorialE + de, PalaceSite.MemorialN + dn, 6, 528000, 183200);
        var ribbon = MeshBuilders.RoadRibbon([At(29, -60), At(29, -20), At(29, 0), At(29, 20), At(29, 60)], 4, false);
        Assert.Equal([.. ribbon.Indices[..6], .. ribbon.Indices[18..]], PalaceSite.ClearAuthoredGround(ribbon, 528000, 183200).Indices);
    }

    [Fact] public void PlazaQuadsOfAGreyStreetAreClearedSoTheRedGroundShows()
    {
        Vector3 At(double u, double v) { var p = PalaceSite.Bng(u, v); return WorldFrame.ToLocal(p.E, p.N, 6, 528000, 183200); }
        // An OSM pedestrian-area outline crossing the plaza (374946176): out of the plaza, across it, out again on the lawn.
        var ribbon = MeshBuilders.RoadRibbon([At(-110, 56), At(-90, 56), At(-30, 56), At(30, 56), At(90, 56), At(110, 56)], 4, false);
        Assert.Equal(ribbon.Indices, PalaceSite.ClearAuthoredGround(ribbon, 528000, 183200).Indices);   // a red street stays whole
        Assert.Equal([.. ribbon.Indices[..6], .. ribbon.Indices[24..]], PalaceSite.ClearAuthoredGround(ribbon, 528000, 183200, plaza: true).Indices);
    }

    [Fact] public void MemorialGround_ClampsInsideFootprint_LeavesOutsideAlone()
    {
        const double e = PalaceSite.MemorialE, n = PalaceSite.MemorialN;
        Assert.Equal(PalaceSite.MemorialBase, PalaceSite.MemorialGround(e, n, 8.39));              // the mound under the monument
        Assert.Equal(PalaceSite.MemorialBase, PalaceSite.MemorialGround(e + 25.8, n, 6.18));       // the high side of the pools' rim
        Assert.Equal(PalaceSite.MemorialBase, PalaceSite.MemorialGround(e, n - 29.9, 5.8));        // under the surround's inner edge
        Assert.Equal(4.2, PalaceSite.MemorialGround(e - 20, n, 4.2));                              // already lower: kept
        Assert.Equal(5.8, PalaceSite.MemorialGround(e, n + 30.1, 5.8));                            // under the paved surround
        Assert.Equal(9.0, PalaceSite.MemorialGround(529076, 179683, 9.0));                         // the Palace forecourt
        Assert.True(PalaceSite.MemorialBase + 0.24 - 0.02 >= PalaceSite.MemorialGround(e + 10, n + 10, 7.6)); // under the lowest step's top
    }

    [Fact] public void TheRedRingRoundTheMemorialKeepsOffItsGroundAndTheForecourt()
    {
        Assert.True(PalaceSite.InRedRing(529197, 179767 - 3));        // the Mall's mouth into the roundabout
        Assert.True(PalaceSite.InRedRing(PalaceSite.MemorialE, PalaceSite.MemorialN + 45));    // Queen's Gardens north of the Memorial
        Assert.False(PalaceSite.InRedRing(PalaceSite.MemorialE, PalaceSite.MemorialN + 20));   // the Memorial's own ground
        Assert.False(PalaceSite.InRedRing(PalaceSite.MemorialE, PalaceSite.MemorialN + 70));   // beyond the ring
        var (fe, fn) = PalaceSite.Bng(0, 45);                         // the forecourt's pavement islands nearest the Memorial
        Assert.True(double.Hypot(fe - PalaceSite.MemorialE, fn - PalaceSite.MemorialN) < PalaceSite.RedRingM);
        Assert.False(PalaceSite.InRedRing(fe, fn));
    }

    [Fact] public void WalkersKeepOffTheMemorial()
    {
        var roads = new FootpathNet.Roads([PalaceSite.MemorialWalkClearing], 528000, 183200);
        Vector2 At(double de, double dn) { var v = WorldFrame.ToLocal(PalaceSite.MemorialE + de, PalaceSite.MemorialN + dn, 0, 528000, 183200); return new(v.X, v.Z); }
        Assert.False(roads.Clear(At(0, 12)));    // the OSM path round the podium
        Assert.False(roads.Clear(At(-29, 4)));   // the footway round the pools (167059075)
        Assert.True(roads.Clear(At(0, 38)));     // the roundabout beyond the kerb
    }
}
