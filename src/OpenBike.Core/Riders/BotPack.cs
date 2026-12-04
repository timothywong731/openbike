using OpenBike.Core.Physics;
using OpenBike.Core.World;

namespace OpenBike.Core.Riders;

/// <summary>The computer riders on the route, with the human among them: draft, spacing and lanes.
/// <para>Bots ride route progress on a closed loop of <see cref="LoopLengthM"/> (an out-and-back route rides as a loop too), in the
/// lanes +1.5 m (the main line), +0.75 m and 0.0 m left of the centreline. Their bodies never overlap: the spacing law keeps 2 m
/// behind a wheel, a lane change needs room, and as a last resort a bot never moves into the one ahead in its line.</para>
/// <para>The human is never capped and never blocked: <see cref="HumanLateralM"/> steers them out round a slower rider when there is
/// room, and otherwise they ride straight through. <see cref="Step"/> allocates nothing.</para></summary>
public sealed class BotPack {
  public const int MaxBots = 24;
  const double MainLineM = 1.5, LaneWidthM = 0.75, LaneRateMps = LaneWidthM / 1.0, LaneCooldownS = 5;
  const double BodyM = 0.6;        // two body half-widths of 0.3 m: closer than this side by side, they touch
  const double NearLineM = 1.0;    // beside: in its line or the next
  const double ClampGapM = 0.1;    // the last resort between bots in a line, wheel to wheel
  const double MergeAheadM = 0.5, MergeBehindS = 2; // slotting in: room ahead, and 2 m behind plus 2 s of any closing speed
  const double HumanSlowerAheadM = 6, HumanOnWheelM = 10, HumanSettleS = 3;
  const double LookAheadM = 100, LookBehindM = 50; // nothing further away matters to a bot this tick (a 2 m/s2 stop from 20 m/s is 100 m)
  static double Bike => DraftModel.BikeLengthM;
  static readonly string[] MoveNames = ["ride", "pull", "swing-off", "attack", "answer", "sprint", "recover"];

  readonly List<BotRider> _bots = new(MaxBots);
  readonly RiderState[] _work = new RiderState[MaxBots + 1], _states = new RiderState[MaxBots + 1]; // bots, then the human
  readonly RiderState[] _near = new RiderState[MaxBots + 1]; // the riders within draft range ahead of the bot looking
  readonly double[] _toY = new double[MaxBots + 1];          // where each rider is heading across the road
  readonly double[] _at = new double[MaxBots + 1];           // each rider's progress on the loop, in [0, loop length)
  readonly int[] _order = new int[MaxBots + 1]; int _orderCount; // riders in order along the loop: kept from tick to tick
  readonly List<BotView> _views = new(MaxBots);
  readonly Random _rng; readonly PhysicsConstants _pc = new();
  BotSight _sight; double _botAheadM;
  RiderState _human; bool _humanOn; int _humanLane; double _humanCooldownS;
  int _nextId = 1, _stateCount, _version, _viewsVersion = -1;

  public BotPack(RoutePlan route, double loopLengthM, int seed) {
    if (!(loopLengthM > 0) || !double.IsFinite(loopLengthM)) throw new ArgumentOutOfRangeException(nameof(loopLengthM));
    Route = route; LoopLengthM = loopLengthM; _rng = new Random(seed);
  }

  public RoutePlan Route { get; }
  public double LoopLengthM { get; }
  /// <summary>The race finish as route progress (laps included), or null when not racing: bots sprint for it from 300 m out.</summary>
  public double? RaceFinishM { get; set; }
  public IReadOnlyList<BotRider> Bots => _bots;
  /// <summary>Bots and the human as of the last <see cref="Step"/>, in order along the loop (for <see cref="DraftModel"/>).</summary>
  public ReadOnlySpan<RiderState> States => _states.AsSpan(0, _stateCount);
  public double HumanSaving { get; private set; }
  /// <summary>Where the human rides across the road: the pack steers them (main line by default).</summary>
  public double HumanLateralM { get; private set; } = MainLineM;

  public static double LaneOffsetM(int lane) => MainLineM - LaneWidthM * lane;

