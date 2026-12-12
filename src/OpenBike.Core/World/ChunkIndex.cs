using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>One square of a network area's world (BNG metres), streamed in as the rider nears it.</summary>
public sealed record ChunkInfo(string Id, double E0, double N0, double E1, double N1)
{
    /// <summary>Metres from (e, n) to the nearest point of the chunk; 0 inside it.</summary>
    public double DistanceM(double e, double n) => double.Hypot(Math.Max(Math.Max(E0 - e, e - E1), 0), Math.Max(Math.Max(N0 - n, n - N1), 0));
}

/// <summary>A side street closed where it meets the network: across the road at (e, n, z), HeadingRad along the side street away
/// from the junction (TrackSample convention); Gate: a park gate, so it gets stone piers too.</summary>
public sealed record ChunkBarrier(double E, double N, double Z, double HeadingRad, double WidthM, string Road, bool Gate);

/// <summary>A coarse heightmap (row 0 = south) and landcover (u8, as the chunks') under and around a network area's chunks, drawn whole:
/// it never rises above a chunk's ground, and carries on past the chunks so the view beyond them reads as ground.</summary>
public sealed record FarGround(string File, string Landcover, double E0, double N0, double CellM, int Cols, int Rows)
{
    public TerrainInfo Terrain => new(File, E0, N0, CellM, Cols, Rows);
}

/// <summary>A network area's chunks/index.json: its frame, attribution and the chunks the world streams in. Each chunk folder holds
/// M1's single-area layers (world.json, terrain, landcover) for its square, plus barriers.json; unknown files and keys are ignored.
/// Far: the far ground (absent from older builds).</summary>
public sealed record ChunkIndex(string Area, string Crs, Origin Origin, double ChunkM, string[] Attribution, ChunkInfo[] Chunks, FarGround? Far = null)
{
    /// <summary>Chunks load within LoadM of the rider and unload beyond UnloadM; between the two they stay as they are, so a rider
    /// riding along the edge doesn't load and drop the same chunk over and over. Fog is total at 1600 m, so a dropped chunk is unseen.</summary>
    public const double LoadM = 1200, UnloadM = 1600;

    static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true,
        RespectRequiredConstructorParameters = true, RespectNullableAnnotations = true,
    };

    public static ChunkIndex Parse(string json) => JsonSerializer.Deserialize<ChunkIndex>(json, Options) ?? throw new JsonException("index.json is null");

    /// <summary>The network world: this frame with the area's graph.json and routes.json. Its single-area layers are empty: they stream per chunk.</summary>
    public WorldData World(string graphJson, string routesJson) =>
        new WorldData(Area, Crs, Origin, [], [], new TerrainInfo("", 0, 0, 1, 1, 1), new LandcoverInfo("", []), [], [], [], [], Attribution)
            .WithNetwork(graphJson, routesJson);

    /// <summary>What to stream for a rider at (e, n): the chunks within LoadM that aren't <paramref name="present"/> (loaded or on
    /// their way), nearest first, and the present ones beyond UnloadM.</summary>
    public (IReadOnlyList<ChunkInfo> Load, IReadOnlyList<string> Unload) Plan(IReadOnlySet<string> present, double e, double n) => Plan(present, [(e, n)]);

    /// <summary>The same for several centres (the menu flyover: its camera and the next shot's start): within LoadM of any loads, nearest
    /// to any first; beyond UnloadM of all unloads.</summary>
    public (IReadOnlyList<ChunkInfo> Load, IReadOnlyList<string> Unload) Plan(IReadOnlySet<string> present, IReadOnlyList<(double E, double N)> centres)
    {
        double D(ChunkInfo c) => centres.Min(p => c.DistanceM(p.E, p.N));
        return ([.. Chunks.Where(c => !present.Contains(c.Id) && D(c) <= LoadM).OrderBy(D)], [.. Chunks.Where(c => present.Contains(c.Id) && D(c) > UnloadM).Select(c => c.Id)]);
    }

    sealed record BarriersFile(ChunkBarrier[] Barriers);

    /// <summary>A chunk's barriers.json (none when the file is absent).</summary>
    public static ChunkBarrier[] Barriers(string? json) =>
        string.IsNullOrWhiteSpace(json) ? [] : (JsonSerializer.Deserialize<BarriersFile>(json, Options) ?? throw new JsonException("barriers.json is null")).Barriers;
}
