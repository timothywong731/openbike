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
    [InlineData("osm-389878837", 526221.68, 175455.42, 33.02, "Juniper Drive", 3)]   // Discovery House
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
        Assert.Null(Style("wandsworth-riverside", "osm-1116653775", 526527.12, 175716.59, 35.2, "brick", "Gartons Way", "apartments",
            null));   // Lambert House: past a third's stretch of the tower
    }

    /// <summary>Review fix: a building under 4.7 m no family fits keeps the pre-district rule, no wall (the Putney Bridge Road cottage
    /// row had taken the 7.4 m mews squashed to 0.55 on the wall facing the route: without the rule this one does); at 5 m the same
    /// house is the terrace house.</summary>
    [Theory]
    [InlineData(3.95, null)]
    [InlineData(5.0, LondonBay.PutneyParade)]
    public void A_low_cottage_on_Putney_Bridge_Road_gets_no_wall(double height, LondonBay? bay)
    {
        const string id = "osm-1008749588";
        double e = 524240, n = 175400;
        var road = new GraphEdge("putney-bridge-road", "Putney Bridge Road", "a", "b",
            [.. Enumerable.Range(0, 51).Select(i => new TrackSample(e - 50 + 2d * i, n - 10, 0, 0, 0, 0, "putney-bridge-road", 2d * i, 1))],
            100, 8);
        var cottage = new Building(id, "", [[e - 4, n], [e + 4, n], [e + 4, n + 6], [e - 4, n + 6]], 0, height, "brick");
        var tags = new LondonFacadeData(new() { [id] = new FacadeTags("Putney Bridge Road", Use: "house") });
        var walls = new LondonFrontages([road], null, tags).Walls(cottage).ToArray();
        if (bay is null) Assert.Empty(walls);
        else Assert.Contains(walls, w => w.Bay == bay && w.OutNorth < -.9);
    }

    /// <summary>W6: each landmark's OSM way is replaced by its model only when the model is loaded, and the street kit keeps off its face.</summary>
    [Theory]
    [InlineData("osm-29795", "v-and-a")]
    [InlineData("osm-237702955", "cambridge-house")]
    [InlineData("osm-38215816", "st-lukes-chelsea")]
    [InlineData("osm-185084284", "royal-artillery-memorial")]
    [InlineData("osm-25739565", "harrods")]
    [InlineData("osm-851727368", "brompton-oratory")]
    [InlineData("osm-3848545", "burlington-house")]
    [InlineData("osm-96128938", "st-mary-putney")]
    [InlineData("osm-290321029", "simpsons-piccadilly")]
    [InlineData("osm-38318289", "the-lanesborough")]
    [InlineData("osm-26706806", "the-ritz")]
    [InlineData("osm-149173471", "palace-theatre")]
    [InlineData("osm-32427834", "chelsea-old-town-hall")]
    [InlineData("osm-369245408", "london-pavilion")]
    [InlineData("osm-149173469", "lyric-theatre")]
    [InlineData("osm-149173453", "apollo-theatre")]
    [InlineData("osm-149173466", "gielgud-theatre")]
    [InlineData("osm-149173477", "sondheim-theatre")]
    [InlineData("osm-300351504", "park-tower-knightsbridge")]
    [InlineData("osm-535163549", "lombard-wharf")]
    [InlineData("osm-231522322", "brompton-road-station")]
    [InlineData("osm-211484721", "fortnum-and-mason")]
    [InlineData("osm-1011414093", "star-and-garter-putney")]
    public void The_landmarks_replace_their_osm_buildings(string id, string model)
    {
        IReadOnlySet<string> loaded = new HashSet<string> { model };
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));
        Assert.True(StreetFurniture.FaceM("london_p1", id, loaded, RegentsSet.Empty) > 0);
        Assert.True(NearbySite.Replaces("london_p1", id, loaded));
    }
}
