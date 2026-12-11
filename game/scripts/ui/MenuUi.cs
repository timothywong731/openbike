using Godot;
using OpenBike.Core.Session;

namespace OpenBike;

/// <summary>Menu-screen pieces shared by the start screen's tab bar, the ride report, the dialogs and the pairing page.</summary>
public static partial class Ui {
  public static readonly Color Sheet = new(0.06f, 0.11f, 0.19f, 0.97f), TitleBar = new("0b1626"), Cadence = new("38d9c9"), Heart = new("ff4d5e");

  public static StyleBoxFlat Flat(Color c, int radius = 10, int marginX = 0, int marginY = 0) {
    var b = new StyleBoxFlat { BgColor = c, ContentMarginLeft = marginX, ContentMarginRight = marginX, ContentMarginTop = marginY, ContentMarginBottom = marginY };
    b.SetCornerRadiusAll(radius);
    return b;
  }

  /// <summary>The screen's one main action: a big orange pill, its words in the heavy face.</summary>
  public static Button Hero(string text, Action onPress, int minW = 420, int minH = 64) {
    var b = Button(text, onPress, primary: true, minW: minW, minH: minH);
    b.AddThemeFontSizeOverride("font_size", minH >= 64 ? 30 : 26);
    return b;
  }

  /// <summary>A dialog: a sheet with a dark title bar (the title centred, heavy, in capitals) over <paramref name="body"/>.</summary>
  public static PanelContainer Modal(Label title, Control body, int minW = 0) {
    var bar = new PanelContainer();
    bar.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = TitleBar, CornerRadiusTopLeft = 16, CornerRadiusTopRight = 16, ContentMarginLeft = 20, ContentMarginRight = 20,
      ContentMarginTop = 6, ContentMarginBottom = 8 });
    title.HorizontalAlignment = HorizontalAlignment.Center; bar.AddChild(title);
    var m = new MarginContainer();
    foreach (var (side, px) in new[] { ("left", 24), ("right", 24), ("top", 14), ("bottom", 20) }) m.AddThemeConstantOverride("margin_" + side, px);
    m.AddChild(body);
    var col = new VBoxContainer(); col.AddThemeConstantOverride("separation", 0); col.AddChild(bar); col.AddChild(m);
    var sheet = new PanelContainer { CustomMinimumSize = new Vector2(minW, 0) };
    sheet.AddThemeStyleboxOverride("panel", Flat(Sheet, 16)); sheet.AddChild(col);
    return sheet;
  }

  /// <summary>A full-rect layer that dims what is behind it and centres <paramref name="sheet"/> (a Modal) on it.</summary>
  public static Control Dimmed(Control sheet, float dim = 0.6f) {
    var root = new Control { Theme = Theme, MouseFilter = Control.MouseFilterEnum.Stop }; root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    root.AddChild(new ColorRect { Color = new Color(0.02f, 0.05f, 0.1f, dim), AnchorRight = 1, AnchorBottom = 1, MouseFilter = Control.MouseFilterEnum.Ignore });
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect); center.AddChild(sheet); root.AddChild(center);
    return root;
  }

  /// <summary>A headline number: a drawn icon, the value in the heavy face and a small unit after it (the ride report's row, the route's
  /// distance and climb). The value and unit are plain Labels, so the dev harness reads them as text.</summary>
  public static HBoxContainer Stat(Glyph.Kind icon, string value, string unit, int size = 44, Color? iconColor = null) {
    var h = new HBoxContainer(); h.AddThemeConstantOverride("separation", Math.Max(6, size / 6));
    var g = new Glyph { Icon = icon, Tint = iconColor ?? Colors.White, CustomMinimumSize = new Vector2(size * 0.8f, size * 0.8f), SizeFlagsVertical = Control.SizeFlags.ShrinkCenter };
    h.AddChild(g);
    var v = Label(value, "Heavy"); v.AddThemeFontSizeOverride("font_size", size); h.AddChild(v);
    var u = Label(unit, "Num", new Color(1, 1, 1, 0.75f)); u.SizeFlagsVertical = Control.SizeFlags.ShrinkEnd; u.AddThemeFontSizeOverride("font_size", Math.Max(15, size * 2 / 5));
    var pad = new MarginContainer { SizeFlagsVertical = Control.SizeFlags.ShrinkEnd }; pad.AddThemeConstantOverride("margin_bottom", size / 6); pad.AddChild(u); h.AddChild(pad);
    return h;
  }

  /// <summary>A row of tab buttons driven by <paramref name="state"/>, the names in the heavy face and in capitals: <paramref name="pill"/> =
  /// the start screen's bar (the open tab a white pill with navy words, the rest white words), else the ride report's segmented control
  /// (a dark track, the open tab orange).</summary>
  public static Control TabButtons(TabState state, bool pill, int minW = 150) {
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", pill ? 6 : 0);
    var buttons = new List<Button>();
    foreach (var t in state.Tabs) {
      var b = Button(t.ToUpperInvariant(), () => state.Select(t), minW: minW, minH: MinTap, sfx: "ui_toggle"); // a tab: the light tick (two generated tab ticks came back silent)
      b.Name = "Tab" + t.Replace(" ", ""); b.AddThemeFontOverride("font", Heavy); b.AddThemeFontSizeOverride("font_size", pill ? 20 : 18);
      buttons.Add(b); row.AddChild(b);
    }
    var on = pill ? Flat(Colors.White, 24, 18, 6) : Flat(Orange, 24, 18, 6);
    var off = pill ? Flat(Colors.Transparent, 24, 18, 6) : Flat(Colors.Transparent, 24, 18, 6);
    var hover = pill ? Flat(new Color(1, 1, 1, 0.15f), 24, 18, 6) : Flat(new Color(1, 1, 1, 0.08f), 24, 18, 6);
    void Paint(string _) {
      for (var i = 0; i < buttons.Count; i++) {
        var sel = i == state.Index; var b = buttons[i];
        b.AddThemeStyleboxOverride("normal", sel ? on : off); b.AddThemeStyleboxOverride("hover", sel ? on : hover); b.AddThemeStyleboxOverride("pressed", on);
        var fc = sel && pill ? Navy : sel ? Colors.White : new Color(1, 1, 1, pill ? 1 : 0.7f);
        foreach (var c in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_focus_color" }) b.AddThemeColorOverride(c, fc);
      }
    }
    Paint(""); state.Changed += Paint;
    row.TreeExiting += () => state.Changed -= Paint;
    if (pill) return row;
    var track = new PanelContainer(); track.AddThemeStyleboxOverride("panel", Flat(new Color(0, 0, 0, 0.55f), 24, 0, 0)); track.AddChild(row);
    return track;
  }
}
