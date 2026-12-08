using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>A display colour, sRGB 0..1 (Godot's Color takes the same).</summary>
public readonly record struct Rgb(float R, float G, float B) {
  public static Rgb Hex(uint c) => new((c >> 16 & 255) / 255f, (c >> 8 & 255) / 255f, (c & 255) / 255f);
}

/// <summary>The light for a Time of day setting (AppSettings.TimeOfDay): the sun, the sky shader's colours, the fill and the haze. Values are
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
  public static readonly string[] Names = ["GoldenHour", "Midday", "Overcast"];
  public static readonly string[] Labels = ["Golden hour", "Midday", "Overcast"];

  /// <summary>Index into Names (trimmed, any case); unknown or missing is golden hour, the default.</summary>
  public static int IndexOf(string? setting) => Math.Max(0, Array.FindIndex(Names, n => string.Equals(n, setting?.Trim(), StringComparison.OrdinalIgnoreCase)));

  public static LightRig For(string? setting) => IndexOf(setting) switch {
    1 => new(58, 200, Rgb.Hex(0xfff6ea), 2.4f, true, 1f, 0.7f,
      Rgb.Hex(0x1554c8), Rgb.Hex(0x9ccdf8), Rgb.Hex(0xc8e0f8), Rgb.Hex(0xffffff), Rgb.Hex(0xc9d2e2), 0.5f,
      Rgb.Hex(0xbcd6f0), 0.55f, 120, 2600, 0.0004f, 1.0f, RiderScale: 0.5f, RiderLift: 0.55f),
    2 => new(40, 220, Rgb.Hex(0xe4e8ee), 0.9f, false, 0.35f, 1.6f,
      Rgb.Hex(0x8a98ab), Rgb.Hex(0xc4cad2), Rgb.Hex(0xcfd0d0), Rgb.Hex(0xe6e8ec), Rgb.Hex(0x9ea6b3), 0.95f,
      Rgb.Hex(0xb8bec6), 0.8f, 60, 1800, 0.002f, 1.25f, GrassLift: 0.15f, RiderScale: 0.85f, RiderLift: 0.2f),
    _ => new(28, 240, Rgb.Hex(0xffd8b0), 4.0f, true, 1f, 0.6f,
      Rgb.Hex(0x1a62d8), Rgb.Hex(0x86c4fb), Rgb.Hex(0xffd4a3), Rgb.Hex(0xfff3ea), Rgb.Hex(0xc9c3dc), 0.6f,
      Rgb.Hex(0xe6d0b4), 0.6f, 80, 2400, 0.0003f, 1.1f, Saturation: 1.1f, AirAlbedo: Rgb.Hex(0xffdcb4)),
  };

  /// <summary>DirectionalLight3D RotationDegrees (x, y) for a sun at this elevation and azimuth: the light shines along its -Z, Godot's -Z is
  /// north and +X east, so the light travels toward azimuth + 180.</summary>
  public static (float X, float Y) SunRotationDeg(float elevationDeg, float azimuthDeg) => (-elevationDeg, ((180 - azimuthDeg) % 360 + 360) % 360);

  /// <summary>Unit vector toward the sun in Godot's local frame (x east, y up, z south).</summary>
  public static Vector3 TowardSun(float elevationDeg, float azimuthDeg) {
    float e = elevationDeg * MathF.PI / 180, a = azimuthDeg * MathF.PI / 180;
    return new Vector3(MathF.Sin(a) * MathF.Cos(e), MathF.Sin(e), -MathF.Cos(a) * MathF.Cos(e));
  }
}
