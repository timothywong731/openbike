namespace OpenBike.Core.Workouts;

public enum SegmentKind { Erg, Free }
public enum TargetUnit { FtpFraction, Watts }

/// <summary>Coach text shown <paramref name="OffsetS"/> seconds after its segment starts.</summary>
public sealed record CoachMessage(double OffsetS, string Text);

public sealed record WorkoutSegment(double StartS, double DurationS, SegmentKind Kind,
  double StartTarget, double EndTarget, TargetUnit Unit, int? CadenceRpm, IReadOnlyList<CoachMessage> Messages);

public sealed record Workout(string Name, string Description, IReadOnlyList<WorkoutSegment> Segments, bool IsRampTest = false, string? Category = null) {
  public double DurationS => Segments.Sum(s => s.DurationS);
}
