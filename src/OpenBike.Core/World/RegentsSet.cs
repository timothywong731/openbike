using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>One Regent's Park model (tools/assets/regents.py): its GLB's origin at BNG (E, N) (heights are OD in the model), its batch
/// (descriptive only: the east/south/west group; not used for merging), and the OSM buildings it stands in for.</summary>
public sealed record RegentsSite(string Name, string Batch, double E, double N, string[] Replaces);

/// <summary>The Regent's Park terraces, Park Crescent and lodges of <c>game/assets/manifest/regents.json</c>, as far as their GLBs are
/// there: which network buildings they replace (in london_p1 and the regents_park legacy world, which share the OSM buildings), and
/// whether a gate stands in the park (its piers are Nash's; the manifest's "park" bounds).</summary>
public sealed class RegentsSet
{
    public string Dir { get; }
    public IReadOnlyList<RegentsSite> Sites { get; }
    readonly Dictionary<string, string> replaced;   // OSM building -> the site standing in for it
    readonly Bounds? park;

    RegentsSet(string dir, RegentsSite[] sites, Bounds? park)
    {
        Dir = dir;
        this.park = park;
        Sites = sites;
        replaced = [];
        foreach (var s in sites) foreach (var id in s.Replaces) replaced.TryAdd(id, s.Name);
    }

    public static readonly RegentsSet Empty = new("", [], null);

    sealed record Spot(double? E, double? N);
    sealed record Entry(string? Name, string? Batch, string[]? Replaces, Spot? Site);
    sealed record Bounds(double E0, double N0, double E1, double N1);
    sealed record File(string? Dir, Bounds? Park, Entry[]? Assets);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };

    /// <summary>The manifest's sited models whose GLB <paramref name="exists"/> (given its res:// path); entries without a site (the
    /// gate pier) are skipped. Throws naming the model for a site without e or n.</summary>
    public static RegentsSet Parse(string json, Func<string, bool> exists)
    {
        var doc = JsonSerializer.Deserialize<File>(json, Options) ?? throw new JsonException("empty Regent's Park manifest");
        var dir = doc.Dir ?? "";
        var sites = (doc.Assets ?? []).Where(a => a.Site is not null).Select(a => a.Site is { E: { } e, N: { } n }
                ? new RegentsSite(a.Name ?? "", a.Batch ?? a.Name ?? "", e, n, a.Replaces ?? [])
                : throw new JsonException($"{a.Name}: a site needs e and n"))
            .Where(s => exists(dir + s.Name + ".glb")).ToArray();
        return new RegentsSet(dir, sites, doc.Park);
    }

    public bool Replaces(string area, string buildingId) => ReplacedBy(area, buildingId) is not null;

    /// <summary>The model placed in a building's stead, or null.</summary>
    public string? ReplacedBy(string area, string buildingId) =>
        area is "london_p1" or "regents_park" && replaced.TryGetValue(buildingId, out var site) ? site : null;

    /// <summary>Inside Regent's Park and its terraces: the manifest's "park" box (tools/assets/_regents.py PARK reads the same); never
    /// without one.</summary>
    public bool InPark(double e, double n) => park is { } p && e > p.E0 && e < p.E1 && n > p.N0 && n < p.N1;

    /// <summary>Park Crescent's colonnades are a wall this thick: tools/assets/regents.py ground_floor "colonnade" stands coupled Ionic
    /// columns on square plinths 2.15 m out, on a floor 2.7 m deep in front of the quadrant's front.</summary>
    public const double ColonnadeM = 2.7;

    /// <summary>Each colonnade's centre line, 1.35 m out from its quadrant's front in tools/assets/regents_survey.json (BNG; the front
    /// offset by shapely and simplified to 5 cm, mirrored here as TrafalgarSite mirrors trafalgar.py).</summary>
    static readonly (string Name, double[][] Line)[] Colonnades = [
        ("park-crescent-west", [[528694.06, 182058.69], [528679.73, 182057.28], [528660.64, 182058.23], [528636.66, 182066.22],
            [528619.90, 182075.12], [528604.20, 182086.80], [528592.33, 182100.71], [528582.84, 182118.88]]),
        ("park-crescent-east", [[528789.05, 182177.68], [528790.15, 182167.03], [528790.46, 182157.92], [528788.85, 182141.08],
            [528783.85, 182123.64], [528779.41, 182114.15], [528774.34, 182105.73], [528764.35, 182092.16], [528758.16, 182085.67],
            [528752.96, 182080.90], [528743.58, 182073.63], [528733.59, 182068.30], [528727.45, 182066.02], [528727.09, 182065.82],
            [528726.81, 182065.52], [528726.58, 182064.89], [528726.63, 182064.35], [528732.42, 182045.73]]),
        ("park-crescent-east", [[528766.54, 182052.86], [528764.15, 182050.83], [528763.89, 182050.53], [528763.67, 182049.91],
            [528763.69, 182048.26]]),   // the short return by Portland Place
    ];

    /// <summary>FootpathNet.Roads entries (BNG) that cut every footpath within reach of the colonnades of the Park Crescent quadrants
    /// placed (half the colonnade's depth + FootpathNet.PadM, as a wall's): OSM's footways run along the column line, so without them
    /// the walkers walk through the columns.</summary>
    public IEnumerable<(double[][] Points, bool Closed, float ClearM)> WalkClearings() =>
        Colonnades.Where(c => Sites.Any(s => s.Name == c.Name)).Select(c => (c.Line, false, (float)(ColonnadeM / 2) + FootpathNet.PadM));
}
