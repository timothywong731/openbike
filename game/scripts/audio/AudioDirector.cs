using Godot;
using OpenBike.Core.Audio;
using OpenBike.Core.Session;

namespace OpenBike;

public enum MusicContext { Menu, Ride, Summary }

/// <summary>Autoload: Music/Effects/Ambience buses (default_bus_layout.tres; the Music bus ducks under Effects through a sidechain compressor),
/// a shuffled, crossfaded playlist from res://assets/music, and one-shot stings from res://assets/sfx. Missing or unreadable files are silent
/// with one log line; nothing here blocks or throws into the UI or a ride.</summary>
public partial class AudioDirector : Node {
  public static AudioDirector? I { get; private set; }
  const float CrossfadeS = 3f;
  const string MusicDir = "res://assets/music";

  Playlist? _playlist;
  AudioStreamPlayer? _cur, _old;
  float _fade = 1;                       // 0..1 progress of the crossfade into _cur (1 = not crossfading)
  float _ctxDb = -6, _ctxTarget = -6;    // per-context music level, eased
  MusicContext _ctx = MusicContext.Menu;
  bool _musicOn = true;
  readonly Dictionary<string, AudioStream?> _sfx = [];
  readonly Dictionary<string, bool> _bad = [];  // tracks that failed to load: logged once, skipped

  ulong _nextAtMs;                       // StartNext cooldown, so a bad track can never spin per frame
  readonly bool _log = OS.GetCmdlineUserArgs().Contains("--audio-log"); // dev: every sting and UI sound as it plays
  public override void _EnterTree() => I = this;
  public override void _ExitTree() { if (I == this) I = null; }

  /// <summary>The app is quitting (App.QuitQuietly): the music stops and stays stopped.</summary>
  public void Silence() { _musicOn = false; StopMusic(); }

  public override void _Ready() {
    try {
      using var dir = DirAccess.Open(MusicDir);
      var tracks = dir is null ? [] : AudioFiles.MusicTracks(dir.GetFiles());
      if (tracks.Count == 0) GD.Print("[audio] no music found in res://assets/music: music is silent");
      else { _playlist = new Playlist(tracks, new Random()); GD.Print($"[audio] {tracks.Count} music tracks"); }
    } catch (Exception e) { GD.PushWarning($"[audio] music scan failed: {e.Message}"); }
    if (App.Arg(OS.GetCmdlineUserArgs(), "--audio-sting") is { } st) CallDeferred(nameof(DevSting), st); // dev: fire one sting at startup
    ApplySettings(App.I?.Settings ?? new AppSettings());
    SetMusicContext(MusicContext.Menu);
    _ctxDb = _ctxTarget;
  }

  public void SetMusicContext(MusicContext c) {
    _ctx = c;
    _ctxTarget = c switch { MusicContext.Menu => -6f, MusicContext.Summary => -3f, _ => 0f };
  }

  /// <summary>Bus volumes and music on/off, live: at startup and whenever the Audio & world settings change.</summary>
  public void ApplySettings(AppSettings s) {
    _musicOn = s.MusicOn; _ambience = s.AmbienceVolume;
    SetBus("Music", _musicOn ? s.MusicVolume : 0);
    SetBus("Effects", s.EffectsVolume);
    SetRidePaused(RidePaused);
    if (!_musicOn) StopMusic();
  }

  double _ambience = 0.6;
  /// <summary>The ride menu (Esc) is open: the Ambience bus ducks 12 dB and BikeAudio silences the bike loops.</summary>
  public bool RidePaused { get; private set; }
  public void SetRidePaused(bool on) { RidePaused = on; SetBus("Ambience", _ambience, on ? -12 : 0); }

  static void SetBus(string name, double linear, float offsetDb = 0) {
    var i = AudioServer.GetBusIndex(name);
    if (i < 0) return; // layout missing: nothing to set
    var (mute, db) = AudioLevels.Bus(linear, offsetDb);
    AudioServer.SetBusMute(i, mute);
    AudioServer.SetBusVolumeDb(i, db);
  }

  public string BusLevels() {
    string One(string n) { var i = AudioServer.GetBusIndex(n); return i < 0 ? $"{n}=none" : $"{n}={(AudioServer.IsBusMute(i) ? "muted" : AudioServer.GetBusVolumeDb(i).ToString("0.0") + "dB")}"; }
    return $"{One("Music")} {One("Effects")} {One("Ambience")}";
  }

  // ---------- stings / sfx ----------
  /// <summary>res://assets/sfx/id.(wav|mp3|ogg) with looping already set for ids ending "_loop"; null when missing (logged once per id).</summary>
  public AudioStream? LoadSfx(string id) {
    if (_sfx.TryGetValue(id, out var cached)) return cached;
    AudioStream? s = null;
    try {
      if (AudioFiles.ResolveSfx(id, p => ResourceLoader.Exists(p)) is { } path) {
        s = ResourceLoader.Load<AudioStream>(path);
        if (s is not null && AudioFiles.IsLoop(id)) SetLoop(s);
      }
    } catch (Exception e) { GD.PushWarning($"[audio] sfx '{id}' failed: {e.Message}"); }
    GD.Print(s is null ? $"[audio] sfx '{id}' missing: silent" : $"[audio] sfx '{id}' loaded");
    return _sfx[id] = s;
  }

