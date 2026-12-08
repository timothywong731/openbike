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
    readonly HashSet<string> replaced;
    readonly Bounds? park;

    RegentsSet(string dir, RegentsSite[] sites, Bounds? park)
    {
        Dir = dir;
        this.park = park;
        Sites = sites;
        replaced = [.. sites.SelectMany(s => s.Replaces)];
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

    public bool Replaces(string area, string buildingId) => area is "london_p1" or "regents_park" && replaced.Contains(buildingId);

    /// <summary>Inside Regent's Park and its terraces: the manifest's "park" box (tools/assets/_regents.py PARK reads the same); never
    /// without one.</summary>
    public bool InPark(double e, double n) => park is { } p && e > p.E0 && e < p.E1 && n > p.N0 && n < p.N1;
}
