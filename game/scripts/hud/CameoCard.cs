using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>A destination card: a square frame (the cameo image, or the name as text when there is none) and a rounded name pill under
/// it. Unpicked: a thin white frame, a white pill with navy text. Picked: a thicker orange frame, a little larger, an orange pill with
/// white text. The junction prompt and the roam start picker share it.</summary>
public static class CameoCard {
  public static readonly Color Navy = new("1a3354");
  static readonly Dictionary<string, Texture2D?> Cache = new();

  /// <summary>The destination's cameo, loaded once; null (a text card) when it has none or its file is missing.</summary>
  public static Texture2D? Texture(Destination? d) {
    if (d?.Cameo is not { } path) return null;
    if (!Cache.TryGetValue(path, out var t)) Cache[path] = t = ResourceLoader.Exists(path) ? GD.Load<Texture2D>(path) : null;
    return t;
  }

  /// <summary>The frame: white 3 px, or orange 6 px when picked; <paramref name="route"/> (a route ride's way) is orange 3 px.</summary>
  public static StyleBoxFlat Frame(bool picked, bool route = false) {
    var s = new StyleBoxFlat { BgColor = Navy, CornerRadiusTopLeft = 10, CornerRadiusTopRight = 10, CornerRadiusBottomLeft = 10, CornerRadiusBottomRight = 10 };
    s.SetBorderWidthAll(picked ? 6 : 3); s.BorderColor = picked || route ? Ui.Orange : Colors.White;
    s.SetContentMarginAll(picked ? 6 : 3);
    return s;
  }

  public static StyleBoxFlat Pill(bool picked) {
    var s = new StyleBoxFlat { BgColor = picked ? Ui.Orange : Colors.White, CornerRadiusTopLeft = 14, CornerRadiusTopRight = 14, CornerRadiusBottomLeft = 14, CornerRadiusBottomRight = 14,
      ContentMarginLeft = 12, ContentMarginRight = 12, ContentMarginTop = 2, ContentMarginBottom = 3 };
    s.ShadowColor = new Color(0, 0, 0, 0.3f); s.ShadowSize = 3;
    return s;
  }

  /// <summary>Styles a button (every state) with <paramref name="box"/>.</summary>
  public static void Style(Button b, StyleBox box) { foreach (var n in (string[])["normal", "hover", "pressed", "disabled", "focus"]) b.AddThemeStyleboxOverride(n, box); }

  /// <summary>The card's square: a button holding the image and, when there is none, the name as text.</summary>
  public sealed class Square {
    public readonly Button Button; readonly TextureRect _image; readonly Label _text; int _style = -1;
    public Square(Action onPress) {
      Button = Ui.Button("", onPress, minW: 0, minH: 0); Button.ClipContents = false;
      _image = new TextureRect { ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered, MouseFilter = Control.MouseFilterEnum.Ignore };
      _text = Hud.H(Hud.Lbl("", al: HorizontalAlignment.Center), 15); _text.AutowrapMode = TextServer.AutowrapMode.WordSmart;
      _text.VerticalAlignment = VerticalAlignment.Center; _text.MouseFilter = Control.MouseFilterEnum.Ignore;
      foreach (var c in new Control[] { _image, _text }) { c.SetAnchorsPreset(Control.LayoutPreset.FullRect); Button.AddChild(c); }
    }
    /// <summary>Shows <paramref name="d"/>'s cameo, or <paramref name="text"/> when it has none; the side is <paramref name="px"/>, larger picked.</summary>
    public void Show(Destination? d, string text, bool picked, bool route, float px) {
      var t = Texture(d); _image.Texture = t; _image.Visible = t is not null; _text.Text = t is null ? text : ""; _text.Visible = t is null;
      if ((picked ? 2 : 0) + (route ? 1 : 0) is var k && k != _style) { Style(Button, Frame(picked, route)); _style = k; }
      var side = picked ? px * 1.15f : px; Button.CustomMinimumSize = new Vector2(side, side);
      var inset = picked ? 6 : 3;
      foreach (var c in new Control[] { _image, _text }) { c.OffsetLeft = c.OffsetTop = inset; c.OffsetRight = c.OffsetBottom = -inset; }
    }
  }
}