  /// <param name="lane">0 = the main line (+1.5 m), 1 = +0.75 m, 2 = 0.0 m.</param>
  public BotRider Add(BotSpec spec, double progressM, int lane, double speedMps = 0) {
    if (_bots.Count >= MaxBots) throw new InvalidOperationException($"at most {MaxBots} bots");
    ArgumentOutOfRangeException.ThrowIfLessThan(lane, 0); ArgumentOutOfRangeException.ThrowIfGreaterThan(lane, 2);
    if (!double.IsFinite(progressM) || !(speedMps >= 0) || !double.IsFinite(speedMps) || !(spec.FtpW > 0) || !(spec.WeightKg > 0))
      throw new ArgumentException($"bad bot {spec.Name}: progress {progressM}, speed {speedMps}, FTP {spec.FtpW}, weight {spec.WeightKg}");
    var y = LaneOffsetM(lane);
    foreach (var o in _bots)
      if (Math.Abs(Wrap(o.ProgressM - progressM)) < Bike && Math.Abs(o.LateralM - y) < BodyM) throw new ArgumentException($"{spec.Name} would overlap {o.Spec.Name}");
    var b = new BotRider(_nextId++, spec, progressM, y, lane, speedMps, _pc);
    _bots.Add(b); _version++;
    return b;
  }

  public void Remove(int id) {
    for (int i = 0; i < _bots.Count; i++) if (_bots[i].Id == id) { _bots.RemoveAt(i); _version++; return; }
  }

  /// <param name="human">The human on the route (Dir +1); any other Dir rides with the pack but gives and takes no draft.</param>
  /// <param name="gradeAt">The road grade in percent at a route progress in [0, loop length).</param>
  public void Step(double dtS, in RiderState human, Func<double, double> gradeAt) {
    if (!(dtS > 0) || !double.IsFinite(dtS)) return;
    _version++;
    int n = _bots.Count;
    for (int i = 0; i < n; i++) Sync(i, _bots[i]);
    _humanOn = human.Dir == 1;
    _work[n] = human with { LateralM = HumanLateralM }; _at[n] = Mod(human.ProgressM);
    SteerHuman(n, dtS);
    _work[n] = _human = human with { LateralM = HumanLateralM }; _toY[n] = LaneOffsetM(_humanLane);
    for (int i = 0; i < n; i++) StepBot(i, n, dtS, gradeAt);
    HumanSaving = DraftModel.Saving(_work.AsSpan(0, n + 1), _human, LoopLengthM);

    _stateCount = n + 1;
    if (_orderCount != _stateCount) { for (int i = 0; i < _stateCount; i++) _order[i] = i; _orderCount = _stateCount; }
    for (int i = 1; i < _stateCount; i++) { // insertion sort along the loop: nearly sorted already
      int x = _order[i], j = i - 1;
      for (; j >= 0 && _at[_order[j]] > _at[x]; j--) _order[j + 1] = _order[j];
      _order[j + 1] = x;
    }
    for (int r = 0; r < _stateCount; r++) _states[r] = _work[_order[r]];
  }

  /// <summary>For the game: one view per bot. Built when read, once per change (a view is a record, so that allocates).</summary>
  public IReadOnlyList<BotView> Views {
    get {
      if (_viewsVersion != _version) {
        _views.Clear();
        foreach (var b in _bots)
          _views.Add(new(b.Id, b.Spec.Name, b.Spec.Jersey, b.ProgressM, b.LateralM, b.SpeedMps, b.CadenceRpm, b.PowerW / b.Spec.WeightKg, MoveNames[(int)b.Move]));
        _viewsVersion = _version;
      }
      return _views;
    }
  }

  void Sync(int i, BotRider b) {
    _work[i] = new(b.Id, b.ProgressM, b.LateralM, b.SpeedMps, 1); _at[i] = Mod(b.ProgressM); _toY[i] = LaneOffsetM(b.Lane);
  }
  double Wrap(double d) => d - LoopLengthM * Math.Floor(d / LoopLengthM + 0.5); // to the nearer way round the loop
  double Mod(double p) => p - LoopLengthM * Math.Floor(p / LoopLengthM);
  // How far rider j is ahead of rider i (behind if negative), the nearer way round the loop.
  double Ahead(int j, int i) { var d = _at[j] - _at[i]; return d >= LoopLengthM / 2 ? d - LoopLengthM : d < -LoopLengthM / 2 ? d + LoopLengthM : d; }

