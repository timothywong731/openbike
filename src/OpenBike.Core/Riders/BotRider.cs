using OpenBike.Core.Physics;
using static OpenBike.Core.Riders.BotMove;

namespace OpenBike.Core.Riders;

/// <summary>What a computer rider is doing: riding at its pace, or a move.</summary>
public enum BotMove { Ride, Pull, SwingOff, Attack, Answer, Sprint, Recover }

/// <summary>How a bot rides for its mode. Free: its type's pace and every move (company). Racer: the same at race pace until it has
/// finished. Pacer: its pace group's level through the pacing table, no noise and no draft, so the level it shows is the truth. Follower:
/// sits on in the group at that level, makes no moves and never passes the pacer or another bot.</summary>
public enum BotRole { Free, Racer, Pacer, Follower }

/// <summary>What a bot sees this tick; <see cref="BotPack"/> fills it in. Gaps are wheel to wheel, +inf when nobody is there.</summary>
internal struct BotSight {
  public double GradePct, Saving;
  public double LineGapM, LineSpeedMps; public bool LineIsBot; // the rider ahead in its own line
  public double BackGapM, BackSpeedMps; public bool BackIsBot; // rejoining: the rearmost rider of the line beside it, to slot in behind
  public double BehindGapM;              // the rider behind in its own line
  public double LeftLineBehindM;         // swinging off: the nearest rider still behind it in the line it left
  public double HumanAheadM;             // the human's progress less its own, the nearer way round; NaN with the human off the route
  public double HumanSpeedMps;
  public double ToFinishM;               // to the race finish; +inf when not racing
}

/// <summary>One computer rider: its physics, W' balance, pace noise and moves. Where it is and which lane it rides in are
/// <see cref="BotPack"/>'s business.</summary>
public sealed class BotRider {
  // Move powers, x FTP (the plan's move table).
  const double PullFloorX = 0.85, EaseX = 0.60, BreakX = 1.5, ChaseX = 1.25, KickX = 1.5, SprinterKickX = 1.9, SitUpX = 0.55;
  // Move lengths, s: the plan's ranges, drawn from a triangular distribution across them.
  const double TurnMinS = 30, TurnMaxS = 60, EaseS = 20, ChaseLimitS = 25, SitUpMinS = 30, SitUpMaxS = 60, BreakLimitS = 40;
  // W', as fractions of the store.
  const double CrackedBelow = 0.15, FreshAbove = 0.70, EffortsAbove = 0.60, BreakSpendMin = 0.25, BreakSpendMax = 0.45;
  const double HoldX = 1.3, LatchS = 300; // a bot's wheel is worth 1.3 FTP of W' to hold; the human's too for 5 min after a chase
  // Tactics.
  const double TacticsRangeM = 80, PassWithinM = 8, OvertakeMarginMps = 0.8, CaughtM = 5, KickFromM = 300, BreakMeanWaitS = 240;
  const double TowGapM = 4, TowForS = 10, FrontClearM = 15, TurnsBelowGradePct = 2, LineGoneM = 4, RejoinS = 30;
  // Pace noise: Ornstein-Uhlenbeck with an 8 s time constant, clipped at 2 sigma so its mean holds.
  const double NoiseTauS = 8, NoiseClip = 2;
  // Following: the speed to hold behind a wheel is its speed + (gap - 2 m) / 0.5 s, no more than a 1.5 m/s2 stop takes off from further
  // back, and no less than 0.5 m/s under its speed when too close. A bot heads for that speed with a 0.25 s time constant (with the
  // 0.5 s gap time the gap settles damped at about 0.7), braking at most 2 m/s2 and closing on a wheel at up to 1 m/s2. Reaching it in
  // one frame instead would turn every mm/s of difference into m v / dt of power: about 40 W at 60 frames a second.
  internal const double WheelGapM = 2, HoldWindowM = 6, OvertakeClearM = 8;
  const double GapTimeS = 0.5, StopMps2 = 1.5, EaseBackMps = 0.5, MaxBrakeMps2 = 2, CloseUpMps2 = 1, FollowTauS = 0.25;
  // Overtaking: its pace against the clear-air power at the speed of the rider ahead, averaged over 5 s; out when 8 W to spare.
  const double SpareOverW = 8, SpareTauS = 5, SpareClampW = 40;
  const double RacePaceX = 0.9; // racing: the flat pace, x FTP, in place of the type's (the climb add and the pacing table stay)
  const double ArriveMaxX = 0.95; // company on its way never rides into its W'

