using Godot;
using OpenBike.Core.Camera;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike;

// The ride camera (ChaseCamera: chase or first person, the setting and the C key) and the rider's drawn heading, eased round corners
// (Core: YawSpring, LookAhead). And the camera's dev evidence: --cam-strip <dir> --strip-from <m> --strip-to <m> [--strip-every <s>]
// rides (at --time-scale) to ride distance `from`, then at real time saves a frame every `every` seconds (default 0.25) as <dir>/NNN.png
// until `to`, and prints the camera's and the rider's yaw rates over the window (max and 99th percentile, deg/s) and the camera's
// largest yaw acceleration (deg/s^2), then finishes the ride.
public partial class RideScene {
  bool _stripInit; string? _stripDir; double _stripFrom, _stripTo, _stripEvery, _stripT; int _stripN;
  float _camYawWas, _riderYawWas; double _camRateWas; bool _stripSeen;
  readonly List<double> _camRates = [], _riderRates = [], _camAccels = [];
  readonly YawSpring _riderYaw = YawSpring.Rider();

  // Where the rider is drawn: on the road as the snapshot has them, but heading along the chord just ahead, eased, so the avatar (and its
  // lane, offset across that heading) rounds a polyline corner rather than snapping round it.
  TrackSample RiderPose(RideSnapshot snap, double dt) {
    var p = snap.Position; var a = _session!.Cursor.Ahead(YawSpring.RiderAheadM);
    return p with { HeadingRad = _riderYaw.Step(LookAhead.Bearing(p.E, p.N, a.E, a.N, p.HeadingRad), dt) };
  }

  bool _groupAhead; bool _fakeLine; // dev --bots-line <n>: n made-up riders in single file straight ahead (FakeLine)

  // After the rider is placed: the camera aims along the rider's way ahead (the cursor's: a pick at the next junction counts), and the
  // chase view rises over a group in the rider's line ahead (on the route, where the bots ride).
  void CameraFrame(RideSnapshot snap, double dt) {
    var p = snap.Position; var c = _session!.Cursor; var v = snap.SpeedKmh / 3.6;
    var a = c.Ahead(LookAhead.AheadM(v, YawSpring.ChaseSmoothS)); var e = c.Ahead(LookAhead.AheadM(v, YawSpring.FirstPersonSmoothS));
    _groupAhead = c.OnRoute && GroupAhead.InLine(_groupAhead, snap.RouteProgressM, _humanLeftM, _fakeBots > 0 ? _fake : snap.Bots);
    _cam.View = CameraViews.Parse(App.I.Settings.CameraView);
    _cam.Follow(dt, new ChaseCamera.Aim(LookAhead.Bearing(p.E, p.N, a.E, a.N, p.HeadingRad), LookAhead.Bearing(p.E, p.N, e.E, e.N, p.HeadingRad),
      _groupAhead, v, snap.CadenceRpm, snap.PowerW, snap.GradePct));
  }

  // The ride's C key: the other camera view, saved (the Audio & world card's Camera row shows it).
  void ToggleCamera() => App.I.SetCameraView(CameraViews.Toggle(CameraViews.Parse(App.I.Settings.CameraView)));

  /// <summary>Dev (--bots-line n): n riders in single file in the rider's line, the first 2.5 m ahead, a wheel's gap (2.2 m) apart, at
  /// the rider's speed.</summary>
  static void FakeLine(List<BotView> into, int n, double riderM, double leftM, double mps) {
    into.Clear();
    for (var i = 0; i < n; i++) into.Add(new BotView(i, $"Line {i + 1}", i, riderM + 2.5 + 2.2 * i, leftM, mps, 88, 2.8, "ride"));
  }

  double[]? _shotsAt; string? _shotsDir; int _shotsNext; double _shotsScale, _shotsWait = -1; ulong _shotsT0; string[] _shotsCam = [];

  /// <summary>Dev --shots-at-m: true when the last shot is saved and the ride finished (the ride frame must stop). With --shots-cam
  /// "e,n,h,bearing,pitch;..." (BNG metres, degrees; one per shot, an empty one for the rider's view) the camera stands there instead
  /// for that shot, the HUD hidden (the world streams round the rider, so keep it within a few hundred metres of the shot's ride distance).</summary>
  bool Shots(RideSnapshot snap) {
    if (_shotsAt is null) {
      var a = OS.GetCmdlineUserArgs();
      if (Arg(a, "--shots-at-m") is not { } at || Arg(a, "--shots-dir") is not { } dir) { _shotsAt = []; return false; }
      _shotsAt = [.. at.Split(',').Select(m => double.Parse(m, System.Globalization.CultureInfo.InvariantCulture))]; _shotsDir = dir;
      _shotsCam = Arg(a, "--shots-cam")?.Split(';') ?? [];
      System.IO.Directory.CreateDirectory(dir);
    }
    if (_shotsNext >= _shotsAt.Length || snap.DistanceM < _shotsAt[_shotsNext]) return false;
    if (_shotsWait < 0) { _shotsScale = Engine.TimeScale; Engine.TimeScale = 1; _shotsT0 = Time.GetTicksMsec(); _shotsWait = 3000; return false; }
    if (_shotsNext < _shotsCam.Length && _shotsCam[_shotsNext].Split(',') is { Length: 5 } spec) {
      var v = spec.Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
      var at = WorldFrame.ToLocal(v[0], v[1], v[2], _world.Origin.E, _world.Origin.N);
      _cam.GlobalTransform = new Transform3D(Basis.FromEuler(new Vector3((float)Mathf.DegToRad(v[4]), (float)-Mathf.DegToRad(v[3]), 0)),
        new Vector3(at.X, at.Y, at.Z));
      foreach (var c in GetChildren()) if (c is CanvasLayer cl) cl.Visible = false; // the world alone (a placed camera's shot)
    }
    if (Time.GetTicksMsec() - _shotsT0 < _shotsWait) return false;
    GetViewport().GetTexture().GetImage().SavePng(System.IO.Path.Combine(_shotsDir!, $"{_shotsAt[_shotsNext]:0}.png"));
    GD.Print($"[shots] {_shotsAt[_shotsNext]:0} m at {snap.Position.E:0} {snap.Position.N:0}");
    _shotsNext++; _shotsWait = -1; Engine.TimeScale = _shotsScale;
    if (_shotsNext < _shotsAt.Length) return false;
    DevFinish();
    return true;
  }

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
      if (_camRates.Count > 0) _camAccels.Add(Math.Abs(rate - _camRateWas) / dt); // from the second rate on
      _camRates.Add(Math.Abs(rate)); _camRateWas = rate;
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
