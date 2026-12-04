using System.Text.Json;

namespace OpenBike.Core.World;

// World-life contract (BNG metres e/n, z = height m above ODN), written by worldbuild/life.py beside world.json.
// Lateral offsets are positive to the LEFT of the ride direction, so the oncoming lane is -2.5 (the rider's right).
public sealed record Footpath(string Id, string Kind, bool Closed, double[][] Points);   // kind: "osm" | "pavement"; points [e, n, z]
public sealed record OncomingLane(double OffsetM, double[][] Points);                    // points in the cars' direction of travel
public sealed record ParkingBay(string Side, string Source, double[][] Points, string? Edge = null); // side: "left" of the ride (only left-kerb bays are written); source: "osm" | "fallback"; edge: a network area's graph edge (left of From to To)
public sealed record AmbientRoad(string Name, double[][] Points);
public sealed record Lanes(OncomingLane? Oncoming, ParkingBay[] Bays, AmbientRoad[] AmbientRoads);
public sealed record StartLine(double E, double N, double Z, double HeadingRad);          // heading: bearing from north, as TrackSample.HeadingRad
public sealed record Lake(double E, double N, double Z, double AreaM2);
public sealed record TreeCluster(double E, double N, double Z, int Count);
public sealed record Pois(StartLine? Start, Lake[] Lakes, TreeCluster[] TreeClusters);

/// <summary>Optional world-life files. A file that is absent (null) or unreadable leaves that part empty, so walkers, traffic and emitters just skip.</summary>
public sealed record LifeData(Footpath[] Footpaths, Lanes Lanes, Pois Pois)
{
    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };

    public static readonly LifeData Empty = new([], new Lanes(null, [], []), new Pois(null, [], []));

    public static LifeData Parse(string? footpathsJson, string? lanesJson, string? poiJson) => new(
        Read<FootpathsFile>(footpathsJson)?.Paths is { } fp ? Keep(fp, f => f.Points) : [],
        Read<Lanes>(lanesJson) is { } l ? l with { Oncoming = l.Oncoming?.Points is null ? null : l.Oncoming, Bays = Keep(l.Bays, b => b.Points), AmbientRoads = Keep(l.AmbientRoads, r => r.Points) } : Empty.Lanes,
        Read<Pois>(poiJson) is { } p ? p with { Lakes = Keep(p.Lakes, _ => 0), TreeClusters = Keep(p.TreeClusters, _ => 0) } : Empty.Pois);

    // arrays from JSON can be null or hold null entries; consumers never see either
    static T[] Keep<T>(T[]? a, Func<T, object?> required) where T : class => a?.Where(x => x is not null && required(x) is not null).ToArray() ?? [];

    sealed record FootpathsFile(Footpath[]? Paths);

    static T? Read<T>(string? json) where T : class
    {
        if (string.IsNullOrWhiteSpace(json)) return null;
        try { return JsonSerializer.Deserialize<T>(json, Options); }
        catch (JsonException) { return null; } // a damaged optional file is the same as an absent one
    }
}
