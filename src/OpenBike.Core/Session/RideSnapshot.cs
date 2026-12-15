using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike.Core.Session;

/// <param name="HeartRate">Live reading only: this is what gets recorded.</param>
/// <param name="HeldHeartRate">Display only: the last real reading (at most 10 s old) while <paramref name="HeartRate"/> is null, e.g. during a brief HR reconnect. Never recorded.</param>
/// <param name="Bots">The computer riders this frame (null without them). The pack refills this same list on the next Tick: read it in
/// the frame, and copy it to keep it.</param>
/// <param name="DraftSaving">The share of drag the rider saved this frame, 0..0.46.</param>
/// <param name="PaceGroup">Riding with a pace group: the panel's state.</param>
/// <param name="RaceStandings">Racing the bots: everyone in place order (BotRace.Standings). Refilled on the next Tick, as
/// <paramref name="Bots"/>.</param>
public sealed record RideSnapshot(int PowerW, double WattsPerKg, int? HeartRate, double CadenceRpm, double SpeedKmh, double DistanceM,
    TimeSpan Elapsed, double ClimbedM, double GradePct, string RouteName, int Lap, double LapFraction, TrackSample Position,
    LinkState BikeLink, LinkState HrLink, int? HeldHeartRate = null, WorkoutState? Workout = null, int? ErgTargetW = null, bool ErgEnabled = true,
    RaceState? Race = null, IReadOnlyList<GhostView>? Ghosts = null, LapEvent? LapCompleted = null, double LapElapsedS = 0, double RouteProgressM = 0,
    IReadOnlyList<BotView>? Bots = null, double DraftSaving = 0, PaceGroupState? PaceGroup = null, IReadOnlyList<RaceEntry>? RaceStandings = null, RoamState? Roam = null) {
  /// <summary>The virtual gear the rider is in; null until gear support lands (the power card shows its GEAR line only with one).</summary>
  public int? Gear { get; init; }
}

/// <summary>Roam mode's HUD state. <paramref name="GoalName"/> and <paramref name="GoalDistanceM"/> are null with no goal;
/// <paramref name="ArrivedName"/> is set for the one frame after arriving.</summary>
public sealed record RoamState(string FromName, string? GoalName, double? GoalDistanceM, string? ArrivedName);
