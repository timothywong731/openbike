using Godot;
using OpenBike.Core.Devices;

namespace OpenBike;

/// <summary>Shared look for the menu screens: HUD theme (Nunito, navy panels) plus buttons, on a bright sky background.</summary>
public static partial class Ui {
  /// <summary>OpenBike 1.0 palette: the app icon's orange is the action colour (OrangeDeep its pressed/lower shade), Blue the secondary
  /// (selected tabs, info chips), Panel the translucent navy behind HUD and menu content. One source for the HUD and the menus.</summary>
  public static readonly Color Orange = new("f96d0d"), OrangeDeep = new("e94a00"), Blue = new("2b8fe8"), Panel = new(0.047f, 0.086f, 0.149f, 0.82f),
    Navy = new("0b1626"), Ok = new("3ddc84"), Warn = new("ffc23d"), Bad = new("ff4d5e"), Idle = new("8a93a3");
  public const int MinTap = 48; // >= 44 px touch target

  static Theme? _theme;
  public static Theme Theme => _theme ??= Build();

  static StyleBoxFlat Box(Color c) => new() {
    BgColor = c, CornerRadiusTopLeft = 10, CornerRadiusTopRight = 10, CornerRadiusBottomLeft = 10, CornerRadiusBottomRight = 10,
    ContentMarginLeft = 20, ContentMarginRight = 20, ContentMarginTop = 10, ContentMarginBottom = 10,
  };

  static Theme Build() {
    var t = (Theme)GD.Load<Theme>("res://style/hud_theme.tres").Duplicate();
    void Btn(string type, Color n, Color h, Color p) {
      t.SetStylebox("normal", type, Box(n)); t.SetStylebox("hover", type, Box(h)); t.SetStylebox("pressed", type, Box(p));
      t.SetStylebox("disabled", type, Box(new Color(0.35f, 0.4f, 0.48f, 0.6f))); t.SetStylebox("focus", type, new StyleBoxEmpty());
      foreach (var c in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_focus_color" }) t.SetColor(c, type, Colors.White);
      t.SetColor("font_disabled_color", type, new Color(1, 1, 1, 0.55f));
    }
    Btn("Button", new Color("24456e"), new Color("2f5a90"), new Color("1a3354"));
    t.AddType("Primary"); t.SetTypeVariation("Primary", "Button");
    Btn("Primary", Orange, new Color("ff9d4d"), new Color("e0741a"));
    Btn("OptionButton", new Color("24456e"), new Color("2f5a90"), new Color("1a3354"));
    t.SetStylebox("panel", "PopupMenu", Box(new Color("0f2038"))); t.SetStylebox("hover", "PopupMenu", Box(new Color("2f5a90")));
    t.SetColor("font_color", "PopupMenu", Colors.White); t.SetColor("font_hover_color", "PopupMenu", Colors.White);
    t.SetConstant("v_separation", "PopupMenu", 24); // dropdown items >= 44 px for touch
    t.SetStylebox("panel", "Card", Box(new Color(0.047f, 0.086f, 0.149f, 0.88f)));
    t.AddType("Card"); t.SetTypeVariation("Card", "PanelContainer");
    return t;
  }

  /// <summary>Full-rect sky gradient.</summary>
  public static Control Background() {
    var g = new Gradient { Colors = [new Color("4fb8f0"), new Color("d8f0ff")], Offsets = [0f, 1f] };
    var tex = new GradientTexture2D { Gradient = g, FillFrom = new Vector2(0.5f, 0), FillTo = new Vector2(0.5f, 1), Width = 8, Height = 256 };
    var r = new TextureRect { Texture = tex, ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.Scale, MouseFilter = Control.MouseFilterEnum.Stop };
    r.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    r.AddChild(new MenuFlyover.View()); // the live drone flight over the still, when there is one (h-drone)
    return r;
  }

  /// <param name="sfx">The press sound; by default from the label: Close and × the card closing (ui_close), Back to menu ui_back, ERG
  /// ui_toggle, else ui_click. "" = none: a button that opens a card, whose own ui_open is its sound (a click on top would bury it).</param>
  public static Button Button(string text, Action onPress, bool primary = false, int minW = 0, int minH = MinTap, string? sfx = null) {
    var b = new Button { Text = text, CustomMinimumSize = new Vector2(minW, minH), FocusMode = Control.FocusModeEnum.None };
    if (primary) b.ThemeTypeVariation = "Primary";
    sfx ??= text is "Close" or "×" ? "ui_close" : text is "Back to menu" ? "ui_back" : text is "ERG" ? "ui_toggle" : "ui_click";
    if (sfx != "") b.Pressed += () => Sfx(sfx);
    b.Pressed += onPress;
    return b;
  }

  /// <summary>UI sounds sit under the stings: riders find loud interface dings annoying.</summary>
  public const float UiDb = -6;

  /// <summary>An interface sound at the UI level: ui_open when a card opens, ui_close when one closes without its Close button, banner_pop
  /// for a HUD banner that has no sting of its own.</summary>
  public static void Sfx(string id) => AudioDirector.I?.PlaySting(id, UiDb);

  public static Label Label(string text, string variation = "", Color? color = null, bool wrap = false) {
    var l = new Label { Text = text };
    if (variation != "") l.ThemeTypeVariation = variation;
    if (color is { } c) l.AddThemeColorOverride("font_color", c);
    if (wrap) { l.AutowrapMode = TextServer.AutowrapMode.WordSmart; l.CustomMinimumSize = new Vector2(10, 0); }
    return l;
  }

  public static PanelContainer Card(Control child) { var p = new PanelContainer { ThemeTypeVariation = "Card" }; p.AddChild(child); return p; }

  static readonly Color[] Zones = [new("8C96A0"), new("3A86FF"), new("2EC27E"), new("F6C343"), new("FF8A3D"), new("E5484D")];
  /// <summary>OpenBike's power-zone colours, Z1..Z6 (grey, blue, green, yellow, orange, red).</summary>
  public static Color ZoneColor(int zone) => Zones[Math.Clamp(zone, 1, 6) - 1];

  static StyleBoxFlat? _marked;
  /// <summary>Marks a button as the current choice (orange outline), or clears the mark.</summary>
  public static void Mark(Button b, bool on) {
    if (_marked is null) { _marked = Box(new Color("2f5a90")); _marked.SetBorderWidthAll(3); _marked.BorderColor = Orange; }
    foreach (var s in new[] { "normal", "hover", "pressed" }) if (on) b.AddThemeStyleboxOverride(s, _marked); else b.RemoveThemeStyleboxOverride(s);
  }

  public static Color LinkColor(LinkState s) => s switch { LinkState.Connected => Ok, LinkState.Connecting => Warn, _ => Bad };

  /// <summary>Round status dot drawn as geometry.</summary>
  public partial class StatusDot : Control {
    public Color Color = Idle;
    public StatusDot() { CustomMinimumSize = new Vector2(18, 18); SizeFlagsVertical = SizeFlags.ShrinkCenter; }
    public void Set(Color c) { if (c != Color) { Color = c; QueueRedraw(); } }
    public override void _Draw() => DrawCircle(Size / 2, Size.X / 2, Color);
  }
}
