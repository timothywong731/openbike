using Godot;

namespace OpenBike;

/// <summary>In-ride overlay opened with Esc, a dialog with a dark title bar: a big Resume pill, Audio & world, End ride. The ride keeps recording underneath (a trainer cannot be paused).</summary>
public partial class PauseMenu : CanvasLayer {
  public event Action? Resume, EndRide, AudioWorld;

  public override void _Ready() {
    Layer = 20;
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(420, 0) };
    col.AddThemeConstantOverride("separation", 14);
    var note = Ui.Label("Your ride keeps recording while this is open.", "Unit", wrap: true); note.HorizontalAlignment = HorizontalAlignment.Center; col.AddChild(note);
    var resume = Ui.Hero("Resume", () => Resume?.Invoke(), minW: 0, minH: 64); col.AddChild(resume);
    col.AddChild(Ui.Button("Audio & world", () => AudioWorld?.Invoke(), minH: 56, sfx: "")); // the card plays ui_open
    col.AddChild(Ui.Button("End ride", () => EndRide?.Invoke(), minH: 56));
    AddChild(Ui.Dimmed(Ui.Modal(Ui.Title("Ride menu"), col), 0.55f));
  }

  readonly ulong _openedFrame = Engine.GetProcessFrames();

  public override void _EnterTree() { AudioDirector.I?.SetRidePaused(true); Ui.Sfx("ui_open"); } // ambience ducks, bike loops pause
  public override void _ExitTree() => AudioDirector.I?.SetRidePaused(false);

  public override void _UnhandledInput(InputEvent e) {
    // ignore the very Escape press that opened this menu (it can be dispatched to the new node in the same frame)
    if (Engine.GetProcessFrames() == _openedFrame) return;
    if (e is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) { GetViewport().SetInputAsHandled(); Ui.Sfx("ui_close"); Resume?.Invoke(); }
    else if (e is InputEventKey) GetViewport().SetInputAsHandled(); // modal: no ride key (U-turn, F12, G, R, C, workout) acts behind it
  }
}
