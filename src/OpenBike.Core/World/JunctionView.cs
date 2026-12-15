namespace OpenBike.Core.World;

/// <summary>One arrow of the junction prompt. IsRoute: the route's way (highlighted); Selected: the way the rider will take there;
/// Cards: the destinations down that way.</summary>
public sealed record JunctionOption(TurnChoice Choice, string RoadName, bool IsRoute, bool Selected, IReadOnlyList<Card> Cards)
{
    // Cards compare by value: the prompt rebuilds only when what it shows changes, not for each fresh list.
    public bool Equals(JunctionOption? o) => o is not null && (Choice, RoadName, IsRoute, Selected) == (o.Choice, o.RoadName, o.IsRoute, o.Selected) && Cards.SequenceEqual(o.Cards);
    public override int GetHashCode() => HashCode.Combine(Choice, RoadName, IsRoute, Selected, Cards.Count);
}

/// <summary>What the junction prompt shows: a status line ("Turns locked" in a race, "Off route — rejoin at …" off the route), the
/// arrows, and the countdown to the junction (Fraction 1 at 200 m out, 0 there).</summary>
public sealed record JunctionView(string? Status, IReadOnlyList<JunctionOption> Options, double DistanceM, bool Locked)
{
    public const double ShowM = 200;

    public double Fraction => Math.Clamp(DistanceM / ShowM, 0, 1);
    /// <summary>"150 m", rounded up to 10 m so it never reads 0 before the junction.</summary>
    public string Distance => $"{Math.Max(10, Math.Ceiling(DistanceM / 10) * 10):0} m";
    /// <summary>A press of <paramref name="c"/> would pick a way: turns aren't locked and the junction has that way.</summary>
    public bool Accepts(TurnChoice c) => !Locked && Options.Any(o => o.Choice == c);

    /// <summary>The prompt for the cursor's state: null when on route (or roaming, which has no rejoin road) with no junction within
    /// 200 m; off route, the status line alone between junctions.</summary>
    public static JunctionView? For(JunctionPrompt? p, bool onRoute, string? rejoinRoad)
    {
        var status = p is { Locked: true } ? "Turns locked" : onRoute || rejoinRoad is null ? null : $"Off route — rejoin at {rejoinRoad}";
        if (p is null) return status is null ? null : new JunctionView(status, [], 0, false);
        return new JunctionView(status, [.. p.Options.Select(o => new JunctionOption(o.Choice, o.RoadName, o.IsRoute, o.Choice == p.Default, o.Cards))], p.DistanceM, p.Locked);
    }
}
