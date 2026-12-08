using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>One elevation of a bay family: its GLB, the height the game fits to the building (the top of its roofline, chimneys aside),
/// its sign-atlas row block, its roofline (parapet, mansard, gable or flat), its storeys (window rows, a mansard's dormers one; 0:
/// unknown) and its eaves (the roofline's foot, metres).</summary>
public sealed record FrontageFile(string File, float Height, int SignBase, string Roof, int Storeys = 0, float Eaves = 0);

/// <summary>A bay family (LondonBay) and its four elevations, the variants LondonFrontages.Appearance picks (a sourced building's
/// family, IonicStore, its one).</summary>
public sealed record FrontageFamily(LondonBay Bay, float Width, IReadOnlyList<FrontageFile> Files);

/// <summary>The roofscape's lead-dome corner turret: its GLB, its height above the roofline and its reach at and below the roofline
/// (LondonFrontages.Turrets keeps that behind both fronts).</summary>
public sealed record FrontageTurret(string File, float Height, float Reach);

/// <summary>game/assets/manifest/frontages.json, written by tools/assets/frontages.py (delivery plan F1): <c>{ "dir", "families": [{ "bay",
/// "width", "files": [{ "file", "height", "sign_base", "roof", "storeys", "eaves" }] }], "turret": { "file", "height", "reach" } }</c>.</summary>
public static class FrontageKit
{
    sealed record Doc(string? Dir, FamilyDoc[]? Families, TurretDoc? Turret);
    sealed record TurretDoc(string? File, float Height, float Reach);
    sealed record FamilyDoc(string? Bay, float Width, FileDoc[]? Files);
    sealed record FileDoc(string? File, float Height, int SignBase, string? Roof, int Storeys, float Eaves);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };

    /// <summary>The kit's folder, families and corner turret (null when the kit has none). Throws a JsonException for a broken file: no
    /// dir, an unknown bay, a family without four elevations or with a nameless, flat-heighted one, (for a family with a roofline)
    /// elevations out of the order Appearance picks from: two non-mansards, then two mansards; or a nameless or reachless turret.</summary>
    public static (string Dir, IReadOnlyList<FrontageFamily> Families, FrontageTurret? Turret) Parse(string json)
    {
        var doc = JsonSerializer.Deserialize<Doc>(json, Options) ?? throw new JsonException("frontages.json is empty");
        if (doc.Dir is not { Length: > 0 } dir || !dir.EndsWith('/')) throw new JsonException("frontages.json: \"dir\" must be a folder ending in '/'");
        var families = new List<FrontageFamily>();
        foreach (var f in doc.Families ?? [])
        {
            if (!Enum.TryParse<LondonBay>(f.Bay, out var bay)) throw new JsonException($"frontages.json: unknown bay \"{f.Bay}\"");
            var files = (f.Files ?? []).Select(e => new FrontageFile(
                e.File ?? throw new JsonException($"frontages.json: a {bay} elevation has no \"file\""),
                e.Height > 0 ? e.Height : throw new JsonException($"frontages.json: {e.File} has no height"), e.SignBase, e.Roof ?? "flat",
                e.Storeys, e.Eaves)).ToArray();
            if (files.Length != (bay == LondonBay.IonicStore ? 1 : 4) || f.Width <= 0)
                throw new JsonException($"frontages.json: {bay} needs a width and {(bay == LondonBay.IonicStore ? "one elevation" : "four elevations")}");
            if (LondonFacades.HasRoofline(bay) && (files[..2].Any(e => e.Roof == "mansard") || files[2..].Any(e => e.Roof != "mansard")))
                throw new JsonException($"frontages.json: {bay}'s elevations must be two non-mansards, then two mansards");
            families.Add(new FrontageFamily(bay, f.Width, files));
        }
        var turret = doc.Turret is not { } t ? null : t is { File.Length: > 0, Height: > 0, Reach: > 0 }
            ? new FrontageTurret(t.File, t.Height, t.Reach) : throw new JsonException("frontages.json: the turret needs a file, a height and a reach");
        return (dir, families, turret);
    }
}
