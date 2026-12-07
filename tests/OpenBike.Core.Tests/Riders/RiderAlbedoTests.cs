using OpenBike.Core.Riders;

namespace OpenBike.Core.Tests.Riders;

public class RiderAlbedoTests {
  static float Max((float R, float G, float B) c) => MathF.Max(c.R, MathF.Max(c.G, c.B));

  [Fact] public void NoChannelOverTheCapTimesTheSunlitScale() {
    foreach (var c in new[] { (1f, 1f, 1f), (1f, 0.195f, 0.01f), (0.21f, 0.77f, 1f), (0.75f, 0.41f, 0.25f) })
      Assert.True(Max(RiderAlbedo.Of(c.Item1, c.Item2, c.Item3)) <= RiderAlbedo.MaxAlbedo * RiderAlbedo.SunlitScale + 1e-6f);
  }

  [Fact] public void KeepsTheHue_ChannelRatiosUnchanged() {
    var (r, g, b) = RiderAlbedo.Of(1f, 0.195f, 0.01f); // the human's orange jersey, ff7a1a in linear light
    Assert.Equal(0.195f, g / r, 4); Assert.Equal(0.01f, b / r, 4);
  }

  [Fact] public void DarkColoursScaleOnly_BrighterStaysBrighter_BlackStaysBlack() {
    Assert.Equal(0.1f * RiderAlbedo.SunlitScale, RiderAlbedo.Of(0.1f, 0.05f, 0.02f).R, 6); // under the cap: the sunlit scale alone
    Assert.Equal((0f, 0f, 0f), RiderAlbedo.Of(0, 0, 0));
    float last = 0;
    for (var v = 0.05f; v <= 1f; v += 0.05f) { var r = RiderAlbedo.Of(v, v, v).R; Assert.True(r >= last - 1e-6f); last = r; }
  }

  [Fact] public void TheCapIsTheBrightestRealPaint_AndTheScaleDarkens() {
    Assert.InRange(RiderAlbedo.MaxAlbedo, 0.8f, 0.9f);
    Assert.InRange(RiderAlbedo.SunlitScale, 0.2f, 1f);
  }
}
