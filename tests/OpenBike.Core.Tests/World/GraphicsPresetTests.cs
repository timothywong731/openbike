using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class GraphicsPresetTests {
  static readonly GraphicsPreset[] Levels = WorldDetailLevel.Names.Select(GraphicsPreset.For).ToArray();

  [Fact] public void FourLevels_LowIsTheOnlyMobilePreset() {
    Assert.Equal(["Low", "Medium", "High", "Ultra"], WorldDetailLevel.Names);
    Assert.Equal(["mobile", "forward_plus", "forward_plus", "forward_plus"], Levels.Select(p => p.Renderer));
  }

  [Fact] public void Low_TurnsOffEveryForwardPlusOnlyEffect() {
    var low = GraphicsPreset.For("Low");
    Assert.False(low.Ssao); Assert.False(low.Ssil); Assert.False(low.VolumetricFog); Assert.False(low.Taa);
  }

  [Theory]
  [InlineData(GpuType.Discrete, "Ultra")]
  [InlineData(GpuType.Integrated, "Medium")] [InlineData(GpuType.Other, "Medium")] [InlineData(GpuType.Virtual, "Medium")] [InlineData(GpuType.Cpu, "Medium")]
  public void DefaultSetting_UltraOnlyOnADiscreteGpu(GpuType gpu, string setting) {
    Assert.Equal(setting, GraphicsPreset.DefaultSetting(gpu));
    Assert.Equal(2, (int)GpuType.Discrete); // Godot's RenderingDevice.DeviceType.DiscreteGpu, cast across in App
  }

  [Fact] public void High_TheFallbackForAnUnknownSetting_HasTheWholeLook() {
    var high = GraphicsPreset.For("High");
    Assert.Equal(high, GraphicsPreset.For(null)); Assert.Equal(high, GraphicsPreset.For("bogus")); Assert.Equal(high, GraphicsPreset.For(" high "));
    Assert.True(high.Ssao); Assert.True(high.Ssil); Assert.True(high.Glow); Assert.True(high.VolumetricFog);
    Assert.True(high.Msaa > 0);
  }

  [Fact] public void GoingUpALevel_NeverTurnsAnythingOff_OrShortensShadows() {
    for (var i = 1; i < Levels.Length; i++) {
      GraphicsPreset lo = Levels[i - 1], hi = Levels[i];
      Assert.True(!lo.Ssao || hi.Ssao); Assert.True(!lo.Ssil || hi.Ssil); Assert.True(!lo.Glow || hi.Glow);
      Assert.True(!lo.VolumetricFog || hi.VolumetricFog); Assert.True(!lo.Taa || hi.Taa);
      Assert.True(hi.SsaoQuality >= lo.SsaoQuality); Assert.True(hi.SsilQuality >= lo.SsilQuality);
      Assert.True(hi.ShadowDistanceM > lo.ShadowDistanceM); Assert.True(hi.ShadowSplits >= lo.ShadowSplits);
      Assert.True(hi.SoftShadowQuality >= lo.SoftShadowQuality); Assert.True(hi.ShadowAtlas >= lo.ShadowAtlas);
      Assert.True(hi.Msaa >= lo.Msaa); Assert.True(hi.LodThreshold <= lo.LodThreshold); Assert.True(hi.BushDensity >= lo.BushDensity);
      Assert.True(!lo.RichMaterials || hi.RichMaterials);
    }
  }

  [Fact] public void RichMaterials_UltraOnly() => // the owner's 1.4 ruling: on for Ultra, off for Low, Medium and High
    Assert.Equal([false, false, false, true], Levels.Select(p => p.RichMaterials));

  [Fact] public void Values_AreInGodotsRanges() {
    foreach (var p in Levels) {
      Assert.InRange(p.SsaoQuality, 0, 4); Assert.InRange(p.SsilQuality, 0, 4); Assert.InRange(p.SoftShadowQuality, 0, 5);
      Assert.Contains(p.ShadowSplits, new[] { 1, 2, 4 }); Assert.Contains(p.Msaa, new[] { 0, 2, 4, 8 });
      Assert.True(p.ShadowAtlas >= 1024 && (p.ShadowAtlas & (p.ShadowAtlas - 1)) == 0); // a power of two
      Assert.InRange(p.BushDensity, 0.1, 1); Assert.True(p.LodThreshold > 0);
    }
  }

  [Fact] public void Ultra_DrawsTheWorldLifeOfHighAtLeast() {
    WorldDetailLevel high = WorldDetailLevel.For("High"), ultra = WorldDetailLevel.For("Ultra");
    Assert.True(ultra.Clouds >= high.Clouds && ultra.Walkers >= high.Walkers && ultra.Spectators >= high.Spectators && ultra.BotRigs >= high.BotRigs);
    Assert.Equal(3, WorldDetailLevel.IndexOf("ultra"));
  }

  [Theory]
  [InlineData("forward_plus", "forward_plus", new[] { "--path", "game" })] // already right
  [InlineData("forward_plus", "mobile", new[] { "--rendering-method", "forward_plus" })] // an explicit choice always wins, and stops a loop
  [InlineData("gl_compatibility", "forward_plus", new string[0])] // Godot fell back (no Vulkan/D3D12): a relaunch cannot help
  public void RendererSwitch_NoRelaunch(string running, string wanted, string[] args) =>
    Assert.Null(RendererSwitch.RelaunchArgs(running, wanted, args));

  [Fact] public void RendererSwitch_Relaunch_PutsTheFlagBeforeTheUserArgs() =>
    Assert.Equal(["--path", "game", "--rendering-method", "mobile", "--", "--sim", "--route", "x"],
      RendererSwitch.RelaunchArgs("forward_plus", "mobile", ["--path", "game", "--", "--sim", "--route", "x"])!);

  [Fact] public void RendererSwitch_NoArgs_JustTheFlag() =>
    Assert.Equal(["--rendering-method", "forward_plus"], RendererSwitch.RelaunchArgs("mobile", "forward_plus", [])!);

  // Every run that quits by itself (a scripted check, a capture, a perf run): its exit code and output must be its own, not a parent's.
  [Theory] [InlineData("--e2e")] [InlineData("--e2e-sync")] [InlineData("--perf")] [InlineData("--lane-check")] [InlineData("--input-check")]
  [InlineData("--junction-check")] [InlineData("--screenshot")] [InlineData("--menu-shot")] [InlineData("--hud-shot")] [InlineData("--connections-shot")]
  [InlineData("--credits-shot")] [InlineData("--cam-strip")] [InlineData("--auto-lap")]
  public void RendererSwitch_HarnessRun_NeverRelaunches(string flag) =>
    Assert.Null(RendererSwitch.RelaunchArgs("forward_plus", "mobile", ["--path", "game", "--", flag]));

  [Fact] public void RendererSwitch_RelaunchedChild_NeverRelaunches() =>
    Assert.Null(RendererSwitch.RelaunchArgs("forward_plus", "mobile", ["--path", "game"], relaunched: true));

  [Fact] public void BushThinning_LowerDensityIsASubsetOfHigher() {
    float[] ds = [0.25f, 0.5f, 0.75f, 1f];
    for (var h = 0; h < 200000; h += 7)
      for (var k = 0; k + 1 < ds.Length; k++)
        if (BushThinning.Keep(h * 2654435761u.GetHashCode(), ds[k])) Assert.True(BushThinning.Keep(h * 2654435761u.GetHashCode(), ds[k + 1]));
    Assert.True(BushThinning.Keep(0xFFFF, 1f));
  }
}
