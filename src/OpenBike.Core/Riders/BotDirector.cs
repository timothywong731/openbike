using OpenBike.Core.Diagnostics;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Physics;
using OpenBike.Core.Session;
using OpenBike.Core.World;

namespace OpenBike.Core.Riders;

/// <summary>Computer riders on a ride: none, a pace group, company out on the road, or a race (AppSettings.BotMode).</summary>
public enum BotMode { Off, Group, Company, Race }

public static class BotModes {
  /// <summary>Case-insensitive name; null, blank or unknown is <see cref="BotMode.Off"/> (unknown is logged).</summary>
  public static BotMode Parse(string? s) {
    if (string.IsNullOrWhiteSpace(s)) return BotMode.Off;
    foreach (var m in Enum.GetValues<BotMode>()) if (m.ToString().Equals(s.Trim(), StringComparison.OrdinalIgnoreCase)) return m;
    DiagLog.Write($"unknown bot mode '{s}', riding without bots");
    return BotMode.Off;
  }

  /// <summary>The ride's sidecar flag: "off" | "group" | "company" | "race".</summary>
  public static string Flag(BotMode m) => m.ToString().ToLowerInvariant();
}

/// <summary>Runs the computer riders for one ride, in one of three modes, on the ride's route (bots never leave it):
/// <list type="bullet">
/// <item>Group: a pace group (<see cref="PaceGroup"/>), placed at the start.</item>
/// <item>Company: small groups out on the road around the human at about their level, coming and going out of sight.</item>
/// <item>Race: a field to race (<see cref="BotRace"/>), on the grid at the start.</item>
/// </list>
/// A bot never appears or vanishes in view: after the start, bots are added and removed only more than <see cref="UnseenM"/> from the
/// human in a straight line. Off the route the human gets no draft, the bots carry on, and no new company comes until they are back on it.</summary>
public sealed class BotDirector {
  /// <summary>The game draws bots to 600 m from the camera (PackRender.DrawM, fading from 540 m): 40 m more, so none pops.</summary>
  public const double UnseenM = 640;
  // Company. Keep 6 bots keeping the human company, in groups of 2-5 (a fifth of them alone): 70 % come from ahead at 0.85-0.95 x the
  // human's level, 30 % from behind at 1.05-1.15 x, out of sight 650-1,500 m ahead or 650-900 m behind along the route (ruling R4).
  const int Keep = 6; const double SingleShare = 0.2, AheadShare = 0.7;
  const double SpawnFromM = 650, SpawnAheadToM = 1500, SpawnBehindToM = 900, StartFromM = 30; // at the start nothing is in view yet
  const double FirstFromM = 40, FirstToM = 200; // the first group of all: up the road, in view
  const double RowM = 4, ClearM = 30, SpawnMps = 8; // a group in single file 4 m apart, 30 m clear of anyone, rolling at 8 m/s
  // On its way. Riding at the human's sort of effort, a group 10 % weaker closes at a few tenths of a m/s: from 650 m that is half an hour.
  // So a new group rides steady (no moves, no digging in for a wheel, never into its W'): ahead, at 0.6 x its pace, rising smoothly to
  // its own pace as the human comes from 300 m to 50 m of it; behind, at 1.35 x (no more than 0.95 FTP), so it comes up to them. Once
  // the human is within 50 m, or it has spent 3 minutes within 300 m without them gaining on it (so a group they can't catch doesn't
  // hang there), the whole group rides as it likes. Its pace never changes faster than 5 % a second.
  const double MeetM = 50, RampFromM = 300, StallMeetS = 180, ArriveAheadX = 0.6, ArriveBehindX = 1.35, GlidePerS = 0.05;
  // After that it keeps the human company while it is within 200 m ahead (in view) or 100 m behind (the camera looks forward), and not
  // on its way out: drawing apart (smoothed over 20 s) fast enough to be gone within 2 minutes. Once it isn't, another comes, so the next
  // group is on its way while this one is still near; and it goes as soon as it is out of sight.
  const double WithAheadM = 200, WithBehindM = 100, LeavingS = 120, ApartTauS = 20;

  readonly Random _rng;
  BotPack? _pack; RouteTrack _track = null!; Func<double, double> _grade = null!;
  double _levelWkg; bool _rolling; int _squads; (int Size, bool Ahead) _next;

