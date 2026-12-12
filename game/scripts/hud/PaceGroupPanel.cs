using Godot;
using OpenBike.Core.Riders;

namespace OpenBike;

/// <summary>Top left, under the ghost gap (or a workout's interval list): the pace group's level and pacer, a range bar that fills as the
/// rider closes on the group (empty out of range), what to do ("With the group", "Catch up to …", "Let … catch up") and the time ridden
/// with it. Text is only rebuilt when what it shows changes.</summary>
public partial class PaceGroupPanel : PanelContainer {
  static readonly Color[] Bands = [new("f6c343"), new("3a86ff"), new("2ec27e"), new("e5484d")]; // 1.5-2, 2.5-3, 3.5-4, 4.5-5 W/kg
  /// <summary>A level's colour (four bands, two levels each): the panel, the range bar and the group's rows in the rider list.</summary>
  public static Color Band(double levelWkg) => Bands[Math.Clamp((int)Math.Ceiling(levelWkg - 1) - 1, 0, Bands.Length - 1)];

  readonly Label _cap = Hud.H(Hud.Lbl("", ""), 13), _pacer = Hud.H(Hud.Lbl("", ""), 15), _state = Hud.H(Hud.Lbl("", ""), 15), _time = Hud.H(Hud.Lbl("", "", al: HorizontalAlignment.Right), 15);
  readonly RangeBar _bar = new() { CustomMinimumSize = new Vector2(0, 8) };
  (string, double, GroupRange, bool, int, int) _shown = ("", -1, (GroupRange)(-1), false, -1, -1); // nothing shown yet

  sealed partial class RangeBar : Control {
    public float Fill; public Color Color;
    public override void _Draw() {
      DrawRect(new Rect2(Vector2.Zero, Size), new Color(1, 1, 1, 0.18f));
      if (Fill > 0) DrawRect(new Rect2(Vector2.Zero, new Vector2(Size.X * Fill, Size.Y)), Color);
    }
  }

  public PaceGroupPanel() {
    ThemeTypeVariation = "HudPanel"; CustomMinimumSize = new Vector2(236, 0); MouseFilter = MouseFilterEnum.Ignore; AddThemeStyleboxOverride("panel", Hud.Card());
    var foot = Hud.Row(8); _state.SizeFlagsHorizontal = SizeFlags.ExpandFill; foot.AddChild(_state); foot.AddChild(_time);
    var v = new VBoxContainer(); v.AddThemeConstantOverride("separation", 4);
    foreach (var c in new Control[] { _cap, _pacer, _bar, foot }) v.AddChild(c);
    AddChild(v);
  }

  public void Set(PaceGroupState g) {
    var key = (g.Name, g.LevelWkg, g.Range, g.Waiting, (int)Math.Round(g.RangeFraction * 100), (int)g.TimeWithGroupS);
    if (key == _shown) return;
    if (key.Item1 != _shown.Item1 || key.Item2 != _shown.Item2) {
      var c = Band(g.LevelWkg);
      _cap.Text = $"PACE GROUP · {g.LevelWkg.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture)} W/KG"; _cap.AddThemeColorOverride("font_color", c);
      _pacer.Text = $"Paced by {g.Name}"; _bar.Color = c;
    }
    if (key.Item3 != _shown.Item3 || key.Item4 != _shown.Item4) {
      var with = g.Range == GroupRange.WithTheGroup; var first = g.Name.Split(' ')[0];
      _state.Text = g.Range switch { GroupRange.WithTheGroup => "With the group", GroupRange.CatchUp => $"Catch up to {first}", _ => $"Let {first} catch up" }
        + (g.Waiting ? " · waiting" : "");
      _state.AddThemeColorOverride("font_color", with ? Ui.Ok : Ui.Warn);
    }
    if (key.Item6 != _shown.Item6) _time.Text = IntervalList.Clock(g.TimeWithGroupS);
    _bar.Fill = (float)g.RangeFraction; _bar.QueueRedraw();
    _shown = key;
  }
}