  // The dynamic pacing table: power x this over the grade, straight lines between the points, flat beyond.
  static readonly double[] TableGradePct = [-3, -2, -1, 0, 1, 2, 6], TableX = [0.80, 0.88, 0.94, 1, 1.03, 1.06, 1.10];

  // How a bot changes move. Each tick it first takes in the road (Perceive: its clocks, and any decision that needs the dice), then
  // these rules are read in order: the first that is open to its current move and whose condition holds takes it into that move.
  delegate bool Holds(BotRider b, in BotSight s);
  readonly record struct Rule(int From, BotMove To, Holds When);
  static int M(BotMove m) => 1 << (int)m;
  static readonly Rule[] Rules = [
    new(~M(Sprint), Sprint, static (BotRider b, in BotSight s) => s.ToFinishM is > 0 and <= KickFromM),
    new(M(Sprint), Recover, static (BotRider b, in BotSight s) => !(s.ToFinishM > 0)),
    new(M(Ride) | M(Pull) | M(Attack) | M(Answer), Recover, static (BotRider b, in BotSight s) => b.WPrime.Fraction < CrackedBelow),
    new(M(Attack), Recover, static (BotRider b, in BotSight s) => b.WPrime.Fraction < b._breakSpentAt || b._inMoveS >= BreakLimitS),
    new(M(Answer), Ride, static (BotRider b, in BotSight s) => !s.LineIsBot && s.LineGapM <= CaughtM), // on the human's wheel
    new(M(Answer), Recover, static (BotRider b, in BotSight s) => b._inMoveS >= ChaseLimitS),
    new(M(Pull), Ride, static (BotRider b, in BotSight s) => s.LineGapM < FrontClearM),
    new(M(Pull), SwingOff, static (BotRider b, in BotSight s) => b._inMoveS >= b._moveLengthS),
    new(M(SwingOff), Ride, static (BotRider b, in BotSight s) => b._inMoveS >= EaseS || b._inMoveS >= 2 && s.LeftLineBehindM > LineGoneM),
    new(M(Recover), Ride, static (BotRider b, in BotSight s) => b.WPrime.Fraction > FreshAbove || b._inMoveS >= b._moveLengthS),
    new(M(Ride), Answer, static (BotRider b, in BotSight s) => b._chase),
    new(M(Ride), Attack, static (BotRider b, in BotSight s) => b._breakDue),
    new(M(Ride), Pull, static (BotRider b, in BotSight s) => b._turnDue),
  ];

  readonly RiderPhysics _phys; readonly BotCast.Traits _t;
  double _inMoveS, _moveLengthS, _towS, _breakClockS, _breakWaitS, _breakSpentAt, _latchedS, _spareW;
  bool _chase, _breakDue, _turnDue, _humanWasBehind;
  double _noise, _spare = double.NaN, _decayDtS, _decay, _follow; // _decay and _follow: per-frame factors, kept while dt holds

  internal BotRider(int id, BotSpec spec, double progressM, double lateralM, int lane, double speedMps, PhysicsConstants pc, Random rng) {
    Id = id; Spec = spec; ProgressM = progressM; LateralM = lateralM; Lane = FromLane = lane; _t = BotCast.Of(spec.Type);
    _phys = RiderPhysics.WithSpeed(spec.WeightKg, pc, speedMps); WPrime = new(spec.FtpW, _t.WPrimeJ); _breakWaitS = BreakWait(rng);
  }