  /// <param name="seed">Fixes the cast and every choice.</param>
  /// <param name="groupLevelWkg">Group: one of <see cref="PaceGroup.Levels"/>.</param>
  /// <param name="fieldSize">Race: one of <see cref="BotRace.FieldSizes"/>.</param>
  public BotDirector(BotMode mode, int seed, double groupLevelWkg = 2.5, int fieldSize = 7) {
    if (mode is not (BotMode.Group or BotMode.Company or BotMode.Race)) throw new ArgumentException($"no director for bot mode {mode}", nameof(mode));
    Mode = mode; _rng = new Random(seed);
    if (mode == BotMode.Group) Group = new PaceGroup(groupLevelWkg);
    if (mode == BotMode.Race) Race = new BotRace(fieldSize);
  }

  public BotMode Mode { get; }
  public BotPack Pack => _pack ?? throw new InvalidOperationException("the director hasn't started");
  public PaceGroup? Group { get; }
  public BotRace? Race { get; }

  /// <summary>Places the riders before the ride's first frame, the human at the start line (route progress 0): the pace group or the race
  /// field on the line, the first company out on the road (one group 40-200 m up the road, in view, the rest anywhere in the bands from
  /// 30 m). RideSession calls it with its route, rider and physics.</summary>
  public void Start(RouteTrack track, Profile human, PhysicsConstants pc) {
    if (_pack is not null) throw new InvalidOperationException("the director has already started");
    _track = track; _grade = p => track.GradeAheadPct(p);
    _pack = new BotPack(track.Plan, track.LengthM, _rng.Next(), pc) { HeadingAt = p => track.Sample(p).HeadingRad };
    _levelWkg = human.FtpW / human.WeightKg;
    if (Group is { } g) g.Place(_pack, 0, _rng);
    else if (Race is { } r) r.Place(_pack, human, 0, _rng);
    else {
      var at = track.Sample(0); var me = new RiderState(0, 0, 0, 0, 1);
      _next = (GroupSize(), true); // the first group up the road in view, so the ride doesn't open alone (ruling R5)
      Spawn(me, at.E, at.N, FirstFromM, FirstToM, sight: false);
      for (int i = 0; i < 100 && Company(me) < Keep; i++) Spawn(me, at.E, at.N, StartFromM, SpawnAheadToM, sight: false);
      KeepCompany(me, at.E, at.N, 0); // any already within 50 m have met the human
    }
  }

  /// <summary>One tick, after the human has moved.</summary>
  /// <param name="human">On the route Dir +1; any other Dir is off it (no draft, no new company).</param>
  /// <param name="humanE">Where the human is (on or off the route), for what is in sight.</param>
  /// <param name="race">Race: the session's race state (the field goes at its GO, and is timed on its clock).</param>
  /// <param name="wallDtS">The wall-clock time of the tick, as the race clock runs (null: <paramref name="dtS"/>).</param>
  public void Step(double dtS, in RiderState human, double humanE, double humanN, RaceState? race = null, double? wallDtS = null) {
    var pack = Pack;
    var dt = dtS > 0 && double.IsFinite(dtS) ? dtS : 0; // a frame that moves nobody still runs the race's wall clock
    _rolling = _rolling || Mode switch { BotMode.Group => human.SpeedMps > 0, BotMode.Race => race is { Phase: not RacePhase.Waiting }, _ => true };
    if (_rolling && race is not null && Race is not null) BotRace.Begin(pack, race);
    if (_rolling && dt > 0) pack.Step(dt, human, _grade);
    if (Group is { } g) g.Step(pack, human, dt, _rolling);
    else if (Race is { } r) { if (race is not null) r.Step(pack, human, race, wallDtS ?? dt); }
    else KeepCompany(human, humanE, humanN, dt);
  }

  // Keeping the human company: on its way to them from where it came, or with them and staying a while.
  bool Keeps(BotRider b, in RiderState h) => Gap(b, h) is var d && (b.Arriving ? d is >= -SpawnBehindToM and <= SpawnAheadToM
    : d is >= -WithBehindM and <= WithAheadM && (d >= 0 ? WithAheadM - d : d + WithBehindM) >= LeavingS * b.ApartMps);
  // Ahead of the human along the route (behind if negative), the nearer way round the loop.
  double Gap(BotRider b, in RiderState h) { var L = Pack.LoopLengthM; var d = b.ProgressM - h.ProgressM; return d - L * Math.Floor(d / L + 0.5); }

  int Company(in RiderState h) {
    int n = 0;
    for (int i = 0; i < Pack.Bots.Count; i++) if (Keeps(Pack.Bots[i], h)) n++;
    return n;
  }

