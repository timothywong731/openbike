using OpenBike.Core.Physics;
using static OpenBike.Core.Riders.BotMove;

namespace OpenBike.Core.Riders;

/// <summary>What a computer rider is doing: riding at its pace, or a move.</summary>
public enum BotMove { Ride, Pull, SwingOff, Attack, Answer, Sprint, Recover }

/// <summary>What a bot sees this tick; <see cref="BotPack"/> fills it in. Gaps are wheel to wheel, +inf when nobody is there.</summary>
internal struct BotSight {
  public double GradePct, Saving;
  public double LeadGapM, LeadSpeedMps; public bool LeadIsBot; // the wheel it follows: ahead in its line, or the one it rejoins behind
  public double LineGapM, LineSpeedMps;  // the rider ahead in its own line
  public double WheelBehindGapM;         // the rider behind in its own line
  public double NearBehindGapM;          // the nearest rider behind in its line or the one beside it (the line it swung off)
  public double HumanAheadM;             // the human's progress less its own, wrapped on the loop; NaN with the human off the route
  public double HumanSpeedMps;
  public double ToFinishM;               // to the race finish; +inf when not racing
}

/// <summary>One computer rider: its physics, W' balance, pace noise and moves, after OpenRadlr's design (re-implemented). Where it is
/// and which lane it rides in are <see cref="BotPack"/>'s business.</summary>
public sealed class BotRider {
  // The tunables, in one place. Powers are x FTP; W' thresholds are fractions of the store.
  const double PullX = 0.85, SwingOffX = 0.60, AttackX = 1.5, AnswerX = 1.25, SprintX = 1.5, SprinterSprintX = 1.9, RecoverX = 0.55;
  const double HoldX = 1.3; // the most a riding bot puts out to stay on a bot's wheel: its W' says for how long
  const double LatchS = 300; // having answered the human, it hangs on to their wheel like that until it cracks, or for 5 min
  const double CrackAt = 0.15, RecoveredAt = 0.70, AttackFrom = 0.60, AnswerFrom = 0.50, AnswerQuitAt = 0.30;
  const double NoiseTauS = 8, NoiseClip = 2; // the pace wanders with an 8 s time constant, clipped at 2 sigma so its mean holds
  const double HumanNearM = 80, PassedWithinM = 8, PassedGainMps = 0.8, OnTheWheelM = 5, AnswerCooldownS = 20, AnswerS = 25;
  const double WheelBehindM = 4, WheelForPullS = 10, ClearToPullM = 15, PullBelowGradePct = 2, SwingOffS = 20, LineGoneM = 4, RejoinS = 30;
  const double SprintM = 300, AttackEveryS = 240, ClimberAttacksFromPct = 4;
  // Spacing: behind a wheel the speed cap is its speed + (gap - 2 m) / 0.5 s, but no more than a 1.5 m/s2 stop can take off from
  // further back, and no less than 0.5 m/s under its speed when too close. Bots brake at most 2 m/s2; they close on a wheel at 1 m/s2.
  internal const double GapM = 2, HoldWindowM = 6, PassLookM = 8;
  const double CloseS = 0.5, EnvelopeMps2 = 1.5, DropBackMps = 0.5, BrakeMps2 = 2, AccelMps2 = 1;
  const double PassUrgeW = 8, UrgeTauS = 5, UrgeClampW = 40, EscapeM = 10; // pull out when 8 W stronger in clear air, over 5 s

  // The dynamic pacing table: power x this over the grade, straight lines between the points, flat beyond.
  static readonly double[] TableGradePct = [-3, -2, -1, 0, 1, 2, 6], TableX = [0.80, 0.88, 0.94, 1, 1.03, 1.06, 1.10];

  readonly RiderPhysics _phys; readonly BotCast.Traits _t;
  double _noise, _leftS, _answerCooldownS, _wheelS, _urgeW, _latchedS, _spare = double.NaN, _decayDtS, _decay;

