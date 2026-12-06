using Godot;
using OpenBike.Core.Camera;

namespace OpenBike;

/// <summary>The ride camera behind the rider (Target). Its yaw is a critically damped spring (YawSpring.Chase) aimed along the road
/// ahead (the bearing RideScene passes each frame, LookAhead's), so it turns into a corner a little before the rider and never snaps or
/// overshoots, even at a U-turn. It orbits the rider at that yaw, 4.5 m back and 1.8 m up, looking 1 m above them; its height is eased
/// at 6/s. With riders straight ahead in the rider's line (GroupAhead) it eases (over ~2 s) up, back and out to 2.6 m up, 5.2 m back
/// and 1 m right, looking 3 m further on, so the group shows over the rider's right shoulder rather than behind their back.</summary>
public partial class ChaseCamera : Camera3D {
  public Node3D? Target;
  readonly YawSpring _yaw = YawSpring.Chase();
  float _y, _group; bool _init;
  const float GroupSideM = 1.0f; // over the rider's right shoulder (toward the centreline): the line ahead shows beside them

  /// <param name="aimRad">The bearing to aim along, clockwise from north (LookAhead.Bearing to LookAhead.AheadM ahead).</param>
  /// <param name="groupAhead">GroupAhead.InLine: riders straight ahead would hide behind the rider.</param>
  public void Follow(double dtS, double aimRad, bool groupAhead = false) {
    if (Target is null) return;
    var dt = (float)dtS;
    var yaw = (float)_yaw.Step(aimRad, dtS);
    _group = _init ? Mathf.Lerp(_group, groupAhead ? 1 : 0, 1f - Mathf.Exp(-1.5f * dt)) : groupAhead ? 1 : 0; // ~2 s, eased
    var fwd = new Vector3(Mathf.Sin(yaw), 0, -Mathf.Cos(yaw)); // north is -Z, east +X (WorldFrame)
    var right = new Vector3(-fwd.Z, 0, fwd.X);
    var tp = Target.GlobalPosition;
    var want = tp - fwd * Mathf.Lerp(4.5f, 5.2f, _group) + Vector3.Up * Mathf.Lerp(1.8f, 2.6f, _group) + right * GroupSideM * _group;
    _y = _init ? Mathf.Lerp(_y, want.Y, 1f - Mathf.Exp(-6f * dt)) : want.Y;
    _init = true;
    GlobalPosition = want with { Y = _y };
    LookAt(tp + Vector3.Up + (fwd * 3f + right * GroupSideM / 2) * _group, Vector3.Up);
  }
}
