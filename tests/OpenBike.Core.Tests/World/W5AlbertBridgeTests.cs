using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 albert-bridge: real buildings (ids, first footprint vertex, height, style and facades.json tags of london_p1) get their
/// district's local frontage (LocalDistricts, AlbertBridgeLocal).</summary>
public class W5AlbertBridgeTests
{
    static (LondonBay Bay, int? Elevation, double Pitch)? Style(string district, string id, double e, double n, double height,
        string style, string street, string? use, string? shop)
    {
        var d = LocalDistricts.At(e, n);
        Assert.Equal(district, d?.Name);
        var b = new Building(id, "", [[e, n]], 0, height, style);
        return d!.Style(b, new FacadeTags(Street: street, Use: use, Shop: shop), "side-street", e, n, 12,
            LondonFrontages.AppearanceSeed(id));
    }

    [Theory]
    [InlineData("osm-1109765902", 523322.48, 175853.77, 9.17, "modern", "Lower Richmond Road", "retail", "shop", 0)]
    [InlineData("osm-428808380", 524111.66, 175529.08, 9.92, "brick", "Putney High Street", null, "food", 1)]
    [InlineData("osm-32432479", 524476.73, 175271.83, 7.32, "brick", "Putney Bridge Road", "house", null, 3)]
    public void Putney_parades_and_terraces(string id, double e, double n, double height, string style, string street, string? use,
        string? shop, int elevation) =>
        Assert.Equal((LondonBay.PutneyParade, (int?)elevation, 5.4), Style("putney", id, e, n, height, style, street, use, shop));

    [Theory]
    [InlineData("osm-389878835", 526229.35, 175405.5, 21.4, "York Road", 2)]   // Nautical House
    [InlineData("osm-455386526", 526709.92, 176478.4, 15.63, "Lombard Road", 1)]   // Groveside Court
    [InlineData("osm-1116653775", 526527.12, 175716.59, 35.2, "Gartons Way", 3)]   // Lambert House
    public void Wandsworth_riverside_flats(string id, double e, double n, double height, string street, int elevation) =>
        Assert.Equal((LondonBay.RiversideBlock, (int?)elevation, 7.0),
            Style("wandsworth-riverside", id, e, n, height, "brick", street, "apartments", null));

    [Theory]
    [InlineData("osm-860771180", 527410.22, 179300.87, 16.0, "Beauchamp Place", "apartments", null, 1)]   // Beauchamp Mansions
    [InlineData("osm-860291065", 527523.8, 179377.68, 16.0, "Hans Road", "apartments", "fashion", 0)]   // Hans Court
    [InlineData("osm-863467169", 527276.7, 179177.18, 12.8, "Brompton Road", null, "florist", 0)]
    [InlineData("osm-154293387", 527090.86, 179039.19, 12.8, "Thurloe Place", "apartments", null, 3)]
    public void Knightsbridge_red_mansions(string id, double e, double n, double height, string street, string? use, string? shop,
        int elevation) =>
        Assert.Equal((LondonBay.RedMansion, (int?)elevation, 6.0), Style("knightsbridge", id, e, n, height, "brick", street, use, shop));

    [Fact]
    public void The_named_landmarks_and_storage_sheds_keep_the_shared_rules()
    {
        Assert.Null(Style("knightsbridge", "osm-25739565", 527697.9, 179413.71, 22.4, "brick", "Brompton Road", "retail", "shop"));   // Harrods
        Assert.Null(Style("wandsworth-riverside", "osm-960891674", 526700, 176400, 17.3, "brick", "Lombard Road", null, "shop"));
        Assert.Null(Style("putney", "osm-1008749590", 524500, 175300, 4.0, "brick", "Putney Bridge Road", "house", null));
    }
}
