using Godot;
using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>A ride's light and renderer look: the environment (GameStyle.tres: AgX, SSAO, SSIL, glow, haze, volumetric fog, the painted sky
/// shader), the sun, the viewport's anti-aliasing and LOD, and the colour-grade LUT. The Graphics setting picks what is on (GraphicsPreset),
/// the Time of day and Weather settings the light (LightRig), and what falls and blows round the camera (WeatherFx). Low runs on the Mobile renderer, which has no SSAO, SSIL, volumetric fog or TAA, so they
/// are off there whatever the preset says (e.g. a dev run with --rendering-method mobile).</summary>
public static class RideLook {
  static ImageTexture3D? _lut;
  internal const string Style = "res://style/GameStyle.tres";

  public static (WorldEnvironment Env, DirectionalLight3D Sun) Build(Node parent, AppSettings settings) {
    var gfx = GraphicsPreset.For(settings.WorldDetail);
    var renderer = RenderingServer.GetCurrentRenderingMethod();
    if (renderer != GraphicsPreset.ForwardPlus) gfx = gfx with { Ssao = false, Ssil = false, VolumetricFog = false, Taa = false };
    var rig = LightRig.Of(settings);
    static Color C(Rgb c) => new(c.R, c.G, c.B);

    var env = (Godot.Environment)GD.Load<Godot.Environment>(Style).Duplicate(true);
    var sky = (ShaderMaterial)env.Sky.SkyMaterial;
    sky.SetShaderParameter("zenith", C(rig.SkyZenith)); sky.SetShaderParameter("horizon", C(rig.SkyHorizon));
    sky.SetShaderParameter("warm", C(rig.SkyWarm)); sky.SetShaderParameter("sun_tint", C(rig.SunColor));
    sky.SetShaderParameter("sun_disc", rig.SunDisc); sky.SetShaderParameter("cloud_cover", rig.CloudCover);
    sky.SetShaderParameter("cloud_lit", C(rig.CloudLit)); sky.SetShaderParameter("cloud_shade", C(rig.CloudShade));
    if (rig.Darkness >= 1) { // night: LIGHT0 is the moon, a smaller disc with no glow-pass bloom, over stars the clouds thin out
      sky.SetShaderParameter("moon", true); sky.SetShaderParameter("stars", 1 - 0.8f * rig.CloudCover);
      sky.SetShaderParameter("sun_energy", 1.3f); sky.SetShaderParameter("sun_size", 0.03f); sky.SetShaderParameter("halo_energy", 0.12f);
    }
    RenderingServer.GlobalShaderParameterSet("ground_lift", rig.LiftScale); // the ground's bounce lift, the wet and the snowy ground
    RenderingServer.GlobalShaderParameterSet("weather_wet", rig.Rain); RenderingServer.GlobalShaderParameterSet("weather_snow", rig.Snow);
    RenderingServer.GlobalShaderParameterSet("weather_wind", rig.Wind);
    env.TonemapExposure = rig.Exposure;
    if (rig.Saturation is { } saturation) env.AdjustmentSaturation = saturation;
    env.AmbientLightEnergy = rig.AmbientEnergy;
    env.FogLightColor = C(rig.FogColor); env.FogDensity = rig.FogDensity; env.FogDepthBegin = rig.FogBeginM; env.FogDepthEnd = rig.FogEndM;
    env.FogSkyAffect = rig.FogSky; env.VolumetricFogSkyAffect = rig.FogSky; env.FogDepthCurve = rig.FogCurve;
    env.VolumetricFogEnabled = gfx.VolumetricFog; env.VolumetricFogDensity = rig.VolumetricDensity;
    if (rig.VolumetricDensity > 0.01f) env.VolumetricFogAmbientInject = 0.6f; // a fog bank: the sky lights it, or a weak sun leaves it murky
    if (rig.AirAlbedo is { } air) env.VolumetricFogAlbedo = C(air);
    // a wet road mirrors the street (Forward+ only: the Mobile renderer has no screen-space reflections)
    env.SsrEnabled = rig.Rain > 0 && renderer == GraphicsPreset.ForwardPlus; env.SsrMaxSteps = 48; env.SsrFadeIn = 0.15f; env.SsrFadeOut = 2f;
    env.SsaoEnabled = gfx.Ssao; env.SsilEnabled = gfx.Ssil; env.GlowEnabled = gfx.Glow;
    env.AdjustmentColorCorrection = Lut();
    RenderingServer.EnvironmentSetSsaoQuality((RenderingServer.EnvironmentSsaoQuality)gfx.SsaoQuality, gfx.SsaoQuality < 2, 0.5f, 2, 50, 300);
    RenderingServer.EnvironmentSetSsilQuality((RenderingServer.EnvironmentSsilQuality)gfx.SsilQuality, gfx.SsilQuality < 2, 0.5f, 2, 50, 300);
    RenderingServer.DirectionalSoftShadowFilterSetQuality((RenderingServer.ShadowQuality)gfx.SoftShadowQuality);
    RenderingServer.DirectionalShadowAtlasSetSize(gfx.ShadowAtlas, true);

    var vp = parent.GetViewport();
    vp.Msaa3D = gfx.Msaa switch { 0 => Viewport.Msaa.Disabled, 2 => Viewport.Msaa.Msaa2X, 4 => Viewport.Msaa.Msaa4X, _ => Viewport.Msaa.Msaa8X };
    vp.ScreenSpaceAA = gfx.Fxaa ? Viewport.ScreenSpaceAAEnum.Fxaa : Viewport.ScreenSpaceAAEnum.Disabled;
    vp.UseTaa = gfx.Taa; vp.MeshLodThreshold = gfx.LodThreshold; vp.UseDebanding = true;

    var we = new WorldEnvironment { Environment = env };
    parent.AddChild(we);
    var (rx, ry) = LightRig.SunRotationDeg(rig.SunElevationDeg, rig.SunAzimuthDeg);
    var sun = new DirectionalLight3D {
      Name = "Sun", LightColor = C(rig.SunColor), LightEnergy = rig.SunEnergy, ShadowEnabled = true, ShadowOpacity = rig.ShadowOpacity,
      DirectionalShadowMode = gfx.ShadowSplits switch { 1 => DirectionalLight3D.ShadowMode.Orthogonal, 2 => DirectionalLight3D.ShadowMode.Parallel2Splits, _ => DirectionalLight3D.ShadowMode.Parallel4Splits },
      DirectionalShadowMaxDistance = gfx.ShadowDistanceM,
      DirectionalShadowSplit1 = 0.07f, DirectionalShadowSplit2 = 0.2f, DirectionalShadowSplit3 = 0.45f, DirectionalShadowBlendSplits = true,
      ShadowBlur = 1.5f, RotationDegrees = new Vector3(rx, ry, 0),
      LightVolumetricFogEnergy = 2f, // the thin air glows toward the sun and through the canopies without whitening the rest
    };
    parent.AddChild(sun);
    if (rig.Rain > 0 || rig.Snow > 0 || rig.Wind >= 2) parent.AddChild(new WeatherFx(rig, WorldDetailLevel.IndexOf(settings.WorldDetail)));
    // dev --look-tweak "env.tonemap_exposure=1.1;sky.zenith=#2f78e0;sun.light_energy=2.5": try values without a rebuild (numbers, #colours)
    if (App.Arg(OS.GetCmdlineUserArgs(), "--look-tweak") is { } tweak)
      foreach (var kv in tweak.Split(';', StringSplitOptions.RemoveEmptyEntries)) {
        var (key, raw) = (kv[..kv.IndexOf('=')], kv[(kv.IndexOf('=') + 1)..]);
        Variant val = raw.StartsWith('#') ? new Color(raw) : float.Parse(raw, System.Globalization.CultureInfo.InvariantCulture);
        if (key == "env.lut") env.AdjustmentColorCorrection = (float)val == 0 ? null : Lut(); // env.lut=0: without the grade
        else if (key.StartsWith("sky.")) sky.SetShaderParameter(key[4..], val);
        else ((GodotObject)(key.StartsWith("sun.") ? sun : env)).Set(key[4..], val);
      }
    GD.Print($"[look] {renderer}, graphics {settings.WorldDetail}, {LightRig.Names[LightRig.IndexOf(settings.TimeOfDay)]} {LightRig.WeatherNames[LightRig.WeatherIndexOf(settings.Weather, settings.TimeOfDay)]}: darkness {rig.Darkness:0.##}, sun {rig.SunElevationDeg} deg at {rig.SunAzimuthDeg}, "
      + $"ssao {gfx.Ssao} ssil {gfx.Ssil} glow {gfx.Glow} volumetric {gfx.VolumetricFog}, shadows {gfx.ShadowDistanceM} m, msaa {gfx.Msaa} fxaa {gfx.Fxaa} taa {gfx.Taa}");
    return (we, sun);
  }

  // The concept grade (ColorGrade) as a 32^3 LUT, built once: slices along blue, as Godot samples a Texture3D with the colour's rgb.
  internal static ImageTexture3D Lut() {
    if (_lut is not null) return _lut;
    const int n = 32;
    var bytes = ColorGrade.Concept.Lut(n);
    var slices = new Godot.Collections.Array<Image>();
    for (var b = 0; b < n; b++) slices.Add(Image.CreateFromData(n, n, false, Image.Format.Rgb8, bytes[(b * n * n * 3)..((b + 1) * n * n * 3)]));
    _lut = new ImageTexture3D();
    _lut.Create(Image.Format.Rgb8, n, n, n, false, slices);
    return _lut;
  }
}
