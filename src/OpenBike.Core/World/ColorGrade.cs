using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>The colour grade baked into the Environment's 3D LUT (applied after the tonemap, on display values 0..1). Graded toward the
/// concept palette (docs/art/light-and-palette.md): cool shade, warm highlights, muted colours lifted more than vivid ones, a gentle
/// S-curve. Pure and monotone along grey, so it never inverts or clips a ramp.</summary>
/// <param name="Strength">0 = identity, 1 = the full grade.</param>
/// <param name="ShadowShift">Added to dark tones, weighted (1 - luma)^2; HighlightShift to bright ones, weighted luma^2.</param>
/// <param name="Vibrance">Saturation gain, scaled by how unsaturated a colour already is.</param>
/// <param name="Contrast">0..1 blend toward a smoothstep S-curve.</param>
public sealed record ColorGrade(float Strength, Vector3 ShadowShift, Vector3 HighlightShift, float Vibrance, float Contrast) {
  public static readonly ColorGrade Concept = new(1f, new(-0.025f, 0f, 0.045f), new(0.035f, 0.012f, -0.03f), 0.3f, 0.18f);
  static readonly Vector3 Luma = new(0.2126f, 0.7152f, 0.0722f);

  public Vector3 Apply(Vector3 c) {
    var l = Vector3.Dot(c, Luma);
    var o = c + ShadowShift * (1 - l) * (1 - l) + HighlightShift * l * l;
    float mx = MathF.Max(o.X, MathF.Max(o.Y, o.Z)), mn = MathF.Min(o.X, MathF.Min(o.Y, o.Z));
    var sat = mx > 1e-5f ? (mx - mn) / mx : 0;
    var lo = Vector3.Dot(o, Luma);
    o = new Vector3(lo) + (o - new Vector3(lo)) * (1 + Vibrance * (1 - sat));
    o = Vector3.Clamp(o, Vector3.Zero, Vector3.One);
    o = Vector3.Lerp(o, o * o * (new Vector3(3) - 2 * o), Contrast);
    return Vector3.Lerp(c, o, Strength);
  }

  /// <summary>An n^3 RGB8 LUT: slice = blue, then rows of green, then red. Texel i holds the grade of (i + 0.5) / n, which is where Godot's
  /// linear sampling of the 3D texture puts that input.</summary>
  public byte[] Lut(int n) {
    var data = new byte[n * n * n * 3];
    var k = 0;
    for (var b = 0; b < n; b++)
      for (var g = 0; g < n; g++)
        for (var r = 0; r < n; r++) {
          var o = Apply(new Vector3((r + 0.5f) / n, (g + 0.5f) / n, (b + 0.5f) / n)) * 255;
          data[k++] = (byte)MathF.Round(o.X); data[k++] = (byte)MathF.Round(o.Y); data[k++] = (byte)MathF.Round(o.Z);
        }
    return data;
  }
}
