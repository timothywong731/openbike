using OpenBike.Core.Display;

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
}
