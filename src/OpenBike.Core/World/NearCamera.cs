using System.Numerics;

namespace OpenBike.Core.World;

/// <summary>The chase camera's see-through rule for vehicles. The camera rides 4.5 m behind the rider on their line (TrafficPlan.RiderLeftM),
/// so it passes a parked car's side about 0.6 m off (TrafficPlan.ParkM keeps the car 0.3 m from the rider's shoulder), and in a bend its
/// spring (YawSpring) swings it across the road, into the oncoming lane or into the parked cars. A vehicle it comes within FadeM of fades,
/// to MaxTransparency at SeeThroughM and nearer, as a bot's rig between the camera and the rider does (PackRender.NearTransparency): the
/// vehicles keep their lanes and the kerb, and the camera never shows a frame filled by one's side (a part-faded car can show its inner
/// faces for a moment). It is not applied in first person: the rider's eye can pass a car's side as near, but the cars ahead are what
/// the rider watches there and stay solid.</summary>
public static class NearCamera {
  public const double FadeM = 2.0, SeeThroughM = 0.5;
  public const float MaxTransparency = 0.85f;

  /// <summary>How far <paramref name="p"/> is from the box <paramref name="min"/>-<paramref name="max"/> (0 inside it), in the box's units.</summary>
  public static double Clearance(Vector3 p, Vector3 min, Vector3 max) =>
    Vector3.Max(Vector3.Max(min - p, p - max), Vector3.Zero).Length();

  /// <summary>A vehicle's transparency with the camera <paramref name="clearM"/> from it: 0 from FadeM out, rising linearly to
  /// MaxTransparency at SeeThroughM, in steps of 0.05 (so it is only set when it changes).</summary>
  public static float Transparency(double clearM) =>
    (float)(Math.Round(Math.Clamp((FadeM - clearM) / (FadeM - SeeThroughM), 0, 1) * MaxTransparency * 20) / 20);
}