  static void SetLoop(AudioStream s) {
    switch (s) {
      case AudioStreamWav w: // LoopEnd is in frames; the sfx import compresses to QOA, so Data's byte count says nothing about it
        w.LoopMode = AudioStreamWav.LoopModeEnum.Forward; w.LoopBegin = 0; w.LoopEnd = (int)Math.Round(w.GetLength() * w.MixRate);
        break;
      case AudioStreamMP3 m: m.Loop = true; break;
      case AudioStreamOggVorbis o: o.Loop = true; break;
    }
  }

  void DevSting(string id) { PlaySting(id); GD.Print($"[audio] dev sting '{id}' fired on Effects: players={GetChildCount()} {BusLevels()}"); }

  public void PlaySting(string id, float volumeDb = 0) {
    if (AudioFiles.IsLoop(id)) { // a looping stream never finishes, so its player would never free: loops are for LoadSfx/3D emitters
      if (_sfx.TryAdd("!" + id, null)) GD.PushWarning($"[audio] PlaySting refuses loop id '{id}'");
      return;
    }
    if (LoadSfx(id) is not { } stream) return;
    var p = new AudioStreamPlayer { Stream = stream, Bus = "Effects", VolumeDb = volumeDb };
    AddChild(p); p.Finished += p.QueueFree; p.Play();
    if (_log) GD.Print($"[audio-log] sting {id} {volumeDb:0} dB");
  }

  // ---------- music ----------
  public override void _Process(double delta) {
    var dt = (float)delta;
    _ctxDb = Mathf.MoveToward(_ctxDb, _ctxTarget, 24f * dt);
    if (!_musicOn || _playlist is null) return;
    if (_fade < 1) {
      _fade = Math.Min(1, _fade + dt / CrossfadeS);
      if (_old is not null) { _old.VolumeDb = _ctxDb + Mathf.LinearToDb(Math.Max(0.0001f, 1 - _fade)); if (_fade >= 1) { _old.QueueFree(); _old = null; } }
    }
    if (_cur is not null) _cur.VolumeDb = _ctxDb + Mathf.LinearToDb(Math.Max(0.0001f, _fade));
    if (_fade >= 1 && Time.GetTicksMsec() >= _nextAtMs && (_cur is null || !_cur.Playing || _cur.Stream!.GetLength() - _cur.GetPlaybackPosition() <= CrossfadeS)) StartNext();
  }

  void StartNext() {
    _nextAtMs = Time.GetTicksMsec() + 1000;
    for (var tries = 0; tries < 6; tries++) {
      if (_playlist!.Next() is not { } name) return;
      if (_bad.Count >= _playlist.Count) { StopMusic(); _playlist = null; GD.PushWarning("[audio] no playable music: music is silent"); return; }
      if (_bad.ContainsKey(name)) continue;
      var stream = LoadTrack($"{MusicDir}/{name}");
      if (stream is null) { _bad[name] = true; GD.PushWarning($"[audio] could not load music '{name}': skipped"); continue; }
      var p = new AudioStreamPlayer { Stream = stream, Bus = "Music", VolumeDb = -80 };
      AddChild(p); p.Play();
      if (_old is not null) { _old.QueueFree(); _old = null; }
      if (_cur is not null && _cur.Playing) { _old = _cur; _fade = 0; } // else first track or silence: start at once, no fade
      else _cur?.QueueFree();
      p.VolumeDb = _ctxDb + (_fade < 1 ? Mathf.LinearToDb(0.0001f) : 0);
      _cur = p;
      GD.Print($"[audio] music playing '{name}' ctx={_ctx} {BusLevels()}");
      return;
    }
  }

  void StopMusic() {
    _cur?.QueueFree(); _cur = null; _old?.QueueFree(); _old = null; _fade = 1;
  }

  static AudioStream? Playable(AudioStream? s) => s is not null && AudioFiles.IsPlayableTrack(s.GetLength(), CrossfadeS) ? s : null; // empty/corrupt/too short

  /// <summary>Imported resource first (exported build, or editor-imported); raw bytes as the fallback for a file the editor hasn't imported.</summary>
  static AudioStream? LoadTrack(string path) {
    try {
      if (ResourceLoader.Exists(path) && ResourceLoader.Load<AudioStream>(path) is { } s) return Playable(s);
      var bytes = Godot.FileAccess.GetFileAsBytes(path);
      if (bytes is not { Length: > 0 }) return null;
      return Playable(path.EndsWith(".ogg", StringComparison.OrdinalIgnoreCase) ? AudioStreamOggVorbis.LoadFromBuffer(bytes) : new AudioStreamMP3 { Data = bytes });
    } catch (Exception) { return null; }
  }
}
