using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>What falls and blows round the camera for the Weather setting (LightRig.Rain, Snow, Wind): rain streaks, snowflakes and blown
/// leaves, each a GPUParticles3D whose box rides with the camera (weather_fall.gdshader). Unshaded, darkened with the light
/// (LightRig.Darkness), no shadows. Not static geometry, so the lane rule does not apply.</summary>
public partial class WeatherFx : Node3D {
  readonly List<ShaderMaterial> _fall = [];
  Vector3 _last;
  bool _started;

  public WeatherFx(LightRig rig, int detailLevel) {
    Name = "WeatherFx";
    var light = 1 - 0.7f * rig.Darkness;
    var wind = SkyLife.Wind * (rig.Wind * 1.6f);
    var share = detailLevel switch { 0 => 0.4f, 1 => 0.7f, _ => 1f }; // Graphics Low .. Ultra
    if (rig.Rain > 0) // 0.7 m streaks falling 11-15 m/s, slanted by the wind
      Add((int)(20000 * rig.Rain * share), new Vector3(36, 20, 36), 6, new Vector3(wind.X, -12.5f, wind.Z), 0,
        new Vector2(0.018f, 0.75f), new Color(0.78f * light, 0.82f * light, 0.9f * light, 0.3f), BaseMaterial3D.BillboardModeEnum.FixedY);
    if (rig.Snow > 0) // flakes drifting down at about 1.2 m/s
      Add((int)(18000 * rig.Snow * share), new Vector3(40, 16, 40), 4, new Vector3(wind.X * 0.6f, -1.2f, wind.Z * 0.6f), 0.6f,
        new Vector2(0.1f, 0.1f), new Color(0.96f * light, 0.97f * light, light, 0.95f), BaseMaterial3D.BillboardModeEnum.Enabled, Round());
    if (rig.Wind >= 2) // leaves tumbling along the ground on a gale
      Add((int)(260 * share), new Vector3(50, 7, 50), 1.5f, new Vector3(wind.X * 2.2f, -0.6f, wind.Z * 2.2f), 1.8f,
        new Vector2(0.11f, 0.08f), new Color(0.55f * light, 0.42f * light, 0.16f * light), BaseMaterial3D.BillboardModeEnum.Enabled);
  }

  // A soft round flake: white, its alpha falling off from the centre.
  static GradientTexture2D Round() => new() {
    Width = 32, Height = 32, Fill = GradientTexture2D.FillEnum.Radial, FillFrom = new Vector2(0.5f, 0.5f), FillTo = new Vector2(0.5f, 0),
    Gradient = new Gradient { Colors = [Colors.White, new Color(1, 1, 1, 0)], Offsets = [0.3f, 1f] },
  };

  void Add(int amount, Vector3 box, float up, Vector3 fall, float flutter, Vector2 size, Color color, BaseMaterial3D.BillboardModeEnum billboard,
      Texture2D? texture = null) {
    var process = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/weather_fall.gdshader") };
    process.SetShaderParameter("box", box); process.SetShaderParameter("fall", fall); process.SetShaderParameter("flutter", flutter);
    _fall.Add(process);
    var mat = new StandardMaterial3D {
      ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, AlbedoColor = color, BillboardMode = billboard, BillboardKeepScale = true,
      Transparency = color.A < 1 || texture is not null ? BaseMaterial3D.TransparencyEnum.Alpha : BaseMaterial3D.TransparencyEnum.Disabled, AlbedoTexture = texture,
      CullMode = BaseMaterial3D.CullModeEnum.Disabled,
      DistanceFadeMode = BaseMaterial3D.DistanceFadeModeEnum.PixelAlpha, DistanceFadeMinDistance = 0.4f, DistanceFadeMaxDistance = 1.6f, // none in the lens
    };
    AddChild(new GpuParticles3D {
      Amount = Math.Max(1, amount), Lifetime = 3600, Explosiveness = 1, LocalCoords = true, ProcessMaterial = process, Position = new Vector3(0, up, 0),
      DrawPass1 = new QuadMesh { Size = size, Material = mat }, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
      VisibilityAabb = new Aabb(-box / 2, box), FixedFps = 0, Interpolate = false,
    });
  }

  public override void _Process(double delta) {
    if (GetViewport().GetCamera3D() is not { } cam) return;
    var at = cam.GlobalPosition;
    var v = _started && delta > 0 ? (at - _last) / (float)delta : Vector3.Zero;
    if (v.Length() > 60) v = Vector3.Zero; // a cut (shots, a respawn), not a ride
    _last = at; _started = true;
    GlobalPosition = at;
    foreach (var m in _fall) m.SetShaderParameter("cam_vel", v);
  }
}
