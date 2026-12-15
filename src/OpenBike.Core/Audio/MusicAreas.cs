using System.Text.Json;

namespace OpenBike.Core.Audio;

/// <summary>One music area: a BNG (EPSG:27700) polygon of [easting, northing] points.</summary>
public sealed record MusicArea(string Id, string Name, double[][] Polygon) {
  /// <summary>Even-odd ray cast; a point on an edge may fall either way.</summary>
  public bool Contains(double e, double n) {
    var p = Polygon; var inside = false;
    for (int i = 0, j = p.Length - 1; i < p.Length; j = i++) {
      var (x1, y1, x2, y2) = (p[i][0], p[i][1], p[j][0], p[j][1]);
      if ((y1 > n) != (y2 > n) && e < (x2 - x1) * (n - y1) / (y2 - y1) + x1) inside = !inside;
    }
    return inside;
  }
}

/// <summary>The London music areas (game/assets/music/areas.json). The first area that holds a point wins, so the file lists small
/// areas before the ones around them.</summary>
public sealed class MusicAreas(IReadOnlyList<MusicArea> areas) {
  public IReadOnlyList<MusicArea> Areas => areas;

  public string? At(double e, double n) {
    foreach (var a in areas) if (a.Contains(e, n)) return a.Id;
    return null;
  }

  sealed record File(List<MusicArea>? Areas);
  static readonly JsonSerializerOptions Opts = new() { PropertyNameCaseInsensitive = true };

  /// <summary>Missing or damaged JSON gives no areas (the general playlist everywhere); polygons under 3 points are dropped.</summary>
  public static MusicAreas Parse(string? json) {
    if (string.IsNullOrWhiteSpace(json)) return new([]);
    try {
      var f = JsonSerializer.Deserialize<File>(json, Opts);
      return new((f?.Areas ?? []).Where(a => a.Id is { Length: > 0 } && a.Polygon is { Length: >= 3 } && a.Polygon.All(p => p is { Length: >= 2 })).ToList());
    } catch (JsonException) { return new([]); }
  }
}

/// <summary>Which area's music plays, with hysteresis: the rider has to stay in another area (or out of every area) for SwitchM metres
/// or SwitchS seconds, whichever comes first, before it changes, so skimming a border never flip-flops the music. The first position
/// of a ride sets the area at once.</summary>
public sealed class MusicAreaTracker(double switchM = 150, double switchS = 15) {
  public string? Current { get; private set; }
  string? _cand;
  double _m, _s;
  bool _started;

  /// <summary>Feed the area the rider is in now (null = none), the metres moved and the seconds since the last call. True when Current changed.</summary>
  public bool Update(string? area, double movedM, double dtS) {
    if (!_started) { _started = true; Current = area; _cand = null; return area is not null; }
    if (area == Current) { _cand = null; return false; }
    if (area != _cand) { _cand = area; _m = 0; _s = 0; }
    _m += Math.Max(0, movedM); _s += Math.Max(0, dtS);
    if (_m < switchM && _s < switchS) return false;
    Current = area; _cand = null;
    return true;
  }

  /// <summary>The ride ended: back to no area, and the next ride's first position sets its area at once.</summary>
  public void Reset() { _started = false; Current = null; _cand = null; }
}

/// <summary>A shuffle bag per area plus the general one. An area without tracks (or no area) plays the general bag.</summary>
public sealed class AreaPlaylists {
  readonly Playlist _general;
  readonly Dictionary<string, Playlist> _areas = [];

  public AreaPlaylists(IReadOnlyList<string> general, IReadOnlyDictionary<string, List<string>> areas, Random rng) {
    _general = new Playlist(general, rng);
    foreach (var (id, tracks) in areas) if (tracks.Count > 0) _areas[id] = new Playlist(tracks, rng);
    Count = general.Count + _areas.Values.Sum(p => p.Count);
  }

  public int Count { get; }
  public IEnumerable<string> AreasWithMusic => _areas.Keys;

  /// <summary>The bag an area plays from: the area itself when it has tracks, else null (the general bag).</summary>
  public string? BagFor(string? area) => area is not null && _areas.ContainsKey(area) ? area : null;

  public string? Next(string? area) => (BagFor(area) is { } a ? _areas[a] : _general).Next();
}
