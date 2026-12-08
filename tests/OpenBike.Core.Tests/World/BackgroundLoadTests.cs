using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class BackgroundLoadTests {
  [Fact] public async Task RetriesAFailedLoadOnTheNextGet() {
    var n = 0; using var go = new ManualResetEventSlim();
    var l = new BackgroundLoad<int>(() => { go.Wait(); return ++n == 1 ? throw new IOException("locked") : n; });
    var first = l.Get(); go.Set();
    await Assert.ThrowsAsync<IOException>(() => first); // the Open waiting on the first load sees it fail
    Assert.Equal(2, await l.Get()); // started afresh
    Assert.Equal(2, await l.Get()); // a good load is kept
    Assert.Equal(2, n);
  }
}
