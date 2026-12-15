using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The street kit's lettering: a street-name plate's name (OSM's street names, in capitals, as London's plates) and an advance
/// direction sign's rows (generic words in white, road numbers in yellow: StreetRules.AdsRows), each a Label3D on the sign's face in
/// FiraSans SemiBold, imported as a multichannel signed distance field so it stays crisp from a pass at the kerb to the far end of its
/// range. The lines are laid out off the main thread (where each sits, its cap height and the room it may fill, from
/// tools/assets/street_signs.py's geometry); Add makes the nodes on the main thread and shrinks a line that would overrun its room.
/// The sign models blank their own stand-in strokes and legend by state (StreetRules.States).</summary>
internal static class SignText {
  /// <summary>One line: its text, where it stands (its basis faces the reader), its alignment at that point, its cap height and the
  /// width it may take (m), its colour and the distance it is drawn to.</summary>
  internal sealed record Line(string Text, Transform3D Xf, HorizontalAlignment Align, float CapM, float RoomM, Color Colour, float RangeM);

  const string FontPath = "res://assets/fonts/FiraSans-SemiBold.ttf";
  const int FontSize = 48;              // the MSDF atlas' own size (msdf_size): any cap height draws crisp from it
  const float CapEm = 0.689f;           // Fira Sans' cap height, em
  const float Lift = 0.0015f;           // the letters' step off the face (street_signs.py's LAYER)
  const float PlateRangeM = 45, AdsRangeM = 140;
  static readonly Color Ink = Color.FromHtml("#1f2a44"), White = Color.FromHtml("#ece8de"), Yellow = Color.FromHtml("#f2c230");
  static readonly Basis Reading = new(Vector3.Up, MathF.PI);   // a Label3D reads from +Z; a sign's face looks along the model's -Z
  static FontFile? _font;

  /// <summary>A name plate's lettering: from the plate's left end of its stand-in strokes, in its middle, on its face (street_signs.py
  /// name_plate: the field 0.03 m inside the frame, the strokes from 0.07 m, the district code after them). <paramref name="plate"/>:
  /// the plate's placement, stretched along X to its name (StreetRules.PlateScale); <paramref name="upright"/>: unstretched.</summary>
  internal static IEnumerable<Line> Plate(string model, string txt, Transform3D plate, Basis upright) {
    var (left, mid, face) = model switch {
      "street-name-plate-posts" => (0.38f, 0.72f, 0.028f + 0.02f),
      "street-name-plate-cast" => (0.39f, 2.25f, 0.035f),
      "street-name-plate" => (0.38f, 2.25f, 0.02f),
      _ => (0f, 0f, -1f),
    };
    if (face < 0) yield break;
    var scale = (float)StreetRules.PlateScale(txt);
    var at = plate * new Vector3(left, mid, -(face + 3 * Lift));   // Blender u (the reader's right) is -X; the face is toward -Z
    yield return new(txt.Trim().ToUpperInvariant(), new Transform3D(upright * Reading, at), HorizontalAlignment.Left,
      (float)StreetRules.PlateCapM, (float)StreetRules.PlateRoomM * scale, Ink, PlateRangeM);
  }

  /// <summary>An advance direction sign's rows on the stack type (street_signs.py ads: a 2.4 x 1.24 m panel from 2.45 m, rows 0.34 m
  /// apart from 0.24 m under its top, 0.12 m capitals; the words after the row's arrow, the road number at the right).</summary>
  internal static IEnumerable<Line> Ads(string model, string txt, Transform3D sign) {
    if (model != "ads-sign") yield break;
    const float w = 2.4f, top = 2.45f + 1.24f, cap = 0.12f, face = 0.085f + 3 * Lift;
    const float wordsAt = -w / 2 + 0.14f + 0.3f, routeAt = w / 2 - 0.12f;
    var rows = StreetRules.AdsRows(txt);
    for (var k = 0; k < rows.Count; k++) {
      var (_, words, route) = rows[k];
      var mid = top - 0.24f - k * 0.34f + cap / 2;
      var routeW = route.Length * cap * 0.85f;   // the room the number takes (a capital or a figure is about 0.6 em)
      if (route.Length > 0)
        yield return new(route, new Transform3D(sign.Basis * Reading, sign * new Vector3(-routeAt, mid, -(face + Lift))), HorizontalAlignment.Right,
          cap, routeW, Yellow, AdsRangeM);
      if (words.Length > 0)
        yield return new(words, new Transform3D(sign.Basis * Reading, sign * new Vector3(-wordsAt, mid, -(face + Lift))), HorizontalAlignment.Left,
          cap, routeAt - wordsAt - routeW - 0.1f, White, AdsRangeM);
    }
  }

  /// <summary>Loads the lettering's font now (StreetKit.Warm, off the main thread), not in a chunk's first step.</summary>
  internal static void Warm() => _font ??= GD.Load<FontFile>(FontPath);

  /// <summary>Adds the lines' Label3Ds under <paramref name="parent"/> (main thread): lit like their sign, no shadow, faded out at their range.</summary>
  internal static void Add(Node parent, IReadOnlyList<Line> lines) {
    _font ??= GD.Load<FontFile>(FontPath);
    var fade = RenderingServer.GetCurrentRenderingMethod() == "forward_plus";
    foreach (var l in lines) {
      var px = l.CapM / (FontSize * CapEm);
      var wide = _font.GetStringSize(l.Text, HorizontalAlignment.Left, -1, FontSize).X * px;
      if (wide > l.RoomM && wide > 0) px *= l.RoomM / wide;   // a long name or place is lettered smaller, never off its sign
      parent.AddChild(new Label3D {
        Text = l.Text, Font = _font, FontSize = FontSize, PixelSize = px, Modulate = l.Colour, OutlineSize = 0, DoubleSided = false, Shaded = true,
        HorizontalAlignment = l.Align, VerticalAlignment = VerticalAlignment.Center, Transform = l.Xf,
        TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmapsAnisotropic, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
        VisibilityRangeEnd = l.RangeM, VisibilityRangeEndMargin = 5,
        VisibilityRangeFadeMode = fade ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
      });
    }
  }
}
