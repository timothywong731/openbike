using OpenBike.Core.Session;

namespace OpenBike.Core.Tests.Session;

public class TabStateTests {
  [Fact] public void StartsOnTheFirstTab() {
    var t = new TabState("Home", "Routes", "Workouts", "Race");
    Assert.Equal("Home", t.Current);
    Assert.Equal(0, t.Index);
    Assert.Equal(["Home", "Routes", "Workouts", "Race"], t.Tabs);
  }

  [Fact] public void Select_ChangesAndTellsOnce() {
    var t = new TabState("Home", "Routes", "Workouts", "Race");
    var seen = new List<string>(); t.Changed += seen.Add;
    Assert.True(t.Select("Workouts"));
    Assert.False(t.Select("Workouts")); // already there: no event
    Assert.Equal("Workouts", t.Current); Assert.Equal(2, t.Index);
    Assert.Equal(["Workouts"], seen);
  }

  [Fact] public void Select_UnknownTabThrows() => Assert.Throws<ArgumentException>(() => new TabState("A", "B").Select("C"));

  [Fact] public void NextAndPrevWrap() {
    var t = new TabState("General", "Timeline", "Power curve");
    t.Prev(); Assert.Equal("Power curve", t.Current);
    t.Next(); Assert.Equal("General", t.Current);
    t.Next(); Assert.Equal("Timeline", t.Current);
  }

  [Fact] public void NeedsATab() => Assert.Throws<ArgumentException>(() => new TabState());
}
