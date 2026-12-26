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

// Network areas (M5b) add graph.json and routes.json, written by the network pipeline in camelCase. Core recomputes lengths from
// the points, so the files' lengthM aren't read. Cars: the road carries motor traffic
// (false for cycle tracks and car-free roads, and when an older file doesn't say).
public sealed record GraphPoint(double E, double N, double H, double Lat, double Lon);
public sealed record GraphEdgeData(string Id, string RoadName, string From, string To, GraphPoint[] Points, double WidthM, bool Cars = false, int RoundaboutDir = 0);
public sealed record GraphData(GraphNode[] Nodes, GraphEdgeData[] Edges);
public sealed record RouteStep(string Edge, int Dir);
public sealed record NetworkRoute(string Id, string Name, RouteStep[] Segments, bool Loop = true)
{
    // A 1.8.0 saved step covered both sides of each new T. New rides can end at the junction.
    public int MapRevision { get; init; }

    public NetworkRoute ForLondon181()
    {
        if (MapRevision != 0 || Segments is null) return this;
        var steps = new List<RouteStep>();
        foreach (var step in Segments)
        {
            if (step?.Edge is "holborn-viaduct" or "new-oxford-street" or "the-tamsin-trail")
            {
                var second = step with { Edge = step.Edge + "~2" };
                steps.Add(step.Dir == 1 ? step : second);
                steps.Add(step.Dir == 1 ? second : step);
            }
            else steps.Add(step!);
        }
        return this with { Segments = [.. steps], MapRevision = 1 };
    }
}

/// <summary>An area's world.json, plus its road network when it has one (absent: the M1 single-loop world). A network chunk's
/// world.json also lists the buildings a road runs through as Arches (M5b; absent elsewhere).</summary>
public sealed record WorldData(
    string Area, string Crs, Origin Origin,
    Road[] Roads, Route[] Routes,
    TerrainInfo Terrain, LandcoverInfo Landcover,
    WaterBody[] Water, Building[] Buildings,
    double[][] Trees, double[][][] Railings,
    string[] Attribution,
    GraphData? Graph = null, NetworkRoute[]? NetworkRoutes = null, Arch[]? Arches = null)
{
    static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        PropertyNameCaseInsensitive = true,
    };
    static readonly JsonSerializerOptions NetworkOptions = new()
    {
        PropertyNameCaseInsensitive = true, RespectRequiredConstructorParameters = true, RespectNullableAnnotations = true,
    };

    public static WorldData Parse(string json) =>
        JsonSerializer.Deserialize<WorldData>(json, Options) ?? throw new JsonException("world.json is null");

    /// <summary>Adds a network area's graph.json and routes.json (an array of routes).</summary>
    public WorldData WithNetwork(string graphJson, string routesJson) => this with
    {
        Graph = JsonSerializer.Deserialize<GraphData>(graphJson, NetworkOptions) ?? throw new JsonException("graph.json is null"),
        NetworkRoutes = JsonSerializer.Deserialize<NetworkRoute[]>(routesJson, NetworkOptions) ?? throw new JsonException("routes.json is null"),
    };
}