  public int Id { get; }
  public BotSpec Spec { get; }
  public BotMove Move { get; private set; }
  /// <summary>Route progress, laps included.</summary>
  public double ProgressM { get; internal set; }
  public double LateralM { get; internal set; }
  /// <summary>The lane it rides in or is moving to: 0 = the main line (+1.5 m), 1 = +0.75 m, 2 = 0.0 m.</summary>
  public int Lane { get; internal set; }
  public double SpeedMps => _phys.SpeedMps;
  public double PowerW { get; private set; }
  public double CadenceRpm { get; private set; }
  public double Saving { get; private set; }
  /// <summary>This tick's power ceiling for its move: the move's power for efforts, the pace and its noise for steady riding (0.55 FTP
  /// recovering), and 1.3 FTP holding a bot's wheel (or the human's, having chased them down).</summary>
  public double MoveCapW { get; private set; }
  public WPrimeBalance WPrime { get; }
  public BotRole Role { get; internal set; }
  internal double LevelW;        // a pace group's level, W: the pace of its pacer and followers
  /// <summary>The director's hand on its pace (x it): a pace group rolling out or waiting, company on its way to the human.</summary>
  public double PaceScale { get; internal set; } = 1;
  /// <summary>Company on its way to the human, not yet met: it rides steady (no moves) at its pace x the director's scale, never into
  /// its W'.</summary>
  public bool Arriving { get; internal set; }
  internal int Squad;            // the company group it came with (0: none)
  internal double GridAheadM;    // racing from a grid slot ahead of the start line: it races that much further (BotRace)
  internal double StalledS;      // on its way: time within 300 m of the human with neither closing on the other
  internal double ApartMps;      // how fast it and the human draw apart (smoothed; negative while closing)

  internal int FromLane, LeftLane;   // the lane it is moving from; the lane it swung off from
  internal double LaneSinceS = 1e9, RejoiningS; // since its last lane change; rejoining: just swung off, slotting in behind the line
  internal bool WantsOut { get; private set; } // to pass the rider ahead, or out of its way in an effort

  /// <summary>The dynamic pacing table: (-3 %, 0.80) (-2, 0.88) (-1, 0.94) (0, 1) (1, 1.03) (2, 1.06) (6, 1.10).</summary>
  public static double PacingFactor(double gradePct) {
    if (gradePct <= TableGradePct[0]) return TableX[0];
    for (int i = 1; i < TableGradePct.Length; i++)
      if (gradePct <= TableGradePct[i])
        return TableX[i - 1] + (TableX[i] - TableX[i - 1]) * (gradePct - TableGradePct[i - 1]) / (TableGradePct[i] - TableGradePct[i - 1]);
    return TableX[^1];
  }

  /// <summary>Riding pace, x FTP: the flat pace through the pacing table, plus the type's climb add, eased in from 2 % to 4 %.</summary>
  public static double PaceX(BotType type, double gradePct) => PaceX(BotCast.Of(type), gradePct);
  static double PaceX(in BotCast.Traits t, double gradePct) => PaceX(t.FlatPace, t.ClimbAdd, gradePct);
  static double PaceX(double flat, double climbAdd, double gradePct) => flat * PacingFactor(gradePct) + climbAdd * Math.Clamp((gradePct - 2) / 2, 0, 1);

  /// <summary>The speed to hold behind a wheel <paramref name="gapM"/> ahead going <paramref name="leadMps"/>; +inf with no wheel.</summary>
  internal static double FollowSpeed(double gapM, double leadMps) {
    if (!(gapM < double.PositiveInfinity)) return double.PositiveInfinity;
    var x = gapM - WheelGapM;
    return Math.Max(0, leadMps + (x >= 0 ? Math.Min(x / GapTimeS, Math.Sqrt(2 * StopMps2 * x)) : Math.Max(x / GapTimeS, -EaseBackMps)));
  }

