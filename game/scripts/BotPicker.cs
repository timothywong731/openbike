using Godot;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;

namespace OpenBike;

/// <summary>The start screen's "Ride with" choice, saved at once (AppSettings.BotMode and GroupLevelWkg): None, a pace group at one of
/// PaceGroup.Levels, or Company (small groups out on the road at about your level). Free rides and workouts ride with it; races don't
/// (Main disables it while one is chosen): a ghost race is ridden alone and Race the bots brings its own field.</summary>
public partial class BotPicker : OptionButton {
  public BotPicker() {
    CustomMinimumSize = new Vector2(250, Ui.MinTap); FocusMode = FocusModeEnum.None;
    AddItem("None");
    foreach (var l in PaceGroup.Levels) AddItem($"Pace group · {l.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture)} W/kg");
    AddItem("Company");
    var s = App.I.Settings;
    Selected = BotModes.Parse(s.BotMode) switch { BotMode.Group => 1 + Array.IndexOf(PaceGroup.Levels, Level(s.GroupLevelWkg)), BotMode.Company => ItemCount - 1, _ => 0 };
    ItemSelected += i => {
      var level = i > 0 && i < ItemCount - 1 ? PaceGroup.Levels[i - 1] : App.I.Settings.GroupLevelWkg; // None and Company keep the last level
      var mode = i == 0 ? BotMode.Off : i == ItemCount - 1 ? BotMode.Company : BotMode.Group;
      App.I.SetRideWith(mode.ToString(), level);
      AudioDirector.I?.PlaySting("ui_toggle", Ui.UiDb);
    };
  }

  /// <summary>The level nearest a saved one (a hand-edited file may hold any number).</summary>
  static double Level(double wkg) => PaceGroup.Levels.MinBy(l => Math.Abs(l - wkg));

  /// <summary>The ride's computer riders: a Race the bots field, none in a ghost race (ridden alone), else the Ride with setting. Null
  /// rides without bots.</summary>
  /// <param name="race">The ride's race (null in a workout: a workout never races).</param>
  public static BotDirector? Director(RaceSetup? race, AppSettings s, int seed) => race is { Bots: > 0 } r ? new BotDirector(BotMode.Race, seed, fieldSize: r.Bots)
    : race is not null ? null
    : BotModes.Parse(s.BotMode) switch {
      BotMode.Group => new BotDirector(BotMode.Group, seed, Level(s.GroupLevelWkg)),
      BotMode.Company => new BotDirector(BotMode.Company, seed),
      _ => null, // Off, or "Race" saved by hand: races are picked per ride
    };
}
