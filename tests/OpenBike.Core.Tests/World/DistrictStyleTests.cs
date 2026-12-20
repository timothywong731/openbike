using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class DistrictStyleTests
{
    static Building Plot(double e, double n, double height, string name = "") =>
        new("plot", name, [[e-4,n-5], [e+4,n-5], [e+4,n+5], [e-4,n+5]], 0, height, "brick");

    [Theory]
    [InlineData("Ealing Broadway", 518000, 180700, WestElevation.Neighbourhood.Ealing)]
    [InlineData("The Vale", 521660, 180095, WestElevation.Neighbourhood.Acton)]
    [InlineData("Shepherds Bush Green", 523700, 179900, WestElevation.Neighbourhood.Bush)]
    [InlineData("Putney Bridge Road", 524800, 175600, WestElevation.Neighbourhood.Putney)]
    [InlineData("Church Road", 522000, 176300, WestElevation.Neighbourhood.Barnes)]
    [InlineData("Church Road", 522000, 180300, null)]
    [InlineData("Kew Green", 519100, 177600, WestElevation.Neighbourhood.Kew)]
    [InlineData("George Street", 517950, 175000, WestElevation.Neighbourhood.Richmond)]
    [InlineData("George Street", 528000, 181400, null)]
    [InlineData("York Road", 530500, 179900, WestElevation.Neighbourhood.SouthBank)]
    public void FacingStreetRespectsDistrictBoundaries(string street, double e, double n, WestElevation.Neighbourhood? district)
        => Assert.Equal(district, WestElevation.District(street, e, n));

    [Theory]
    [InlineData("osm-1322140", LondonMasonry.RedBrick)]
    [InlineData("osm-1065790883", LondonMasonry.ModernStone)]
    [InlineData("osm-54478457", LondonMasonry.Stucco)]
    [InlineData("osm-37743403", LondonMasonry.Service)]
    [InlineData("osm-10807015", LondonMasonry.Service)]
    [InlineData("osm-545040", LondonMasonry.Tudor)]
    public void KnownBuildingsKeepTheirSurveyedFinish(string id, LondonMasonry finish)
    {
        var front = LondonArchitecture.For(Plot(0, 0, 12) with { Id = id }, 0, 0);
        Assert.Equal(finish, front.Masonry);
        Assert.InRange(front.Bays(12), 3, 5);
        Assert.Equal(0, front.RoofRise(26));
        Assert.InRange(new LondonArchitecture(LondonMasonry.RedBrick, 32768).RoofRise(12), 1.3f, 1.4f);
    }

    [Fact] public void StreetFixturesOnlyAttachToDrawnWalls()
    {
        var walls = StreetFurniture.DrawnWalls([Plot(0,0,10), Plot(30,0,2), Plot(60,0,50,"BT Tower")]);
        Assert.True(walls.Near(-4, 0, .1));
        Assert.False(walls.Near(26, 0, .1));
        Assert.False(walls.Near(56, 0, .1));
    }

    [Theory]
    [InlineData("osm-27922125", "all-souls")]
    [InlineData("osm-583928480", "shaftesbury-fountain")]
    [InlineData("osm-27186032", "serpentine-south")]
    [InlineData("osm-161783824", "serpentine-north")]
    [InlineData("osm-1185531228", "memorial-gates")]
    [InlineData("osm-150920358", "nelson-column")]
    [InlineData("osm-297204228", "duke-of-york-column")]
    [InlineData("osm-1187551170", "mall-artillery-memorial")]
    public void ReplacementAvoidsDrawingTheOriginalFootprintTwice(string osm, string model)
        => Assert.Equal(model, NearbySite.ReplacedBy("london_p1", osm));

    [Fact] public void MallLanesTaperBeforeTrafalgarSquare()
    {
        Assert.Equal((1f, 1f), NearbySite.MallLaneMarks(600));
        Assert.Equal((1f, 0f), NearbySite.MallLaneMarks(820));
        Assert.True(NearbySite.DressEdge("charing-cross", 20, 45));
        Assert.True(NearbySite.TrafalgarPrecinct(530018, 180461));
        Assert.False(NearbySite.TrafalgarPrecinct(530018, 180800));
    }

    [Theory]
    [InlineData(521800, 176300, "Barnes High Street", "retail", 9, LondonBay.BarnesVillage)]
    [InlineData(522500, 177600, "Castelnau", "house", 8, LondonBay.CastelnauVilla)]
    [InlineData(523420, 179300, "Shepherds Bush Road", "hotel", 11, LondonBay.BushTerrace)]
    [InlineData(523420, 179300, "Shepherds Bush Road", "retail", 11, LondonBay.BushTerrace)]
    [InlineData(523420, 179300, "Shepherds Bush Road", "office", 11, null)]
    [InlineData(517950, 175000, "George Street", "retail", 5, LondonBay.Parade)]
    [InlineData(517950, 175000, "George Street", null, 10, LondonBay.RichmondParade)]
    [InlineData(518300, 174000, "Richmond Hill", "house", 11, LondonBay.RichmondGeorgian)]
    [InlineData(518600, 176450, "Kew Road", "house", 9, null)] // west of the road, inside the gardens
    [InlineData(518800, 176450, "Kew Road", "house", 9, LondonBay.KewRoadVilla)]
    [InlineData(522300, 178600, "King Street", "retail", 10, LondonBay.ChiswickParade)]
    [InlineData(522300, 178600, "King Street", "house", 10, null)]
    [InlineData(524100, 179000, "Hammersmith Road", "apartments", 14, LondonBay.RedMansion)]
    [InlineData(525499, 179400, "Kensington High Street", "retail", 13, LondonBay.KensingtonTerrace)]
    [InlineData(525500, 179400, "Kensington High Street", "retail", 13, LondonBay.RedMansion)]
    [InlineData(525500, 179400, "Kensington High Street", "house", 13, LondonBay.KensingtonTerrace)]
    public void LocalStyleFollowsTheStreetUseAndPlot(double e, double n, string street, string? use, double height,
        LondonBay? expected)
    {
        var district = LocalDistricts.At(e, n);
        Assert.NotNull(district);
        var style = district.Style(Plot(e, n, height), new(street, Use: use), "side-street", e, n, 8, 1);
        Assert.Equal(expected, style?.Bay);
    }

    [Theory]
    [InlineData("All Saints Church")]
    [InlineData("Union Chapel")]
    [InlineData("Fire Station")]
    [InlineData("Acton Station")]
    [InlineData("Primary School")]
    [InlineData("West College")]
    [InlineData("Town Hall")]
    [InlineData("Council Offices")]
    [InlineData("Housing Association")]
    [InlineData("Public Library")]
    [InlineData("Chiswick Police Station")]
    [InlineData("King Street Cinema")]
    [InlineData("Odeon")]
    [InlineData("New Theatre")]
    [InlineData("Palace Hotel")]
    [InlineData("The Crown Inn")]
    [InlineData("Hilton")]
    [InlineData("Design Museum")]
    [InlineData("Rose Cottage")]
    [InlineData("Porter's Lodge")]
    [InlineData("St. Mary's")]
    [InlineData("St Paul")]
    public void InstitutionalNamesOverrideAnIncidentalShopTag(string name)
    {
        var b = Plot(522300, 178600, 10, name);
        var tags = new FacadeTags("King Street", Shop: "coffee");
        Assert.Null(AlbertHallLocal.Chiswick(b, tags, "king-street", 522300, 178600, 8, 1));
    }

    [Theory]
    [InlineData("Churchill Books")]
    [InlineData("Stationery Supplies")]
    [InlineData("The Hallmark Bookshop")]
    public void PartialWordsDoNotDisqualifyAShop(string name)
    {
        var b = Plot(522300, 178600, 10, name);
        var tags = new FacadeTags("King Street", Shop: "books");
        Assert.Equal(LondonBay.ChiswickParade, AlbertHallLocal.Chiswick(b, tags, "king-street", 522300, 178600, 8, 1)?.Bay);
    }

    [Theory]
    [InlineData("Queen's Court")]
    [InlineData("York House")]
    [InlineData("Market Square")]
    [InlineData("West Tower")]
    [InlineData("Exchange Building")]
    public void NamedBlocksKeepTheirOwnFrontUnlessTheShopOccupiesTheBuilding(string name)
    {
        var b = Plot(524100, 179000, 10, name);
        var shop = new FacadeTags("Hammersmith Road", Shop: "books");
        Assert.Equal(LondonBay.KensingtonTerrace,
            AlbertHallLocal.Kensington(b, shop, "hammersmith-road", 524100, 179000, 8, 1)?.Bay);
        Assert.Null(AlbertHallLocal.Kensington(b, shop with { Use = "apartments" }, "hammersmith-road", 524100, 179000, 8, 1));
    }
}
