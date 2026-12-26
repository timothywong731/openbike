using System.Text.Json;
using OpenBike.Core.Devices;
using OpenBike.Core.Ghosts;

namespace OpenBike.Core.Session;

/// <param name="HrLinkPreset">Hidden knob (not in the UI): BLE link preset requested for the HR device, parsed with LinkPresets.Parse
/// (missing/unknown = LinkPresets.HrDefault, "None" = no request).</param>
/// <param name="WorldDetail">The Graphics setting: "Low" | "Medium" | "High" | "Ultra" (WorldDetailLevel: world life; GraphicsPreset: the
/// renderer and its effects); null when never saved: the game then picks one for the GPU (GraphicsPreset.DefaultSetting). Volumes are
/// linear 0..1.</param>
/// <param name="TimeOfDay">One of LightRig.Names, "Sunrise" .. "Night" (missing/unknown = GoldenHour; the pre-1.5 "Overcast" = Midday with
/// Overcast weather).</param>
/// <param name="Weather">One of LightRig.WeatherNames, "Clear" .. "Windy" (missing/unknown = Clear).</param>
/// <param name="GhostReplay">Free-ride lap ghosts, parsed with GhostReplays.Parse (missing/unknown = PersonalBest).</param>
/// <param name="AutoUpload">Queue each saved ride for the enabled services. Flags only: credentials live in the secret store, never here.</param>
/// <param name="StravaEnabled">Set by a successful Strava connect, cleared by Disconnect.</param>
/// <param name="IntervalsEnabled">Set by a passing intervals.icu key test, cleared by Remove.</param>
/// <param name="RouteId">The route picked on the start screen; null (or one the world no longer has) rides the default (RouteList.Pick).</param>
/// <param name="DraftFeelPct">How much of the draft the trainer feels in SIM, 0..100 (clamped where used). ERG never feels it.</param>
/// <param name="BotMode">"Ride with" on the start screen: "Off" | "Group" | "Company" (parsed with BotModes.Parse; races choose their own).</param>
/// <param name="GroupLevelWkg">The pace group's level (one of PaceGroup.Levels; the game snaps any other value to the nearest).</param>
/// <param name="CameraView">The ride camera: "Chase" | "FirstPerson" (parsed with CameraViews.Parse; unknown = Chase).</param>
/// <param name="MenuFlyover">The live drone flight round London's landmarks behind the menus; off leaves the still.</param>
/// <param name="RoamFromId">The destination a roam ride starts from (destinations.json id); null (or one the network can't reach) starts from
/// the first reachable destination by name.</param>
public sealed record AppSettings(Profile Profile, ulong? BikeAddress, string? BikeName, ulong? HrAddress, string? HrName, bool UseSimulatedBike,
    string? HrLinkPreset = nameof(LinkPreset.PowerOptimized),
    string? GhostReplay = nameof(Ghosts.GhostReplay.PersonalBest), // = LinkPresets.HrDefault
    bool AutoUpload = true, bool StravaEnabled = false, bool IntervalsEnabled = false,
    bool MusicOn = true, double MusicVolume = 0.6, double EffectsVolume = 0.8, double AmbienceVolume = 0.6, string? WorldDetail = null,
    string? RouteId = null, double DraftFeelPct = 100, string BotMode = "Off", double GroupLevelWkg = 2.5, string TimeOfDay = "GoldenHour",
    string CameraView = "Chase", bool MenuFlyover = true, string? RoamFromId = null, string Weather = "Clear") {
  public World.NetworkRoute[]? CustomRoutes { get; init; }
  public AppSettings() : this(new Profile(), null, null, null, null, false) { }
}

public static class SettingsStore {
  static readonly JsonSerializerOptions Opts = new() { WriteIndented = true };

  public static AppSettings Load(string path) => Load(path, out _);

  /// <summary>Missing file gives defaults. Any read/parse/validation failure also gives defaults, sets reset, and moves an unparseable
  /// file to settings.json.bad (a file that merely cannot be read, e.g. locked, is left in place).</summary>
  public static AppSettings Load(string path, out bool reset) {
    reset = false;
    if (!File.Exists(path)) return new AppSettings();
    string text;
    try { text = File.ReadAllText(path); }
    catch (Exception) { reset = true; return new AppSettings(); }
    try {
      var s = JsonSerializer.Deserialize<AppSettings>(text, Opts) ?? throw new JsonException("null");
      Validate(s);
      return s;
    } catch (Exception) {
      reset = true;
      try { File.Move(path, path + ".bad", true); } catch (Exception) { }
      return new AppSettings();
    }
  }

  static void Validate(AppSettings s) {
    var p = s.Profile ?? throw new JsonException("no profile");
    static bool In(double v, double lo, double hi) => double.IsFinite(v) && v >= lo && v <= hi;
    if (!In(p.WeightKg, 30, 200) || !In(p.HeightCm, 100, 230) || !In(p.FtpW, 50, 600) || !In(p.TrainerDifficultyPct, 0, 100))
      throw new JsonException("profile values out of range");
  }

  public static void Save(string path, AppSettings s) {
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
    var tmp = path + ".tmp";
    File.WriteAllText(tmp, JsonSerializer.Serialize(s, Opts));
    File.Move(tmp, path, true);
  }
}