  internal void Step(in BotSight s, double dtS, Random rng) {
    var group = Role is BotRole.Pacer or BotRole.Follower;
    var ftp = Spec.FtpW; var v0 = _phys.SpeedMps; var cda = Role == BotRole.Pacer ? 1 : 1 - s.Saving; // the pacer ignores the draft
    RejoiningS = Math.Max(0, RejoiningS - dtS); _latchedS = Math.Max(0, _latchedS - dtS); LaneSinceS += dtS;
    if (!group && !Arriving) { // a pace group, and company on its way, just ride
      Perceive(s, dtS, rng);
      foreach (var rule in Rules)
        if ((rule.From & M(Move)) != 0 && rule.When(this, s)) { Enter(rule.To, rng); break; }
    }

    if (dtS != _decayDtS) { _decay = Math.Exp(-dtS / NoiseTauS); _follow = 1 - Math.Exp(-dtS / FollowTauS); _decayDtS = dtS; }
    _noise = _noise * _decay + Math.Sqrt(1 - _decay * _decay) * Gaussian(rng);
    var pace = group ? LevelW * PacingFactor(s.GradePct) * PaceScale
      : (Role == BotRole.Racer && s.ToFinishM > 0 ? PaceX(RacePaceX, _t.ClimbAdd, s.GradePct) : PaceX(_t, s.GradePct)) * ftp * PaceScale;
    if (Arriving) pace = Math.Min(pace, ArriveMaxX * ftp);
    // The wheel it follows: the rider ahead in its line, or, rejoining, the one it is slotting in behind if that asks for less speed.
    double leadGap = s.LineGapM, leadV = s.LineSpeedMps; var leadBot = s.LineIsBot;
    if (Move == Ride && RejoiningS > 0 && FollowSpeed(s.BackGapM, s.BackSpeedMps) < FollowSpeed(leadGap, leadV)) {
      leadGap = s.BackGapM; leadV = s.BackSpeedMps; leadBot = s.BackIsBot;
    }
    var vFollow = FollowSpeed(leadGap, leadV);

    // The move's power. Steady riding wanders with the noise, within its bounds (a pull never under 0.85 FTP, recovering never over
    // 0.55); efforts go flat out.
    var x = Move switch {
      Pull => Math.Max(pace, PullFloorX * ftp), SwingOff => EaseX * ftp, Recover => SitUpX * ftp, Attack => BreakX * ftp,
      Answer => ChaseX * ftp, Sprint => (Spec.Type == BotType.Sprinter ? SprinterKickX : KickX) * ftp, _ => pace };
    var sigma = !group && Move is Ride or Pull or SwingOff or Recover ? _t.NoiseSigma : 0;
    var want = x * (1 + sigma * Math.Clamp(_noise, -NoiseClip, NoiseClip));
    var cap = Move == Recover ? x : x * (1 + NoiseClip * sigma);
    if (Arriving) cap = Math.Min(cap, ArriveMaxX * ftp); // its noise included
    want = Move == Pull ? Math.Max(want, PullFloorX * ftp) : Math.Min(want, cap);
    if (Move == Ride && leadGap <= HoldWindowM) { // on a wheel: the power that holds it
      if ((leadBot || _latchedS > 0) && !Arriving) cap = HoldX * ftp; // on its way, it keeps to its own pace
      want = _phys.PowerFor(v0, Math.Max(0, v0 + Math.Clamp((vFollow - v0) * _follow, -MaxBrakeMps2 * dtS, CloseUpMps2 * dtS)), s.GradePct, dtS, cda);
    }
    MoveCapW = cap;
    var p = Math.Min(want, Math.Min(cap, WPrime.MaxPowerW(dtS)));
    // Never faster than heading for the following speed allows, braking at most 2 m/s2: negative power is the brakes.
    if (vFollow < double.PositiveInfinity)
      p = Math.Min(p, _phys.PowerFor(v0, Math.Max(0, v0 + Math.Max((vFollow - v0) * _follow, -MaxBrakeMps2 * dtS)), s.GradePct, dtS, cda));
    _phys.Step(p, s.GradePct, dtS, cda);
    PowerW = Math.Max(p, 0); WPrime.Step(PowerW, dtS); Saving = s.Saving;
    CadenceRpm = PowerW < 0.05 * ftp ? 0 : Math.Clamp(86 + 10 * (PowerW / ftp - 0.7) - 1.5 * s.GradePct, 65, 110);

    if (s.LineGapM < OvertakeClearM)
      _spareW += (Math.Clamp(pace - _phys.PowerFor(s.LineSpeedMps, s.LineSpeedMps, s.GradePct, dtS), -SpareClampW, SpareClampW) - _spareW) * dtS / SpareTauS;
    else _spareW = 0;
    WantsOut = Move is Attack or Sprint ? s.LineGapM < OvertakeClearM
      : Move == Ride && _spareW > SpareOverW && !(Role == BotRole.Follower && s.LineIsBot); // a follower only ever goes round the human
  }

