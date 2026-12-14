using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace OpenBike.Core.World;

/// <summary>Per-axis jitter of a prop family: yaw ± degrees, uniform scale ± fraction, lean up to degrees.</summary>
public readonly record struct PropJitter(double YawDeg, double Scale, double LeanDeg);

/// <summary>game/assets/manifest/street-palettes.json (furniture plan §4.3): per borough and road class, which model of a family stands
/// and what its paint slots are tinted, plus per-family state weights and jitter. A lookup tries the road class's block, then the
/// borough's, then "default"; the first block with the key wins (so the TfL trunk override beats a borough). Schema in the file's
/// "_schema" and in docs/superpowers/specs/2026-12-14-street-furniture-layers.md. Absent or unreadable: Empty (no models, no tints).</summary>
public sealed class StreetPalette
{
    public static readonly StreetPalette Empty = new(new JsonObject());

    readonly JsonObject _root;
    StreetPalette(JsonObject root) => _root = root;

    public static StreetPalette Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try { return JsonNode.Parse(json) is JsonObject o ? new(o) : Empty; }
        catch (JsonException) { return Empty; }
    }

    IEnumerable<JsonObject> Blocks(string? borough, string? roadClass)
    {
        if (roadClass is not null && _root["road_class"]?[roadClass] is JsonObject r) yield return r;
        if (borough is not null && _root["boroughs"]?[borough] is JsonObject b) yield return b;
        if (_root["default"] is JsonObject d) yield return d;
    }

    /// <summary>The weighted models of a family (e.g. "lamp"): the first block with models[family] holding "conservation" (when
    /// conservation), the road class or "*". Empty when none.</summary>
    public IReadOnlyList<(string Model, double Weight)> Models(string family, string? borough, string? roadClass, bool conservation)
    {
        foreach (var block in Blocks(borough, roadClass))
        {
            if (block["models"]?[family] is not JsonObject m) continue;
            foreach (var key in new[] { conservation ? "conservation" : null, roadClass, "*" })
                if (key is not null && m[key] is JsonArray list)
                    return [.. list.OfType<JsonArray>().Select(p => (p[0]!.GetValue<string>(), p[1]!.GetValue<double>()))];
        }
        return [];
    }

    /// <summary>The colours paint slot 1-3 of a family may take (key "family" for slot 1, "family.2", "family.3"); named entries
    /// ("galvanised") resolve through "named". Empty when no block has the key: the game leaves those faces' vertex colour.</summary>
    public IReadOnlyList<Rgb> Paint(string family, int slot, string? borough, string? roadClass)
    {
        var key = slot == 1 ? family : $"{family}.{slot}";
        foreach (var block in Blocks(borough, roadClass))
            if (block["paint"]?[key] is JsonArray list)
                return [.. list.Select(c => c!.GetValue<string>()).Select(c => Hex(c.StartsWith('#') ? c : _root["named"]![c]!.GetValue<string>()))];
        return [];
    }

    /// <summary>The borough's name-plate style ("district-red"...), or null.</summary>
    public string? Plate(string? borough) => Blocks(borough, null).Select(b => b["plate"]?.GetValue<string>()).FirstOrDefault(p => p is not null);

    /// <summary>Per state slot (0-6) of a family, the weights of its states 0-2; a slot not listed stays in state 0.</summary>
    public IReadOnlyList<double[]> States(string family) =>
        _root["states"]?[family] is JsonArray a ? [.. a.OfType<JsonArray>().Select(w => w.Select(x => x!.GetValue<double>()).ToArray())] : [];

    public PropJitter Jitter(string family) => _root["jitter"]?[family] is JsonObject j
        ? new(D(j, "yaw"), D(j, "scale"), D(j, "lean")) : default;

    /// <summary>"#rrggbb" as LightRig's sRGB Rgb.</summary>
    public static Rgb Hex(string hex) => Rgb.Hex(uint.Parse(hex.AsSpan(1), NumberStyles.HexNumber, CultureInfo.InvariantCulture));

    static double D(JsonObject o, string key) => o[key]?.GetValue<double>() ?? 0;
}
