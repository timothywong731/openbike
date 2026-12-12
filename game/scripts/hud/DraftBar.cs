using Godot;
using OpenBike.Core.Riders;

namespace OpenBike;

/// <summary>Under the power figure: "DRAFT n%" and a bar that fills with the share of drag saved, full at the group cap (DraftModel.GroupCap).
/// The shown value eases (0.3 s) so it doesn't flicker as the wheel ahead wobbles; at 0 % it is invisible. It takes no room: the HUD
/// draws it in the space between the power figure and the speed row, so the top panel stays the size everything below it expects.</summary>
public partial class DraftBar : HBoxContainer {
  static readonly Color Air = Hud.Air;
  const double EaseS = 0.3;
  readonly Label _pct = Hud.H(Hud.Lbl("", "", Air, minW: 78), 13);
  readonly Bar _bar = new() { CustomMinimumSize = new Vector2(110, 6), SizeFlagsVertical = SizeFlags.ShrinkCenter, SizeFlagsHorizontal = SizeFlags.ExpandFill };
  double _shown; int _lPct = -1;

  sealed partial class Bar : Control {
    public float Fill;
    public override void _Draw() {
      DrawRect(new Rect2(Vector2.Zero, Size), new Color(1, 1, 1, 0.18f));
      if (Fill > 0) DrawRect(new Rect2(Vector2.Zero, new Vector2(Size.X * Fill, Size.Y)), Air);
    }
  }

  public DraftBar() {
    AddThemeConstantOverride("separation", 8); MouseFilter = MouseFilterEnum.Ignore; Modulate = Colors.Transparent;
    AddChild(_pct); AddChild(_bar);
  }

  public void Set(double saving, double dt) {
    _shown += ((double.IsFinite(saving) ? saving : 0) - _shown) * (1 - Math.Exp(-dt / EaseS));
    var pct = (int)Math.Round(_shown * 100);
    if (pct == _lPct) return;
    _lPct = pct; Modulate = pct > 0 ? Colors.White : Colors.Transparent;
    _pct.Text = $"DRAFT {pct}%";
    _bar.Fill = (float)Math.Clamp(_shown / DraftModel.GroupCap, 0, 1); _bar.QueueRedraw();
  }
}
