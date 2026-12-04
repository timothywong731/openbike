using System.Text;

namespace OpenBike.Core.Riders;

public enum BotType { Rouleur, Climber, Sprinter, Attacker, Tourer }

/// <summary>One computer rider: who it is and how strong. FTP stands in for critical power.</summary>
/// <param name="Jersey">One of <see cref="BotCast.Jerseys"/> kit colours.</param>
public sealed record BotSpec(string Name, BotType Type, double WeightKg, double FtpW, int Jersey);

/// <summary>The cast: original names (a first name and a surname from the lists below), a riding type and a jersey from a stable hash
/// of the name, and each type's body, energy and pace. After OpenRadlr's design (its numbers, re-implemented).</summary>
public static class BotCast {
  /// <param name="SharePct">Share of names of this type.</param>
  /// <param name="WPrimeJ">Work above CP: absolute, whatever the FTP.</param>
  /// <param name="FlatPace">Riding pace on the flat, x FTP.</param>
  /// <param name="ClimbAdd">Added to the pace on climbs above 2 %, x FTP.</param>
  /// <param name="NoiseSigma">How much the pace wanders (relative standard deviation).</param>
  public readonly record struct Traits(int SharePct, double MinKg, double MaxKg, double WPrimeJ, double FlatPace, double ClimbAdd, double NoiseSigma);

  static readonly Traits[] Table = [
    new(30, 68, 82, 15000, 0.72, 0.10, 0.03), // rouleur: steady, does the pulling
    new(20, 52, 64, 14000, 0.66, 0.22, 0.05), // climber
    new(20, 72, 88, 22000, 0.68, 0.06, 0.06), // sprinter
    new(15, 60, 74, 18000, 0.70, 0.12, 0.08), // attacker
    new(15, 60, 95, 10000, 0.58, 0.06, 0.10), // tourer: makes no moves, and wanders most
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
    var h = Hash(name); var t = Of(TypeOf(h));
    var kg = t.MinKg + (t.MaxKg - t.MinKg) * rng.NextDouble();
    return new(name, TypeOf(h), kg, ftpWkg * kg, (int)((h >> 32) % Jerseys));
  }

  public static BotType TypeOf(string name) => TypeOf(Hash(name));

  static BotType TypeOf(ulong hash) {
    int bucket = (int)(hash % 100), upTo = 0;
    for (int i = 0; ; i++) if (bucket < (upTo += Table[i].SharePct)) return (BotType)i;
  }

  // 64-bit FNV-1a over the UTF-8 bytes: the same on every run and machine (string.GetHashCode is randomised per process).
  static ulong Hash(string s) {
    var h = 14695981039346656037UL;
    foreach (var b in Encoding.UTF8.GetBytes(s)) h = (h ^ b) * 1099511628211UL;
    return h;
  }
}
