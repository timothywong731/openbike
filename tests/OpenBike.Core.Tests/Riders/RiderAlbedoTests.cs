using OpenBike.Core.Riders;

namespace OpenBike.Core.Tests.Riders;

public class RiderAlbedoTests {
  static float Max((float R, float G, float B) c) => MathF.Max(c.R, MathF.Max(c.G, c.B));

  [Theory] [InlineData(0.4f)] [InlineData(0.85f)]
  public void NoChannelOverTheCapTimesTheScale(float scale) {
    foreach (var c in new[] { (1f, 1f, 1f), (1f, 0.195f, 0.01f), (0.21f, 0.77f, 1f), (0.75f, 0.41f, 0.25f) })
      Assert.True(Max(RiderAlbedo.Of(c.Item1, c.Item2, c.Item3, scale)) <= RiderAlbedo.MaxAlbedo * scale + 1e-6f);
  }

  [Fact] public void KeepsTheHue_ChannelRatiosUnchanged() {
    var (r, g, b) = RiderAlbedo.Of(1f, 0.195f, 0.01f, 0.4f); // the human's orange jersey, ff7a1a in linear light
    Assert.Equal(0.195f, g / r, 4); Assert.Equal(0.01f, b / r, 4);
  }

  [Fact] public void DarkColoursScaleOnly_BrighterStaysBrighter_BlackStaysBlack() {
    Assert.Equal(0.1f * 0.4f, RiderAlbedo.Of(0.1f, 0.05f, 0.02f, 0.4f).R, 6); // under the cap: the light's scale alone
    Assert.Equal((0f, 0f, 0f), RiderAlbedo.Of(0, 0, 0, 0.4f));
    float last = 0;
    for (var v = 0.05f; v <= 1f; v += 0.05f) { var r = RiderAlbedo.Of(v, v, v, 0.4f).R; Assert.True(r >= last - 1e-6f); last = r; }
  }

  [Fact] public void TheLightsScale_DarkensInProportion() {
    var dim = RiderAlbedo.Of(1f, 0.195f, 0.01f, 0.4f); var bright = RiderAlbedo.Of(1f, 0.195f, 0.01f, 0.8f);
    Assert.Equal(2 * dim.R, bright.R, 5); Assert.Equal(2 * dim.G, bright.G, 5);
  }
}
