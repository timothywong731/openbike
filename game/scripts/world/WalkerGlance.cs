using Godot;

namespace OpenBike.World;

// Turn around the neck after the walk clip. Skeleton3D restores the animated pose after each frame.
internal partial class WalkerGlance : SkeletonModifier3D {
  public int Head;
  public float Yaw;
  public override void _ProcessModificationWithDelta(double delta) {
    var rig = GetSkeleton();
    rig.SetBonePoseRotation(Head, rig.GetBonePoseRotation(Head) * new Quaternion(Vector3.Up, Yaw));
  }
}
