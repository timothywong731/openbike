using OpenBike.Core.Display;

namespace OpenBike.Core.Tests.Display;

public class ListWindowTests {
  [Fact] public void WholeList_WhenItFits() {
    Assert.Equal((0, 5), ListWindow.Around(5, 2, 11, 5));
    Assert.Equal((0, 11), ListWindow.Around(11, 10, 11, 5));
  }

  [Fact] public void Centred_OnTheFocus() {
    // 30 riders, me 15th (index 14), 11 rows, 5 above me: rows 9..19
    Assert.Equal((9, 11), ListWindow.Around(30, 14, 11, 5));
  }

  [Fact] public void Clamped_AtBothEnds() {
    Assert.Equal((0, 11), ListWindow.Around(30, 2, 11, 5));   // near the top: starts at the leader
    Assert.Equal((19, 11), ListWindow.Around(30, 28, 11, 5)); // near the bottom: ends at the last row
  }

  [Fact] public void Lead_PutsTheFocusLowerDown() {
    // 40 intervals, the 21st current (index 20), 14 rows with 3 done rows above it: 17..30
    Assert.Equal((17, 14), ListWindow.Around(40, 20, 14, 3));
    Assert.Equal((0, 14), ListWindow.Around(40, 1, 14, 3));
  }

  [Fact] public void Degenerate() {
    Assert.Equal((0, 0), ListWindow.Around(0, 0, 11, 5));
    Assert.Equal((0, 0), ListWindow.Around(10, 3, 0, 5));
    Assert.Equal((0, 11), ListWindow.Around(30, -1, 11, 5)); // focus missing: from the top
    Assert.Equal((19, 11), ListWindow.Around(30, 99, 11, 5)); // past the end: clamped
  }
}

public class RiderListWindowTests {
  [Fact] public void Riders_AllFit_NoMoreLine() {
    Assert.Equal((0, 4, 0), ListWindow.Riders(4, 2, 4, 10));   // me + 3 riders: all shown
    Assert.Equal((0, 10, 0), ListWindow.Riders(10, 9, 10, 10)); // exactly 10: all shown, no "+N more"
  }

  [Fact] public void Riders_MoreThanFit_TheMoreLineTakesARow() {
    // 12 rows built (me, 11 nearest bots) of 20 riding: 9 rows round me (4 above), the 10th line says "+11 more"
    Assert.Equal((2, 9, 11), ListWindow.Riders(12, 6, 20, 10));
    // 11 rows built, all riding: 9 shown and "+2 more", so the list never grows past 10 lines
    Assert.Equal((0, 9, 2), ListWindow.Riders(11, 0, 11, 10));
  }

  [Fact] public void Riders_Degenerate() {
    Assert.Equal((0, 0, 0), ListWindow.Riders(0, 0, 0, 10));
    Assert.Equal((0, 1, 0), ListWindow.Riders(1, 0, 0, 10)); // riding under the rows built (bad input): never a negative count
  }
}
