namespace OpenBike.Core.Riders;

public enum BotType { Rouleur, Climber, Sprinter, Attacker, Tourer }

/// <summary>One computer rider: who it is and how strong. FTP stands in for critical power.</summary>
/// <param name="Jersey">One of <see cref="BotCast.Jerseys"/> kit colours.</param>
public sealed record BotSpec(string Name, BotType Type, double WeightKg, double FtpW, int Jersey);

/// <summary>The cast: original names (a first name and a surname from the lists below), a riding type from a stable hash of the name,
/// and each type's body, energy, pace and tactics.</summary>
public static class BotCast {
  /// <param name="SharePct">Share of names of this type.</param>
  /// <param name="WPrimeJ">Work above CP: absolute, whatever the FTP.</param>
  /// <param name="FlatPace">Riding pace on the flat, x FTP.</param>
  /// <param name="ClimbAdd">Added to the pace on climbs above 2 %, x FTP.</param>
  /// <param name="NoiseSigma">How much the pace wanders (relative standard deviation).</param>
  /// <param name="TurnShare">How often it takes a turn on the front when it has been towing a wheel.</param>
  /// <param name="ChaseShare">How often it chases the human down when they come past (<paramref name="ClimbChaseShare"/> on climbs).</param>
  /// <param name="BreaksFromGradePct">The grade from which it attacks (+inf: never).</param>
  public readonly record struct Traits(int SharePct, double MinKg, double MaxKg, double WPrimeJ, double FlatPace, double ClimbAdd, double NoiseSigma,
    double TurnShare, double ChaseShare, double ClimbChaseShare, double BreaksFromGradePct);

  const double Never = double.PositiveInfinity, Anywhere = double.NegativeInfinity;
  static readonly Traits[] Table = [
    new(30, 68, 82, 15000, 0.72, 0.10, 0.03, 1.0, 0.3, 0.3, Never),    // rouleur: steady, takes every turn
    new(20, 52, 64, 14000, 0.66, 0.22, 0.05, 0.3, 0.3, 0.6, 4),        // climber: attacks on the climbs
    new(20, 72, 88, 22000, 0.68, 0.06, 0.06, 0.3, 0.3, 0.3, Never),    // sprinter
    new(15, 60, 74, 18000, 0.70, 0.12, 0.08, 0.3, 0.7, 0.7, Anywhere), // attacker: attacks anywhere, chases most
    new(15, 60, 95, 10000, 0.58, 0.06, 0.10, 0.0, 0.0, 0.0, Never),    // tourer: makes no moves, and wanders most
  ];
  public const int Jerseys = 8;

  static readonly string[] FirstNames = [
    "Alys", "Bram", "Cerys", "Dev", "Edie", "Finn", "Gwen", "Hal", "Ines", "Jory", "Keira", "Luca", "Maeve", "Nico", "Orla", "Pip",
    "Rhea", "Seb", "Tamsin", "Ugo", "Vida", "Wren", "Xavi", "Yusuf", "Zara", "Ayo", "Bryony", "Cole", "Dilys", "Ezra", "Fen", "Gil",
    "Hattie", "Ivo", "Juno", "Kit", "Lorna", "Mags", "Ned", "Odile"];
  static readonly string[] Surnames = [
    "Ashdown", "Birchall", "Coldridge", "Denholm", "Easterby", "Fenmore", "Garside", "Hartwell", "Ingleby", "Jessop", "Kettleby",
    "Langridge", "Merrow", "Northcott", "Ormsby", "Pembury", "Quarrell", "Radwell", "Selwood", "Thornbury", "Underwood", "Vickery",
    "Whitlock", "Yardley", "Abbotsley", "Bramwell", "Cresswell", "Dunstable", "Elsworth", "Foxley", "Greaves", "Halloran", "Kingsmill",
    "Lockhart", "Merriman", "Nettleton", "Oakham", "Pellow", "Rushworth", "Stanway"];

  public static Traits Of(BotType type) => Table[(int)type];

  /// <summary>A rider drawn from the cast at <paramref name="ftpWkg"/> (the mode sets it: a level, or from the human's FTP).</summary>
  // ponytail: names can repeat among live riders (1 in 1,600 per pair); the director can redraw if that ever shows.
  public static BotSpec Make(Random rng, double ftpWkg) {
    var name = FirstNames[rng.Next(FirstNames.Length)] + " " + Surnames[rng.Next(Surnames.Length)];
    var type = TypeOf(name); var t = Of(type);
    var kg = t.MinKg + (t.MaxKg - t.MinKg) * rng.NextDouble();
    return new(name, type, kg, ftpWkg * kg, rng.Next(Jerseys));
  }

  /// <summary>The name's riding type: its hash as a point in [0, 1), against the types' shares laid end to end.</summary>
  public static BotType TypeOf(string name) {
    var u = (NameHash(name) >> 8) / (double)(1 << 24); double upTo = 0;
    for (int i = 0; i < Table.Length - 1; i++) if (u < (upTo += Table[i].SharePct / 100.0)) return (BotType)i;
    return (BotType)(Table.Length - 1);
  }

  // Stable across runs and machines (string.GetHashCode is randomised per process): each character stirred in with xorshift steps.
  static uint NameHash(string s) {
    uint h = 0x5BD1E995;
    foreach (var c in s) { h ^= c; h ^= h << 13; h ^= h >> 17; h ^= h << 5; }
    return h;
  }
}
