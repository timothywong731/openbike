namespace OpenBike.Core.Rides;

/// <summary>One recorded second. BalanceLeftPct is the LEFT pedal share.</summary>
public sealed record RideSample(DateTime Utc, int PowerW, double CadenceRpm, int? HeartRate, double SpeedMps, double DistanceM, double AltitudeM, double Lat, double Lon, double? BalanceLeftPct, string RoadId, double RoadOffsetM, int Dir);

/// <summary>Lap boundaries in seconds from the first sample.</summary>
public sealed record LapSplit(double StartS, double EndS);
