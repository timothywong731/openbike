using System.Text.Json;
using System.Text.RegularExpressions;

namespace OpenBike.Core.World;

/// <summary>One asset a manifest lists: <c>Dir + Name + ".glb"</c>. Group: a set placement picks from by index (shrub, groundcover);
/// KitOnly: loaded only for the dev kit view, never in a ride; KitRow: the kit view's row; Lod1: a far LOD <c>Name-lod1.glb</c> sits beside it;
/// Far: the far LOD it shares instead, another entry's <c>-lod1</c> (a tree variant's species LOD, so the far batches merge).
/// Foot: the radius (m) of what stands between 0.15 and 2.3 m, for the lane guard; Mount: "wall" (authored in front of the wall plane at
/// its real height) or "column" (about a column's axis), loaded where authored, not dropped to the ground (street furniture 1.4); MountZ:
/// a prop built standing on the ground that mounts this high (m: a lamp-post bin, a hydrant plate, a wall billboard). Stack: a
/// supplementary plate's height and its gap (m): stacked under a sign, it hangs that much below the sign's own plate.</summary>
public sealed record AssetEntry(string Name, string Dir, string Family, string? Group = null, bool KitOnly = false, int? KitRow = null, bool Lod1 = false,
    string? Far = null, double? Foot = null, string? Mount = null, double? MountZ = null, double[][]? Posts = null, PosterCells? Poster = null,
    double? Stack = null)
{
    /// <summary>The UV offset that shows atlas cell <paramref name="k"/> (wrapped to the grid) on the model's poster faces, which are
    /// authored on cell 0 (WP-C, tools/assets/poster_atlas.py); zero without a poster.</summary>
    public (double U, double V) PosterOffset(uint k) => Poster is { Grid: [var cols, var rows], CellUv: [var cu, var cv] } && cols * rows > 0
        ? ((k % (uint)(cols * rows)) % (uint)cols * cu, Math.Floor((k % (uint)(cols * rows)) / (double)cols) * cv) : (0, 0);

    /// <summary>The lane rule's radius about the model's origin: its foot, widened to its outermost post (an ADS stands on two, ±0.9 m
    /// across the kerb); null where the manifest gives no foot.</summary>
    public double? LaneRadiusM => Foot + (Posts is { Length: > 0 } p ? p.Max(q => double.Hypot(q[0], q.Length > 1 ? q[1] : 0)) : 0);

    public string Path => Dir + Name + ".glb";

    /// <summary>The far LOD's name: its shared one, else its own, else null (none).</summary>
    public string? FarName => Far ?? (Lod1 ? Name + "-lod1" : null);
}

/// <summary>A model's poster faces on the atlas: its band, the band's grid (columns, rows) and one cell's UV size.</summary>
public sealed record PosterCells(string? Band, int[] Grid, double[] CellUv);

/// <summary>The game's asset lists, from <c>game/assets/manifest/*.json</c> (art bible section 6): one file per family, so a new asset stream
/// adds a file instead of editing a C# list. A file is <c>{ "dir": "res://.../", "assets": [{ "name", "group"?, "kit_only"?, "kit_row"?,
/// "lod1"?, "far"? }] }</c>; unknown keys are ignored. Files join in file-name order and entries keep their order, so a group's order (which a
/// placement hash indexes) only changes when a file adds to it.</summary>
public sealed partial class AssetManifest
{
    public IReadOnlyList<AssetEntry> Assets { get; }

    AssetManifest(List<AssetEntry> assets) => Assets = assets;

