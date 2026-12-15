using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>A display colour, sRGB 0..1 (Godot's Color takes the same).</summary>
public readonly record struct Rgb(float R, float G, float B) {
  public static Rgb Hex(uint c) => new((c >> 16 & 255) / 255f, (c >> 8 & 255) / 255f, (c & 255) / 255f);
}

/// <summary>The light for a Time of day setting (AppSettings.TimeOfDay) under a Weather (AppSettings.Weather): the sun (the moon at night), the sky shader's colours, the fill and the haze. Values are
/// measured from the concept images (docs/art/light-and-palette.md, tools/art/sample_concepts.py) and tuned against them in game.</summary>
/// <param name="SunAzimuthDeg">Where the sun stands, clockwise from north.</param>
/// <param name="SunEnergy">DirectionalLight3D energy; AmbientEnergy is the sky fill's (Environment ambient energy).</param>
/// <param name="ShadowOpacity">1 = full shadows; an overcast sky leaves only a soft trace.</param>
/// <param name="SkyZenith">The sky straight up; SkyHorizon at the horizon away from the sun; SkyWarm at the horizon under the sun.</param>
/// <param name="CloudCover">0..1 share of the sky shader's cloud layer.</param>
/// <param name="FogColor">The distance haze; FogDensity is its strength at FogEndM (depth fog), from nothing at FogBeginM.</param>
/// <param name="VolumetricDensity">The near air that shows the sun's shafts (Forward+ presets with volumetric fog).</param>
/// <param name="Exposure">AgX tonemap exposure.</param>
/// <param name="GrassLift">The lawn's share of the light sunlit facades and paving bounce into the shade (terrain.tres grass_lift,
/// docs/art/surfaces.md): 0.25 under a sun; an overcast sky lights the shade itself and has no sunlit facades, so it takes less.</param>
/// <param name="RiderScale">How far a rider's capped colours are darkened (RiderAlbedo): golden hour's low sun lights a rider's back square
/// on and blooms it above 0.4 (unlifted); a weaker sun takes less.</param>
/// <param name="RiderLift">The rider's share of the light the world's shade_lift stands for, as emission of its albedo: lit by the sky
/// alone (0.16), a rider in shade or riding into the sun read rust-brown. Sun, sky and lift together stay under golden hour's unlifted
/// 0.4 peak; measured in game against 0.15's shaded jersey (docs/art/art-bible.md, riders).</param>
/// <param name="Saturation">The Environment's adjustment saturation; null keeps GameStyle.tres's (1.25). A warm sun already saturates warm
/// surfaces, so golden hour boosts colour less.</param>
/// <param name="AirAlbedo">The volumetric fog's albedo, the colour the near air scatters; null keeps GameStyle.tres's near-white. Golden
/// hour's is warm, so the air glows amber toward the low sun (0.17 fix: docs/art/light-and-palette.md, section 6).</param>
public sealed record LightRig(float SunElevationDeg, float SunAzimuthDeg, Rgb SunColor, float SunEnergy, bool SunDisc, float ShadowOpacity,
    float AmbientEnergy, Rgb SkyZenith, Rgb SkyHorizon, Rgb SkyWarm, Rgb CloudLit, Rgb CloudShade, float CloudCover,
    Rgb FogColor, float FogDensity, float FogBeginM, float FogEndM, float VolumetricDensity, float Exposure, float GrassLift = 0.25f,
    float RiderScale = 0.35f, float RiderLift = 0.65f, float? Saturation = null, Rgb? AirAlbedo = null) {
  /// <summary>The Time of day setting's values, in the menu's order (a day from dawn to night); Labels are what the menu shows.</summary>
  public static readonly string[] Names = ["Sunrise", "Morning", "Midday", "Afternoon", "GoldenHour", "Sunset", "Night"];
  public static readonly string[] Labels = ["Sunrise", "Morning", "Midday", "Afternoon", "Golden hour", "Sunset", "Night"];
  /// <summary>The Weather setting's values (AppSettings.Weather), a modifier on the time of day's light; Clear changes nothing.</summary>
  public static readonly string[] WeatherNames = ["Clear", "Cloudy", "Overcast", "Rain", "Fog", "Snow", "Windy"];
  public static readonly string[] WeatherLabels = ["Clear", "Cloudy", "Overcast", "Rain", "Fog", "Snow", "Windy"];
  public const int GoldenHour = 4, MiddayIndex = 2;
  const string LegacyOvercast = "Overcast"; // a time of day before 1.5: now Midday with Overcast weather

  /// <summary>0 by day, 1 at night, about 0.5 at sunrise and sunset; heavy weather adds a little. Night lighting (floodlights, lit windows)
  /// switches on from it.</summary>
  public float Darkness { get; init; }
  /// <summary>0..1 rain falling (streaks round the camera, a wet road); Snow the same for snow (flakes, whitened ground).</summary>
  public float Rain { get; init; }
  public float Snow { get; init; }
  /// <summary>The wind's strength, 1 = a breeze: how fast the clouds drift and how far the trees sway; above 2 leaves blow.</summary>
  public float Wind { get; init; } = 1;
  /// <summary>How much of the haze lies over the sky too (Environment fog_sky_affect): 0 in clear air, most of it in fog.</summary>
  public float FogSky { get; init; }
  /// <summary>The depth fog's curve (Environment fog_depth_curve): below 1 it thickens close to the camera, as fog does.</summary>
  public float FogCurve { get; init; } = 1;
  /// <summary>The share of the ground's bounce lift (the shade_lift emission of road, paving and grass) the light leaves: 1 whenever the
  /// sun is up (Darkness up to 0.5), down to 0.2 at night, as the moon bounces next to nothing off facades.</summary>
  public float LiftScale => 1 - 0.8f * Math.Clamp((Darkness - 0.5f) * 2, 0, 1);

  /// <summary>Index into Names (trimmed, any case); the old "Overcast" is Midday; unknown or missing is golden hour, the default.</summary>
  public static int IndexOf(string? setting) {
    if (string.Equals(setting?.Trim(), LegacyOvercast, StringComparison.OrdinalIgnoreCase)) return MiddayIndex;
    var i = Array.FindIndex(Names, n => string.Equals(n, setting?.Trim(), StringComparison.OrdinalIgnoreCase));
    return i < 0 ? GoldenHour : i;
  }

  /// <summary>Index into WeatherNames (trimmed, any case); unknown or missing is Clear, except that a settings file from before 1.5 whose
  /// time of day was "Overcast" (its weather then loads as Clear) is Overcast.</summary>
  public static int WeatherIndexOf(string? weather, string? timeOfDay = null) {
    var i = Math.Max(0, Array.FindIndex(WeatherNames, n => string.Equals(n, weather?.Trim(), StringComparison.OrdinalIgnoreCase)));
    return i == 0 && string.Equals(timeOfDay?.Trim(), LegacyOvercast, StringComparison.OrdinalIgnoreCase) ? 2 : i;
  }

  /// <summary>The light for a time of day under a weather (both settings' strings; see IndexOf and WeatherIndexOf).</summary>
  public static LightRig For(string? timeOfDay, string? weather = null) {
    var rig = TimeOf(IndexOf(timeOfDay));
    var w = WeatherIndexOf(weather, timeOfDay);
    return w == 0 ? rig : Fit(Compose(rig, w));
  }

  /// <summary>The settings' light: For(TimeOfDay, Weather).</summary>
  public static LightRig Of(Session.AppSettings s) => For(s.TimeOfDay, s.Weather);

  static LightRig TimeOf(int i) => i switch {
    0 => Fit(new(7, 95, Rgb.Hex(0xffb27a), 2.6f, true, 1f, 0.55f,
      Rgb.Hex(0x3d64b4), Rgb.Hex(0xe9bca6), Rgb.Hex(0xffa565), Rgb.Hex(0xffd7bc), Rgb.Hex(0x9a8fb4), 0.45f,
      Rgb.Hex(0xe8c3ad), 0.6f, 60, 2000, 0.0006f, 1.2f, RiderScale: 0.5f, RiderLift: 0.5f, Saturation: 1.1f, AirAlbedo: Rgb.Hex(0xffd4b8)) { Darkness = 0.5f }),
    1 => Fit(new(30, 125, Rgb.Hex(0xfff0de), 3.0f, true, 1f, 0.65f,
      Rgb.Hex(0x1a5cd0), Rgb.Hex(0x9fcbf5), Rgb.Hex(0xf2e2cc), Rgb.Hex(0xffffff), Rgb.Hex(0xc6cede), 0.5f,
      Rgb.Hex(0xc8dbee), 0.55f, 100, 2500, 0.0004f, 1.05f, RiderScale: 0.45f, RiderLift: 0.55f)),
    2 => new(58, 200, Rgb.Hex(0xfff6ea), 2.4f, true, 1f, 0.7f,
      Rgb.Hex(0x1554c8), Rgb.Hex(0x9ccdf8), Rgb.Hex(0xc8e0f8), Rgb.Hex(0xffffff), Rgb.Hex(0xc9d2e2), 0.5f,
      Rgb.Hex(0xbcd6f0), 0.55f, 120, 2600, 0.0004f, 1.0f, RiderScale: 0.5f, RiderLift: 0.55f),
    3 => Fit(new(42, 225, Rgb.Hex(0xfff1df), 2.8f, true, 1f, 0.65f,
      Rgb.Hex(0x1858cc), Rgb.Hex(0x98c9f6), Rgb.Hex(0xf0dcc0), Rgb.Hex(0xfffaf2), Rgb.Hex(0xc8ccdc), 0.55f,
      Rgb.Hex(0xcad6e4), 0.55f, 100, 2500, 0.0004f, 1.05f, RiderScale: 0.45f, RiderLift: 0.55f)),
    5 => Fit(new(5, 285, Rgb.Hex(0xff9c62), 2.4f, true, 1f, 0.5f,
      Rgb.Hex(0x2a3c88), Rgb.Hex(0xeea486), Rgb.Hex(0xff8a4c), Rgb.Hex(0xffbc96), Rgb.Hex(0x7c6c9c), 0.5f,
      Rgb.Hex(0xe2ab92), 0.65f, 60, 1800, 0.0006f, 1.25f, RiderScale: 0.5f, RiderLift: 0.5f, Saturation: 1.1f, AirAlbedo: Rgb.Hex(0xffc8a2)) { Darkness = 0.55f }),
    // night: a cool moon, low and dim; under AgX a lit world keeps its colour however dim the light, so the colour is pulled down
    // (saturation 0.7) to read as moonlight, and the exposure rises a little so the road and its markings stay readable
    6 => Fit(new(38, 150, Rgb.Hex(0x94ace4), 0.22f, true, 0.85f, 0.35f,
      Rgb.Hex(0x02050f), Rgb.Hex(0x0c1428), Rgb.Hex(0x1a1828), Rgb.Hex(0x262e44), Rgb.Hex(0x10141f), 0.3f,
      Rgb.Hex(0x0e1424), 0.5f, 40, 1500, 0.0008f, 1.2f, GrassLift: 0.1f, RiderScale: 0.85f, RiderLift: 0.25f, Saturation: 0.7f,
      AirAlbedo: Rgb.Hex(0x9fb0d8)) { Darkness = 1 }),
    _ => new(28, 240, Rgb.Hex(0xffd8b0), 4.0f, true, 1f, 0.6f,
      Rgb.Hex(0x1a62d8), Rgb.Hex(0x86c4fb), Rgb.Hex(0xffd4a3), Rgb.Hex(0xfff3ea), Rgb.Hex(0xc9c3dc), 0.6f,
      Rgb.Hex(0xe6d0b4), 0.6f, 80, 2400, 0.0003f, 1.1f, Saturation: 1.1f, AirAlbedo: Rgb.Hex(0xffdcb4)) { Darkness = 0.15f },
  };

  // A weather on a time of day's light. Grey: how far the sky, clouds and haze go to a cloud-grey of the light's own brightness (so a
  // grey night stays dark); SunKeep, ShadowKeep and AmbientMul scale the sun, its shadows and the sky fill; FogEnd scales how far the haze
  // reaches, FogMin is its least strength, Volumetric the least near air.
  readonly record struct Weather(float Cover, float Grey, float SunKeep, float ShadowKeep, float AmbientMul, float FogMin, float FogEnd,
      float FogBegin, float Volumetric, float Exposure, float Dark, float Rain = 0, float Snow = 0, float Wind = 1, bool Heavy = false,
      float SkyDim = 1, float? Saturation = null, float FogSky = 0, float FogCurve = 1);

  static readonly Weather[] Weathers = [
    default, // Clear
    new(0.8f, 0.25f, 0.7f, 0.8f, 1.15f, 0, 0.9f, 1, 0, 1.05f, 0.05f, Wind: 1.5f),
    new(0.95f, 0.8f, 0.375f, 0.35f, 2.3f, 0.8f, 0.7f, 0.5f, 0.002f, 1.25f, 0.1f, Heavy: true),
    new(1f, 0.85f, 0.3f, 0.25f, 1.6f, 0.85f, 0.4f, 0.3f, 0.003f, 1.0f, 0.15f, Rain: 1, Wind: 1.8f, Heavy: true, SkyDim: 0.72f, Saturation: 1f, FogSky: 0.3f),
    new(0.9f, 0.85f, 0.35f, 0.3f, 2.1f, 0.97f, 0.065f, 0.02f, 0.03f, 1.2f, 0.1f, Wind: 0.5f, Heavy: true, Saturation: 0.9f, FogSky: 0.9f, FogCurve: 0.6f),
    new(1f, 0.9f, 0.35f, 0.3f, 2.2f, 0.85f, 0.45f, 0.3f, 0.003f, 1.0f, 0.1f, Snow: 1, Heavy: true, Saturation: 1f, FogSky: 0.4f),
    new(0.6f, 0.1f, 0.95f, 0.95f, 1.05f, 0, 1, 1, 0, 1, 0, Wind: 3.5f),
  ];

  static LightRig Compose(LightRig r, int index) {
    var w = Weathers[index];
    static float Lum(Rgb c) => 0.2126f * c.R + 0.7152f * c.G + 0.0722f * c.B;
    static Rgb Mix(Rgb a, Rgb b, float t) => new(a.R + (b.R - a.R) * t, a.G + (b.G - a.G) * t, a.B + (b.B - a.B) * t);
    static Rgb Grey(float v, float k = 1) => new(MathF.Min(1, v * k * 0.97f), MathF.Min(1, v * k * 0.99f), MathF.Min(1, v * k * 1.02f));
    var g = Lum(r.SkyHorizon) * w.SkyDim;
    return r with {
      SunColor = Mix(r.SunColor, Grey(MathF.Max(Lum(r.SunColor), 0.9f)), w.Grey * 0.6f), SunEnergy = r.SunEnergy * w.SunKeep,
      SunDisc = r.SunDisc && !w.Heavy, ShadowOpacity = r.ShadowOpacity * w.ShadowKeep, AmbientEnergy = r.AmbientEnergy * w.AmbientMul,
      SkyZenith = Mix(r.SkyZenith, Grey(g, 0.75f), w.Grey), SkyHorizon = Mix(r.SkyHorizon, Grey(g), w.Grey), SkyWarm = Mix(r.SkyWarm, Grey(g, 1.02f), w.Grey),
      CloudLit = Mix(r.CloudLit, Grey(Lum(r.CloudLit), 0.95f * w.SkyDim), w.Grey), CloudShade = Mix(r.CloudShade, Grey(Lum(r.CloudShade), 0.95f * w.SkyDim), w.Grey),
      CloudCover = MathF.Max(r.CloudCover, w.Cover), FogColor = Mix(r.FogColor, Grey(Lum(r.FogColor) * w.SkyDim), w.Grey),
      FogDensity = MathF.Max(r.FogDensity, w.FogMin), FogBeginM = r.FogBeginM * w.FogBegin, FogEndM = r.FogEndM * w.FogEnd,
      VolumetricDensity = MathF.Max(r.VolumetricDensity, w.Volumetric), Exposure = r.Exposure * w.Exposure,
      GrassLift = w.Heavy ? MathF.Min(r.GrassLift, 0.15f) : r.GrassLift, RiderScale = w.Heavy ? MathF.Max(r.RiderScale, 0.85f) : r.RiderScale,
      RiderLift = w.Heavy ? MathF.Min(r.RiderLift, 0.2f) : r.RiderLift, Saturation = r.Darkness >= 1 ? r.Saturation : w.Heavy ? w.Saturation : r.Saturation, FogSky = w.FogSky, FogCurve = w.FogCurve,
      AirAlbedo = w.Heavy ? null : r.AirAlbedo,
      Darkness = MathF.Min(1, r.Darkness + w.Dark), Rain = w.Rain, Snow = w.Snow, Wind = w.Wind,
    };
  }

  // Sun, sky and lift together light a rider no brighter than golden hour's unlifted 0.4 peak (RiderAlbedo): a rig whose light adds up
  // to more darkens the rider's colours further.
  static readonly float RiderPeak = 0.4f * (TimeOf(GoldenHour).SunEnergy + TimeOf(GoldenHour).RiderFill);
  static float Linear(float c) => c <= 0.04045f ? c / 12.92f : MathF.Pow((c + 0.055f) / 1.055f, 2.4f);
  /// <summary>The sky fill's linear brightness on a rider: ambient energy times the horizon's brightest channel.</summary>
  public float RiderFill => AmbientEnergy * Linear(MathF.Max(SkyHorizon.R, MathF.Max(SkyHorizon.G, SkyHorizon.B)));
  static LightRig Fit(LightRig r) => r with { RiderScale = MathF.Min(r.RiderScale, RiderPeak / (r.SunEnergy + r.RiderFill + r.RiderLift)) };

  /// <summary>DirectionalLight3D RotationDegrees (x, y) for a sun at this elevation and azimuth: the light shines along its -Z, Godot's -Z is
  /// north and +X east, so the light travels toward azimuth + 180.</summary>
  public static (float X, float Y) SunRotationDeg(float elevationDeg, float azimuthDeg) => (-elevationDeg, ((180 - azimuthDeg) % 360 + 360) % 360);

  /// <summary>Unit vector toward the sun in Godot's local frame (x east, y up, z south).</summary>
  public static Vector3 TowardSun(float elevationDeg, float azimuthDeg) {
    float e = elevationDeg * MathF.PI / 180, a = azimuthDeg * MathF.PI / 180;
    return new Vector3(MathF.Sin(a) * MathF.Cos(e), MathF.Sin(e), -MathF.Cos(a) * MathF.Cos(e));
  }
}
