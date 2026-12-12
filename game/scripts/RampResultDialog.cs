using Godot;
using OpenBike.Core.Workouts;

namespace OpenBike;

/// <summary>Over the ride when a ramp test ends: best minute and new FTP with [Save new FTP] / [Keep old], or "Not enough data" with [OK].
/// Unlike the reference app (which silently applies only higher results) the rider confirms, and a lower FTP can be saved too.
/// Every button just closes it; the ride carries on in free ride underneath.</summary>
public partial class RampResultDialog : CanvasLayer {
  /// <summary>SettingsStore.Validate's FTP range: a value outside it would reset settings.json on the next launch.</summary>
  public const int MinFtpW = 50, MaxFtpW = 600;
  /// <summary>[Save new FTP] with the FTP to store.</summary>
  public event Action<int>? Save;
  readonly RampResult _r; readonly int _oldW;

  public RampResultDialog(RampResult r, int oldFtpW) { _r = r; _oldW = oldFtpW; }

  public override void _Ready() {
    Layer = 25; // above the ride menu and the summary, so ending the ride doesn't hide the result
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(600, 0) };
    col.AddThemeConstantOverride("separation", 18);
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
    if (_r.FtpW < MinFtpW) { // FtpW 0: ended before any step sample; under 50 W can't be stored either
      col.AddChild(Ui.Label("Not enough data to estimate FTP", "Num"));
      row.AddChild(Ui.Hero("OK", QueueFree, minW: 220, minH: 60));
    } else {
      var body = new RichTextLabel { BbcodeEnabled = true, FitContent = true, AutowrapMode = TextServer.AutowrapMode.Off, ScrollActive = false, MouseFilter = Control.MouseFilterEnum.Ignore };
      body.AddThemeFontSizeOverride("normal_font_size", 24); body.AddThemeFontSizeOverride("bold_font_size", 32);
      body.AddThemeFontOverride("bold_font", Ui.Heavy);
      var ftp = Math.Min(_r.FtpW, MaxFtpW); // shown and saved: the rider confirms the number that is stored
      body.Text = $"Best minute [b]{_r.BestMinuteW} W[/b] · New FTP [b][color=#{Ui.Orange.ToHtml(false)}]{ftp} W[/color][/b] (was {_oldW} W)";
      col.AddChild(body);
      if (ftp < _r.FtpW) col.AddChild(Ui.Label($"Capped at {MaxFtpW} W, the highest FTP OpenBike stores (estimate {_r.FtpW} W)", "Unit", Ui.Warn));
      row.AddChild(Ui.Hero("Save new FTP", () => { Save?.Invoke(ftp); QueueFree(); }, minW: 260, minH: 60));
      row.AddChild(Ui.Button($"Keep {_oldW} W", QueueFree, minW: 200, minH: 56));
    }
    row.Alignment = BoxContainer.AlignmentMode.Center; col.AddChild(row);
    AddChild(Ui.Dimmed(Ui.Modal(Ui.Title("Ramp test complete"), col), 0.55f)); // the sheet is opaque: no HUD text showing through
  }

  /// <summary>Modal: no ride key (U-turn, F12, G, R, C, workout) acts behind it. Added to Main after the ride, so it sees them first.</summary>
  public override void _UnhandledInput(InputEvent e) { if (e is InputEventKey) GetViewport().SetInputAsHandled(); }
}
