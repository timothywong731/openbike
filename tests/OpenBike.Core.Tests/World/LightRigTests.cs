using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class LightRigTests {
  static readonly LightRig Golden = LightRig.For("GoldenHour"), Midday = LightRig.For("Midday"), Overcast = LightRig.For("Midday", "Overcast"),
    Sunrise = LightRig.For("Sunrise"), Sunset = LightRig.For("Sunset"), Night = LightRig.For("Night");
  static IEnumerable<LightRig> All => LightRig.Names.SelectMany(t => LightRig.WeatherNames.Select(w => LightRig.For(t, w)));

  [Fact] public void Names_InTheMenusOrder_DawnToNight_GoldenHourTheDefault() {
    Assert.Equal(["Sunrise", "Morning", "Midday", "Afternoon", "GoldenHour", "Sunset", "Night"], LightRig.Names);
    Assert.Equal(["Sunrise", "Morning", "Midday", "Afternoon", "Golden hour", "Sunset", "Night"], LightRig.Labels);
    Assert.Equal(["Clear", "Cloudy", "Overcast", "Rain", "Fog", "Snow", "Windy"], LightRig.WeatherNames);
    Assert.Equal(LightRig.WeatherNames.Length, LightRig.WeatherLabels.Length);
    Assert.Equal(4, LightRig.IndexOf(null)); Assert.Equal(4, LightRig.IndexOf("bogus")); Assert.Equal(2, LightRig.IndexOf(" midday "));
    Assert.Equal(6, LightRig.IndexOf("NIGHT"));
    Assert.Equal(Golden, LightRig.For(null)); Assert.Equal(Golden, LightRig.For("bogus")); Assert.Equal(Golden, LightRig.For("GoldenHour", "Clear"));
    Assert.Equal(0, LightRig.WeatherIndexOf(null)); Assert.Equal(0, LightRig.WeatherIndexOf("bogus")); Assert.Equal(3, LightRig.WeatherIndexOf(" rain "));
    Assert.Equal("GoldenHour", new AppSettings().TimeOfDay); Assert.Equal("Clear", new AppSettings().Weather);
    Assert.Equal(Golden, LightRig.Of(new AppSettings()));
  }

  [Fact] public void GoldenHour_KeepsItsPre15Values() {
    Assert.Equal(new LightRig(28, 240, Rgb.Hex(0xffd8b0), 4.0f, true, 1f, 0.6f,
      Rgb.Hex(0x1a62d8), Rgb.Hex(0x86c4fb), Rgb.Hex(0xffd4a3), Rgb.Hex(0xfff3ea), Rgb.Hex(0xc9c3dc), 0.6f,
      Rgb.Hex(0xe6d0b4), 0.6f, 80, 2400, 0.0003f, 1.1f, Saturation: 1.1f, AirAlbedo: Rgb.Hex(0xffdcb4)) { Darkness = 0.15f }, Golden);
  }

  [Fact] public void LegacyOvercastTimeOfDay_IsMiddayUnderOvercastWeather() {
    Assert.Equal(2, LightRig.IndexOf("Overcast"));
    Assert.Equal(2, LightRig.WeatherIndexOf(null, "Overcast")); Assert.Equal(2, LightRig.WeatherIndexOf("Clear", "overcast"));
    Assert.Equal(3, LightRig.WeatherIndexOf("Rain", "Overcast")); // a weather chosen since wins
    Assert.Equal(Overcast, LightRig.For("Overcast")); Assert.Equal(Overcast, LightRig.For("Overcast", "Clear"));
    Assert.Equal(Overcast, LightRig.Of(new AppSettings() with { TimeOfDay = "Overcast" }));
  }

  [Fact] public void Darkness_DayZero_GoldenLow_DawnAndDuskHalf_NightOne_HeavyWeatherAddsALittle() {
    foreach (var t in new[] { "Morning", "Midday", "Afternoon" }) Assert.Equal(0, LightRig.For(t).Darkness);
    Assert.InRange(Golden.Darkness, 0.05f, 0.3f);
    Assert.InRange(Sunrise.Darkness, 0.4f, 0.6f); Assert.InRange(Sunset.Darkness, 0.4f, 0.6f);
    Assert.Equal(1, Night.Darkness);
    Assert.True(Midday.Darkness < Golden.Darkness && Golden.Darkness < Sunrise.Darkness && Sunrise.Darkness < Night.Darkness);
    foreach (var w in new[] { "Overcast", "Rain", "Fog", "Snow" }) {
      var d = LightRig.For("Midday", w).Darkness;
      Assert.InRange(d, 0.05f, 0.25f);
    }
    Assert.True(LightRig.For("Midday", "Rain").Darkness > LightRig.For("Midday", "Cloudy").Darkness);
    Assert.Equal(1, LightRig.For("Night", "Rain").Darkness); // never past 1
    Assert.True(Night.LiftScale < 0.3f && Math.Abs(Midday.LiftScale - 1) < 1e-6 && Math.Abs(Golden.LiftScale - 1) < 1e-6 && Math.Abs(Sunrise.LiftScale - 1) < 1e-6);
    Assert.Equal(1, LightRig.For("GoldenHour", "Rain").LiftScale); // only the night takes the bounce away
  }

  [Fact] public void Night_ADimCoolMoon_ADarkSky_HigherExposure() {
    Assert.True(Night.SunEnergy < 0.6f && Night.SunColor.B > Night.SunColor.R);
    Assert.True(Night.SkyZenith.R + Night.SkyZenith.G + Night.SkyZenith.B < 0.3f && Night.SkyZenith.B > Night.SkyZenith.R);
    Assert.True(Night.Exposure > Midday.Exposure + 0.1f && Night.Saturation < 1); // readable, the colour drained as moonlight drains it
    Assert.True(Night.SunDisc); // the moon's disc
  }

  [Fact] public void SunriseAndSunset_ALowSunAndAWarmHorizon_EastThenWest() {
    foreach (var r in new[] { Sunrise, Sunset }) {
      Assert.InRange(r.SunElevationDeg, 2, 12);
      Assert.True(r.SkyWarm.R > r.SkyWarm.B + 0.3f && r.SunColor.R > r.SunColor.B + 0.3f);
    }
    Assert.InRange(Sunrise.SunAzimuthDeg, 60, 120); Assert.InRange(Sunset.SunAzimuthDeg, 240, 300);
  }

  [Fact] public void Weather_ComposesOntoTheTimeOfDay() {
    foreach (var t in LightRig.Names) {
      var clear = LightRig.For(t);
      Assert.Equal(clear, LightRig.For(t, "Clear"));
      Assert.Equal(clear.SunAzimuthDeg, LightRig.For(t, "Rain").SunAzimuthDeg); // the sun stays where the time of day put it
      foreach (var w in new[] { "Cloudy", "Overcast", "Rain", "Fog", "Snow" }) {
        var r = LightRig.For(t, w);
        Assert.True(r.CloudCover > clear.CloudCover && r.SunEnergy < clear.SunEnergy && r.ShadowOpacity < clear.ShadowOpacity, $"{t} {w}");
      }
      var fog = LightRig.For(t, "Fog");
      Assert.True(fog.FogEndM < clear.FogEndM / 4 && fog.FogDensity > 0.9f && fog.VolumetricDensity > clear.VolumetricDensity * 10, t);
      Assert.Equal(1, LightRig.For(t, "Rain").Rain); Assert.Equal(0, LightRig.For(t, "Rain").Snow);
      Assert.Equal(1, LightRig.For(t, "Snow").Snow); Assert.Equal(0, clear.Rain + clear.Snow);
      Assert.True(LightRig.For(t, "Windy").Wind > 2 && Math.Abs(clear.Wind - 1) < 1e-6);
      Assert.False(LightRig.For(t, "Overcast").SunDisc);
      var grey = LightRig.For(t, "Overcast").SkyZenith;
      Assert.True(grey.B - grey.R < clear.SkyZenith.B - clear.SkyZenith.R + 1e-4f, t); // a greyer sky
    }
    Assert.True(LightRig.For("Night", "Overcast").SkyHorizon.G < 0.25f); // a grey night stays dark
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
    Assert.True(Golden.AirAlbedo is { } air && air.R - air.B > 0.1f && Math.Abs(air.R - 1) < 1e-6);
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
    foreach (var r in All) {
      Assert.True(r.RiderScale * (r.SunEnergy + Fill(r) + r.RiderLift) <= glowFree + 1e-4f, $"{r.SunEnergy}: {r.RiderScale} x lift {r.RiderLift}");
      Assert.True(r.RiderLift > 0, "the shade lifted"); // with the sky fill alone a rider in shade or against the sun read rust-brown (0.16)
    }
    Assert.True(Overcast.RiderScale > Midday.RiderScale && Midday.RiderScale > Golden.RiderScale); // a weaker sun can't bloom it
    Assert.True(Night.RiderScale > Midday.RiderScale);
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
    foreach (var r in All)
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
      Assert.Equal("Clear", SettingsStore.Load(p).Weather);
      SettingsStore.Save(p, new AppSettings() with { TimeOfDay = "Night", Weather = "Snow" });
      Assert.Equal("Night", SettingsStore.Load(p).TimeOfDay); Assert.Equal("Snow", SettingsStore.Load(p).Weather);
    } finally { Directory.Delete(dir, true); }
  }
}