  void StepBot(int i, int n, double dtS, Func<double, double> gradeAt) {
    var b = _bots[i];
    var grade = gradeAt(_at[i]);
    Look(i, n, b, double.IsFinite(grade) ? grade : 0);
    b.Step(_sight, dtS, _rng);
    // Along the route, but never into the bot ahead in its line: a last resort, as the spacing law keeps 2 m.
    b.ProgressM = Math.Max(b.ProgressM, Math.Min(b.ProgressM + b.SpeedMps * dtS, b.ProgressM + _botAheadM - Bike - ClampGapM));
    Sync(i, b);
    ChooseLane(i, n, b, dtS);
    MoveSideways(i, n, b, dtS);
    Sync(i, b);
  }

  // What bot i sees: one pass over the riders (bots already stepped this tick are where they now are).
  void Look(int i, int n, BotRider b, double grade) {
    ref readonly var me = ref _work[i];
    double L = LoopLengthM, half = L / 2, at = _at[i], y = me.LateralM, reach = Bike + DraftModel.RangeM;
    var rejoining = b.RejoiningS > 0 && b.Move == BotMove.Ride && b.Lane > 0 && y == LaneOffsetM(b.Lane);
    var kerbY = LaneOffsetM(b.Lane - 1);
    double line = double.PositiveInfinity, lineV = 0, behind = double.PositiveInfinity, near = double.PositiveInfinity, botAhead = double.PositiveInfinity;
    double back = double.PositiveInfinity, backV = 0; bool lineBot = false, backBot = false; int k = 0;
    for (int j = 0; j <= n; j++) {
      if (j == i || j == n && !_humanOn) continue;
      var d = _at[j] - at; if (d >= half) d -= L; else if (d < -half) d += L; // the nearer way round the loop
      if (d > LookAheadM || d < -LookBehindM) continue;
      ref readonly var o = ref _work[j];
      if (d > 0 && d < reach) _near[k++] = o;
      var dy = Math.Abs(o.LateralM - y);
      if (dy < BodyM) {
        if (d > 0) { if (d < line) { line = d; lineV = o.SpeedMps; lineBot = j < n; } if (j < n && d < botAhead) botAhead = d; }
        else if (-d < behind) behind = -d;
      }
      if (dy < NearLineM && d <= 0 && -d < near) near = -d;
      // Rejoining: the rearmost rider of the line beside, from just behind to a little ahead, is the wheel to slot in behind.
      if (rejoining && Math.Abs(o.LateralM - kerbY) < BodyM && d > -(Bike + BotRider.GapM) && d <= Bike + BotRider.HoldWindowM && d < back) {
        back = d; backV = o.SpeedMps; backBot = j < n;
      }
    }
    _sight.GradePct = grade;
    _sight.Saving = DraftModel.Saving(_near.AsSpan(0, k), me, L);
    _sight.LineGapM = line - Bike; _sight.LineSpeedMps = lineV;
    var useBack = back < double.PositiveInfinity && BotRider.SpeedCap(back - Bike, backV) < BotRider.SpeedCap(line - Bike, lineV);
    _sight.LeadGapM = (useBack ? back : line) - Bike; _sight.LeadSpeedMps = useBack ? backV : lineV; _sight.LeadIsBot = useBack ? backBot : lineBot;
    _sight.WheelBehindGapM = behind - Bike; _sight.NearBehindGapM = near - Bike;
    _sight.HumanAheadM = _humanOn ? Ahead(n, i) : double.NaN; _sight.HumanSpeedMps = _human.SpeedMps;
    _sight.ToFinishM = RaceFinishM is double f ? f - b.ProgressM : double.PositiveInfinity;
    _botAheadM = botAhead;
  }

  void ChooseLane(int i, int n, BotRider b, double dtS) {
    b.LaneCooldownS = Math.Max(0, b.LaneCooldownS - dtS);
    if (b.LateralM != LaneOffsetM(b.Lane)) return; // still moving across
    var free = b.LaneCooldownS <= 0; int to = -1;
    switch (b.Move) {
      case BotMove.SwingOff: // one lane aside, outwards if there is room
        if (b.Lane == b.SwingFromLane) to = FirstClear(i, n, b.Lane + 1, b.Lane - 1, BotRider.GapM, BotRider.GapM, false);
        break;
      case BotMove.Answer:   // into the human's line, behind them
        if (_humanOn && _humanLane != b.Lane) to = FirstClear(i, n, b.Lane + Math.Sign(_humanLane - b.Lane), -1, MergeAheadM, BotRider.GapM, false);
        break;
      default:
        if (b.WantsPast && (free || b.Move != BotMove.Ride)) to = FirstClear(i, n, b.Lane + 1, b.Lane - 1, BotRider.PassLookM, BotRider.GapM, false);
        else if (b.Move == BotMove.Ride && b.Lane > 0 && free) to = FirstClear(i, n, b.Lane - 1, -1, MergeAheadM, BotRider.GapM, true); // keep left
        break;
    }
    if (to < 0) return;
    if (to < b.Lane) b.RejoiningS = 0;
    b.FromLane = b.Lane; b.Lane = to; b.LaneCooldownS = LaneCooldownS;
  }

