using OpenBike.Core.Workouts;

namespace OpenBike.Core.Tests.Workouts;

public class WorkoutLibraryTests {
  static readonly string[] Categories = ["Recovery", "Endurance", "Tempo", "Sweet Spot", "Threshold", "VO2 Max", "Anaerobic", "Sprint", "Mixed"];

  static string Dir() {
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d != null && !Directory.Exists(Path.Combine(d.FullName, "game", "workouts"))) d = d.Parent;
    return Path.Combine((d ?? throw new DirectoryNotFoundException("game/workouts")).FullName, "game", "workouts");
  }

  static IEnumerable<WorkoutSource> Files() =>
    Directory.GetFiles(Dir(), "*.zwo").Select(f => new WorkoutSource(Path.GetFileNameWithoutExtension(f), File.ReadAllText(f), true));

  [Fact] public void AllBuiltIns_Parse_NoSkips_WithCategory() {
    var (entries, errors) = WorkoutLibrary.Load(Files());
    Assert.Empty(errors);
    Assert.Equal(19, entries.Count);
    foreach (var f in Files()) { ZwoParser.Parse(f.Xml, out var skipped); Assert.Equal(0, skipped); }
    Assert.All(entries, e => Assert.Contains(e.Workout.Category, Categories));
    Assert.Equal(Categories.OrderBy(c => c), entries.Select(e => e.Workout.Category!).Distinct().OrderBy(c => c));
    Assert.All(entries, e => Assert.NotEmpty(e.Workout.Description));
  }

  [Fact] public void BuiltIns_Sane() {
    var (entries, _) = WorkoutLibrary.Load(Files());
    foreach (var (id, w, _) in entries) {
      Assert.InRange(w.DurationS / 60, 20, 120);
      var first = w.Segments[0]; var last = w.Segments[^1];
      Assert.True(first.StartTarget <= 0.6 && first.EndTarget > first.StartTarget, id);
      Assert.True(last.EndTarget <= 0.6 && last.StartTarget <= 0.8, id);
      Assert.True(w.Segments.Max(s => Math.Max(s.StartTarget, s.EndTarget)) <= (id == "sprints-8x15s" ? 2.0 : 1.5), id);
    }
    Assert.Equal(entries.Count, entries.Select(e => e.Workout.Name).Distinct().Count());
    Assert.Equal(entries.OrderBy(e => e.Workout.DurationS).Select(e => e.Id), entries.Select(e => e.Id));
  }

  [Fact] public void Load_CollectsErrors_ForBadSources() {
    var ok = Files().First();
    var (entries, errors) = WorkoutLibrary.Load([new("bad", "<nope", false), ok]);
    Assert.Single(entries);
    Assert.StartsWith("bad:", Assert.Single(errors));
  }

  [Fact] public void Load_SortsBuiltInsFirst() {
    var xml = "<workout_file><name>U</name><workout><SteadyState Duration=\"60\" Power=\"0.5\"/></workout></workout_file>";
    var (entries, _) = WorkoutLibrary.Load([new("user", xml, false), .. Files()]);
    Assert.False(entries[^1].BuiltIn);
    Assert.Equal("user", entries[^1].Id);
  }

  [Fact] public void Parser_ReadsCategory_EmptyIsNull() {
    Assert.Equal("Tempo", ZwoParser.Parse("<w><category> Tempo </category><workout><SteadyState Duration=\"60\" Power=\"0.5\"/></workout></w>").Category);
    Assert.Null(ZwoParser.Parse("<w><category> </category><workout><SteadyState Duration=\"60\" Power=\"0.5\"/></workout></w>").Category);
  }
}
