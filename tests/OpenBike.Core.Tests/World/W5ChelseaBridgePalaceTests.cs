using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

/// <summary>W5 chelsea-bridge-palace: real buildings (ids, first footprint vertex, height, style and facades.json tags of london_p1)
/// get their district's local frontage (LocalDistricts, ChelseaBridgePalaceLocal).</summary>
public class W5ChelseaBridgePalaceTests
{
    static (LondonBay Bay, int? Elevation, double Pitch)? Style(string district, string id, double e, double n, double height,
        string style, string street, string? use, string? shop, string? material = null)
    {
        var d = LocalDistricts.At(e, n);
        Assert.Equal(district, d?.Name);
        var b = new Building(id, "", [[e, n]], 0, height, style);
        return d!.Style(b, new FacadeTags(Street: street, Use: use, Material: material, Shop: shop), "side-street", e, n, 12,
            LondonFrontages.AppearanceSeed(id));
    }

    [Theory]
    [InlineData("osm-12269082", 527590.32, 177783.2, 12.8, "Cheyne Court", "apartments", LondonBay.RedMansion, 3)]   // Cheyne Court
    [InlineData("osm-902524020", 527785.07, 178018.36, 18.83, "Ormonde Gate", "apartments", LondonBay.RedMansion, 1)]
    [InlineData("osm-905138716", 527378.32, 177677.54, 12.8, "Cheyne Walk", "house", LondonBay.RichmondGeorgian, 3)]   // Georgian stretch
    [InlineData("osm-860055609", 527568.95, 177742.97, 12.8, "Cheyne Walk", "house", LondonBay.RichmondGeorgian, 3)]   // the east end
    [InlineData("osm-903269522", 527658.94, 177847.65, 9.6, "Royal Hospital Road", "house", LondonBay.RichmondGeorgian, 1)]
    [InlineData("osm-903269523", 527655.29, 177842.24, 9.6, "Royal Hospital Road", "house", LondonBay.RichmondGeorgian, 2)]
    [InlineData("osm-902224515", 527620.21, 177757.5, 6.4, "Royal Hospital Road", "terrace", LondonBay.RichmondGeorgian, 0)]
    public void Chelsea_mansions_and_georgian_houses(string id, double e, double n, double height, string street, string use,
        LondonBay bay, int elevation) =>
        Assert.Equal((bay, (int?)elevation, bay == LondonBay.RedMansion ? 6.0 : 5.8),
            Style("chelsea-embankment", id, e, n, height, "brick", street, use, null));

    [Theory]
    [InlineData("osm-535769842", 528244.04, 178414.06, 9.6, "brick", "shop", 1)]   // Sibyl Colefax & John Fowler
    [InlineData("osm-535769837", 528228.59, 178408.95, 9.6, "brick", "books", 0)]   // Jamb
    [InlineData("osm-535799339", 528258.11, 178439.32, 9.6, "stucco", "shop", 2)]   // Czech & Speake
    [InlineData("osm-544478858", 528288.7, 178440.18, 13.8, null, "books", 3)]   // Christopher Butterworth
    public void Pimlico_road_parades(string id, double e, double n, double height, string? material, string shop, int elevation) =>
        Assert.Equal((LondonBay.PimlicoParade, (int?)elevation, 5.2),
            Style("pimlico-road", id, e, n, height, "brick", "Pimlico Road", null, shop, material));

    [Theory]
    [InlineData("osm-807329715", 527982.76, 178328.98, 12.8, "Sloane Court West", "terrace", LondonBay.RedMansion, 3)]
    [InlineData("osm-535799153", 528280.2, 178412.84, 9.6, "Bloomfield Terrace", "house", LondonBay.RichmondGeorgian, 1)]
    public void Pimlico_houses_and_mansions_are_chelseas(string id, double e, double n, double height, string street, string use,
        LondonBay bay, int elevation) =>
        Assert.Equal((bay, (int?)elevation, bay == LondonBay.RedMansion ? 6.0 : 5.8),
            Style("pimlico-road", id, e, n, height, "brick", street, use, null, "brick"));

    [Theory]
    [InlineData("osm-538990085", 528862.3, 179300.49, 15.47, "Victoria Square", "house", null, LondonBay.GrosvenorGardens, 0)]
    [InlineData("osm-211340325", 528888.18, 179237.12, 15.77, "Buckingham Palace Road", null, "fashion", LondonBay.GrosvenorGardens, 1)]
    [InlineData("osm-538990058", 528895.89, 179276.45, 16.64, "Buckingham Palace Road", null, null, LondonBay.GrosvenorGardens, 1)]
    [InlineData("osm-147253652", 528748.02, 179193.88, 24.52, "Grosvenor Gardens", null, null, LondonBay.GrosvenorGardens, 2)]
    [InlineData("osm-147253660", 528790.96, 179096.54, 29.35, "Grosvenor Gardens", null, null, LondonBay.GrosvenorGardens, 3)]
    [InlineData("osm-538457911", 528971.66, 179367.01, 23.31, "Buckingham Palace Road", null, "food", LondonBay.GrosvenorGardens, 2)]   // the Rubens
    [InlineData("osm-538449874", 528978.86, 179393.89, 20.57, "Buckingham Palace Road", null, "books", LondonBay.RedMansion, 2)]   // Warwick House
    [InlineData("osm-538437383", 528993.76, 179428.32, 23.7, "Buckingham Palace Road", "apartments", "food", LondonBay.RedMansion, 2)]   // Rosscourt Mansions
    [InlineData("osm-538435055", 528996.32, 179390.71, 23.83, "Palace Place", null, null, LondonBay.RedMansion, 1)]
    public void Victoria_stucco_houses_french_blocks_and_red_mansions(string id, double e, double n, double height, string street,
        string? use, string? shop, LondonBay bay, int elevation) =>
        Assert.Equal((bay, (int?)elevation, 6.0), Style("victoria-grosvenor", id, e, n, height, "brick", street, use, shop));

