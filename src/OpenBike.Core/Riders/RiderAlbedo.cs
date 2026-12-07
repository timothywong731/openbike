namespace OpenBike.Core.Riders;

/// <summary>The albedo a rider's clothes and skin are drawn with (art bible section 2, riders), in linear light, from the rider's own
/// colours (the jersey's, the helmet's, the skin's, a ghost's tint; the HUD shows those unchanged). Capped at MaxAlbedo, the brightest
/// real paint or fabric (no dye reflects all of its red), then scaled by the ride's light (LightRig.RiderScale). The low golden-hour sun
/// (energy 4, exposure 1.1) lights a rider's back square on: at the colours themselves the whole rider passed the glow threshold and
/// bloomed, and the orange jersey rendered a pale peach (AgX desaturates bright saturated colours). The scale was measured in game, as the
/// art bible calibrates every albedo against its sunlit render: at golden hour's 0.4 the rider adds no glow of its own; a weaker sun
/// darkens it less, and LightRig.RiderLift lifts its shade.</summary>
public static class RiderAlbedo {
  public const float MaxAlbedo = 0.85f;

  public static (float R, float G, float B) Of(float r, float g, float b, float scale) {
    var max = MathF.Max(r, MathF.Max(g, b));
    var k = scale * (max > MaxAlbedo ? MaxAlbedo / max : 1);
    return (r * k, g * k, b * k);
  }
}
