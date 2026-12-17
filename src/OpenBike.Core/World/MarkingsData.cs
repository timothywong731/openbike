using System.Text.Json;

namespace OpenBike.Core.World;

// markings.json (written by worldbuild/markings.py beside graph.json): what road markings and kerbs need from OSM. BNG metres. Sides are
// the way's own, left/right of its node order (an edge run's Rev says the edge runs against it).
/// <summary>A carriageway way's marking tags. Kerb sides: "dy" double yellow, "sy" single yellow, "dr" red route, "bay" parking bay.
/// Bus, Cycle (painted lane), Track (protected cycle lane): "left", "right" or "both". Surf: "sett", "flags" or "gravel" (absent: asphalt). GiveWay: the way's ends that give way.</summary>
public sealed record WayTags(string Hw = "", int Oneway = 0, int Round = 0, int? Lanes = null, int? Fwd = null, int? Bwd = null, int Nolines = 0,
    string? Bus = null, string? Cycle = null, string? KerbL = null, string? KerbR = null, string? TurnF = null, string? TurnB = null,
    string? Surf = null, int Red = 0, double[][]? Giveway = null, string? Track = null, double PathM = 0, int Split = 0)
{
    public static readonly WayTags None = new();
}

/// <summary>A stretch of a graph edge (metres along it) over one OSM way; Rev = 1: the way runs the other way.</summary>
public sealed record EdgeRun(double From, double To, string Way, int Rev = 0);

/// <summary>A crossing's line across the road. Kind: "zebra", "signals", "cycle" (squares) or "plain" (dropped kerbs and tactile only).
/// Clear (a zebra's or signal crossing's; null: clear both ways): metres along the street it crosses to another road's carriageway, on
/// the side left and right of the line drawn from its first point to its last, measured by worldbuild over the whole road set.</summary>
public sealed record CrossingLine(string Kind, double[][] Points, int Island = 0, int Tactile = 1, double[]? Clear = null);

/// <summary>The area's markings.json; absent or unreadable: Empty (the game then draws no markings and no kerbs from it).</summary>
public sealed class MarkingsData
{
    sealed record File(string[]? Attribution, Dictionary<string, WayTags>? Ways, Dictionary<string, EdgeRun[]>? Edges,
        CrossingLine[]? Crossings, double[][]? Signals, double[][]? Boxes);

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    const double Cell = 50;

    public static readonly MarkingsData Empty = new(new File([], [], [], [], [], []));

    public IReadOnlyList<string> Attribution { get; }
    public IReadOnlyDictionary<string, WayTags> Ways { get; }
    public IReadOnlyDictionary<string, EdgeRun[]> Edges { get; }
    public IReadOnlyList<CrossingLine> Crossings { get; }
    public IReadOnlyList<double[]> Signals { get; }
    public IReadOnlyList<double[]> Boxes { get; }
    public bool Any => Ways.Count > 0;
    readonly Dictionary<(int, int), List<int>> _crossingCells = [];

    MarkingsData(File f)
    {
        Attribution = f.Attribution ?? [];
        Ways = (f.Ways ?? []).Where(kv => kv.Value is not null).ToDictionary(kv => kv.Key, kv => kv.Value);
        Edges = (f.Edges ?? []).Where(kv => kv.Value is not null).ToDictionary(kv => kv.Key, kv => kv.Value.Where(r => r?.Way is not null).ToArray());
        Crossings = (f.Crossings ?? []).Where(c => c?.Points is { Length: >= 2 } && c.Kind is not null).ToArray();
        Signals = (f.Signals ?? []).Where(p => p is { Length: >= 2 }).ToArray();
        Boxes = (f.Boxes ?? []).Where(p => p is { Length: >= 2 }).ToArray();
        for (var i = 0; i < Crossings.Count; i++)
            foreach (var p in Crossings[i].Points)
            {
                var k = Key(p[0], p[1]);
                if (!_crossingCells.TryGetValue(k, out var l)) _crossingCells[k] = l = [];
                if (l.Count == 0 || l[^1] != i) l.Add(i);
            }
    }

    static (int, int) Key(double e, double n) => ((int)Math.Floor(e / Cell), (int)Math.Floor(n / Cell));

    public static MarkingsData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try { return JsonSerializer.Deserialize<File>(json, Options) is { } f ? new MarkingsData(f) : Empty; }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }

    public WayTags Way(string id) => Ways.TryGetValue(id, out var t) ? t : WayTags.None;

    /// <summary>The crossings with a point in the box (BNG), each once.</summary>
    public IEnumerable<CrossingLine> CrossingsNear(double e0, double n0, double e1, double n1)
    {
        var seen = new HashSet<int>();
        var (x0, y0) = Key(e0, n0); var (x1, y1) = Key(e1, n1);
        for (var x = x0; x <= x1; x++)
            for (var y = y0; y <= y1; y++)
                if (_crossingCells.TryGetValue((x, y), out var l))
                    foreach (var i in l)
                        if (seen.Add(i)) yield return Crossings[i];
    }
}
