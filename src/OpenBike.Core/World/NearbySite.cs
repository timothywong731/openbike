namespace OpenBike.Core.World;

public static class NearbySite
{
    static double Smooth(double from, double to, double value)
    {
        var t = Math.Clamp((value - from) / (to - from), 0, 1);
        return t * t * (3 - 2 * t);
    }

    // OSM has four lanes west of 795 m, then drops a lane before the Admiralty approaches divide.
    // Keep this visual-width profile aligned with the authored Palace kerbs in tools/assets/palace.py.
    public static double MallWidth(double rideWidth, double along) =>
        rideWidth + Math.Max(0, 18 - rideWidth) * Smooth(18, 72, along) * (1 - Smooth(795, 870, along));

    public static (float Left, float Right) MallLaneMarks(double along) =>
        ((float)(Smooth(38, 72, along) * (1 - Smooth(827, 870, along))),
         (float)(Smooth(38, 72, along) * (1 - Smooth(785, 819, along))));

    public static bool Replaces(string area, string feature, IReadOnlySet<string> models) => ReplacedBy(area, feature) is { } model && models.Contains(model);

    /// <summary>The hero (heritage.json) that stands in for a network OSM feature, its GLB there or not (Replaces asks that), or null.</summary>
    public static string? ReplacedBy(string area, string feature) => area != "london_p1" ? null : feature switch
    {
        "osm-27922125" => "all-souls",
        "osm-583928480" => "shaftesbury-fountain",
        "osm-17074208" => "admiralty-arch",
        "osm-185548919" => "apsley-gate",
        "osm-41772567" => "marble-arch",
        "osm-24923117" => "wellington-arch",
        "osm-120316250" => "apsley-house",
        "osm-27186032" => "serpentine-south",
        "osm-161783824" or "osm-645526167" => "serpentine-north",
        "osm-1185531228" or "osm-1185531229" or "osm-1185531230" or "osm-1185531231" => "memorial-gates",
        "osm-1387097848" => "national-gallery",
        "osm-20346396" => "canada-house",
        "osm-30734455" => "south-africa-house",
        "osm-179717015" => "grand-buildings",
        "osm-150920358" => "nelson-column",
        "osm-297204228" => "duke-of-york-column",
        "osm-1187551170" => "mall-artillery-memorial",
        "osm-133153176" => "horse-guards",
        "osm-30734422" => "st-martin-in-the-fields",
        "osm-5983916" => "london-central-mosque",
        // Hyde Park west (M11): the barracks' tower and blocks, the Serpentine Lido, Cumberland Gate Lodge
        "osm-33849701" or "osm-633596100" or "osm-633596101" or "osm-379084043" or "osm-379084044" or "osm-633596102"
            => "hyde-park-barracks",
        "osm-27186053" => "serpentine-lido",
        "osm-186635648" => "cumberland-gate-lodge",
        // Westminster (the nine routes): the Palace (its relation and the ways of its towers, halls and ranges), the London Eye
        // (wheel, pier and ticket hall), County Hall (relation and main way) and the Abbey. Westminster Bridge has no footprint to replace.
        "osm-1567699" or "osm-123557148" or "osm-367642689" or "osm-367642704" or "osm-367642699" or "osm-367642700" or "osm-5465171"
            or "osm-367642706" or "osm-367642724" => "palace-of-westminster",
        "osm-204068874" or "osm-153273222" or "osm-1133007198" => "london-eye",
        "osm-1789966" or "osm-315860437" => "county-hall",
        "osm-364313092" => "westminster-abbey",   // the church (its cloisters, chapter house and school stay the network's)
        _ => null
    };

    public static bool TrafalgarPrecinct(double east, double north) =>
        east is >= 529937 and <= 530057 &&
        north >= 180397 + (east - 529937) * .30 && north <= 180497 + (east - 529937) * .30;

    // Horse Guards Parade's gravel: between Horse Guards Road's east kerb and the Horse Guards building's west front (OSM ways 1336792887,
    // 2263981 and 133153176), from the Treasury garden wall to the Admiralty.
    static readonly (double E, double N)[] Parade = [(529950, 180030), (530055, 180038), (530055, 180140), (529930, 180135), (529938, 180080)];

    public static bool HorseGuardsParade(double east, double north)
    {
        if (east < 529925 || east > 530060 || north < 180025 || north > 180145) return false;
        var inside = false;
        for (int i = 0, j = Parade.Length - 1; i < Parade.Length; j = i++)
            if ((Parade[i].N > north) != (Parade[j].N > north)
                && east < Parade[j].E + (Parade[i].E - Parade[j].E) * (north - Parade[j].N) / (Parade[i].N - Parade[j].N))
                inside = !inside;
        return inside;
    }

    public static bool DressEdge(string id, double along, double length) =>
        along >= 12 && along <= length - 12 && id switch
        {
            "the-mall" or "constitution-hill" => true,
            "marble-arch" or "wellington-arch" or "charing-cross" => true,
            _ => LondonFrontages.IsRoad(id)
        };

    public static bool PalaceRoadEdge(string id, double along, bool palace) =>
        palace && (id == "the-mall" && along <= 300 || id == "constitution-hill" && along >= 490);
}
