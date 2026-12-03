using System.Collections.Concurrent;
using System.Diagnostics;
using OpenBike.Core.Diagnostics;

namespace OpenBike.Core.Tests.Diagnostics;

public class GapWatchTests {
  [Fact] public void FirstNotification_ReportsOsConnectedAndReattachTotal_OnlyWhenMarked_ThenConsumed() {
    var lines = new ConcurrentQueue<string>(); DiagLog.Sink = lines.Enqueue;
    try {
      var g = new DiagLog.GapWatch("[gw-test]");
      g.Reset(); g.Tick();                         // first attach: no drop, no OS event
      g.Dropped(); g.Dropped();                    // flapping link: the first drop counts
      g.Reset(Stopwatch.GetTimestamp()); g.Tick(); // re-attach that actually ran after an OS Connected event
      g.Reset(); g.Tick();                         // marks were consumed
      var mine = lines.Where(l => l.Contains("[gw-test]")).ToList();
      Assert.Equal(3, mine.Count);
      Assert.DoesNotContain("after OS Connected", mine[0]); Assert.DoesNotContain("reattach total", mine[0]);
      Assert.Contains("after OS Connected", mine[1]); Assert.Contains("reattach total", mine[1]);
      Assert.DoesNotContain("after OS Connected", mine[2]); Assert.DoesNotContain("reattach total", mine[2]);
    } finally { DiagLog.Sink = null; }
  }
}
