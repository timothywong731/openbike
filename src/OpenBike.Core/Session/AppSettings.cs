using System.Text.Json;

namespace OpenBike.Core.Session;

public sealed record AppSettings(Profile Profile, ulong? BikeAddress, string? BikeName, ulong? HrAddress, string? HrName, bool UseSimulatedBike) {
  public AppSettings() : this(new Profile(), null, null, null, null, false) { }
}

public static class SettingsStore {
  static readonly JsonSerializerOptions Opts = new() { WriteIndented = true };

  /// <summary>Missing file or unreadable JSON gives defaults; a corrupt file is moved to settings.json.bad.</summary>
  public static AppSettings Load(string path) {
    if (!File.Exists(path)) return new AppSettings();
    try { return JsonSerializer.Deserialize<AppSettings>(File.ReadAllText(path), Opts) ?? throw new JsonException("null"); }
    catch (Exception e) when (e is JsonException or NotSupportedException) {
      try { File.Move(path, path + ".bad", true); } catch (IOException) { }
      return new AppSettings();
    }
  }

  public static void Save(string path, AppSettings s) {
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
    var tmp = path + ".tmp";
    File.WriteAllText(tmp, JsonSerializer.Serialize(s, Opts));
    File.Move(tmp, path, true);
  }
}
