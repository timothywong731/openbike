using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Workouts;
using OpenBike.Core.World;

namespace OpenBike.Core.Session;

/// <param name="HeartRate">Live reading only: this is what gets recorded.</param>
/// <param name="HeldHeartRate">Display only: the last real reading (at most 10 s old) while <paramref name="HeartRate"/> is null, e.g. during a brief HR reconnect. Never recorded.</param>
public sealed record RideSnapshot(int PowerW, double WattsPerKg, int? HeartRate, double CadenceRpm, double SpeedKmh, double DistanceM,
    TimeSpan Elapsed, double ClimbedM, double GradePct, string RouteName, int Lap, double LapFraction, TrackSample Position,
    LinkState BikeLink, LinkState HrLink, int? HeldHeartRate = null, WorkoutState? Workout = null, int? ErgTargetW = null, bool ErgEnabled = true,
    RaceState? Race = null, IReadOnlyList<GhostView>? Ghosts = null, LapEvent? LapCompleted = null, double LapElapsedS = 0, double RouteProgressM = 0);
