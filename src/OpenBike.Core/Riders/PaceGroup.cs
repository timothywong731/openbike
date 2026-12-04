namespace OpenBike.Core.Riders;

/// <summary>Where the human is against their pace group, for the panel: "With the group" (with the range bar), "Catch up" (more than
/// 50 m behind, or off the route) or "Let them catch up" (more than 15 m ahead of the leader).</summary>
public enum GroupRange { WithTheGroup, CatchUp, LetThemCatchUp }

/// <param name="Name">The pacer's name.</param>
/// <param name="RangeFraction">The range bar: 1 beside a group rider, falling to 0 at 50 m from the nearest one along the route; 0 out of range.</param>
/// <param name="TimeWithGroupS">Time ridden in range.</param>
/// <param name="Waiting">The group has lost the human for 60 s and eases to 0.9 x its level until they are back in range.</param>
public readonly record struct PaceGroupState(string Name, double LevelWkg, GroupRange Range, double RangeFraction, double TimeWithGroupS, bool Waiting);

/// <summary>A pace group: a pacer and five riders at one level, all 75 kg, so the level's watts are level x 75. The pacer rides those watts
/// through the dynamic pacing table and ignores the draft; the five sit on its wheel. Nobody attacks. The human starts 10 m behind the
/// last rider; the group rolls out when they do. In range means within 50 m of any group rider along the route, the nearer way round the
/// loop (a group that has lapped a stopped human comes up behind them).</summary>
public sealed class PaceGroup {
  public static readonly double[] Levels = [1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0];
  public const double RiderKg = 75;
  public const int Riders = 6;
  public const double RangeM = 50;
  const double AheadM = 15, LostAfterS = 60, WaitX = 0.9, JoinBehindM = 10, SpacingM = 4;
  const double RollOutS = 30, RollOutFromX = 0.5; // from the line it rolls out, 50 % to 100 % over 30 s, so the line and the human stay on
  const double HeadroomX = 1.4; // their FTP over the level: holding the wheel never costs them W', so a group rider never cracks

  double _withS, _outS, _rolledS;

  internal PaceGroup(double levelWkg) {
    if (Array.IndexOf(Levels, levelWkg) < 0) throw new ArgumentException($"no {levelWkg} W/kg pace group (levels: {string.Join(", ", Levels)})", nameof(levelWkg));
    LevelWkg = levelWkg;
  }

  public double LevelWkg { get; }
  public double LevelW => LevelWkg * RiderKg;
  public BotRider Pacer { get; private set; } = null!;
  public PaceGroupState State { get; private set; }

  /// <summary>The group in single file in the main line, the pacer in front and the last rider 10 m up the road from the human.</summary>
  internal void Place(BotPack pack, double humanProgressM, Random rng) {
    for (int k = 0; k < Riders; k++) {
      var spec = BotDirector.Draw(pack, rng, 1) with { WeightKg = RiderKg, FtpW = HeadroomX * LevelW };
      var b = pack.Add(spec, humanProgressM + JoinBehindM + (Riders - 1 - k) * SpacingM, 0);
      b.Role = k == 0 ? BotRole.Pacer : BotRole.Follower; b.LevelW = LevelW;
      if (k == 0) Pacer = b;
    }
    Step(pack, new RiderState(0, humanProgressM, 0, 0, 1), 0, rolling: false);
  }

  /// <summary>After the bots have moved: the human's range, the time with the group, and whether it waits for them.</summary>
  internal void Step(BotPack pack, in RiderState human, double dtS, bool rolling) {
    double front = double.NegativeInfinity, nearest = double.PositiveInfinity, L = pack.LoopLengthM;
    for (int i = 0; i < pack.Bots.Count; i++) {
      var d = pack.Bots[i].ProgressM - human.ProgressM; d -= L * Math.Floor(d / L + 0.5); // the nearer way round
      front = Math.Max(front, d); nearest = Math.Min(nearest, Math.Abs(d));
    }
    var on = human.Dir == 1; var inRange = on && nearest <= RangeM;
    var range = on && front < -AheadM ? GroupRange.LetThemCatchUp : inRange ? GroupRange.WithTheGroup : GroupRange.CatchUp;
    if (rolling) { _rolledS += dtS; if (inRange) { _withS += dtS; _outS = 0; } else _outS += dtS; }
    // Lost behind (or off the route) for a minute: it eases off until they are back. Ahead of it, easing would only lose them further.
    var waiting = _outS > LostAfterS && range == GroupRange.CatchUp;
    var scale = Math.Min(waiting ? WaitX : 1, RollOutFromX + (1 - RollOutFromX) * _rolledS / RollOutS);
    for (int i = 0; i < pack.Bots.Count; i++) pack.Bots[i].PaceScale = scale;
    State = new(Pacer.Spec.Name, LevelWkg, range, inRange ? 1 - nearest / RangeM : 0, _withS, waiting);
  }
}
