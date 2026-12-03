namespace OpenBike.Core.Audio;

/// <summary>Shuffle-bag over the tracks: every track plays once per pass, and the first track of a new pass is never the last one of the
/// previous pass, so with 2+ tracks nothing repeats back to back. Empty list gives null.</summary>
public sealed class Playlist(IReadOnlyList<string> tracks, Random rng) {
  public int Count => tracks.Count;
  readonly List<string> _bag = [];
  string? _last;

  public string? Next() {
    if (tracks.Count == 0) return null;
    if (_bag.Count == 0) {
      _bag.AddRange(tracks);
      for (var i = _bag.Count - 1; i > 0; i--) { var j = rng.Next(i + 1); (_bag[i], _bag[j]) = (_bag[j], _bag[i]); }
      if (_bag.Count > 1 && _bag[^1] == _last) { var j = rng.Next(_bag.Count - 1); (_bag[^1], _bag[j]) = (_bag[j], _bag[^1]); }
    }
    var t = _bag[^1]; _bag.RemoveAt(_bag.Count - 1); // draw from the end
    return _last = t;
  }
}

/// <summary>Pure file-name rules for the audio director (kept out of Godot types so they can be tested).</summary>
public static class AudioFiles {
  static readonly string[] SfxExts = [".wav", ".mp3", ".ogg"];
  static readonly string[] MusicExts = [".mp3", ".ogg"];

  /// <summary>First existing res://assets/sfx/id.(wav|mp3|ogg), or null (missing = silent).</summary>
  public static string? ResolveSfx(string id, Func<string, bool> exists) {
    foreach (var e in SfxExts) { var p = $"res://assets/sfx/{id}{e}"; if (exists(p)) return p; }
    return null;
  }

  /// <summary>A track must outlast the crossfade; a 0-length (empty/corrupt) one would re-trigger the next-track check every frame.</summary>
  public static bool IsPlayableTrack(double lengthS, double crossfadeS) => double.IsFinite(lengthS) && lengthS > crossfadeS;

  public static bool IsLoop(string id) => id.EndsWith("_loop", StringComparison.Ordinal);

  /// <summary>Music file names from a directory listing. An exported build lists "x.mp3.import"/"x.mp3.remap": strip that to the loadable name.</summary>
  public static List<string> MusicTracks(IEnumerable<string> names) {
    var r = new List<string>();
    foreach (var n0 in names) {
      var n = n0;
      foreach (var suf in new[] { ".import", ".remap" }) if (n.EndsWith(suf, StringComparison.OrdinalIgnoreCase)) n = n[..^suf.Length];
      if (MusicExts.Any(e => n.EndsWith(e, StringComparison.OrdinalIgnoreCase)) && !r.Contains(n)) r.Add(n);
    }
    return r;
  }
}
