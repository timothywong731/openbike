using Godot;
using OpenBike.Core.Camera;
using OpenBike.Core.Riders;

namespace OpenBike;

/// <summary>The ride camera, following the rider (Target): behind them (CameraView.Chase, the default) or from their eyes over the
/// handlebars (FirstPerson). Both views turn on critically damped springs (YawSpring) aimed along the road ahead (the bearings RideScene
/// passes each frame, LookAhead's), so they turn into a corner a little before the rider and never snap or overshoot, even at a U-turn.
/// Both springs run all the time, so switching view is a clean cut.
///
/// Chase: it orbits the rider at its yaw, 4.5 m back and 1.8 m up, looking 1 m above them; its height is eased at 6/s. With riders
/// straight ahead in the rider's line (GroupAhead) it eases (over ~2 s) up, back and out to 2.6 m up, 5.2 m back and 1 m right, looking
/// 3 m further on, so the group shows over the rider's right shoulder rather than behind their back.
///
/// First person: the eye 1.5 m over the road at the rider, a quicker spring, looking a little down and pitched with the grade; the
/// handlebars, gloves and forearms (handlebars.glb, the sleeves in the rider's jersey) are a view model under the camera. The view bobs
/// with the pedal strokes and the bars rock with them (RideMotion: more with power), and both lean into turns (the bars more than the
/// head). The rider's own body is hidden.</summary>
public partial class ChaseCamera : Camera3D {
  public Node3D? Target;
  public CameraView View;
  readonly YawSpring _yaw = YawSpring.Chase(), _eyeYaw = YawSpring.FirstPerson();
  float _y, _group; bool _init;
  const float GroupSideM = 1.0f; // over the rider's right shoulder (toward the centreline): the line ahead shows beside them

  const float EyeM = 1.5f, EyeAheadM = 0.15f, LookDownRad = 0.0f, EyeFov = 70f, EyeNear = 0.05f;
  static readonly Vector3 BarsAt = new(0, -0.26f, -0.45f); // the bars' centre clamp in the eye's frame: the concept art's framing, the hands lifted clear of the HUD's bottom strip
  Node3D? _bars; CameraView? _shown; Node3D? _shownTarget; float _chaseFov, _chaseNear; // the chase lens: as RideScene set it
  double _crank, _lean, _pitch;

  /// <summary>One frame's aims and the rider's state.</summary>
  /// <param name="Chase">Bearing to aim the chase view along, clockwise from north (LookAhead.Bearing to LookAhead.AheadM ahead).</param>
  /// <param name="Eye">The same for the first-person view (AheadM at YawSpring.FirstPersonSmoothS).</param>
  /// <param name="GroupAhead">GroupAhead.InLine: riders straight ahead would hide behind the rider (chase only).</param>
  public readonly record struct Aim(double Chase, double Eye, bool GroupAhead, double SpeedMps, double CadenceRpm, double PowerW, double GradePct);

  public void Follow(double dtS, in Aim a) {
    if (Target is null) return;
    var dt = (float)dtS;
    var yaw = (float)_yaw.Step(a.Chase, dtS); var eyeYaw = (float)_eyeYaw.Step(a.Eye, dtS);
    _group = _init ? Mathf.Lerp(_group, a.GroupAhead ? 1 : 0, 1f - Mathf.Exp(-1.5f * dt)) : a.GroupAhead ? 1 : 0; // ~2 s, eased
    _crank = PackRender.Advance(_crank, a.CadenceRpm, dtS);
    _lean = Smooth(_lean, RideMotion.Lean(a.SpeedMps, _eyeYaw.Rate), 4, dtS);
    _pitch = Smooth(_pitch, Math.Atan(a.GradePct / 100), 2, dtS);
    if (View != _shown || Target != _shownTarget) ApplyView();
    var tp = Target.GlobalPosition;
    if (View == CameraView.FirstPerson) {
      var bob = (float)RideMotion.Bob(_crank, a.CadenceRpm, a.PowerW); var rock = RideMotion.Rock(_crank, a.CadenceRpm, a.PowerW);
      GlobalPosition = tp + Forward(eyeYaw) * EyeAheadM + Vector3.Up * (EyeM + bob);
      GlobalBasis = Basis.FromEuler(new Vector3((float)_pitch - LookDownRad, -eyeYaw, -(float)(_lean * 0.25 + rock * 0.3))); // roll: + = right
      _bars!.Transform = new Transform3D(Basis.FromEuler(new Vector3(LookDownRad, 0, -(float)(_lean * 0.35 + rock * 0.7))), BarsAt + Vector3.Down * bob * 0.6f);
      _init = false; // back in the chase view, its height starts afresh
      return;
    }
    var fwd = Forward(yaw);
    var right = new Vector3(-fwd.Z, 0, fwd.X);
    var want = tp - fwd * Mathf.Lerp(4.5f, 5.2f, _group) + Vector3.Up * Mathf.Lerp(1.8f, 2.6f, _group) + right * GroupSideM * _group;
    _y = _init ? Mathf.Lerp(_y, want.Y, 1f - Mathf.Exp(-6f * dt)) : want.Y;
    _init = true;
    GlobalPosition = want with { Y = _y };
    LookAt(tp + Vector3.Up + (fwd * 3f + right * GroupSideM / 2) * _group, Vector3.Up);
  }

  static Vector3 Forward(float yaw) => new(Mathf.Sin(yaw), 0, -Mathf.Cos(yaw)); // a bearing: north is -Z, east +X (WorldFrame)
  static double Smooth(double v, double to, double k, double dt) => v + (to - v) * (1 - Math.Exp(-k * dt));

  // On a change of view (or rider): the view model, the lens, and the rider's body shown or hidden.
  void ApplyView() {
    var eye = View == CameraView.FirstPerson;
    if (eye && _bars is null) {
      AddChild(_bars = GD.Load<PackedScene>("res://assets/models/rider/handlebars.glb").Instantiate<Node3D>());
      var jersey = (Target as RiderAvatar)?.JerseyColor ?? RiderAvatar.Jersey;
      foreach (var n in _bars.FindChildren("*", "MeshInstance3D", true, false)) {
        var m = (MeshInstance3D)n; m.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
        for (var s = 0; s < m.Mesh.GetSurfaceCount(); s++)
          if (m.Mesh.SurfaceGetMaterial(s) is StandardMaterial3D { ResourceName: "Jersey" or "Skin" } j) { // as the rider's (RiderAvatar.Albedo)
            var mine = (StandardMaterial3D)j.Duplicate(); mine.AlbedoColor = RiderAvatar.Albedo(j.ResourceName == "Jersey" ? jersey : j.AlbedoColor);
            m.SetSurfaceOverrideMaterial(s, mine);
          }
      }
    }
    if (_bars is not null) _bars.Visible = eye;
    if (_shown is null) (_chaseFov, _chaseNear) = (Fov, Near);
    (Fov, Near) = eye ? (EyeFov, EyeNear) : (_chaseFov, _chaseNear);
    Target!.Visible = !eye; // not even its shadow: the body would shade the view model, which sits where its arms are
    (_shown, _shownTarget) = (View, Target);
  }
}
