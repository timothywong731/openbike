using Godot;
using OpenBike.Core.Session;

namespace OpenBike;

// The ride camera's dev evidence: --cam-strip <dir> --strip-from <m> --strip-to <m> [--strip-every <s>] rides (at
// --time-scale) to ride distance `from`, then at real time saves a frame every `every` seconds (default 0.25) as <dir>/NNN.png until
// `to`, and prints the camera's and the rider's yaw rates over the window (max and 99th percentile, deg/s) and the camera's largest
// yaw acceleration (deg/s^2), then finishes the ride.
public partial class RideScene {
  bool _stripInit; string? _stripDir; double _stripFrom, _stripTo, _stripEvery, _stripT; int _stripN;
  float _camYawWas, _riderYawWas; double _camRateWas; bool _stripSeen;
  readonly List<double> _camRates = [], _riderRates = [], _camAccels = [];

  /// <summary>True when the strip is done and the ride finished (the ride frame must stop).</summary>
  bool Strip(RideSnapshot snap, double dt) {
    if (!_stripInit) {
      _stripInit = true; var a = OS.GetCmdlineUserArgs(); var ic = System.Globalization.CultureInfo.InvariantCulture;
      if ((_stripDir = Arg(a, "--cam-strip")) is null) return false;
      _stripFrom = double.Parse(Arg(a, "--strip-from") ?? "0", ic); _stripTo = double.Parse(Arg(a, "--strip-to") ?? "100", ic);
      _stripEvery = double.Parse(Arg(a, "--strip-every") ?? "0.25", ic);
      System.IO.Directory.CreateDirectory(_stripDir);
    }
    if (_stripDir is null || snap.DistanceM < _stripFrom || !(dt > 0)) return false;
    static float Yaw(Node3D n) { var f = -n.GlobalBasis.Z; return Mathf.Atan2(f.X, -f.Z); }
    float cy = Yaw(_cam), ry = Yaw(_rider!);
    if (!_stripSeen) { _stripSeen = true; Engine.TimeScale = 1; _stripT = _stripEvery; }
    else {
      var rate = Mathf.RadToDeg(Mathf.AngleDifference(_camYawWas, cy)) / dt;
      _camRates.Add(Math.Abs(rate)); _camAccels.Add(Math.Abs(rate - _camRateWas) / dt); _camRateWas = rate;
      _riderRates.Add(Math.Abs(Mathf.RadToDeg(Mathf.AngleDifference(_riderYawWas, ry)) / dt));
    }
    (_camYawWas, _riderYawWas) = (cy, ry);
    if ((_stripT += dt) >= _stripEvery) {
      _stripT -= _stripEvery;
      GetViewport().GetTexture().GetImage().SavePng(System.IO.Path.Combine(_stripDir, $"{_stripN++:000}.png"));
    }
    if (snap.DistanceM < _stripTo) return false;
    static string Stats(List<double> l) { var s = l.Order().ToArray(); return s.Length == 0 ? "-" : $"max {s[^1]:0} (p99 {s[(int)(s.Length * 0.99)]:0})"; }
    GD.Print($"[cam-strip] {_stripN} frames, {_camRates.Count} ride frames from {_stripFrom:0} to {_stripTo:0} m: camera yaw rate deg/s {Stats(_camRates)},"
      + $" rider yaw rate deg/s {Stats(_riderRates)}, camera yaw accel deg/s^2 {Stats(_camAccels)}");
    _stripDir = null;
    DevFinish();
    return true;
  }
}
