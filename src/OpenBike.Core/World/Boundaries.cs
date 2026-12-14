using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>One boundary run of boundaries.json (worldbuild boundaries.py; docs/superpowers/specs/2026-12-14-street-furniture-layers.md):
/// its type T (iron-rail, railing-on-wall, dwarf-wall, brick-wall-tall, stone-parapet, fence-closeboard, fence-palisade, fence-chainlink,
/// fence-weldmesh, fence-bowtop, front-hedge, guard-rail-osm, hedge, heras-panel), height H in metres (0: the type's own), the polyline
/// Pts as [e, n, h] (BNG metres, ground height), its source Src ("osm/way/123" or "rule:front") and the Gaps along it, [s0, s1]
/// metres from its first point, where gates or open plots break it.</summary>
public sealed record BoundaryRun(string T, double H, double[][] Pts, string Src, double[][]? Gaps = null);

/// <summary>The area's boundaries.json; absent or unreadable: Empty, and the game falls back to the chunks' untyped railings.</summary>
public sealed class BoundariesData
{
    sealed record File(BoundaryRun?[]? Runs);
    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly BoundariesData Empty = new([]);

    public IReadOnlyList<BoundaryRun> Runs { get; }

    BoundariesData(BoundaryRun[] runs) => Runs = runs;

    public static BoundariesData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try
        {
            var f = JsonSerializer.Deserialize<File>(json, Options);
            return new([.. (f?.Runs ?? []).Where(r => r?.T is not null && r.Pts is { Length: >= 2 }).Select(r => r!)]);
        }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }
}
