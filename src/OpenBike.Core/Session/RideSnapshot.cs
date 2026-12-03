using OpenBike.Core.Devices;
using OpenBike.Core.World;

namespace OpenBike.Core.Session;

public sealed record RideSnapshot(int PowerW, double WattsPerKg, int? HeartRate, double CadenceRpm, double SpeedKmh, double DistanceM,
    TimeSpan Elapsed, double ClimbedM, double GradePct, string RouteName, int Lap, double LapFraction, TrackSample Position,
    LinkState BikeLink, LinkState HrLink);
