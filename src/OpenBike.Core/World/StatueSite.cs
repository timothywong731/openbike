using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>Where a statue stands, from its manifest entry's <c>"site"</c> (game/assets/manifest/statues-*.json): the base centre at BNG
/// (E, N), the absolute height H it stands on (its plinth's top), its front toward Bearing (compass degrees, clockwise from north) and a
/// uniform Scale. Lod1: a far LOD <c>Name-lod1.glb</c> sits beside it (tools/assets/statues/README.md).</summary>
public sealed record StatueSite(string Name, bool Lod1, double E, double N, double H, double Bearing, double Scale = 1)
{
    /// <summary>The yaw (radians about +Y) that turns a model whose front is +Z (the glTF statue convention) to face Bearing, in the game's
    /// frame (east +X, north -Z): +Z goes to (sin yaw, cos yaw), the bearing's direction is (sin b, -cos b).</summary>
    public double Yaw => Math.PI - Bearing * Math.PI / 180;

    sealed record Spot(double? E, double? N, double? H, double? Bearing, double? Scale);
    sealed record Entry(string? Name, bool Lod1, Spot? Site, Spot[]? Sites); // Sites: one model at several places (the Landseer lions)
    sealed record File(string? Dir, Entry[]? Assets);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };

    /// <summary>The manifest's folder and its sited statues, in order (an entry's "sites" list stands its model at each); entries without a site are skipped (AssetManifest checks the rest of
    /// the file). Throws naming the statue for a site missing e, n, h or bearing.</summary>
    public static (string Dir, StatueSite[] Sites) Parse(string json)
    {
        var doc = JsonSerializer.Deserialize<File>(json, Options) ?? throw new JsonException("empty statue manifest");
        var sites = (doc.Assets ?? []).SelectMany(a => (a.Site is { } one ? [one] : a.Sites ?? []).Select(s => s is { E: { } e, N: { } n, H: { } h, Bearing: { } b }
            ? new StatueSite(a.Name ?? "", a.Lod1, e, n, h, b, s.Scale ?? 1)
            : throw new JsonException($"{a.Name}: a site needs e, n, h and bearing"))).ToArray();
        return (doc.Dir ?? "", sites);
    }
}
