using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class ColorGradeTests {
  static readonly ColorGrade G = ColorGrade.Concept;

  [Fact] public void StrengthZero_IsIdentity() {
    var off = G with { Strength = 0 };
    foreach (var c in new Vector3[] { new(0.1f, 0.5f, 0.9f), new(0.8f, 0.2f, 0.3f), new(0, 0, 0), new(1, 1, 1) })
      Assert.True(Vector3.Distance(c, off.Apply(c)) < 1e-6f);
  }

  [Fact] public void Shadows_LeanCool_Highlights_LeanWarm_MidGreyStaysGrey() {
    var shadow = G.Apply(new Vector3(0.15f)); var high = G.Apply(new Vector3(0.85f)); var mid = G.Apply(new Vector3(0.5f));
    Assert.True(shadow.Z > shadow.X + 0.01f, $"shadow {shadow}");
    Assert.True(high.X > high.Z + 0.01f, $"highlight {high}");
    Assert.True(MathF.Abs(mid.X - mid.Z) < 0.03f, $"mid {mid}");
  }

  [Fact] public void MutedColours_GainMoreSaturationThanVividOnes() {
    static float Sat(Vector3 c) { var mx = MathF.Max(c.X, MathF.Max(c.Y, c.Z)); return (mx - MathF.Min(c.X, MathF.Min(c.Y, c.Z))) / mx; }
    Vector3 muted = new(0.45f, 0.55f, 0.4f), vivid = new(0.2f, 0.8f, 0.1f);
    Assert.True(Sat(G.Apply(muted)) - Sat(muted) > Sat(G.Apply(vivid)) - Sat(vivid));
  }

  [Fact] public void Output_StaysInRange_AndGreyRampNeverDarkens() {
    var rng = new Random(7);
    for (var i = 0; i < 2000; i++) {
      var o = G.Apply(new Vector3(rng.NextSingle(), rng.NextSingle(), rng.NextSingle()));
      Assert.InRange(o.X, 0, 1); Assert.InRange(o.Y, 0, 1); Assert.InRange(o.Z, 0, 1);
    }
    var last = -1f;
    for (var x = 0f; x <= 1f; x += 1f / 64) {
      var o = G.Apply(new Vector3(x)); var y = Vector3.Dot(o, new Vector3(0.2126f, 0.7152f, 0.0722f));
      Assert.True(y >= last - 1e-5f, $"luminance fell at {x}"); last = y;
    }
  }

  [Fact] public void Lut_IsBlueSlices_SampledAtTexelCentres() {
    const int n = 8;
    var lut = G.Lut(n);
    Assert.Equal(n * n * n * 3, lut.Length);
    int r = 6, g = 1, b = 3; var i = ((b * n + g) * n + r) * 3;
    var want = G.Apply(new Vector3((r + 0.5f) / n, (g + 0.5f) / n, (b + 0.5f) / n)) * 255;
    Assert.Equal((byte)MathF.Round(want.X), lut[i]); Assert.Equal((byte)MathF.Round(want.Y), lut[i + 1]); Assert.Equal((byte)MathF.Round(want.Z), lut[i + 2]);
  }
}
