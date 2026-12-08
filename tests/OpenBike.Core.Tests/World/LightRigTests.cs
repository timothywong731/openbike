using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class LightRigTests {
  static readonly LightRig Golden = LightRig.For("GoldenHour"), Midday = LightRig.For("Midday"), Overcast = LightRig.For("Overcast");

  [Fact] public void Names_InTheMenusOrder_GoldenHourFirstAndDefault() {
    Assert.Equal(["GoldenHour", "Midday", "Overcast"], LightRig.Names);
    Assert.Equal(["Golden hour", "Midday", "Overcast"], LightRig.Labels);
    Assert.Equal(0, LightRig.IndexOf(null)); Assert.Equal(0, LightRig.IndexOf("bogus")); Assert.Equal(1, LightRig.IndexOf(" midday "));
    Assert.Equal(Golden, LightRig.For(null)); Assert.Equal(Golden, LightRig.For("bogus"));
    Assert.Equal("GoldenHour", new AppSettings().TimeOfDay);
  }

  [Fact] public void GoldenHour_LowWarmSun_CoolSkyFill_SunDiscOn() {
    Assert.InRange(Golden.SunElevationDeg, 25, 32);
    // warm key, not orange: 0.13-0.16's #ffdcb0 (4300 K) under saturation 1.25 turned the near-neutral bronze of the Trafalgar lions
    // brown (flank #7d5936 against the concept's #615453) and the barracks' dark brick orange (#e06533); M12's #ffe6d0 (5000 K) made
    // golden hour the coolest rig (frame warmth +0.002 against 0.16's +0.028, a lilac road). The 0.17 fix's #ffd8b0 (about 4200 K, a
    // shade warmer than #ffdcb0) under saturation 1.1 and warm air brings the warmth back and keeps the bronze and brick between the two
    // (lion flank saturation 0.49, 0.16: 0.57, M12: 0.34; barracks brick 0.72, 0.16: 0.77, M12: 0.65)
    Assert.Equal(1f, Golden.SunColor.R);
    Assert.InRange(Golden.SunColor.R - Golden.SunColor.B, 0.26f, 0.32f);
    Assert.True(Golden.SkyZenith.B > Golden.SkyZenith.R + 0.3f); // cool fill from a blue sky
    Assert.True(Golden.SkyWarm.R > Golden.SkyWarm.B); // the horizon warms toward the sun
    Assert.True(Golden.SunDisc);
  }

  [Fact] public void GoldenHour_LessSaturationBoost_ThinnerAir_ThanTheOtherRigs() {
    // the warm light already saturates warm surfaces: golden hour boosts colour less (frame mean saturation 0.45 -> 0.39, the concept's
    // 0.387), the others keep GameStyle's (null: the environment's own value, not a copy of it)
    var root = AppContext.BaseDirectory;
    while (!File.Exists(Path.Combine(root, "OpenBike.sln"))) root = Path.GetDirectoryName(root)!;
    var style = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(Path.Combine(root, "game/style/GameStyle.tres")), @"adjustment_saturation = ([\d.]+)");
    var gameStyle = float.Parse(style.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture);
    Assert.Equal(1.25f, gameStyle);
    Assert.Equal(1.1f, Golden.Saturation);
    Assert.True(Golden.Saturation < gameStyle);
    Assert.Null(Midday.Saturation); Assert.Null(Overcast.Saturation);
    // looking into the low sun, the air's in-scatter veiled a backlit landmark 120 m away (Marble Arch from Oxford Street) into a pale
    // block: half the 0.16 density keeps the glow toward the sun and the arch's form
    Assert.InRange(Golden.VolumetricDensity, 0.0002f, 0.0004f);
    Assert.True(Overcast.VolumetricDensity > Golden.VolumetricDensity);
  }

  [Fact] public void GoldenHour_HazeAndAirAreWarm_TheOtherRigsKeepGameStylesAir() {
    // 0.17 fix: the grey-lilac haze (#d9d4cf) and GameStyle's near-white air read lavender toward the low sun; an amber-cream haze and
    // warm air (the volumetric fog's albedo) bring the glow back without a warmer sun on the bronze. Midday and Overcast keep their own
    // haze and GameStyle's air (null).
    Assert.True(Golden.FogColor.R - Golden.FogColor.B > 0.1f);
    Assert.True(Golden.AirAlbedo is { } air && air.R - air.B > 0.1f && air.R == 1f);
    Assert.Null(Midday.AirAlbedo); Assert.Null(Overcast.AirAlbedo);
  }

  [Fact] public void Midday_SunHigherAndWhiterThanGoldenHour() {
    Assert.True(Midday.SunElevationDeg > Golden.SunElevationDeg + 15);
    Assert.True(Midday.SunColor.R - Midday.SunColor.B < Golden.SunColor.R - Golden.SunColor.B);
  }

  [Fact] public void Overcast_WeakSun_BrighterFill_NoDisc_SoftShadows() {
    Assert.True(Overcast.SunEnergy < Golden.SunEnergy / 2);
    Assert.True(Overcast.AmbientEnergy > Golden.AmbientEnergy);
    Assert.False(Overcast.SunDisc);
    Assert.True(Overcast.ShadowOpacity < Golden.ShadowOpacity);
    Assert.True(Overcast.CloudCover > Golden.CloudCover);
  }

  [Fact] public void GrassLift_SunlitRigsKeepThe012Lawn_OvercastLiftsLess() {
    // the lawn's bounce lift (terrain.tres grass_lift) stands in for sunlit facades lighting the shade: 0.25 under a sun (0.12's lawn);
    // an overcast sky has no sunlit facades and already fills the shade (ambient 1.6), so the lawn takes less (0.11's Overcast lawn)
    Assert.Equal(0.25f, Golden.GrassLift); Assert.Equal(0.25f, Midday.GrassLift);
    Assert.InRange(Overcast.GrassLift, 0.05f, Golden.GrassLift - 0.05f);
  }

  [Fact] public void Riders_NoLightBloomsTheSunlitRider_TheShadeIsLifted_WeakerSunsDarkenLess() {
    // A rider's colours are capped and scaled by the light's RiderScale (RiderAlbedo) and lifted by RiderLift (emission: the bounce the
    // world's shade_lift stands for). Its brightest, square to the sun: cap x scale x (sun + sky fill + lift). Golden hour's 0.4 with no
    // lift (M12 look) was measured as the most that adds no glow of its own, so no light may light a rider brighter than that.
    static float Linear(float c) => c <= 0.04045f ? c / 12.92f : MathF.Pow((c + 0.055f) / 1.055f, 2.4f);
    static float Fill(LightRig r) => r.AmbientEnergy * Linear(MathF.Max(r.SkyHorizon.R, MathF.Max(r.SkyHorizon.G, r.SkyHorizon.B)));
    var glowFree = 0.4f * (Golden.SunEnergy + Fill(Golden));
    foreach (var r in LightRig.Names.Select(LightRig.For)) {
      Assert.True(r.RiderScale * (r.SunEnergy + Fill(r) + r.RiderLift) <= glowFree + 1e-4f, $"{r.SunEnergy}: {r.RiderScale} x lift {r.RiderLift}");
      Assert.True(r.RiderLift > 0, "the shade lifted"); // with the sky fill alone a rider in shade or against the sun read rust-brown (0.16)
    }
    Assert.True(Overcast.RiderScale > Midday.RiderScale && Midday.RiderScale > Golden.RiderScale); // a weaker sun can't bloom it
  }

  [Fact] public void SunRotation_MatchesGodotsLightFrame() {
    // the 0.10.0 sun: 44 deg up at azimuth 236 (WSW) was RotationDegrees (-44, 304, 0) in RideScene
    var (x, y) = LightRig.SunRotationDeg(44, 236);
    Assert.Equal(-44, x, 3); Assert.Equal(304, y, 3);
  }

  [Theory]
  [InlineData(30, 90)] [InlineData(28, 240)] [InlineData(60, 0)]
  public void TowardSun_PointsUpAtTheElevation_AndAtTheAzimuth(float elev, float az) {
    var v = LightRig.TowardSun(elev, az); // Godot local: x east, y up, z south
    Assert.Equal(1, v.Length(), 4);
    Assert.Equal(MathF.Sin(elev * MathF.PI / 180), v.Y, 4);
    var bearing = (MathF.Atan2(v.X, -v.Z) * 180 / MathF.PI + 360) % 360;
    Assert.Equal(az, bearing, 2);
  }

  [Fact] public void EveryRig_ColoursAreDisplayValues() {
    foreach (var r in LightRig.Names.Select(LightRig.For))
      foreach (var c in new[] { r.SunColor, r.SkyZenith, r.SkyHorizon, r.SkyWarm, r.CloudLit, r.CloudShade, r.FogColor }) {
        Assert.InRange(c.R, 0, 1); Assert.InRange(c.G, 0, 1); Assert.InRange(c.B, 0, 1);
      }
  }

  [Fact] public void Settings_WrittenBeforeTheField_LoadAsGoldenHour_AndTheFieldRoundTrips() {
    var dir = Path.Combine(Path.GetTempPath(), "ob-tod-" + Guid.NewGuid().ToString("N")); var p = Path.Combine(dir, "settings.json");
    try {
      Directory.CreateDirectory(dir);
      File.WriteAllText(p, "{\"Profile\":{},\"WorldDetail\":\"Medium\"}");
      Assert.Equal("GoldenHour", SettingsStore.Load(p).TimeOfDay);
      SettingsStore.Save(p, new AppSettings() with { TimeOfDay = "Overcast" });
      Assert.Equal("Overcast", SettingsStore.Load(p).TimeOfDay);
    } finally { Directory.Delete(dir, true); }
  }
}
