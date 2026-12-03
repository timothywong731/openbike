using Godot;

namespace OpenBike;

// 4.5 m behind and 1.8 m above the target (along its yaw only), looking 1 m above it; position smoothed at 6/s.
public partial class ChaseCamera : Camera3D {
  public Node3D? Target;
  Vector3 _pos;
  bool _init;

  public void Follow(double dtS) {
    if (Target is null) return;
    var fwd = -Target.GlobalTransform.Basis.Z; fwd.Y = 0; fwd = fwd.Normalized();
    var tp = Target.GlobalPosition;
    var want = tp - fwd * 4.5f + Vector3.Up * 1.8f;
    _pos = _init ? _pos.Lerp(want, 1f - Mathf.Exp(-6f * (float)dtS)) : want;
    _init = true;
    GlobalPosition = _pos;
    LookAt(tp + Vector3.Up, Vector3.Up);
  }
}
