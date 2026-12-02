using System.Text.Json;

namespace OpenBike.Core.World;

// World data contract (EPSG:27700 metres, heights m above ODN). Written by the pipeline, read here from contents.
public sealed record Origin(double E, double N);
public sealed record Road(string Id, string Name, bool Rideable, bool Closed, double WidthM, double[][] Points);
public sealed record RouteSegment(string Road, int Dir);
public sealed record Route(string Id, string Name, RouteSegment[] Segments, double StartOffsetM);
public sealed record TerrainInfo(string File, double E0, double N0, double CellM, int Cols, int Rows);
public sealed record LandcoverInfo(string File, Dictionary<string, string> Classes);
public sealed record WaterBody(double[][] Polygon, double H);
public sealed record Building(string Id, string Name, double[][] Footprint, double BaseH, double HeightM, string Style);

public sealed record WorldData(
    string Area, string Crs, Origin Origin,
    Road[] Roads, Route[] Routes,
    TerrainInfo Terrain, LandcoverInfo Landcover,
    WaterBody[] Water, Building[] Buildings,
    double[][] Trees, double[][][] Railings,
    string[] Attribution)
{
    static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        PropertyNameCaseInsensitive = true,
    };

    public static WorldData Parse(string json) =>
        JsonSerializer.Deserialize<WorldData>(json, Options) ?? throw new JsonException("world.json is null");
}
