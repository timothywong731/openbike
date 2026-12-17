using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 palace-tottenham-court-road: real buildings (ids, first footprint vertex, height, style and facades.json tags of
/// london_p1) get their district's local frontage (LocalDistricts, PalaceTottenhamCourtRoadLocal).</summary>
public class W5PalaceTottenhamCourtRoadTests
{
    static (LondonBay Bay, int? Elevation, double Pitch)? Style(string district, string id, double e, double n, double height,
        string style, FacadeTags tags, string name = "")
    {
        var d = LocalDistricts.At(e, n);
        Assert.Equal(district, d?.Name);
        var b = new Building(id, name, [[e, n]], 0, height, style);
        return d!.Style(b, tags, "side-street", e, n, 12, LondonFrontages.AppearanceSeed(id));
    }

    /// <summary>Tagged roofs only (an untagged one rolls the street's mansard share), facades.json's own tags.</summary>
    [Theory]
    [InlineData("osm-349340737", 529954.2, 180982.9, 16.0, "modern", "Charing Cross Road", null, "flat", 0)]
    [InlineData("osm-993181258", 529864.55, 181095.98, 11.83, "brick", "Old Compton Street", null, "flat", 1)]
    [InlineData("osm-279007859", 529885.2, 181255.1, 12.8, "modern", "Denmark Street", null, "mansard", 2)]   // every low Denmark St front
    [InlineData("osm-561143267", 529874.84, 181100.49, 9.6, "brick", "Charing Cross Road", "stock", null, 2)]   // stock brick (II)
    [InlineData("osm-279007865", 529875.8, 181247.9, 16.0, "brick", "Denmark Street", null, "mansard", 3)]
    public void Charing_cross_road_and_its_side_streets(string id, double e, double n, double height, string style, string street,
        string? colour, string? roof, int elevation) =>
        Assert.Equal((LondonBay.CharingCrossRoad, (int?)elevation, 6.0), Style("charing-cross-road", id, e, n, height, style,
            new FacadeTags(Street: street, Roof: roof, Material: "brick", Colour: colour)));

    /// <summary>Final review: the family's one stock-brick elevation is the mansard range (2), so a stock front under a parapet keeps the
    /// shared rules rather than showing a mansard over parapet side walls.</summary>
    [Theory]
    [InlineData("mansard", 2)]
    [InlineData("flat", null)]
    public void A_stock_brick_charing_cross_road_front_is_the_mansard_range_only_under_a_mansard(string roof, int? elevation) =>
        Assert.Equal(elevation is { } v ? (LondonBay.CharingCrossRoad, (int?)v, 6.0) : null,
            Style("charing-cross-road", "osm-561143267", 529874.84, 181100.49, 9.6, "brick",
                new FacadeTags(Street: "Charing Cross Road", Roof: roof, Material: "brick", Colour: "stock")));

    [Theory]
    [InlineData("osm-558576334", 530303.5, 180700.8, "Bedford Street", "brick", "stock", "flat", 0)]   // 44 Bedford Street (II)
    [InlineData("osm-100013447", 530277.7, 180731.6, "Bedford Street", "stucco", "white", "flat", 1)]
    [InlineData("osm-183362099", 530086.0, 180846.8, "Garrick Street", "brick", "stock", "mansard", 2)]
    public void Covent_garden_shops(string id, double e, double n, string street, string material, string colour, string roof,
        int elevation) =>
        Assert.Equal((LondonBay.CoventGardenShop, (int?)elevation, 5.4), Style("covent-garden", id, e, n, 12.8, "brick",
            new FacadeTags(Street: street, Levels: 4, Material: material, Colour: colour, Roof: roof)));

    /// <summary>Fix round 1: the height guards (6-24 m on Charing Cross Road's streets, 5-24 m in Covent Garden).</summary>
    [Theory]
    [InlineData(5.9, null)]
    [InlineData(6.0, 1)]
    [InlineData(24.0, 0)]
    [InlineData(24.1, null)]
    public void Charing_cross_road_height_guards(double height, int? elevation) =>
        Assert.Equal(elevation is { } v ? (LondonBay.CharingCrossRoad, (int?)v, 6.0) : null,
            Style("charing-cross-road", "osm-993181258", 529864.55, 181095.98, height, "brick",
                new FacadeTags("Old Compton Street", Roof: "flat")));

    [Theory]
    [InlineData(4.9, null)]
    [InlineData(5.0, 0)]
    [InlineData(24.0, 1)]
    [InlineData(24.1, null)]
    public void Covent_garden_height_guards(double height, int? elevation) =>
        Assert.Equal(elevation is { } v ? (LondonBay.CoventGardenShop, (int?)v, 5.4) : null,
            Style("covent-garden", "osm-558576334", 530303.5, 180700.8, height, "brick",
                new FacadeTags("Bedford Street", Material: "brick", Colour: "stock", Roof: "flat")));

    /// <summary>Fix round 1: OSM's masonry wins (stucco and stone keep the shared rules), theatres and stone public buildings keep
    /// theirs, and only the walk's streets take the families (not Chinatown, Soho's other streets or St Martin's Lane).</summary>
    [Fact]
    public void Stucco_stone_theatres_and_other_streets_keep_the_shared_rules()
    {
        Assert.Null(Style("charing-cross-road", "osm-561143268", 529873.48, 181105.26, 9.6, "brick",
            new FacadeTags("Charing Cross Road", Material: "stucco", Colour: "white")));
        Assert.Null(Style("covent-garden", "osm-146481553", 530163.51, 180818.34, 12.8, "modern",
            new FacadeTags("Garrick Street", Use: "commercial", Material: "stucco", Colour: "white", Roof: "mansard")));   // no stucco mansard
        Assert.Null(Style("covent-garden", "osm-146481556", 530035.01, 180804.53, 12.8, "brick",
            new FacadeTags("St Martin's Lane", Material: "stone", Colour: "grey"), "No\u00ebl Coward Theatre"));
        Assert.Null(Style("covent-garden", "osm-146481556", 530035.01, 180804.53, 12.8, "brick",
            new FacadeTags("Garrick Street"), "No\u00ebl Coward Theatre"));   // the name guard alone
        Assert.Null(Style("covent-garden", "osm-146481554", 530056.78, 180823.64, 9.6, "brick",
            new FacadeTags("Garrick Street", Material: "stone")));   // Browns: the stone guard alone
        Assert.Null(Style("charing-cross-road", "osm-993439437", 529822.15, 180876.25, 12.8, "modern",
            new FacadeTags("Gerrard Street", Use: "retail", Material: "brick", Colour: "stock", Roof: "flat")));
    }

    /// <summary>LowByStyleOnly: in the district a building under 4.7 m gets no wall (Style's height guard leaves it, the shared mews
    /// rule may not take it); at 5 m the same building is a Covent Garden shop.</summary>
    [Theory]
    [InlineData(4.5, false)]
    [InlineData(5.0, true)]
    public void A_low_building_in_covent_garden_gets_no_wall(double height, bool walled)
    {
        const string id = "osm-558576334";
        double e = 530300, n = 180700;
        var road = new GraphEdge("bedford-street", "Bedford Street", "a", "b",
            [.. Enumerable.Range(0, 51).Select(i => new TrackSample(e - 50 + 2d * i, n - 10, 0, 0, 0, 0, "bedford-street", 2d * i, 1))],
            100, 8);
        var low = new Building(id, "", [[e - 5, n], [e + 5, n], [e + 5, n + 8], [e - 5, n + 8]], 0, height, "brick");
        var tags = new LondonFacadeData(new() { [id] = new FacadeTags("Bedford Street", Material: "brick", Colour: "stock", Roof: "flat") });
        var walls = new LondonFrontages([road], null, tags).Walls(low).ToArray();
        if (walled) Assert.Contains(walls, w => w.Bay == LondonBay.CoventGardenShop);
        else Assert.Empty(walls);
    }

    /// <summary>Ruling R10: Bedford Street has a street profile, so the route's own bedford-street edge is a main road and the
    /// Bedford Street building facing it takes the covent-garden district's wall (before, Facing found no road there).</summary>
    [Fact]
    public void A_Bedford_Street_building_fronts_the_route_with_a_Covent_Garden_shop()
    {
        const string id = "osm-558576334";   // 44 Bedford Street
        double e = 530300, n = 180700;
        var road = new GraphEdge("bedford-street", "Bedford Street", "a", "b",
            [.. Enumerable.Range(0, 51).Select(i => new TrackSample(e - 50 + 2d * i, n - 10, 0, 0, 0, 0, "bedford-street", 2d * i, 1))],
            100, 8);
        var shop = new Building(id, "", [[e - 5, n], [e + 5, n], [e + 5, n + 8], [e - 5, n + 8]], 0, 12.8, "brick");
        var tags = new LondonFacadeData(new() { [id] = new FacadeTags("Bedford Street", Levels: 4, Material: "brick", Colour: "stock",
            Roof: "flat") });
        var walls = new LondonFrontages([road], null, tags).Walls(shop).ToArray();
        Assert.Contains(walls, w => w.Bay == LondonBay.CoventGardenShop && w.Elevation == 0 && w.OutNorth < -.9);
    }

    [Fact]
    public void Pubs_sited_fronts_landmarks_and_churches_keep_the_shared_rules()
    {
        Assert.Null(Style("charing-cross-road", "osm-175157358", 529994.8, 180869.4, 12.8, "brick",
            new FacadeTags("Charing Cross Road", Shop: "pub", Roof: "flat")));   // the Porcupine (WestLondon.Sites)
        Assert.Null(Style("covent-garden", "osm-565171598", 530162.8, 180859.4, 9.6, "brick",
            new FacadeTags("Rose Street", Shop: "pub", Roof: "flat")));   // the Lamb and Flag
        Assert.Null(Style("charing-cross-road", "osm-149173471", 529893.9, 181024.6, 19.2, "brick",
            new FacadeTags("Romilly Street", Material: "brick")));   // the Palace Theatre (a model replaces it)
        Assert.Null(Style("charing-cross-road", "osm-349327526", 529922.9, 180994.0, 18.9, "civic",
            new FacadeTags("Charing Cross Road", Use: "church")));   // the Welsh Chapel
        Assert.Null(Style("covent-garden", "osm-183362109", 530113.4, 180821.1, 9.6, "brick",
            new FacadeTags("Garrick Street", Material: "stone")));   // the Garrick Club (surveyed)
    }

    /// <summary>W6: each landmark's OSM ways (and, ruling R9, the block under the Hippodrome's corner tower) are replaced by its model
    /// only when the model is loaded, and the street kit keeps off its face.</summary>
    [Theory]
    [InlineData("osm-41117907", "centre-point")]
    [InlineData("osm-41117906", "centre-point")]
    [InlineData("osm-40463234", "st-giles-in-the-fields")]
    [InlineData("osm-1902531", "dover-house")]
    [InlineData("osm-547280182", "dover-house")]
    [InlineData("osm-139940240", "wyndhams-theatre")]
    [InlineData("osm-183362109", "garrick-club")]
    [InlineData("osm-31119923", "gwydyr-house")]
    [InlineData("osm-425013598", "flying-horse")]
    [InlineData("osm-109555", "west-strand-pepperpots")]
    [InlineData("osm-183366864", "dominion-theatre")]
    [InlineData("osm-107056902", "phoenix-theatre")]
    [InlineData("osm-172645316", "london-hippodrome")]
    [InlineData("osm-349340734", "london-hippodrome")]
    [InlineData("osm-140469329", "trafalgar-theatre")]
    [InlineData("osm-139810507", "leicester-square-station")]
    [InlineData("osm-1083568906", "outernet")]
    [InlineData("osm-96237045", "charing-cross-road-books")]
    public void The_landmarks_replace_their_osm_buildings(string id, string model)
    {
        IReadOnlySet<string> loaded = new HashSet<string> { model };
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));
        Assert.True(StreetFurniture.FaceM("london_p1", id, loaded, RegentsSet.Empty) > 0);
        Assert.True(NearbySite.Replaces("london_p1", id, loaded));
    }

    /// <summary>Final review: the street kit and the OSM railings keep off each model's measured front (0-3 m over its ground),
    /// LandmarkFaceM where it stands within 0.3 m of its outlines.</summary>
    [Theory]
    [InlineData("osm-31119923", "gwydyr-house", 6.51)]   // the paved apron, 6.5 m out on Whitehall
    [InlineData("osm-1083568906", "outernet", 2.05)]
    [InlineData("osm-1902531", "dover-house", 1.48)]   // its area railings on the column line
    [InlineData("osm-547280182", "dover-house", 1.48)]
    [InlineData("osm-172645316", "london-hippodrome", 1.37)]
    [InlineData("osm-349340734", "london-hippodrome", 1.37)]
    [InlineData("osm-109555", "west-strand-pepperpots", 1.32)]
    [InlineData("osm-107056902", "phoenix-theatre", 1.27)]
    [InlineData("osm-40463234", "st-giles-in-the-fields", 0.57)]
    [InlineData("osm-139940240", "wyndhams-theatre", 0.48)]
    [InlineData("osm-139810507", "leicester-square-station", 0.37)]
    [InlineData("osm-96237045", "charing-cross-road-books", 0.31)]
    [InlineData("osm-41117907", "centre-point", StreetFurniture.LandmarkFaceM)]
    [InlineData("osm-425013598", "flying-horse", StreetFurniture.LandmarkFaceM)]
    [InlineData("osm-183366864", "dominion-theatre", StreetFurniture.LandmarkFaceM)]
    [InlineData("osm-183362109", "garrick-club", StreetFurniture.LandmarkFaceM)]
    [InlineData("osm-140469329", "trafalgar-theatre", StreetFurniture.LandmarkFaceM)]
    public void The_street_kit_and_railings_keep_off_the_models_fronts(string id, string model, double face)
    {
        IReadOnlySet<string> loaded = new HashSet<string> { model };
        Assert.Equal(face, StreetFurniture.FaceM("london_p1", id, loaded, RegentsSet.Empty));
        double[][] square = [[0, 0], [10, 0], [10, 10], [0, 10]];
        Assert.Equal(face, Assert.Single(StreetFurniture.RailOutlines("london_p1", id, square, loaded, RegentsSet.Empty)).FaceM);
        // an OSM railing section 4 m out (as Gwydyr House's run beside its own railings) goes only by its apron's allowance, and one
        // just past any model's allowance stays
        var clear = StreetFurniture.ClearOfBuildings(StreetFurniture.RailOutlines("london_p1", id, square, loaded, RegentsSet.Empty));
        Assert.Equal(face < 3.9, clear(5, -4, 0));
        Assert.True(clear(5, -face - StreetFurniture.BuildingClearM - .05, 0));
    }
}
