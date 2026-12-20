using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class DistrictStyleTests
{
    static Building Plot(double e, double n, double height, string name = "") =>
        new("plot", name, [[e-4,n-5], [e+4,n-5], [e+4,n+5], [e-4,n+5]], 0, height, "brick");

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