    sealed record Entry(string? Name, string? Group, bool KitOnly, int? KitRow, bool Lod1, string? Far, double? Foot, string? Mount, double? MountZ, double[][]? Posts, PosterCells? Poster, double? Stack);
    sealed record File(string? Dir, Entry[]? Assets);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };

    [GeneratedRegex("^[a-z0-9]+(-[a-z0-9]+)*$")]
    private static partial Regex Kebab();

    /// <summary>The manifest of these files (name, contents). Throws a JsonException naming the file for a broken one: no dir (or one not
    /// ending in '/'), an entry without a kebab-case name, a negative kit row, a far LOD that is not some entry's own <c>-lod1</c>, or a
    /// name some file already listed.</summary>
    public static AssetManifest Parse(IEnumerable<(string File, string Json)> files)
    {
        var assets = new List<AssetEntry>();
        var seen = new Dictionary<string, string>();
        foreach (var (file, json) in files.OrderBy(f => f.File, StringComparer.Ordinal))
        {
            if (file is "destinations.json" or "street-palettes.json") continue;   // places and tints, not models: Destinations, StreetPalette
            File doc;
            try { doc = JsonSerializer.Deserialize<File>(json, Options) ?? throw new JsonException("empty"); }
            catch (JsonException e) { throw new JsonException($"{file}: {e.Message}", e); }
            if (doc.Dir is not { Length: > 0 } dir || !dir.EndsWith('/')) throw new JsonException($"{file}: \"dir\" must be a folder ending in '/'");
            var family = System.IO.Path.GetFileNameWithoutExtension(file);
            foreach (var e in doc.Assets ?? [])
            {
                if (e.Name is not { } name) throw new JsonException($"{file}: an asset has no \"name\"");
                if (!Kebab().IsMatch(name)) throw new JsonException($"{file}: \"{name}\" is not a kebab-case name");
                if (e.KitRow < 0) throw new JsonException($"{file}: {name}'s kit_row is negative");
                if (!seen.TryAdd(name, file)) throw new JsonException($"{name} is listed by {seen[name]} and by {file}");
                assets.Add(new AssetEntry(name, dir, family, e.Group, e.KitOnly, e.KitRow, e.Lod1, e.Far, e.Foot, e.Mount, e.MountZ, e.Posts, e.Poster, e.Stack));
            }
        }
        foreach (var a in assets.Where(a => a.Far is not null))
            if (!assets.Any(o => o.Lod1 && o.Name + "-lod1" == a.Far && o.Dir == a.Dir))
                throw new JsonException($"{a.Family}.json: {a.Name}'s far LOD {a.Far} is no entry's own -lod1 in {a.Dir}");
        return new AssetManifest(assets);
    }

    public AssetEntry? Find(string name) => Assets.FirstOrDefault(a => a.Name == name);

    /// <summary>The names in a group, in manifest order (empty for an unknown group).</summary>
    public string[] Group(string group) => [.. Assets.Where(a => a.Group == group).Select(a => a.Name)];

    /// <summary>A group placement indexes into (a hash modulo its length): throws, naming the group, when it has fewer than
    /// <paramref name="min"/> names, instead of a DivideByZero or IndexOutOfRange somewhere in a chunk's build.</summary>
    public string[] RequiredGroup(string group, int min = 1)
    {
        var names = Group(group);
        return names.Length >= min ? names : throw new InvalidOperationException(
            $"asset group \"{group}\" lists {names.Length} assets, needs {min}: game/assets/manifest/*.json (missing from the export, or emptied)");
    }

    /// <summary>The kit view's row, in manifest order.</summary>
    public string[] KitRow(int row) => [.. Assets.Where(a => a.KitRow == row).Select(a => a.Name)];

    /// <summary>What to load (name, folder): every asset (of the families <paramref name="family"/> passes, when given), without the
    /// kit-only ones unless <paramref name="all"/>, each followed by its own far LOD when it has one.</summary>
    public IEnumerable<(string Name, string Dir)> LoadNames(bool all, Func<string, bool>? family = null) =>
        Assets.Where(a => (all || !a.KitOnly) && family?.Invoke(a.Family) != false)
            .SelectMany(a => a.Lod1 ? new[] { (a.Name, a.Dir), (a.Name + "-lod1", a.Dir) } : [(a.Name, a.Dir)]);
}
