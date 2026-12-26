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
  const double MainLineM = 1.5, LaneWidthM = 0.75, LaneRateMps = LaneWidthM / 1.0;
  const double LaneEveryS = 5, EffortLaneEveryS = 2; // between a bot's lane changes: riding, and in an effort
  const double BodyM = 0.6;        // two body half-widths of 0.3 m: closer than this side by side, they touch
  const double ClampGapM = 0.1;    // the last resort between bots in a line, wheel to wheel
  const double MergeAheadM = 0.5, MergeBehindS = 2, MergeClosingS = 20; // slotting in: room ahead and behind, and not onto a slower wheel
  // The human: out round a rider only when about to reach it (inside 0.5 m plus 2 s of the closing speed), into a lane with 6 m clear
  // ahead plus 2 s of closing on anyone slower. Back towards the main line with no wheel within 10 m in their own, slotting in behind a
  // wheel with 0.5 m of room plus 8 s of any closing speed (settling in, then out again, would take about that): so they pass a
  // strung-out line in one go, and sit back in behind a group they came up on too fast. At least 1 s between changes, 3 s before heading
  // back in.
  const double HumanRoomM = 0.5, HumanReachS = 2, HumanClearM = 6, HumanBackClosingS = 8, HumanOnWheelM = 10, HumanSteerS = 1, HumanSettleS = 3;
  const double HumanMovingMps = 1; // slower (stopped at the roadside), the human stays where they are across the road
  const double LookAheadM = 100, LookBehindM = 50; // nothing further away matters to a bot this tick (a 2 m/s2 stop from 20 m/s is 100 m)
  static double Bike => DraftModel.BikeLengthM;
  static readonly string[] MoveNames = ["ride", "pull", "swing-off", "attack", "answer", "sprint", "recover"];

  readonly List<BotRider> _bots = new(MaxBots);
  readonly RiderState[] _work = new RiderState[MaxBots + 1], _states = new RiderState[MaxBots + 1]; // bots, then the human
  readonly RiderState[] _near = new RiderState[MaxBots + 1]; // the riders within draft range ahead of the bot looking
  readonly double[] _toY = new double[MaxBots + 1];          // where each rider is heading across the road
  readonly double[] _at = new double[MaxBots + 1];           // each rider's progress on the loop, in [0, loop length)
  // Everyone as they were at the start of the tick: what bots see. Seeing a wheel after it has moved this tick would put that frame's
  // length into the gap, and every millisecond of frame jitter into the follower's speed and power.
  readonly RiderState[] _start = new RiderState[MaxBots + 1]; readonly double[] _atStart = new double[MaxBots + 1];
  readonly double[] _heading = new double[MaxBots + 1]; // each rider's route heading at the start of the tick (HeadingAt)
  readonly int[] _order = new int[MaxBots + 1]; int _orderCount; // riders in order along the loop: kept from tick to tick
  readonly List<BotView> _views = new(MaxBots);
  readonly Random _rng; readonly PhysicsConstants _pc;
  BotSight _sight; double _botAheadM;
  RiderState _human; bool _humanOn; int _humanLane; double _humanSinceS = 1e9;
  int _nextId = 1, _stateCount, _version, _viewsVersion = -1;

  /// <param name="pc">The ride's physics (the human's); null = the defaults.</param>
  public BotPack(RoutePlan route, double loopLengthM, int seed, PhysicsConstants? pc = null) {
    if (!(loopLengthM > 0) || !double.IsFinite(loopLengthM)) throw new ArgumentOutOfRangeException(nameof(loopLengthM));
    _half = route.Loop ? loopLengthM / 2 : double.PositiveInfinity;
    Route = route; LoopLengthM = loopLengthM; _rng = new Random(seed); _pc = pc ?? new();
  }

  public RoutePlan Route { get; }
  public double LoopLengthM { get; }
  readonly double _half; // Open routes never wrap. Compare already-normalised positions without dividing per rider pair.
  /// <summary>The route's heading (rad, as RouteTrack.Sample's) at a route progress in [0, loop length). Two riders whose headings differ
  /// by more than 90 degrees are either side of a hairpin, across the road from each other: neither drafts the other, and neither steers
  /// the human. Null: the whole route runs one way.</summary>
  public Func<double, double>? HeadingAt { get; init; }
  /// <summary>The race finish as route progress (laps included), or null when not racing: bots sprint for it from 300 m out. A bot that
  /// started ahead of the line has its finish that much further on (BotRace).</summary>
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
    var b = new BotRider(_nextId++, spec, progressM, y, lane, speedMps, _pc, _rng);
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
    if (HeadingAt is { } heading) for (int i = 0; i <= n; i++) _heading[i] = heading(_at[i]);
    SteerHuman(n, dtS);
    _work[n] = _human = human with { LateralM = HumanLateralM }; _toY[n] = LaneOffsetM(_humanLane);
    Array.Copy(_work, _start, n + 1); Array.Copy(_at, _atStart, n + 1);
    for (int i = 0; i < n; i++) StepBot(i, n, dtS, gradeAt);
    int k = 0; // the human's draft: from the bots going their way
    for (int j = 0; j < n; j++) if (!Apart(n, j)) _near[k++] = _work[j];
    HumanSaving = DraftModel.Saving(_near.AsSpan(0, k), _human, Route.Loop ? LoopLengthM : 0);

    _stateCount = n + 1;
    if (_orderCount != _stateCount) { for (int i = 0; i < _stateCount; i++) _order[i] = i; _orderCount = _stateCount; }
    for (int i = 1; i < _stateCount; i++) { // insertion sort along the loop: nearly sorted already
      int x = _order[i], j = i - 1;
      for (; j >= 0 && _at[_order[j]] > _at[x]; j--) _order[j + 1] = _order[j];
      _order[j + 1] = x;
    }
    for (int r = 0; r < _stateCount; r++) _states[r] = _work[_order[r]];
  }

  /// <summary>For the game: one view per bot. A view is a record, so reading this after a <see cref="Step"/> allocates one per bot
  /// (later reads in the same tick get the same list): read it at most once a frame. <see cref="Bots"/> reads without allocating.</summary>
  public IReadOnlyList<BotView> Views {
    get {
      if (_viewsVersion != _version) {
        _views.Clear();
        foreach (var b in _bots) {
          if (!Route.Loop && (b.ProgressM < 0 || b.ProgressM > LoopLengthM)) continue;
          _views.Add(new(b.Id, b.Spec.Name, b.Spec.Jersey, b.ProgressM, b.LateralM, b.SpeedMps, b.CadenceRpm, b.PowerW / b.Spec.WeightKg, MoveNames[(int)b.Move]));
        }
        _viewsVersion = _version;
      }
      return _views;
    }
  }

  void Sync(int i, BotRider b) {
    _work[i] = new(b.Id, b.ProgressM, b.LateralM, b.SpeedMps, 1); _at[i] = Mod(b.ProgressM); _toY[i] = LaneOffsetM(b.Lane);
  }
  internal double Wrap(double d) => Route.Loop ? d - LoopLengthM * Math.Floor(d / LoopLengthM + 0.5) : d; // to the nearer way round the loop
  double Mod(double p) => Route.Loop ? p - LoopLengthM * Math.Floor(p / LoopLengthM) : p;
  // How far rider j is ahead of rider i (behind if negative), the nearer way round the loop.
  double Ahead(int j, int i) { var d = _at[j] - _at[i]; return d >= _half ? d - LoopLengthM : d < -_half ? d + LoopLengthM : d; }
  // Riders i and j heading more than 90 degrees apart (HeadingAt): either side of a hairpin, so no draft and no steering between them. A
  // square corner is not one, whatever the rounding (cos 270 degrees is -2e-16).
  bool Apart(int i, int j) => HeadingAt is not null && Math.Cos(_heading[i] - _heading[j]) < -1e-9;

  void StepBot(int i, int n, double dtS, Func<double, double> gradeAt) {
    var b = _bots[i];
    var grade = gradeAt(_at[i]);
    Look(i, n, b, double.IsFinite(grade) ? grade : 0);
    b.Step(_sight, dtS, _rng);
    // Along the route, but never into the bot ahead in its line: a last resort, as the spacing law keeps 2 m.
    b.ProgressM = Math.Max(b.ProgressM, Math.Min(b.ProgressM + b.SpeedMps * dtS, b.ProgressM + _botAheadM - Bike - ClampGapM));
    Sync(i, b);
    PickLane(i, n, b);
    MoveSideways(i, n, b, dtS);
    Sync(i, b);
  }

  // What bot i sees: one pass over the riders as they were at the start of the tick. Only the last-resort clamp looks at where the bots
  // already stepped this tick now are.
  void Look(int i, int n, BotRider b, double grade) {
    ref readonly var me = ref _start[i];
    double L = LoopLengthM, half = _half, at = _atStart[i], y = me.LateralM, reach = Bike + DraftModel.RangeM;
    var rejoining = b.RejoiningS > 0 && b.Lane > 0 && y == LaneOffsetM(b.Lane);
    var kerbY = LaneOffsetM(b.Lane - 1); var leftY = b.Move == BotMove.SwingOff ? LaneOffsetM(b.LeftLane) : double.NaN;
    double line = double.PositiveInfinity, lineV = 0, behind = double.PositiveInfinity, left = double.PositiveInfinity, botAhead = double.PositiveInfinity;
    double back = double.PositiveInfinity, backV = 0; bool lineBot = false, backBot = false; int k = 0;
    for (int j = 0; j <= n; j++) {
      if (j == i || j == n && !_humanOn) continue;
      var d = _atStart[j] - at; if (d >= half) d -= L; else if (d < -half) d += L;
      if (d > LookAheadM || d < -LookBehindM) continue;
      ref readonly var o = ref _start[j];
      if (j < n && Math.Abs(_work[j].LateralM - y) < BodyM) { // the bot ahead in its line, where it is now
        var now = _at[j] - at; if (now >= half) now -= L; else if (now < -half) now += L;
        if (now > 0 && now < botAhead) botAhead = now;
      }
      if (d > 0 && d < reach && !Apart(i, j)) _near[k++] = o;
      var dy = Math.Abs(o.LateralM - y);
      if (dy < BodyM) {
        if (d > 0) { if (d < line) { line = d; lineV = o.SpeedMps; lineBot = j < n; } }
        else if (-d < behind) behind = -d;
      } else if (d > 0 && d < line && j < n && b.Role == BotRole.Follower && _bots[j].Role == BotRole.Pacer) {
        line = d; lineV = o.SpeedMps; lineBot = true; // a pace-group rider stays behind its pacer, whichever lane either is in
      }
      if (d <= 0 && Math.Abs(o.LateralM - leftY) < BodyM && -d < left) left = -d; // still behind it in the line it swung off
      // Rejoining: the rearmost rider of the line beside, from just behind to a little ahead, is the wheel to slot in behind.
      if (rejoining && Math.Abs(o.LateralM - kerbY) < BodyM && d > -(Bike + BotRider.WheelGapM) && d <= Bike + BotRider.HoldWindowM && d < back) {
        back = d; backV = o.SpeedMps; backBot = j < n;
      }
    }
    _sight.GradePct = grade;
    _sight.Saving = DraftModel.Saving(_near.AsSpan(0, k), me, Route.Loop ? LoopLengthM : 0);
    _sight.LineGapM = line - Bike; _sight.LineSpeedMps = lineV; _sight.LineIsBot = lineBot;
    _sight.BackGapM = back - Bike; _sight.BackSpeedMps = backV; _sight.BackIsBot = backBot;
    _sight.BehindGapM = behind - Bike; _sight.LeftLineBehindM = left - Bike;
    _sight.HumanAheadM = _humanOn ? Ahead(n, i) : double.NaN; _sight.HumanSpeedMps = _human.SpeedMps;
    _sight.ToFinishM = RaceFinishM is double f ? f + b.GridAheadM - b.ProgressM : double.PositiveInfinity;
    _botAheadM = botAhead;
  }

  void PickLane(int i, int n, BotRider b) {
    if (b.LateralM != LaneOffsetM(b.Lane)) return; // still moving across
    var effort = b.Move is BotMove.Attack or BotMove.Sprint; int to = -1;
    switch (b.Move) {
      case BotMove.SwingOff: // one lane aside, outwards if there is room
        if (b.Lane == b.LeftLane) to = FirstClear(i, n, b.Lane + 1, b.Lane - 1, BotRider.WheelGapM, BotRider.WheelGapM, 0);
        break;
      case BotMove.Answer:   // into the human's line, behind them
        if (_humanOn && _humanLane != b.Lane) to = FirstClear(i, n, b.Lane + Math.Sign(_humanLane - b.Lane), -1, MergeAheadM, BotRider.WheelGapM, 0);
        break;
      default:
        if (b.LaneSinceS < (effort ? EffortLaneEveryS : LaneEveryS)) break;
        if (b.WantsOut) to = FirstClear(i, n, b.Lane + 1, b.Lane - 1, BotRider.OvertakeClearM, BotRider.WheelGapM, 0); // out to pass
        else if (b.Move == BotMove.Ride && b.Lane > 0) to = FirstClear(i, n, b.Lane - 1, -1, MergeAheadM, BotRider.WheelGapM, MergeClosingS); // keep left
        break;
    }
    if (to < 0) return;
    if (to < b.Lane) b.RejoiningS = 0;
    b.FromLane = b.Lane; b.Lane = to; b.LaneSinceS = 0;
  }

  int FirstClear(int i, int n, int lane, int orElse, double aheadM, double behindM, double closingS) =>
    Clear(i, n, lane, aheadM, behindM, closingS) ? lane : Clear(i, n, orElse, aheadM, behindM, closingS) ? orElse : -1;

  // Whether rider i (a bot, or the human at n) has room to move into a lane: nobody in it or crossing it from aheadM in front (plus
  // closingS of closing speed on anyone slower) to behindM behind (plus 2 s of the closing speed of anyone faster).
  bool Clear(int i, int n, int lane, double aheadM, double behindM, double closingS) {
    if (lane is < 0 or > 2) return false;
    ref readonly var me = ref _work[i]; var y = LaneOffsetM(lane);
    for (int j = 0; j <= n; j++) {
      if (j == i || j == n && !_humanOn || i == n && Apart(i, j)) continue; // the human isn't steered by a rider across a hairpin
      ref readonly var o = ref _work[j];
      if (Math.Max(o.LateralM, _toY[j]) <= y - BodyM || Math.Min(o.LateralM, _toY[j]) >= y + BodyM) continue; // not in it, not crossing it
      var d = Ahead(j, i);
      if (d > 0 ? d < Bike + aheadM + Math.Max(0, me.SpeedMps - o.SpeedMps) * closingS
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

  // The human: out a lane (either side) round a rider they are about to reach if there is room, else straight through; back towards the
  // main line once no wheel is near and there is room. One lane per second. Nothing here ever slows them.
  void SteerHuman(int n, double dtS) {
    _humanSinceS += dtS;
    ref readonly var h = ref _work[n];
    if (!_humanOn) _humanLane = 0;
    else if (h.SpeedMps <= HumanMovingMps) return; // stopped: no steering, no sliding back
    else if (HumanLateralM == LaneOffsetM(_humanLane)) {
      double ahead = double.PositiveInfinity, aheadV = 0;
      for (int j = 0; j < n; j++) {
        var d = Ahead(j, n);
        if (d > 0 && d < ahead && Math.Abs(_work[j].LateralM - h.LateralM) < BodyM && !Apart(n, j)) { ahead = d; aheadV = _work[j].SpeedMps; }
      }
      // On a wheel the speeds wobble about each other, and the gap with them: that is drafting. Only a real closing steers them out.
      var gap = ahead - Bike; var closing = h.SpeedMps - aheadV;
      if (closing > 0 && gap < HumanRoomM + closing * HumanReachS) {
        if (_humanSinceS >= HumanSteerS && FirstClear(n, n, _humanLane + 1, _humanLane - 1, HumanClearM, BotRider.WheelGapM, HumanReachS) is var to and >= 0) {
          _humanLane = to; _humanSinceS = 0;
        }
      } else if (_humanLane > 0 && gap > HumanOnWheelM && _humanSinceS >= HumanSettleS && Clear(n, n, _humanLane - 1, MergeAheadM, BotRider.WheelGapM, HumanBackClosingS)) {
        _humanLane--; _humanSinceS = 0;
      }
    }
    var y = LaneOffsetM(_humanLane); var step = LaneRateMps * dtS;
    HumanLateralM = Math.Abs(y - HumanLateralM) <= step ? y : HumanLateralM + Math.Sign(y - HumanLateralM) * step;
  }
}
