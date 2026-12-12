using Godot;
using OpenBike.Core.Devices;

namespace OpenBike;

/// <summary>OpenBike's one visual system, for the menus and the HUD's buttons: Nunito (bold for text, its heaviest weight for titles,
/// numerals and the call-to-action pills), rounded pill buttons (orange for the screen's action, navy-blue for the rest), rounded
/// translucent navy cards, all over a blurred still of OpenBike's own London.</summary>
public static partial class Ui {
  /// <summary>OpenBike 1.0 palette: the app icon's orange is the action colour (OrangeDeep its pressed/lower shade), Blue the secondary
  /// (selected tabs, info chips), Panel the translucent navy behind HUD and menu content. One source for the HUD and the menus.</summary>
  public static readonly Color Orange = new("f96d0d"), OrangeDeep = new("e94a00"), Blue = new("2b8fe8"), Panel = new(0.047f, 0.086f, 0.149f, 0.82f),
    Navy = new("0b1626"), Ok = new("3ddc84"), Warn = new("ffc23d"), Bad = new("ff4d5e"), Idle = new("8a93a3");
  /// <summary>The secondary button: navy-blue, lighter on hover, darker pressed.</summary>
  public static readonly Color Second = new("24456e"), SecondHover = new("2f5a90"), SecondDown = new("1a3354");
  public const int MinTap = 48; // >= 44 px touch target
  /// <summary>Corner radius of every button: a pill at the usual heights (Godot clamps it to half the height).</summary>
  public const int PillR = 28;

  static Theme? _theme;
  public static Theme Theme => _theme ??= Build();

  static FontVariation? _heavy;
  /// <summary>Nunito at its heaviest weight (the variable font's wght axis at 900): titles, big numbers and the pills.</summary>
  public static FontVariation Heavy => _heavy ??= new FontVariation { BaseFont = GD.Load<FontFile>("res://assets/fonts/Nunito.ttf"), VariationOpentype = new() { { 2003265652, 900.0 } } }; // 'wght'

  static StyleBoxFlat Box(Color c, int radius = PillR) {
    var b = new StyleBoxFlat { BgColor = c, ContentMarginLeft = 22, ContentMarginRight = 22, ContentMarginTop = 8, ContentMarginBottom = 8, AntiAliasing = true };
    b.SetCornerRadiusAll(radius);
    return b;
  }

  static Theme Build() {
    var t = (Theme)GD.Load<Theme>("res://style/hud_theme.tres").Duplicate();
    void Btn(string type, Color n, Color h, Color p) {
      t.SetStylebox("normal", type, Box(n)); t.SetStylebox("hover", type, Box(h)); t.SetStylebox("pressed", type, Box(p));
      t.SetStylebox("disabled", type, Box(new Color(0.35f, 0.4f, 0.48f, 0.6f))); t.SetStylebox("focus", type, new StyleBoxEmpty());
      foreach (var c in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_focus_color" }) t.SetColor(c, type, Colors.White);
      t.SetColor("font_disabled_color", type, new Color(1, 1, 1, 0.55f));
    }
    Btn("Button", Second, SecondHover, SecondDown);
    t.AddType("Primary"); t.SetTypeVariation("Primary", "Button");
    Btn("Primary", Orange, Orange.Lightened(0.12f), OrangeDeep);
    t.SetFont("font", "Primary", Heavy);
    Btn("OptionButton", Second, SecondHover, SecondDown);
    t.SetStylebox("panel", "PopupMenu", Box(new Color("0f2038"), 12)); t.SetStylebox("hover", "PopupMenu", Box(SecondHover, 10));
    t.SetColor("font_color", "PopupMenu", Colors.White); t.SetColor("font_hover_color", "PopupMenu", Colors.White);
    t.SetConstant("v_separation", "PopupMenu", 24); // dropdown items >= 44 px for touch
    var card = Box(Panel, 16); card.ContentMarginLeft = card.ContentMarginRight = 20; card.ContentMarginTop = card.ContentMarginBottom = 14;
    t.SetStylebox("panel", "Card", card);
    t.AddType("Card"); t.SetTypeVariation("Card", "PanelContainer");
    // headings and numerals in the heavy face: Title (screen and dialog titles, uppercase), Big and Mid (numbers), Heavy (any size)
    foreach (var (type, size) in new[] { ("Title", 34), ("Heavy", 22), ("Big", 56), ("Mid", 34) }) {
      t.AddType(type); t.SetTypeVariation(type, "Label"); t.SetFont("font", type, Heavy); t.SetFontSize("font_size", type, size);
    }
    t.SetColor("font_shadow_color", "Title", new Color(0, 0, 0, 0.35f)); t.SetConstant("shadow_offset_y", "Title", 2); // legible on the backdrop
    return t;
  }

  static Texture2D? _backdrop;
  /// <summary>Full-rect menu backdrop: a blurred, darkened still of OpenBike's own London (the Outer Circle by the Nash terraces), as the
  /// genre blurs its world behind its menus. Covers any window shape; takes the pointer so nothing behind the page reacts.</summary>
  public static Control Background() {
    _backdrop ??= GD.Load<Texture2D>("res://assets/brand/menu-backdrop.jpg");
    var r = new TextureRect { Texture = _backdrop, ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize, StretchMode = TextureRect.StretchModeEnum.KeepAspectCovered,
      MouseFilter = Control.MouseFilterEnum.Stop };
    r.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    r.AddChild(new MenuFlyover.View()); // the live drone flight over the still, when there is one (h-drone)
    return r;
  }

  /// <param name="sfx">The press sound; by default from the label: Close and × the card closing (ui_close), Back to menu and OK ui_back, ERG
  /// ui_toggle, else ui_click. "" = none: a button that opens a card, whose own ui_open is its sound (a click on top would bury it).</param>
  public static Button Button(string text, Action onPress, bool primary = false, int minW = 0, int minH = MinTap, string? sfx = null) {
    var b = new Button { Text = text, CustomMinimumSize = new Vector2(minW, minH), FocusMode = Control.FocusModeEnum.None };
    if (primary) b.ThemeTypeVariation = "Primary";
    sfx ??= text is "Close" or "×" ? "ui_close" : text is "Back to menu" or "OK" ? "ui_back" : text is "ERG" ? "ui_toggle" : "ui_click";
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

  /// <summary>A screen or dialog title: the heavy face, shown in capitals (Text keeps the words as written).</summary>
  public static Label Title(string text, int size = 34) {
    var l = Label(text, "Title"); l.Uppercase = true;
    if (size != 34) l.AddThemeFontSizeOverride("font_size", size);
    return l;
  }

  public static PanelContainer Card(Control child) { var p = new PanelContainer { ThemeTypeVariation = "Card" }; p.AddChild(child); return p; }

  static readonly Color[] Zones = [new("8C96A0"), new("3A86FF"), new("2EC27E"), new("F6C343"), new("FF8A3D"), new("E5484D")];
  /// <summary>OpenBike's power-zone colours, Z1..Z6 (grey, blue, green, yellow, orange, red).</summary>
  public static Color ZoneColor(int zone) => Zones[Math.Clamp(zone, 1, 6) - 1];

  static StyleBoxFlat? _marked;
  /// <summary>Marks a button as the current choice (orange outline), or clears the mark.</summary>
  public static void Mark(Button b, bool on) {
    if (_marked is null) { _marked = Box(SecondHover); _marked.SetBorderWidthAll(3); _marked.BorderColor = Orange; }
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