  internal BotRider(int id, BotSpec spec, double progressM, double lateralM, int lane, double speedMps, PhysicsConstants pc) {
    Id = id; Spec = spec; ProgressM = progressM; LateralM = lateralM; Lane = FromLane = lane; _t = BotCast.Of(spec.Type);
    _phys = RiderPhysics.WithSpeed(spec.WeightKg, pc, speedMps); WPrime = new(spec.FtpW, _t.WPrimeJ);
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
  /// <summary>This tick's power ceiling for its move: the move's power for efforts, the pace and its noise for steady riding, and
  /// 1.3 FTP holding a bot's wheel (or the human's, having answered them).</summary>
  public double MoveCapW { get; private set; }
  public WPrimeBalance WPrime { get; }

  internal int FromLane, SwingFromLane;
  internal double LaneCooldownS, RejoiningS; // rejoining: just swung off, looking to slot in at the back of the line it left
  internal bool WantsPast { get; private set; }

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
  static double PaceX(in BotCast.Traits t, double gradePct) => t.FlatPace * PacingFactor(gradePct) + t.ClimbAdd * Math.Clamp((gradePct - 2) / 2, 0, 1);

  /// <summary>The speed cap behind a wheel <paramref name="gapM"/> ahead going <paramref name="leadMps"/>; +inf with no wheel.</summary>
  internal static double SpeedCap(double gapM, double leadMps) {
    if (!(gapM < double.PositiveInfinity)) return double.PositiveInfinity;
    var x = gapM - GapM;
    return Math.Max(0, leadMps + (x >= 0 ? Math.Min(x / CloseS, Math.Sqrt(2 * EnvelopeMps2 * x)) : Math.Max(x / CloseS, -DropBackMps)));
  }

  internal void Step(in BotSight s, double dtS, Random rng) {
    var ftp = Spec.FtpW; var v0 = _phys.SpeedMps; var cda = 1 - s.Saving;
    RejoiningS = Math.Max(0, RejoiningS - dtS); _latchedS = Math.Max(0, _latchedS - dtS);
    Decide(s, dtS, rng);
    if (dtS != _decayDtS) { _decay = Math.Exp(-dtS / NoiseTauS); _decayDtS = dtS; } // Ornstein-Uhlenbeck, unit variance
    _noise = _noise * _decay + Math.Sqrt(1 - _decay * _decay) * Gaussian(rng);
    var pace = PaceX(_t, s.GradePct) * ftp;
    var vCap = SpeedCap(s.LeadGapM, s.LeadSpeedMps);

    double want, cap;
    var steady = Move is Ride or Pull or SwingOff or Recover; // efforts go flat out; steady riding wanders with the noise
    var x = Move switch {
      Pull => Math.Max(pace, PullX * ftp), SwingOff => SwingOffX * ftp, Recover => RecoverX * ftp, Attack => AttackX * ftp,
      Answer => AnswerX * ftp, Sprint => (Spec.Type == BotType.Sprinter ? SprinterSprintX : SprintX) * ftp, _ => pace };
    var sigma = steady ? _t.NoiseSigma : 0;
    cap = x * (1 + NoiseClip * sigma);
    want = x * (1 + sigma * Math.Clamp(_noise, -NoiseClip, NoiseClip));
    if (Move == Ride && s.LeadGapM <= HoldWindowM) {
      // On a wheel: the power that holds it. A bot's wheel is worth digging into W' for; the human's only at the bot's own pace,
      // unless it has answered them.
      if (s.LeadIsBot || _latchedS > 0) cap = HoldX * ftp;
      want = _phys.PowerFor(v0, Math.Max(0, Math.Clamp(vCap, v0 - BrakeMps2 * dtS, v0 + AccelMps2 * dtS)), s.GradePct, dtS, cda);
    }
    MoveCapW = cap;
    var p = Math.Min(want, Math.Min(cap, WPrime.MaxPowerW(dtS)));
    // Never faster than the cap behind the wheel, braking at most 2 m/s2: negative power is the brakes.
    if (vCap < double.PositiveInfinity) p = Math.Min(p, _phys.PowerFor(v0, Math.Max(vCap, v0 - BrakeMps2 * dtS), s.GradePct, dtS, cda));
    _phys.Step(p, s.GradePct, dtS, cda);
    PowerW = Math.Max(p, 0); WPrime.Step(PowerW, dtS); Saving = s.Saving;
    CadenceRpm = PowerW < 0.05 * ftp ? 0 : Math.Clamp(86 + 10 * (PowerW / ftp - 0.7) - 1.5 * s.GradePct, 65, 110);

    // Wanting past the rider ahead: its own pace against the clear-air power at that rider's speed, averaged over 5 s.
    if (s.LineGapM < PassLookM)
      _urgeW += (Math.Clamp(pace - _phys.PowerFor(s.LineSpeedMps, s.LineSpeedMps, s.GradePct, dtS), -UrgeClampW, UrgeClampW) - _urgeW) * dtS / UrgeTauS;
    else _urgeW = 0;
    WantsPast = Move is Attack or Sprint ? s.LineGapM < EscapeM : Move == Ride && _urgeW > PassUrgeW;
  }

  // The moves: a state machine. Moves start only from riding; attacks need the human within 80 m.
  void Decide(in BotSight s, double dtS, Random rng) {
    _leftS -= dtS; _answerCooldownS = Math.Max(0, _answerCooldownS - dtS);
    var f = WPrime.Fraction; var type = Spec.Type;
    switch (Move) {
      case Pull:
        if (s.LineGapM < ClearToPullM) Start(Ride, 0);
        else if (_leftS <= 0) { Start(SwingOff, SwingOffS); SwingFromLane = Lane; }
        return;
      case SwingOff: // once aside (2 s), until the line has gone by, or 20 s; then it rejoins at the back
        if (_leftS <= 0 || _leftS < SwingOffS - 2 && s.NearBehindGapM > LineGoneM) { Start(Ride, 0); RejoiningS = RejoinS; }
        return;
      case Attack: if (_leftS <= 0 || f < CrackAt) SitUp(rng); return;
      case Answer:
        if (s.LineGapM <= OnTheWheelM) { Start(Ride, 0); _latchedS = LatchS; }
        else if (_leftS <= 0 || f < AnswerQuitAt) SitUp(rng);
        return;
      case Sprint: if (!(s.ToFinishM > 0)) SitUp(rng); return;
      case Recover: if (_leftS <= 0 || f > RecoveredAt) Start(Ride, 0); return;
    }
    if (f < CrackAt) { SitUp(rng); return; } // cracked holding a wheel
    if (s.ToFinishM is > 0 and <= SprintM) { Start(Sprint, 0); return; }
    if (type == BotType.Tourer) return;      // tourers make no moves
    if (s.HumanAheadM - DraftModel.BikeLengthM is > 0 and <= PassedWithinM && s.HumanSpeedMps >= SpeedMps + PassedGainMps
        && _answerCooldownS <= 0 && f > AnswerFrom) { // the human has just come past
      _answerCooldownS = AnswerCooldownS;           // one roll per pass
      if (rng.NextDouble() < (type == BotType.Attacker ? 0.7 : type == BotType.Climber && s.GradePct > 2 ? 0.6 : 0.3)) { Start(Answer, AnswerS); return; }
    }
    if (Math.Abs(s.HumanAheadM) <= HumanNearM && f > AttackFrom
        && (type == BotType.Attacker || type == BotType.Climber && s.GradePct >= ClimberAttacksFromPct) && rng.NextDouble() < dtS / AttackEveryS) {
      Start(Attack, 20 + 25 * rng.NextDouble()); return;
    }
    // A wheel sat on for 10 s with clear road ahead: a rouleur always comes through, others 3 times in 10. Not on climbs.
    _wheelS = s.WheelBehindGapM <= WheelBehindM && s.LineGapM > ClearToPullM && s.GradePct < PullBelowGradePct ? _wheelS + dtS : 0;
    if (_wheelS >= WheelForPullS) { _wheelS = 0; if (type == BotType.Rouleur || rng.NextDouble() < 0.3) Start(Pull, 30 + 30 * rng.NextDouble()); }
  }

  void Start(BotMove move, double forS) { Move = move; _leftS = forS; _wheelS = 0; }
  void SitUp(Random rng) { Start(Recover, 30 + 30 * rng.NextDouble()); _latchedS = 0; }

  // Box-Muller: two standard normals per pair of draws; the second is kept for the next call.
  double Gaussian(Random rng) {
    if (!double.IsNaN(_spare)) { var z = _spare; _spare = double.NaN; return z; }
    double r = Math.Sqrt(-2 * Math.Log(1 - rng.NextDouble())), a = 2 * Math.PI * rng.NextDouble();
    _spare = r * Math.Sin(a); return r * Math.Cos(a);
  }
}
