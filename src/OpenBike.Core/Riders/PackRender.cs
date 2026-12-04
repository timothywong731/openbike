namespace OpenBike.Core.Riders;

/// <summary>The pure logic behind drawing the bots (the game's BotRiders): which ones get the full rider rig, which baked crank pose an
/// instanced one shows, and how a lane change is eased in. Crank angles are RiderAvatar's: 0 = right pedal at the top, increasing =
/// pedalling (the pedal goes forward, then down).</summary>
public static class PackRender {
  /// <summary>Instanced riders are baked at this many crank angles, PoseAngle(k), every 45 degrees.</summary>
  public const int Poses = 8;
  /// <summary>Bots are drawn up to this distance from the camera, shrinking to nothing from FadeStartM (FadeScale), so none pops in or
  /// out of view as it crosses it. Nothing is drawn beyond it.</summary>
  public const double DrawM = 600;
  /// <summary>Where the fade toward DrawM starts. Full rigs stay inside it; past it a bot is an instance, shrinking. The bot director must
  /// spawn and despawn a bot only where it is invisible: more than DrawM from the camera in a straight line, or behind the camera.</summary>
  public const double FadeStartM = 540;
  /// <summary>A rider swapping between full rig and instanced, or gaining a name tag, must be this much nearer than the one it displaces.</summary>
  public const double SwapHysteresisM = 10;
  /// <summary>Name tags: the nearest this many bots within TagM.</summary>
  public const int Tags = 5;
  public const double TagM = 100;
  /// <summary>Lateral easing rate (1/s): a lane change settles in about a second.</summary>
  public const double LateralK = 3;
  /// <summary>The most a lane change turns the rider off the road's heading.</summary>
  public const double MaxYawRad = 0.12;

  /// <summary>The chase camera looks at the rider from behind, so a bot on the rider's wheel sits between them: a full rig nearer the
  /// camera than the rider (along the camera's view) fades, from NearFadeM nearer to NearSeeThroughM nearer, and stays at its most
  /// see-through nearer than that (RiderAvatar.SeeThrough). Bots alongside or ahead stay solid.</summary>
  public const double NearFadeM = 1, NearSeeThroughM = 2.5, NearMaxTransparency = 0.8;

  /// <summary>A full rig's transparency when it is <paramref name="nearerM"/> nearer the camera than the rider, along the camera's view:
  /// 0 up to NearFadeM, rising linearly to NearMaxTransparency at NearSeeThroughM, in steps of 0.05 (so it is only set when it changes).</summary>
  public static float NearTransparency(double nearerM) =>
    (float)(Math.Round(Math.Clamp((nearerM - NearFadeM) / (NearSeeThroughM - NearFadeM), 0, 1) * NearMaxTransparency * 20) / 20);

  /// <summary>A drawn bot's scale at distM from the camera: 1 up to FadeStartM, falling linearly to 0 at DrawM, 0 beyond.</summary>
  public static double FadeScale(double distM) => Math.Clamp((DrawM - distM) / (DrawM - FadeStartM), 0, 1);

  /// <summary>The crank angle in [0, 2π) after dtS at cadenceRpm.</summary>
  public static double Advance(double crankRad, double cadenceRpm, double dtS) => Wrap(crankRad + cadenceRpm / 60 * Math.Tau * dtS);

  /// <summary>The baked pose nearest a crank angle.</summary>
  public static int PoseFor(double crankRad) => (int)Math.Round(Wrap(crankRad) / Math.Tau * Poses) % Poses;

  /// <summary>The crank angle pose k is baked at.</summary>
  public static double PoseAngle(int pose) => pose * Math.Tau / Poses;

  /// <summary>A bot's starting crank angle, spread by its id (golden-ratio steps) so riders at one cadence don't pedal in step.</summary>
  public static double PhaseFor(int id) => Wrap(id * 0.6180339887498949 * Math.Tau);

  /// <summary>Eases current toward target with weight 1 − e^(−k·dt), the same whatever the frame rate.</summary>
  public static double Smooth(double current, double target, double k, double dtS) => current + (target - current) * (1 - Math.Exp(-k * dtS));

  /// <summary>The yaw (rad, positive = turning left) of a rider moving left at lateralMps while riding at speedMps, capped at MaxYawRad.</summary>
  public static double YawInto(double lateralMps, double speedMps) => Math.Clamp(Math.Atan2(lateralMps, Math.Max(speedMps, 1)), -MaxYawRad, MaxYawRad);

  /// <summary>Marks the n riders nearest the camera (distM) that are within maxM. A rider marked last frame (chosen on entry) counts as
  /// hysteresisM nearer, so two riders at about the same distance don't swap back and forth. NaN = not drawn. Allocates nothing.</summary>
  public static void PickNearest(ReadOnlySpan<double> distM, Span<bool> chosen, int n, double hysteresisM = SwapHysteresisM, double maxM = DrawM) {
    Span<bool> pick = distM.Length <= 256 ? stackalloc bool[distM.Length] : new bool[distM.Length];
    for (var k = 0; k < n; k++) {
      int best = -1; var bd = double.MaxValue;
      for (var i = 0; i < distM.Length; i++) {
        if (pick[i] || !(distM[i] < maxM)) continue;
        var d = distM[i] - (chosen[i] ? hysteresisM : 0);
        if (d < bd) { bd = d; best = i; }
      }
      if (best < 0) break;
      pick[best] = true;
    }
    pick.CopyTo(chosen);
  }

  static double Wrap(double a) { var r = a % Math.Tau; return r < 0 ? r + Math.Tau : r; }
}
