using System.Globalization;
using System.Text;

namespace OpenBike.Core.World;

/// <summary>A district's own frontage style: the bay family, elevation and pitch for a wall, or null to leave it to the shared rules.</summary>
public delegate (LondonBay Bay, int? Elevation, double Pitch)? LocalStyle(Building b, FacadeTags? tags, string road,
    double east, double north, double width, uint seed);

/// <summary>A district (BNG box) with its own frontage families. Families and MaxHeightM are mirrored to tools/worldbuild/local_types.json.
/// LowByStyleOnly: a building under 4.7 m gets a wall only from Style, never from the shared rules (the mews and the primary wall).</summary>
public sealed record LocalDistrict(string Name, double E0, double N0, double E1, double N1,
    IReadOnlyList<LondonBay> Families, double MaxHeightM, LocalStyle Style, bool LowByStyleOnly = false);

/// <summary>Registry of local districts; a wave adds its own entry to All instead of touching LondonFrontages.Walls.</summary>
public static class LocalDistricts
{
    public static readonly IReadOnlyList<LocalDistrict> All =
    [
        new("west", 517450, 179650, 525940, 181150, [LondonBay.WestHouse, LondonBay.Parade], 22,
            (b, tags, road, east, _, width, seed) => WestLondon.Style(b, tags, road, east, width, seed)),

        // W5 albert-bridge
        new("putney", 523150, 174850, 525300, 175960, [LondonBay.PutneyParade], 14, AlbertBridgeLocal.Putney, true),
        new("wandsworth-riverside", 525700, 174860, 526900, 176760, [LondonBay.RiversideBlock], 34.4, AlbertBridgeLocal.Riverside,
            true),
        new("knightsbridge", 527000, 178950, 527800, 179600, [LondonBay.RedMansion], 27, AlbertBridgeLocal.Knightsbridge, true),

        // W5 barnes
        new("barnes-village", 521740, 176120, 522445, 176690, [LondonBay.BarnesVillage, LondonBay.CastelnauVilla], 12,
            (b, tags, _, east, north, width, seed) => Barnes.Style(b, tags, east, north, width, seed)),
        new("castelnau", 522355, 176690, 522935, 177980, [LondonBay.CastelnauVilla, LondonBay.BarnesVillage], 12,
            (b, tags, _, east, north, width, seed) => Barnes.Style(b, tags, east, north, width, seed)),
        new("shepherds-bush-road", 523320, 178950, 523580, 179650, [LondonBay.BushTerrace], 14,
            (b, tags, _, east, north, width, seed) => Barnes.Style(b, tags, east, north, width, seed)),

        // W5 richmond
        new("richmond", 517700, 173650, 518500, 175560, [LondonBay.RichmondParade, LondonBay.RichmondGeorgian, LondonBay.KewRoadVilla], 16,
            Richmond.Style),
        new("kew", 518300, 175560, 519420, 178420, [LondonBay.RichmondParade, LondonBay.RichmondGeorgian, LondonBay.KewRoadVilla], 16,
            Richmond.Style),

        // W5 albert-hall
        new("chiswick-king-street", 520300, 178380, 523320, 178760, [LondonBay.ChiswickParade], 16, AlbertHallLocal.Chiswick, true),
        new("kensington", 523620, 178550, 525950, 179650, [LondonBay.KensingtonTerrace, LondonBay.RedMansion], 18,
            AlbertHallLocal.Kensington, true),

        // W5 ealing-broadway-trafalgar-square

        // W5 task-10 (R1, R2)
        // W5 palace-limehouse (R1)
        new("cable-street", 533950, 180740, 536360, 181080, [LondonBay.CableTerrace, LondonBay.StepneyWalkup, LondonBay.StepneyDeck],
            19.5, CableStreet.Style, true),

        // W5 palace-tottenham-court-road
        new("charing-cross-road", 529800, 180860, 530000, 181265, [LondonBay.CharingCrossRoad], 24,
            PalaceTottenhamCourtRoadLocal.CharingCrossRoad, true),
        new("covent-garden", 530000, 180655, 530350, 180900, [LondonBay.CoventGardenShop], 24, PalaceTottenhamCourtRoadLocal.CoventGarden,
            true),

        // W5 task-11 (R3)
        new("chelsea-embankment", 527280, 177600, 527900, 178100, [LondonBay.RedMansion, LondonBay.RichmondGeorgian], 22,
            ChelseaBridgePalaceLocal.Chelsea, true),
        new("pimlico-road", 527980, 178270, 528600, 178560,
            [LondonBay.PimlicoParade, LondonBay.RedMansion, LondonBay.RichmondGeorgian], 17, ChelseaBridgePalaceLocal.Pimlico, true),
        new("victoria-grosvenor", 528730, 179050, 529030, 179430, [LondonBay.GrosvenorGardens, LondonBay.RedMansion], 31,
            ChelseaBridgePalaceLocal.Victoria, true),

        // W5 task-12 (R4, R5)

    ];

    /// <summary>The first district whose box holds the point (west edges inclusive for east, exclusive for north, as WestLondon.InDistrict).</summary>
    public static LocalDistrict? At(double e, double n) =>
        All.FirstOrDefault(d => e >= d.E0 && e < d.E1 && n > d.N0 && n < d.N1);

    /// <summary>The text of tools/worldbuild/local_types.json (1-space indent, trailing newline).</summary>
    public static string Json()
    {
        static string N(double v) => v.ToString("0.###", CultureInfo.InvariantCulture);
        var sb = new StringBuilder("{\n \"districts\": [\n");
        for (var i = 0; i < All.Count; i++)
        {
            var d = All[i];
            sb.Append("  {\n")
              .Append($"   \"name\": \"{d.Name}\",\n")
              .Append($"   \"box\": [{N(d.E0)}, {N(d.N0)}, {N(d.E1)}, {N(d.N1)}],\n")
              .Append($"   \"families\": [{string.Join(", ", d.Families.Select(f => $"\"{f}\""))}],\n")
              .Append($"   \"max_height_m\": {N(d.MaxHeightM)}\n")
              .Append(i < All.Count - 1 ? "  },\n" : "  }\n");
        }
        return sb.Append(" ]\n}\n").ToString();
    }
}
