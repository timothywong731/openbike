using Godot;

namespace OpenBike;

/// <summary>In-ride overlay opened with Esc: Resume / Audio & world / End ride. The ride keeps recording underneath (a trainer cannot be paused).</summary>
public partial class PauseMenu : CanvasLayer {
  public event Action? Resume, EndRide, AudioWorld;

  public override void _Ready() {
    Layer = 20;
    var root = new Control { Theme = Ui.Theme, MouseFilter = Control.MouseFilterEnum.Stop };
    root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    root.AddChild(new ColorRect { Color = new Color(0.02f, 0.05f, 0.1f, 0.55f), AnchorRight = 1, AnchorBottom = 1, MouseFilter = Control.MouseFilterEnum.Ignore });
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(380, 0) };
    col.AddThemeConstantOverride("separation", 14);
    col.AddChild(Ui.Label("Ride menu", "Mid"));
    col.AddChild(Ui.Label("Your ride keeps recording while this is open.", "Unit", wrap: true));
    col.AddChild(Ui.Button("Resume", () => Resume?.Invoke(), primary: true, minH: 56));
    col.AddChild(Ui.Button("Audio & world", () => AudioWorld?.Invoke(), minH: 56, sfx: "")); // the card plays ui_open
    col.AddChild(Ui.Button("End ride", () => EndRide?.Invoke(), minH: 56));
    var card = Ui.Card(col);
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    center.AddChild(card); root.AddChild(center); AddChild(root);
  }

  readonly ulong _openedFrame = Engine.GetProcessFrames();

  public override void _EnterTree() { AudioDirector.I?.SetRidePaused(true); Ui.Sfx("ui_open"); } // ambience ducks, bike loops pause
  public override void _ExitTree() => AudioDirector.I?.SetRidePaused(false);

  public override void _UnhandledInput(InputEvent e) {
    // ignore the very Escape press that opened this menu (it can be dispatched to the new node in the same frame)
    if (Engine.GetProcessFrames() == _openedFrame) return;
    if (e is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) { GetViewport().SetInputAsHandled(); Ui.Sfx("ui_close"); Resume?.Invoke(); }
  }
}
