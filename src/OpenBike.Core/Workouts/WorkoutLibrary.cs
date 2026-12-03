namespace OpenBike.Core.Workouts;

public sealed record WorkoutSource(string Id, string Xml, bool BuiltIn);
public sealed record WorkoutEntry(string Id, Workout Workout, bool BuiltIn);

public static class WorkoutLibrary {
  /// <summary>Parses every source; bad ones are reported as "id: message". Built-ins first, then shortest first.</summary>
  public static (IReadOnlyList<WorkoutEntry> Entries, IReadOnlyList<string> Errors) Load(IEnumerable<WorkoutSource> sources) {
    List<WorkoutEntry> entries = [];
    List<string> errors = [];
    foreach (var s in sources) {
      try { entries.Add(new(s.Id, ZwoParser.Parse(s.Xml), s.BuiltIn)); }
      catch (FormatException e) { errors.Add($"{s.Id}: {e.Message}"); }
    }
    return (entries.OrderByDescending(e => e.BuiltIn).ThenBy(e => e.Workout.DurationS).ToList(), errors);
  }
}
