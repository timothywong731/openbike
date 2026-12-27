using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>A hero landmark of <c>game/assets/manifest/heritage.json</c> (HeritageDressing): its GLB's origin at BNG (E, N), heights in metres
/// OD inside the model. Mall: placed by The Mall's scene (Admiralty Arch), every other one by Hyde Park's. Each site uses its full mesh throughout its visibility range.</summary>
public sealed record HeritageSite(string Name, double E, double N, bool Mall = false)
{
    public double? StairBearing { get; init; }
    public double[][] Flight()
    {
        var a = double.DegreesToRadians(StairBearing!.Value);
        double x = Math.Sin(a) * 1.9, y = Math.Cos(a) * 1.9;
        return [[E - x, N - y], [E + x, N + y]];
    }

    sealed record Spot(double? E, double? N, double? StairBearing);
    sealed record Entry(string? Name, bool Mall, Spot? Site);
    sealed record File(string? Dir, Entry[]? Assets);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };

    /// <summary>The manifest's folder and its sited landmarks, in order; entries without a site are skipped (AssetManifest checks the rest of
    /// the file). Throws naming the landmark for a site without e or n.</summary>
    public static (string Dir, HeritageSite[] Sites) Parse(string json)
    {
        var doc = JsonSerializer.Deserialize<File>(json, Options) ?? throw new JsonException("empty heritage manifest");
        var sites = (doc.Assets ?? []).Where(a => a.Site is not null).Select(a => a.Site is { E: { } e, N: { } n }
            ? new HeritageSite(a.Name ?? "", e, n, a.Mall) { StairBearing = a.Site.StairBearing }
            : throw new JsonException($"{a.Name}: a site needs e and n")).ToArray();
        return (doc.Dir ?? "", sites);
    }
}
