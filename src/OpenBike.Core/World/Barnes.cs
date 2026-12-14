namespace OpenBike.Core.World;

/// <summary>W5 barnes: the route's own fronts. Castelnau's semi-detached villas (and the village's Victorian houses), the village's shops on Church Road
/// and Barnes High Street, and Shepherds Bush Road's terraces. The districts' boxes (LocalDistricts) hold the streets; the street a
/// building is tagged with (facades.json) picks the family, so side streets keep the shared rules.</summary>
public static class Barnes
{
    static bool House(FacadeTags? t) => t?.Use is "house" or "residential" or "detached" or "semidetached_house" or "terrace";

    // A run of neighbours (80 m of the street) shares its painted or brick finish, as the real rows do.
    static bool Painted(double north) => (uint)Math.Floor(north / 80) * 2654435761u >> 30 == 0;

    public static (LondonBay Bay, int? Elevation, double Pitch)? Style(Building b, FacadeTags? tags, double north,
        double width, uint seed)
    {
        if (width < 3 || b.Style == "civic" || tags?.Shop == "pub" ||
            tags?.Use is "church" or "chapel" or "school" or "garage" or "garages" or "shed" or "industrial" or "train_station"
                or "fire_station" or "office" or "dormitory" or "construction" or "apartments") return null;
        bool commercial = tags?.Shop is not null || tags?.Use is "retail" or "commercial";
        // A terrace house turned hotel keeps its terrace's front; a named hall or library keeps its own.
        bool hotel = tags?.Use == "hotel" || b.Name.Contains("Hotel", StringComparison.Ordinal) || b.Name.EndsWith(" Inn", StringComparison.Ordinal);
        if (!commercial && !hotel && !string.IsNullOrEmpty(b.Name)) return null;
        var h = b.HeightM;
        switch (tags?.Street)
        {
            // The village's shops, and the parade at Castelnau's bridge end.
            case "Castelnau" or "Church Road" or "Barnes High Street" when commercial && h is >= 5.7 and < 11.5:
                return (LondonBay.BarnesVillage, h < 8 ? (int)(seed & 1) : Painted(north) ? 3 : 2, 5);
            // Castelnau's villas, and the village's Victorian houses between the shops.
            case "Castelnau" or "Church Road" or "Barnes High Street" when House(tags) && h is >= 5 and < 11.5:
                return (LondonBay.CastelnauVilla, h >= 8.5 ? 3 : Painted(north) ? 2 : (int)(seed & 1), 7.2);
            case "Shepherds Bush Road" when h is >= 8 and < 14 && width <= 40:
                if (commercial) return (LondonBay.BushTerrace, (int)(seed & 1), 6);
                if (House(tags) || hotel || tags?.Use is null) return (LondonBay.BushTerrace, Painted(north) ? 3 : 2, 6);
                return null;
            default:
                return null;
        }
    }
}
