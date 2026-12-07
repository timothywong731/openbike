using OpenBike.Core.Display;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.Display;

public class DoubleTapTests {
  [Fact] public void Window_FollowsTheSystem_ElseHalfASecond() {
    Assert.Equal(500u, DoubleTap.WindowMs(500));
    Assert.Equal(700u, DoubleTap.WindowMs(700));     // Windows' Mouse settings, slower
    Assert.Equal(200u, DoubleTap.WindowMs(200));
    Assert.Equal(500u, DoubleTap.WindowMs(null));    // not Windows, or user32 missing
    Assert.Equal(500u, DoubleTap.WindowMs(0));       // nonsense: the default
    Assert.Equal(500u, DoubleTap.WindowMs(60_000));  // past SetDoubleClickTime's 5 s cap
  }

  [Fact] public async Task BackgroundLoad_RetriesAFailedLoadOnTheNextGet() {
    var n = 0; using var go = new ManualResetEventSlim();
    var l = new BackgroundLoad<int>(() => { go.Wait(); return ++n == 1 ? throw new IOException("locked") : n; });
    var first = l.Get(); go.Set();
    await Assert.ThrowsAsync<IOException>(() => first); // the Open waiting on the first load sees it fail
    Assert.Equal(2, await l.Get()); // started afresh
    Assert.Equal(2, await l.Get()); // a good load is kept
    Assert.Equal(2, n);
  }
}
