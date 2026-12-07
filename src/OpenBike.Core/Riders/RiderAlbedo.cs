namespace OpenBike.Core.Riders;

/// <summary>The albedo a rider's clothes and skin are drawn with (art bible section 2, riders), in linear light, from the rider's own
/// colours (the jersey's, the helmet's, the skin's, a ghost's tint; the HUD shows those unchanged). Capped at MaxAlbedo, the brightest
/// real paint or fabric (no dye reflects all of its red), then scaled by SunlitScale. The low golden-hour sun (energy 4, exposure 1.1)
/// lights a rider's back square on: at the colours themselves the whole rider passed the glow threshold and bloomed, and the orange
/// jersey rendered a pale peach (AgX desaturates bright saturated colours). SunlitScale was measured in game, as the art bible
/// calibrates every albedo against its sunlit render: at 0.4 the rider adds no glow of its own, the jersey reads orange, the white helmet
/// off-white and the skin lands on the concept's sunlit skin.</summary>
public static class RiderAlbedo {
  public const float MaxAlbedo = 0.85f, SunlitScale = 0.4f;

  public static (float R, float G, float B) Of(float r, float g, float b) {
    var max = MathF.Max(r, MathF.Max(g, b));
    var k = SunlitScale * (max > MaxAlbedo ? MaxAlbedo / max : 1);
    return (r * k, g * k, b * k);
  }
}