  int FirstClear(int i, int n, int lane, int orElse, double aheadM, double behindM, bool slowerAheadBlocks) =>
    Clear(i, n, lane, aheadM, behindM, slowerAheadBlocks) ? lane : Clear(i, n, orElse, aheadM, behindM, slowerAheadBlocks) ? orElse : -1;

  // Whether rider i (a bot, or the human at n) has room to move into a lane: nobody in it or crossing it from aheadM in front to
  // behindM (plus 2 s of closing speed) behind, nor, if asked, a slower rider within 8 m ahead.
  bool Clear(int i, int n, int lane, double aheadM, double behindM, bool slowerAheadBlocks) {
    if (lane is < 0 or > 2) return false;
    ref readonly var me = ref _work[i]; var y = LaneOffsetM(lane);
    for (int j = 0; j <= n; j++) {
      if (j == i || j == n && !_humanOn) continue;
      ref readonly var o = ref _work[j];
      if (Math.Max(o.LateralM, _toY[j]) <= y - BodyM || Math.Min(o.LateralM, _toY[j]) >= y + BodyM) continue; // not in it, not crossing it
      var d = Ahead(j, i);
      if (d > 0 ? d < Bike + aheadM || slowerAheadBlocks && d < Bike + BotRider.PassLookM && o.SpeedMps < me.SpeedMps
                : -d < Bike + behindM + Math.Max(0, o.SpeedMps - me.SpeedMps) * MergeBehindS) return false;
    }
    return true;
  }

  // One lane per second; if a bot is in the way, turn back to the lane it came from.
  void MoveSideways(int i, int n, BotRider b, double dtS) {
    var y = LaneOffsetM(b.Lane); var step = LaneRateMps * dtS;
    if (b.LateralM == y) return;
    var ny = Math.Abs(y - b.LateralM) <= step ? y : b.LateralM + Math.Sign(y - b.LateralM) * step;
    for (int j = 0; j < n; j++)
      if (j != i && Math.Abs(Ahead(j, i)) < Bike && Math.Abs(_work[j].LateralM - ny) < BodyM) {
        (b.Lane, b.FromLane) = (b.FromLane, b.Lane); return;
      }
    b.LateralM = ny;
  }

  // The human: out one lane round a slower rider within 6 m ahead if there is room (else straight through), back to the main line
  // once clear, one lane per second. Nothing here ever slows them.
  void SteerHuman(int n, double dtS) {
    _humanCooldownS = Math.Max(0, _humanCooldownS - dtS);
    ref readonly var h = ref _work[n];
    if (!_humanOn) _humanLane = 0;
    else if (HumanLateralM == LaneOffsetM(_humanLane)) {
      double ahead = double.PositiveInfinity, aheadV = 0;
      for (int j = 0; j < n; j++) {
        var d = Ahead(j, n);
        if (d > 0 && d < ahead && Math.Abs(_work[j].LateralM - h.LateralM) < BodyM) { ahead = d; aheadV = _work[j].SpeedMps; }
      }
      var gap = ahead - Bike;
      if (gap < HumanSlowerAheadM && aheadV < h.SpeedMps) {
        if (Clear(n, n, _humanLane + 1, HumanSlowerAheadM, BotRider.GapM, false)) { _humanLane++; _humanCooldownS = HumanSettleS; }
      } else if (gap > HumanOnWheelM && _humanCooldownS <= 0 && Clear(n, n, _humanLane - 1, HumanSlowerAheadM, BotRider.GapM, false)) {
        _humanLane--; _humanCooldownS = HumanSettleS;
      }
    }
    var y = LaneOffsetM(_humanLane); var step = LaneRateMps * dtS;
    HumanLateralM = Math.Abs(y - HumanLateralM) <= step ? y : HumanLateralM + Math.Sign(y - HumanLateralM) * step;
  }
}
