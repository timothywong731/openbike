using Godot;
using OpenBike.Core.Session;

namespace OpenBike;

/// <summary>Menu-screen pieces shared by the start screen's tab bar, the ride report and the pairing page.</summary>
public static partial class Ui {
  public static readonly Color Sheet = new(0.06f, 0.11f, 0.19f, 0.97f), TitleBar = new("0b1626"), Cadence = new("38d9c9"), Heart = new("ff4d5e");

  public static StyleBoxFlat Flat(Color c, int radius = 10, int marginX = 0, int marginY = 0) {
    var b = new StyleBoxFlat { BgColor = c, ContentMarginLeft = marginX, ContentMarginRight = marginX, ContentMarginTop = marginY, ContentMarginBottom = marginY };
    b.SetCornerRadiusAll(radius);
    return b;
  }

  /// <summary>The screen's one main action: a big orange button with large text.</summary>
  public static Button Hero(string text, Action onPress, int minW = 420, int minH = 64) {
    var b = Button(text, onPress, primary: true, minW: minW, minH: minH);
    b.AddThemeFontSizeOverride("font_size", 26);
    return b;
  }

  /// <summary>A row of tab buttons driven by <paramref name="state"/>: <paramref name="pill"/> = the start screen's bar (the open tab a white
  /// pill, the rest plain white text), else the ride report's segmented control (a dark track, the open tab orange).</summary>
  public static Control TabButtons(TabState state, bool pill, int minW = 150) {
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", pill ? 6 : 0);
    var buttons = new List<Button>();
    foreach (var t in state.Tabs) {
      var b = Button(t, () => state.Select(t), minW: minW, minH: MinTap, sfx: "ui_toggle"); // a tab: the light tick (two generated tab ticks came back silent)
      b.Name = "Tab" + t.Replace(" ", "");
      buttons.Add(b); row.AddChild(b);
    }
    var on = pill ? Flat(Colors.White, 22, 18, 6) : Flat(Orange, 8, 18, 6);
    var off = pill ? Flat(Colors.Transparent, 22, 18, 6) : Flat(Colors.Transparent, 8, 18, 6);
    var hover = pill ? Flat(new Color(1, 1, 1, 0.15f), 22, 18, 6) : Flat(new Color(1, 1, 1, 0.08f), 8, 18, 6);
    void Paint(string _) {
      for (var i = 0; i < buttons.Count; i++) {
        var sel = i == state.Index; var b = buttons[i];
        b.AddThemeStyleboxOverride("normal", sel ? on : off); b.AddThemeStyleboxOverride("hover", sel ? on : hover); b.AddThemeStyleboxOverride("pressed", on);
        var fc = sel && pill ? Navy : Colors.White;
        foreach (var c in new[] { "font_color", "font_hover_color", "font_pressed_color", "font_focus_color" }) b.AddThemeColorOverride(c, fc);
      }
    }
    Paint(""); state.Changed += Paint;
    row.TreeExiting += () => state.Changed -= Paint;
    if (pill) return row;
    var track = new PanelContainer(); track.AddThemeStyleboxOverride("panel", Flat(new Color(0, 0, 0, 0.45f), 8, 0, 0)); track.AddChild(row);
    return track;
  }
}
