using System.Globalization;
using Godot;
using OpenBike.Core.Rides;

namespace OpenBike;

/// <summary>Shown after a ride: distance, time, average power and HR, the FIT path, Open folder, Back to menu.</summary>
public partial class RideSummary : CanvasLayer {
  public event Action? BackToMenu;
  FinishedRide? _ride; RideScene.RideStats? _stats;

  public void Setup(FinishedRide ride, RideScene.RideStats? stats) { _ride = ride; _stats = stats; }

  public override void _Ready() {
    Layer = 20;
    var root = new Control { Theme = Ui.Theme };
    root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    root.AddChild(Ui.Background());
    var col = new VBoxContainer { CustomMinimumSize = new Vector2(640, 0) };
    col.AddThemeConstantOverride("separation", 14);
    var saved = _ride is { Samples: > 0 };
    col.AddChild(Ui.Label(saved ? "Ride saved" : "Ride ended", "Mid"));
    if (_stats is { } s) {
      var grid = new GridContainer { Columns = 4 };
      grid.AddThemeConstantOverride("h_separation", 36);
      void Stat(string cap, string val) { var v = new VBoxContainer(); v.AddChild(Ui.Label(cap, "Cap")); v.AddChild(Ui.Label(val, "Big")); grid.AddChild(v); }
      var t = s.Elapsed;
      Stat("DISTANCE km", (s.DistanceM / 1000).ToString("0.00", CultureInfo.InvariantCulture));
      Stat("TIME", $"{(int)t.TotalHours}:{t.Minutes:00}:{t.Seconds:00}");
      Stat("AVG POWER W", s.AvgPowerW.ToString("0", CultureInfo.InvariantCulture));
      Stat("AVG HR bpm", s.AvgHr is { } h ? h.ToString("0", CultureInfo.InvariantCulture) : "--");
      col.AddChild(grid);
    }
    col.AddChild(Ui.Label(saved ? _ride!.FitPath : "Too short to save (no samples recorded).", "Unit", wrap: true));
    var row = new HBoxContainer(); row.AddThemeConstantOverride("separation", 12);
    if (saved) row.AddChild(Ui.Button("Open folder", () => OS.ShellOpen(System.IO.Path.GetDirectoryName(_ride!.FitPath)!), minW: 180));
    row.AddChild(Ui.Button("Back to menu", () => BackToMenu?.Invoke(), primary: true, minW: 220));
    col.AddChild(row);
    var center = new CenterContainer(); center.SetAnchorsPreset(Control.LayoutPreset.FullRect);
    center.AddChild(Ui.Card(col)); root.AddChild(center); AddChild(root);
  }
}