    [Fact]
    public void The_landmarks_pubs_modern_blocks_and_low_shops_keep_the_shared_rules()
    {
        Assert.Null(Style("pimlico-road", "osm-147249462", 528381.94, 178458.51, 13.03, "brick", "Pimlico Road", null, "pub"));   // The Orange
        Assert.Null(Style("pimlico-road", "osm-174444765", 528396.65, 178453.69, 14.44, "civic", "St. Barnabas Street", "church",
            null, "stone"));
        Assert.Null(Style("chelsea-embankment", "osm-902224518", 527610.33, 177714.63, 12.8, "brick", "Chelsea Embankment", "house",
            null));   // Swan House
        Assert.Null(Style("victoria-grosvenor", "osm-78961", 528909, 179402, 11.06, "brick", "The Royal Mews", null, null));
        Assert.Null(Style("victoria-grosvenor", "osm-538990064", 528916.12, 179304.88, 9.6, "brick", "Buckingham Palace Road", null,
            "pub"));   // Bag O Nails
        Assert.Null(Style("victoria-grosvenor", "osm-451259199", 528917.23, 179225.65, 46.98, "brick", "Sir Simon Milton Square",
            "apartments", "food"));   // Nova
        Assert.Null(Style("pimlico-road", "osm-544503977", 528317.35, 178450.78, 7.47, "brick", "Pimlico Road", null, "shop"));
    }

    /// <summary>The Walls the game fits (as Write_local_walls builds them: every graph edge, the chunk's roads, facades.json, the
    /// kit): Pimlico Road and Royal Hospital Road are fronted streets (LondonFacades.Streets), so a Pimlico Road shop takes its
    /// parade; the National Army Museum, on Royal Hospital Road, keeps its own block (no wall).</summary>
    [Fact]
    public void The_route_fits_pimlico_parades_and_leaves_the_national_army_museum()
    {
        if (!London.Available || !File.Exists(Path.Combine(London.Dir, "facades.json"))) return;
        var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")));
        var edges = RoadGraph.Load(ix.World(File.ReadAllText(Path.Combine(London.Dir, "graph.json")),
            File.ReadAllText(Path.Combine(London.Dir, "routes.json")))).Edges.Values.ToArray();
        var facades = LondonFacadeData.Parse(File.ReadAllText(Path.Combine(London.Dir, "facades.json")));
        var kit = FrontageKit.Parse(File.ReadAllText(Path.Combine(London.Dir, "..", "..", "assets", "manifest", "frontages.json"))).Families;
        var walls = new Dictionary<string, LondonBay[]>();
        foreach (var c in ix.Chunks)
        {
            var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", c.Id, "world.json")));
            var mine = chunk.Buildings.Where(b => b.Id is "osm-535769842" or "osm-10807015").ToArray();
            if (mine.Length == 0) continue;
            var site = new LondonFrontages(edges, chunk.Roads, facades, kit);
            foreach (var b in mine) walls[b.Id] = site.Walls(b).Select(w => w.Bay).ToArray();
        }
        Assert.Contains(LondonBay.PimlicoParade, walls["osm-535769842"]);   // Sibyl Colefax & John Fowler
        Assert.Empty(walls["osm-10807015"]);
    }

    [Fact]
    public void The_districts_overlap_no_other_box()
    {
        var mine = LocalDistricts.All.Where(d => d.Name is "chelsea-embankment" or "pimlico-road" or "victoria-grosvenor").ToArray();
        Assert.Equal(3, mine.Length);
        foreach (var a in mine)
            Assert.DoesNotContain(LocalDistricts.All, b => b != a && a.E0 < b.E1 && b.E0 < a.E1 && a.N0 < b.N1 && b.N0 < a.N1);
    }

    [Theory]
    [InlineData("osm-140328710", "grosvenor-hotel")]
    [InlineData("osm-742341354", "victoria-coach-station")]
    [InlineData("osm-174444765", "st-barnabas-pimlico")]
    [InlineData("osm-111759951", "national-audit-office")]
    [InlineData("osm-78961", "royal-mews")]
    [InlineData("osm-147249462", "the-orange")]
    [InlineData("osm-902224518", "swan-house")]
    [InlineData("osm-1182683505", "cabmens-shelter-chelsea")]
    public void A_landmark_replaces_its_osm_building_only_with_its_glb(string id, string model)
    {
        var heroes = new HashSet<string> { model };
        Assert.Equal(model, NearbySite.ReplacedBy("london_p1", id));
        Assert.False(NearbySite.Replaces("london_p1", id, new HashSet<string>()));
        Assert.True(NearbySite.Replaces("london_p1", id, heroes));
        Assert.True(StreetFurniture.FaceM("london_p1", id, heroes, RegentsSet.Empty) > 0);
    }

    [Fact]
    public void Victoria_station_and_the_new_landmarks_have_roam_cards()
    {
        if (!London.Available) return;
        var all = Destinations.Parse(File.ReadAllText(Path.Combine(London.Dir, "..", "..", "assets", "manifest", "destinations.json")));
        var ranking = new DestinationRanking(RoadGraph.Load(London.Data.Value.World), all);
        foreach (var id in new[] { "victoria-station", "grosvenor-hotel", "victoria-coach-station", "st-barnabas-pimlico",
            "national-audit-office", "royal-mews", "the-orange", "swan-house", "cabmens-shelter-chelsea" })
            Assert.Contains(ranking.Reachable, d => d.Id == id);
    }
}
