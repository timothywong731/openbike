using Godot;
using OpenBike.Core.World;
using OpenBike.World;

namespace OpenBike;

// World + free-fly debug camera (WASD/QE, right-mouse look, Shift = fast). Task 13+ replaces the camera.
// Screenshots: -- --screenshot <png> --shot overview|york-gate|east-side
public partial class RideScene : Node3D {
  Camera3D _cam = null!;
  WorldEnvironment _env = null!;
  string? _shotPath, _shot;
  int _frames;
  float _yaw, _pitch;

  static string? Arg(string[] a, string k) { var i = Array.IndexOf(a, k); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }

  public override void _Ready() {
    var args = OS.GetCmdlineUserArgs();
    _shotPath = Arg(args, "--screenshot");
    _shot = Arg(args, "--shot") ?? "overview";

    _env = new WorldEnvironment { Environment = GD.Load<Godot.Environment>("res://style/GameStyle.tres") };
    AddChild(_env);
    AddChild(new DirectionalLight3D {
      LightColor = new Color("fff4e0"), LightEnergy = 1.2f, ShadowEnabled = true,
      DirectionalShadowMaxDistance = 250f, RotationDegrees = new Vector3(-50, 215, 0),
    });
    _cam = new Camera3D { Near = 0.2f, Far = 6000f, Fov = 70f };
    AddChild(_cam);

    var (world, _) = WorldLoader.Load(this, "regents_park");
    var track = RouteTrack.Build(world, world.Routes[0].Id);
    Vector3 L(double e, double n, double h) { var v = WorldFrame.ToLocal(e, n, h, world.Origin.E, world.Origin.N); return new Vector3(v.X, v.Y, v.Z); }

    switch (_shot) {
      case "york-gate": {
        var s = track.Sample(0);
        Look(L(s.E, s.N, s.H + 1.6), L(s.E + Math.Sin(s.HeadingRad) * 50, s.N + Math.Cos(s.HeadingRad) * 50, s.H + 6));
        break;
      }
      case "east-side": {
        TrackSample best = track.Sample(0);
        for (double d = 0; d < track.LengthM; d += 5) { var s = track.Sample(d); if (s.E > best.E) best = s; }
        var p = L(best.E, best.N, best.H + 1.6);
        Look(p, p + new Vector3(0, 8, -50));
        break;
      }
      case "verge": { // westernmost point of the loop; clockwise travel heads north there, park on the right
        TrackSample best = track.Sample(0);
        for (double d = 0; d < track.LengthM; d += 5) { var s = track.Sample(d); if (s.E < best.E) best = s; }
        var p = L(best.E, best.N, best.H + 1.6);
        Look(p, L(best.E + Math.Sin(best.HeadingRad) * 50, best.N + Math.Cos(best.HeadingRad) * 50, best.H + 6));
        break;
      }
      default: {
        _cam.Near = 5f; _cam.Far = 20000f;
        _env.Environment = (Godot.Environment)_env.Environment.Duplicate();
        _env.Environment.FogDepthBegin = 2500; _env.Environment.FogDepthEnd = 9000;
        var c = L(528000, 183200, 30);
        Look(c + new Vector3(0, 1100, 1300), c);
        break;
      }
    }
  }

  void Look(Vector3 from, Vector3 at) {
    _cam.Position = from;
    _cam.LookAt(at, Vector3.Up);
    _yaw = _cam.Rotation.Y; _pitch = _cam.Rotation.X;
  }

  public override void _UnhandledInput(InputEvent e) {
    if (e is InputEventMouseMotion m && Input.IsMouseButtonPressed(MouseButton.Right)) {
      _yaw -= m.Relative.X * 0.003f;
      _pitch = Mathf.Clamp(_pitch - m.Relative.Y * 0.003f, -1.5f, 1.5f);
      _cam.Rotation = new Vector3(_pitch, _yaw, 0);
    }
  }

  public override void _Process(double delta) {
    var v = Vector3.Zero;
    if (Input.IsKeyPressed(Key.W)) v.Z -= 1;
    if (Input.IsKeyPressed(Key.S)) v.Z += 1;
    if (Input.IsKeyPressed(Key.A)) v.X -= 1;
    if (Input.IsKeyPressed(Key.D)) v.X += 1;
    if (Input.IsKeyPressed(Key.E)) v.Y += 1;
    if (Input.IsKeyPressed(Key.Q)) v.Y -= 1;
    var speed = Input.IsKeyPressed(Key.Shift) ? 200f : 30f;
    _cam.Position += _cam.GlobalTransform.Basis * v * speed * (float)delta;

    if (_shotPath is not null && ++_frames > 20) {
      System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(_shotPath))!);
      GetViewport().GetTexture().GetImage().SavePng(_shotPath);
      _shotPath = null;
      GetTree().Quit();
    }
  }
}
