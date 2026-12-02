using System.Collections.Concurrent;
using Godot;
using OpenBike.Ble.Windows;
using OpenBike.Core.Devices;

namespace OpenBike;

// Temporary sensor readout (replaced in Task 15). Scan = real WinRT; live values = SimulatedBike.
public partial class Main : Control {
  Label _label = null!;
  readonly ConcurrentDictionary<ulong, string> _found = new();
  volatile string _scanState = "scanning...";
  BikeReading? _last; // ponytail: struct write may tear across threads; fine for a readout
  SimulatedBike _bike = new(TimeProvider.System);
  string? _shotPath;
  double _t;
  bool _pressed;

  public override void _Ready() {
    _label = GetNode<Label>("Label");
    var args = OS.GetCmdlineUserArgs();
    var i = Array.IndexOf(args, "--screenshot");
    if (i >= 0 && i + 1 < args.Length) _shotPath = args[i + 1];
    _bike.Reading += r => _last = r;
    _bike.Watts = 150;
    _ = _bike.ConnectAsync(default);
    _ = ScanAsync();
  }

  async Task ScanAsync() {
    try {
      await foreach (var d in new WinBleScanner().ScanAsync(TimeSpan.FromSeconds(10), default))
        _found[d.Address] = $"{d.Name} ({d.Rssi} dBm)";
      _scanState = "scan done";
    } catch (Exception e) { _scanState = "scan failed: " + e.Message; }
  }

  public override void _UnhandledInput(InputEvent e) {
    if (e is InputEventKey { Pressed: true } k) {
      if (k.Keycode == Key.Up) _bike.Watts += 10;
      else if (k.Keycode == Key.Down) _bike.Watts = Math.Max(0, _bike.Watts - 10);
    }
  }

  public override void _Process(double delta) {
    var r = _last;
    var names = string.Join("\n", _found.Values.Order());
    _label.Text = $"SIM  {(r?.PowerW.ToString() ?? "--")} W {(r?.CadenceRpm.ToString("0") ?? "--")} rpm  (Up/Down = +/-10 W)\n\nBLE {_scanState}\n{names}";
    _t += delta;
    // Screenshot mode: inject 3x Up once (proves input path), then capture after the 10 s scan.
    if (_shotPath is not null && !_pressed && _t > 1) {
      _pressed = true;
      for (var n = 0; n < 3; n++) Input.ParseInputEvent(new InputEventKey { Keycode = Key.Up, Pressed = true });
    }
    if (_shotPath is not null && _t > 12) {
      GetViewport().GetTexture().GetImage().SavePng(_shotPath);
      _shotPath = null;
      GetTree().Quit();
    }
  }
}