  void Perceive(in BotSight s, double dtS, Random rng) {
    _inMoveS += dtS;
    var f = WPrime.Fraction;
    // The human coming past (behind it last tick, now just ahead and clearly faster): one decision, there and then, whether to chase.
    _chase = _humanWasBehind && s.HumanAheadM is > 0 and <= PassWithinM && s.HumanSpeedMps >= SpeedMps + OvertakeMarginMps && f > EffortsAbove
      && rng.NextDouble() < (s.GradePct > 2 ? _t.ClimbChaseShare : _t.ChaseShare);
    _humanWasBehind = s.HumanAheadM <= 0;
    // A break comes after a random wait (exponential, mean 240 s) counted only while one makes sense: riding on its kind of road, fresh,
    // with the human within 80 m.
    var breakable = Move == Ride && s.GradePct >= _t.BreaksFromGradePct && Math.Abs(s.HumanAheadM) <= TacticsRangeM && f > EffortsAbove;
    if (breakable) _breakClockS += dtS;
    _breakDue = breakable && _breakClockS >= _breakWaitS;
    // A turn on the front: after towing a wheel (one within 4 m behind) for 10 s with the road clear ahead, off the climbs, one roll.
    _towS = Move == Ride && s.BehindGapM <= TowGapM && s.LineGapM > FrontClearM && s.GradePct < TurnsBelowGradePct ? _towS + dtS : 0;
    _turnDue = _towS >= TowForS && rng.NextDouble() < _t.TurnShare;
    if (_towS >= TowForS) _towS = 0;
  }

  void Enter(BotMove to, Random rng) {
    var from = Move; Move = to; _inMoveS = 0; _towS = 0; RejoiningS = 0;
    switch (to) {
      case Pull: _moveLengthS = Triangular(rng, TurnMinS, TurnMaxS); break;
      case SwingOff: LeftLane = Lane; break;
      case Recover: _moveLengthS = Triangular(rng, SitUpMinS, SitUpMaxS); _latchedS = 0; break;
      case Attack: // it goes until it has spent its share of W' (25-45 %), or 40 s; the next break waits afresh
        _breakSpentAt = WPrime.Fraction - (BreakSpendMin + (BreakSpendMax - BreakSpendMin) * rng.NextDouble());
        _breakClockS = 0; _breakWaitS = BreakWait(rng); break;
      case Ride:
        if (from == Answer) _latchedS = LatchS;   // caught the human: it hangs on
        if (from == SwingOff) RejoiningS = RejoinS; // back down the line to its tail
        break;
    }
  }

  static double Triangular(Random rng, double min, double max) => min + (max - min) * (rng.NextDouble() + rng.NextDouble()) / 2;
  static double BreakWait(Random rng) => -BreakMeanWaitS * Math.Log(1 - rng.NextDouble());

  // Box-Muller: two standard normals per pair of draws; the second is kept for the next call.
  double Gaussian(Random rng) {
    if (!double.IsNaN(_spare)) { var z = _spare; _spare = double.NaN; return z; }
    double r = Math.Sqrt(-2 * Math.Log(1 - rng.NextDouble())), a = 2 * Math.PI * rng.NextDouble();
    _spare = r * Math.Sin(a); return r * Math.Cos(a);
  }
}