  // The pace a bot is heading for, x its own: on its way from ahead, 0.6 rising to 1 from 300 m to 50 m; from behind, 1.35; then its own.
  double Target(BotRider b, in RiderState h) => !b.Arriving ? 1 : Gap(b, h) is var d && d < 0 ? ArriveBehindX
    : ArriveAheadX + (1 - ArriveAheadX) * Math.Clamp((RampFromM - d) / (RampFromM - MeetM), 0, 1);

  void KeepCompany(in RiderState h, double e, double n, double dtS) {
    var bots = Pack.Bots;
    for (int i = 0; i < bots.Count; i++) { // the human has reached a group on its way, or it theirs: all of it rides as it likes from here
      var b = bots[i];
      if (!b.Arriving || h.Dir != 1) continue;
      var g = Gap(b, h); var d = Math.Abs(g);
      if (d <= RampFromM && (g > 0 ? h.SpeedMps <= b.SpeedMps : b.SpeedMps <= h.SpeedMps)) b.StalledS += dtS; // in view, not closing
      if (d <= MeetM || b.StalledS > StallMeetS) for (int j = 0; j < bots.Count; j++) if (bots[j].Squad == b.Squad) bots[j].Arriving = false;
    }
    for (int i = 0; i < bots.Count; i++) {
      var b = bots[i]; b.PaceScale += Math.Clamp(Target(b, h) - b.PaceScale, -GlidePerS * dtS, GlidePerS * dtS);
      var apart = (b.SpeedMps - h.SpeedMps) * Math.Sign(Gap(b, h)); b.ApartMps += (apart - b.ApartMps) * Math.Min(1, dtS / ApartTauS);
    }
    for (int i = bots.Count - 1; i >= 0; i--) // a bot that no longer keeps them company goes, once out of sight
      if (!Keeps(bots[i], h) && Straight(bots[i].ProgressM, e, n) > UnseenM) Pack.Remove(bots[i].Id);
    if (h.Dir == 1 && Company(h) < Keep) Spawn(h, e, n, SpawnFromM, SpawnAheadToM, sight: true); // off the route nobody new comes
  }

  int GroupSize() => _rng.NextDouble() < SingleShare ? 1 : 2 + _rng.Next(4);

  // One try at the next group: a spot in the band ahead or behind, the whole group in it, out of sight and clear of everyone. If the spot
  // won't do, nothing comes this tick, and the same group tries again (so bigger groups, and groups from ahead, aren't the ones that lose
  // out). A group comes whole, however many are missing: riders leave one by one.
  void Spawn(in RiderState h, double e, double n, double fromM, double aheadToM, bool sight) {
    if (_next.Size == 0) _next = (GroupSize(), _rng.NextDouble() < AheadShare);
    var (size, ahead) = _next; var len = (size - 1) * RowM;
    if (Pack.Bots.Count + size > BotPack.MaxBots) return;
    var (lo, hi) = ahead ? (h.ProgressM + fromM + len, h.ProgressM + aheadToM) : (h.ProgressM - SpawnBehindToM + len, h.ProgressM - fromM);
    var lead = lo + (hi - lo) * _rng.NextDouble();
    var x = (ahead ? 0.85 + 0.10 * _rng.NextDouble() : 1.05 + 0.10 * _rng.NextDouble()) * _levelWkg;
    if (sight) for (int k = 0; k < size; k++) if (Straight(lead - k * RowM, e, n) <= UnseenM) return;
    var L = Pack.LoopLengthM;
    for (int i = 0; i < Pack.Bots.Count; i++) {
      var d = Pack.Bots[i].ProgressM - lead; d -= L * Math.Floor(d / L + 0.5);
      if (d > -len - ClearM && d < ClearM) return;
    }
    _squads++; _next = default;
    for (int k = 0; k < size; k++) {
      var b = Pack.Add(Draw(Pack, _rng, x), lead - k * RowM, 0, SpawnMps);
      b.Arriving = true; b.Squad = _squads; b.PaceScale = Target(b, h);
    }
  }

  double Straight(double progressM, double e, double n) {
    var s = _track.Sample(progressM);
    return Math.Sqrt((s.E - e) * (s.E - e) + (s.N - n) * (s.N - n));
  }

  /// <summary>A rider from the cast at <paramref name="ftpWkg"/>, with a name nobody in the pack has.</summary>
  internal static BotSpec Draw(BotPack pack, Random rng, double ftpWkg) {
    var s = BotCast.Make(rng, ftpWkg);
    for (int i = 0; i < 20 && Taken(pack, s.Name); i++) s = BotCast.Make(rng, ftpWkg);
    return s;
  }
  static bool Taken(BotPack pack, string name) { for (int i = 0; i < pack.Bots.Count; i++) if (pack.Bots[i].Spec.Name == name) return true; return false; }
}
