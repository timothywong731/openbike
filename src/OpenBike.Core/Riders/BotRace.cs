using OpenBike.Core.Ghosts;
using OpenBike.Core.Session;
using static OpenBike.Core.Riders.BotType;

namespace OpenBike.Core.Riders;

/// <summary>A rider in "Race the bots": a bot, or the human (<see cref="Id"/> 0, no name).</summary>
/// <param name="FinishS">On the race clock (the human's is their race result); null until they cross the line.</param>
/// <param name="ProgressM">Route progress, laps included.</param>
public readonly record struct RaceEntry(int Id, string Name, double? FinishS, double ProgressM) {
  public bool IsHuman => Id == 0;
}

/// <summary>"Race the bots": a field of 5, 7 or 9 bots with FTPs spread over 0.85-1.15 x the human's and mixed types, on a grid at the
/// start line with the human on the front row. They go at the race's GO (the human's first pedal stroke), race at race pace with every
/// move (attacks, answers, the sprint from 300 m out), and are timed across the line on the race's clock.</summary>
public sealed class BotRace {
  public static readonly int[] FieldSizes = [5, 7, 9];
  const double LowX = 0.85, HighX = 1.15, GridRowM = 2.5, ClearBehindM = 6; // nobody on the main line within 6 m behind the human: the
                                                                             // chase camera sits there
  static readonly BotType[] Mix = [Rouleur, Sprinter, Climber, Attacker, Tourer, Rouleur, Sprinter, Climber, Attacker];
  static readonly Comparison<RaceEntry> ByPlace = static (a, b) =>
    a.FinishS is double x ? b.FinishS is double y ? x.CompareTo(y) : -1 : b.FinishS is null ? b.ProgressM.CompareTo(a.ProgressM) : 1;

  readonly int _size;
  readonly List<RaceEntry> _standings;
  double[] _finishS = [], _wasM = [];
  double _clockS, _wasClockS; bool _started;

  internal BotRace(int fieldSize) {
    if (Array.IndexOf(FieldSizes, fieldSize) < 0) throw new ArgumentException($"a field of {fieldSize} (sizes: {string.Join(", ", FieldSizes)})", nameof(fieldSize));
    _size = fieldSize; _standings = new(fieldSize + 1);
  }

  /// <summary>Everyone in place order: those across the line by time, then the rest by how far they have got. Rebuilt every tick (read it
  /// in the frame you got it).</summary>
  public IReadOnlyList<RaceEntry> Standings => _standings;

  internal void Place(BotPack pack, Profile human, double humanProgressM, Random rng) {
    var x = new double[_size];
    for (int i = 0; i < _size; i++) x[i] = LowX + (HighX - LowX) * i / (_size - 1);
    rng.Shuffle(x); // strength and type mixed
    // Rows 2.5 m apart behind the line, the human in the main line of the front row: the rows within 6 m of them leave the main line free.
    var slots = new List<(int Row, int Lane)>();
    for (int row = 0; slots.Count < _size; row++)
      for (int lane = row * GridRowM >= ClearBehindM ? 0 : 1; lane <= 2 && slots.Count < _size; lane++) slots.Add((row, lane));
    for (int i = 0; i < _size; i++) {
      var spec = BotDirector.Draw(pack, rng, 1);
      for (int tries = 0; spec.Type != Mix[i] && tries < 1000; tries++) spec = BotDirector.Draw(pack, rng, 1);
      var (row, lane) = slots[i];
      pack.Add(spec with { FtpW = x[i] * human.FtpW }, humanProgressM - row * GridRowM, lane).Role = BotRole.Racer;
    }
    _finishS = new double[_size]; Array.Fill(_finishS, double.NaN);
    _wasM = new double[_size]; for (int i = 0; i < _size; i++) _wasM[i] = pack.Bots[i].ProgressM;
    Rank(pack, humanProgressM, null);
  }

  /// <summary>The line for the bots' sprint, set as the race starts (the race's laps x the lap).</summary>
  internal static void Begin(BotPack pack, RaceState race) => pack.RaceFinishM ??= race.Laps * pack.LoopLengthM;

  /// <summary>After the bots have moved: who crossed the line, and when. The clock is the race's: it starts at GO and runs on the wall
  /// clock, as the human's does, and carries on after the human has finished.</summary>
  internal void Step(BotPack pack, in RiderState human, RaceState race, double wallDtS) {
    if (race.Phase == RacePhase.Waiting) return;
    if (_started) _clockS += double.IsFinite(wallDtS) && wallDtS > 0 ? wallDtS : 0; else _started = true;
    var line = pack.RaceFinishM ?? double.PositiveInfinity;
    for (int i = 0; i < _size; i++) {
      var p = pack.Bots[i].ProgressM;
      if (double.IsNaN(_finishS[i]) && p >= line)
        _finishS[i] = p > _wasM[i] ? Math.Clamp(_wasClockS + (line - _wasM[i]) / (p - _wasM[i]) * (_clockS - _wasClockS), _wasClockS, _clockS) : _clockS;
      _wasM[i] = p;
    }
    _wasClockS = _clockS;
    Rank(pack, human.ProgressM, race.Phase == RacePhase.Finished ? race.Result?.TimeS : null);
  }

  void Rank(BotPack pack, double humanProgressM, double? humanFinishS) {
    _standings.Clear();
    _standings.Add(new(0, "", humanFinishS, humanProgressM));
    for (int i = 0; i < _size; i++) {
      var b = pack.Bots[i];
      _standings.Add(new(b.Id, b.Spec.Name, double.IsNaN(_finishS[i]) ? null : _finishS[i], b.ProgressM));
    }
    _standings.Sort(ByPlace);
  }
}
