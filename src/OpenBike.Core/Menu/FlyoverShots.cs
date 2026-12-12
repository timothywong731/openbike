namespace OpenBike.Core.Menu;

/// <summary>Where the menu flyover's camera is (BNG e, n; metres OD), the point it looks at and its vertical field of view.</summary>
public readonly record struct FlyoverPose(double E, double N, double H, double LookE, double LookN, double LookH, double FovDeg);

/// <summary>One drone shot of a landmark behind the menus: the camera flies a polar path round the landmark at (E, N), always looking at
/// LookUpM above its ground. Bearing (clockwise from north, landmark to camera), range and height over GroundH (metres OD) ease from
/// their From to their To values over DurationS, so one shape covers an orbit, a push in or pull out and a rising reveal.</summary>
public sealed record FlyoverShot(string Id, string Name, double E, double N, double GroundH, double LookUpM,
    double FromBearingDeg, double ToBearingDeg, double FromRangeM, double ToRangeM, double FromHeightM, double ToHeightM,
    double DurationS = 25, double FovDeg = 45) {
  public FlyoverPose At(double t) {
    var u = Ease(Math.Clamp(t / DurationS, 0, 1));
    double L(double a, double b) => a + (b - a) * u;
    double b = L(FromBearingDeg, ToBearingDeg) * Math.PI / 180, r = L(FromRangeM, ToRangeM);
    return new(E + Math.Sin(b) * r, N + Math.Cos(b) * r, GroundH + L(FromHeightM, ToHeightM), E, N, GroundH + LookUpM, FovDeg);
  }

  /// <summary>Eased in and out without ever stopping (half constant speed, half smoothstep): a drone glides, it doesn't park.</summary>
  public static double Ease(double u) => 0.5 * u + 0.5 * u * u * (3 - 2 * u);
}

/// <summary>Random order without repeats: every shot plays once a round, and a round never opens with the shot the last one ended on.</summary>
public sealed class ShotBag(int count, int seed) {
  readonly Random _rng = new(seed);
  readonly Queue<int> _queue = new();
  int _last = -1;

  public int Next() {
    if (_queue.Count == 0) {
      var round = Enumerable.Range(0, count).ToArray();
      _rng.Shuffle(round);
      if (count > 1 && round[0] == _last) (round[0], round[^1]) = (round[^1], round[0]);
      foreach (var i in round) _queue.Enqueue(i);
    }
    return _last = _queue.Dequeue();
  }
}

/// <summary>The flyover's clock. A shot waits at its start (Alpha 0: the menu's still shows) until its ground is in and the still has
/// shown for HoldS, then plays, fading in over FadeInS and out over its last FadeOutS, and cuts to Next, which the game streams in
/// meanwhile. <paramref name="fixedId"/> plays only that shot; <paramref name="holdAtS"/> stops the clock there at full alpha (captures).</summary>
public sealed class FlyoverDirector {
  public const double FadeInS = 1.5, FadeOutS = 1.2, HoldS = 0.3;
  readonly IReadOnlyList<FlyoverShot> _shots;
  readonly ShotBag? _bag;
  readonly double? _holdAtS;
  double _waitS;

  public FlyoverShot Shot { get; private set; }
  public FlyoverShot Next { get; private set; }
  /// <summary>Seconds into Shot.</summary>
  public double T { get; private set; }
  /// <summary>False while the shot waits on its ground at its start.</summary>
  public bool Playing { get; private set; }
  /// <summary>How much of the flyover shows over the still, 0..1.</summary>
  public double Alpha => !Playing ? 0 : _holdAtS is not null ? 1 : Math.Clamp(Math.Min(T / FadeInS, (Shot.DurationS - T) / FadeOutS), 0, 1);
  public FlyoverPose Pose => Shot.At(T);

  public FlyoverDirector(IReadOnlyList<FlyoverShot> shots, int seed, string? fixedId = null, double? holdAtS = null) {
    _shots = shots; _holdAtS = holdAtS;
    if (fixedId is not null) Shot = Next = shots.FirstOrDefault(s => s.Id == fixedId) ?? throw new ArgumentException($"No flyover shot '{fixedId}'", nameof(fixedId));
    else { _bag = new ShotBag(shots.Count, seed); Shot = shots[_bag.Next()]; Next = shots[_bag.Next()]; }
  }

  /// <param name="ready">The current shot's ground is in (the game's chunks round its start).</param>
  public void Tick(double dt, bool ready) {
    if (!Playing) {
      _waitS += dt;
      if (ready && _waitS >= HoldS) { Playing = true; T = _holdAtS ?? 0; }
      return;
    }
    if (_holdAtS is not null) return;
    T += dt;
    if (T < Shot.DurationS) return;
    Shot = Next; Next = _bag is null ? Shot : _shots[_bag.Next()];
    T = 0; _waitS = 0; Playing = false;
  }
}

/// <summary>The London network's drone shots (BNG; ground heights OD from the LiDAR terrain the chunks carry). Each looks into the area
/// the chunks cover (Kensington Gardens to Trafalgar Square, Knightsbridge to Regent's Park), never out over the bare far ground, and the
/// menu's haze takes what lies past about a kilometre.</summary>
public static class FlyoverShots {
  public static readonly FlyoverShot[] London = [
    new("wellington-arch", "Wellington Arch, Hyde Park Corner", 528445, 179799, 17, 12, 190, 220, 210, 160, 56, 60),
    new("victoria-memorial", "The Victoria Memorial and Buckingham Palace", 529157, 179739, 5, 12, 25, 60, 230, 180, 60, 45),
    new("admiralty-arch", "Admiralty Arch from The Mall", 529968, 180310, 10, 10, 218, 232, 300, 240, 38, 44, FovDeg: 50),
    new("trafalgar-square", "Trafalgar Square and the National Gallery", 530019, 180420, 11, 20, 165, 195, 200, 150, 55, 48, FovDeg: 50),
    new("marble-arch", "Marble Arch", 527852, 180968, 30, 8, 150, 190, 170, 120, 30, 38),
    new("serpentine-bridge", "The Serpentine Bridge", 526920, 180173, 17, 4, 255, 290, 230, 180, 35, 48),
    new("serpentine-lido", "The Serpentine and its Lido", 527140, 179995, 17, 4, 60, 100, 200, 150, 35, 45),
    new("regents-terraces", "Regent's Park: York and Cornwall Terraces", 528060, 182140, 33, 12, -30, 15, 320, 260, 55, 70),
    new("park-crescent", "Park Crescent", 528710, 182080, 30, 10, 165, 200, 170, 140, 75, 85),
    new("cumberland-terrace", "Regent's Park: Cumberland and Chester Terraces", 528720, 182940, 36, 6, 245, 275, 170, 140, 100, 110, FovDeg: 40),
  ];
}
