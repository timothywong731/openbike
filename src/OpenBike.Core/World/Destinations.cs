using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>A place a rider names (<c>game/assets/manifest/destinations.json</c>): roam mode ranks these over the road graph and shows them
/// on junction cards. E, N are BNG; Importance is 1-3 (3 world-famous); Cameo is <c>res://assets/cameos/&lt;id&gt;.webp</c> or null.</summary>
public sealed record Destination(string Id, string Name, double E, double N, int Importance, string? Cameo);

public static class Destinations
{
    sealed record Entry(string? Id, string? Name, double? E, double? N, int Importance, string? Cameo);
    sealed record File(Entry[]? Destinations);

    /// <summary>The places the owner asked for by name: each always gets a cameo shot and must lie within
    /// <see cref="DestinationRanking.MaxAnchorM"/> of a rideable road.</summary>
    public static readonly string[] OwnerPicks =
        ["buckingham-palace", "trafalgar-square", "oxford-street", "canary-wharf", "ealing-broadway", "red-lion-and-pineapple", "kingston-gate"];

    static readonly (string Long, string Short)[] RoadWords = [("Street", "St"), ("Square", "Sq"), ("Road", "Rd")];

    /// <summary>A card's short label: the road words Street, Square and Road become St, Sq and Rd as whole words ("Broadway" and the rest stay).</summary>
    public static string ShortName(string name) =>
        string.Join(' ', name.Split(' ').Select(w => RoadWords.FirstOrDefault(r => w.TrimEnd(',') == r.Long) is { Long: not null } r ? r.Short + w[r.Long.Length..] : w));

    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };

    /// <summary>The manifest's destinations in order. Throws <see cref="JsonException"/> naming the entry for a missing id, name, e or n,
    /// an importance outside 1-3, a duplicate id, or a cameo that is neither null nor <c>res://assets/cameos/&lt;id&gt;.webp</c>.</summary>
    public static IReadOnlyList<Destination> Parse(string json)
    {
        var doc = JsonSerializer.Deserialize<File>(json, Options) ?? throw new JsonException("empty destinations manifest");
        var seen = new HashSet<string>();
        var list = new List<Destination>();
        foreach (var (x, i) in (doc.Destinations ?? []).Select((x, i) => (x, i)))
        {
            var who = x.Id ?? x.Name ?? $"entry {i}";
            if (string.IsNullOrWhiteSpace(x.Id)) throw new JsonException($"{who}: a destination needs an id");
            if (string.IsNullOrWhiteSpace(x.Name)) throw new JsonException($"{who}: a destination needs a name");
            if (x.E is not { } e || x.N is not { } n) throw new JsonException($"{who}: a destination needs e and n");
            if (x.Importance is < 1 or > 3) throw new JsonException($"{who}: importance {x.Importance} is outside 1-3");
            if (!seen.Add(x.Id)) throw new JsonException($"{who}: duplicate id");
            if (x.Cameo is not null && x.Cameo != $"res://assets/cameos/{x.Id}.webp")
                throw new JsonException($"{who}: cameo must be null or res://assets/cameos/{x.Id}.webp");
            list.Add(new Destination(x.Id, x.Name, e, n, x.Importance, x.Cameo));
        }
        return list;
    }
}
