using Godot;
using OpenBike.Core.Sync;

namespace OpenBike;

/// <summary>Full-screen Connections overlay (same pattern as RacePicker): set up Strava (the owner's own API app, loopback OAuth in the
/// system browser) and intervals.icu (API key) once, then rides upload automatically. Lists the last 20 uploads, with Retry on failures and on retries waiting out their backoff.
/// SyncService.Changed arrives on a background thread and only sets a flag; _Process redraws on the main thread.</summary>
public partial class ConnectionsView : Control {
  const string StravaApiSettings = "https://www.strava.com/settings/api";
  static readonly TimeSpan OAuthTimeout = TimeSpan.FromMinutes(3);

  /// <summary>Text for the start screen's toasts (text, error).</summary>
  public event Action<string, bool>? Message;
  /// <summary>Opens the Strava sign-in page. The dev harness swaps it to fetch the URL from a local stub, with no browser.</summary>
  internal Action<string> OpenBrowser = url => OS.ShellOpen(url);

  Control _setup = null!, _waitRow = null!, _connRow = null!;
  LineEdit _id = null!, _secret = null!, _key = null!;
  Label _connLabel = null!, _stravaMsg = null!, _ivStatus = null!;
  Button _reconnect = null!, _disconnect = null!, _test = null!, _remove = null!;
  CheckButton _auto = null!;
  VBoxContainer _list = null!;
  CancellationTokenSource? _oauthCts; // set while waiting for the browser
  bool _stravaBusy, _ivBusy;
  string? _ivError;
  volatile bool _dirty;

  public override void _Ready() {
    Visible = false; SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
    AddChild(Ui.Background());
    var margin = new MarginContainer(); margin.SetAnchorsPreset(LayoutPreset.FullRect);
    foreach (var (side, v) in new[] { ("left", 24), ("right", 24), ("top", 16), ("bottom", 16) }) margin.AddThemeConstantOverride("margin_" + side, v);
    AddChild(margin);
    var page = new VBoxContainer(); page.AddThemeConstantOverride("separation", 12); margin.AddChild(page);

    var top = new HBoxContainer(); top.AddThemeConstantOverride("separation", 8); page.AddChild(top);
    top.AddChild(Ui.Label("Connections", "Mid", Ui.Navy));
    top.AddChild(new Control { SizeFlagsHorizontal = SizeFlags.ExpandFill });
    top.AddChild(Ui.Button("Close", Close, minW: 140));

    var body = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill }; body.AddThemeConstantOverride("separation", 12); page.AddChild(body);
    var left = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; left.AddThemeConstantOverride("separation", 12);
    var leftScroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, CustomMinimumSize = new Vector2(600, 0) };
    leftScroll.AddChild(left); body.AddChild(leftScroll);

    // Strava: setup steps + fields, or waiting for the browser, or connected / needs reconnect
    var sv = new VBoxContainer(); sv.AddThemeConstantOverride("separation", 10);
    sv.AddChild(Ui.Label("STRAVA", "Cap"));
    var setup = new VBoxContainer(); setup.AddThemeConstantOverride("separation", 10); _setup = setup; sv.AddChild(setup);
    setup.AddChild(Ui.Label("1. Create an app (Website: http://localhost, Authorization Callback Domain: 127.0.0.1).", wrap: true));
    setup.AddChild(Ui.Label("2. Paste its Client ID and Client Secret below.", wrap: true));
    setup.AddChild(Row(Ui.Button("Open Strava API settings", () => OS.ShellOpen(StravaApiSettings), minW: 260)));
    _id = Field(setup, "Client ID", false);
    _secret = Field(setup, "Client Secret", true);
    setup.AddChild(Row(Ui.Button("Connect Strava", () => _ = ConnectStrava(), primary: true, minW: 220)));
    var wait = Ui.Label("Waiting for Strava in your browser…"); wait.SizeFlagsHorizontal = SizeFlags.ExpandFill; wait.VerticalAlignment = VerticalAlignment.Center;
    sv.AddChild(_waitRow = Row(wait, Ui.Button("Cancel", () => _oauthCts?.Cancel(), minW: 140)));
    _connLabel = Ui.Label("", "Num"); _connLabel.SizeFlagsHorizontal = SizeFlags.ExpandFill; _connLabel.VerticalAlignment = VerticalAlignment.Center;
    _reconnect = Ui.Button("Reconnect", () => _ = ConnectStrava(), primary: true, minW: 150);
    _disconnect = Ui.Button("Disconnect", () => _ = DisconnectStrava(), minW: 150);
    sv.AddChild(_connRow = Row(_connLabel, _reconnect, _disconnect));
    _stravaMsg = Ui.Label("", color: Ui.Bad, wrap: true); sv.AddChild(_stravaMsg);
    left.AddChild(Ui.Card(sv));

    // intervals.icu: an API key, tested before it is used
    var iv = new VBoxContainer(); iv.AddThemeConstantOverride("separation", 10);
    iv.AddChild(Ui.Label("INTERVALS.ICU", "Cap"));
    _key = Field(iv, "API key", true);
    iv.AddChild(Ui.Label("intervals.icu → Settings → Developer Settings → API key", "Unit", wrap: true));
    _ivStatus = Ui.Label("", wrap: true); _ivStatus.SizeFlagsHorizontal = SizeFlags.ExpandFill; _ivStatus.VerticalAlignment = VerticalAlignment.Center;
    _test = Ui.Button("Save & test", () => _ = TestIntervals(), primary: true, minW: 170);
    _remove = Ui.Button("Remove", RemoveIntervals, minW: 130);
    iv.AddChild(Row(_test, _remove, _ivStatus));
    left.AddChild(Ui.Card(iv));

    // automatic upload + the last 20 uploads
    var rv = new VBoxContainer(); rv.AddThemeConstantOverride("separation", 10);
    _auto = new CheckButton { Text = "Upload rides automatically", CustomMinimumSize = new Vector2(0, Ui.MinTap), FocusMode = FocusModeEnum.None };
    _auto.Toggled += on => App.I.SetAutoUpload(on);
    rv.AddChild(_auto);
    rv.AddChild(Ui.Label("UPLOADS", "Cap"));
    _list = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill }; _list.AddThemeConstantOverride("separation", 6);
    var scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, SizeFlagsVertical = SizeFlags.ExpandFill };
    scroll.AddChild(_list); rv.AddChild(scroll);
    var rightCard = Ui.Card(rv); rightCard.SizeFlagsHorizontal = SizeFlags.ExpandFill; body.AddChild(rightCard);

    App.I.Sync.Changed += OnSyncChanged;
  }

  public override void _ExitTree() => App.I.Sync.Changed -= OnSyncChanged;
  void OnSyncChanged() => _dirty = true; // background thread: no Godot calls here

  public override void _Process(double delta) {
    if (_dirty && Visible) { _dirty = false; Refresh(); }
  }

  static HBoxContainer Row(params Control[] items) {
    var h = new HBoxContainer(); h.AddThemeConstantOverride("separation", 12);
    foreach (var c in items) h.AddChild(c);
    return h;
  }

  static LineEdit Field(Control parent, string label, bool secret) {
    var l = Ui.Label(label); l.CustomMinimumSize = new Vector2(150, 0); l.VerticalAlignment = VerticalAlignment.Center;
    var e = new LineEdit { Secret = secret, SizeFlagsHorizontal = SizeFlags.ExpandFill, CustomMinimumSize = new Vector2(0, Ui.MinTap) };
    parent.AddChild(Row(l, e));
    return e;
  }

  /// <summary>Shows the panel with the saved credentials filled in (masked where secret).</summary>
  public void Open() {
    _id.Text = App.I.Secret(App.StravaIdKey) ?? ""; _secret.Text = App.I.Secret(App.StravaSecretKey) ?? ""; _key.Text = App.I.Secret(App.IntervalsKey) ?? "";
    _auto.SetPressedNoSignal(App.I.Settings.AutoUpload);
    Visible = true; Refresh(); Ui.Sfx("ui_open");
  }

  public void Close() => Visible = false; // a Strava sign-in still waiting carries on and shows its result when reopened

  public override void _UnhandledInput(InputEvent e) {
    if (Visible && e is InputEventKey { Pressed: true, Echo: false, Keycode: Key.Escape }) { Close(); Ui.Sfx("ui_close"); GetViewport().SetInputAsHandled(); }
  }

  void Refresh() {
    var a = App.I; var s = a.Settings; var q = a.Uploads.Entries;
    bool NeedsAuth(SyncTarget t) => q.Any(e => e.Target == t && e.State == UploadState.NeedsAuth);

    var waiting = _oauthCts is not null;
    var tokens = a.Strava?.Tokens;
    var connected = (s.StravaEnabled && tokens is not null) || _stravaBusy;
    var reconnect = connected && !_stravaBusy && NeedsAuth(SyncTarget.Strava);
    _setup.Visible = !waiting && !connected;
    _waitRow.Visible = waiting;
    _connRow.Visible = !waiting && connected;
    _connLabel.Text = _stravaBusy ? "Disconnecting…" : reconnect ? "Reconnect Strava"
      : tokens?.AthleteName is { } name && name.Trim() != "" ? $"Connected as {name} ✓" : "Connected to Strava ✓";
    _connLabel.AddThemeColorOverride("font_color", _stravaBusy ? Colors.White : reconnect ? Ui.Warn : Ui.Ok);
    _reconnect.Visible = reconnect;
    _disconnect.Disabled = _stravaBusy;
    _stravaMsg.Visible = _stravaMsg.Text != "";

    var ivOn = s.IntervalsEnabled && a.Intervals is not null;
    var (ivText, ivColor) = _ivBusy ? ("Testing…", Colors.White) : _ivError is { } err ? (err, Ui.Bad)
      : !ivOn ? ("", Colors.White) : NeedsAuth(SyncTarget.Intervals) ? ("Check your intervals.icu API key", Ui.Warn) : ("Connected ✓", Ui.Ok);
    _ivStatus.Text = ivText; _ivStatus.AddThemeColorOverride("font_color", ivColor);
    _test.Disabled = _remove.Disabled = _ivBusy;

    foreach (var c in _list.GetChildren()) { _list.RemoveChild(c); c.QueueFree(); }
    var last = q.TakeLast(20).Reverse().ToList(); // newest first
    if (last.Count == 0) _list.AddChild(Ui.Label("No uploads yet. Rides you save go to the services connected here.", "Unit", wrap: true));
    foreach (var e in last) _list.AddChild(UploadRow(e));
  }

  Control UploadRow(UploadEntry e) {
    var date = Ui.Label(App.RideDate(e.RideId)); date.CustomMinimumSize = new Vector2(150, 0);
    var target = Ui.Label(e.Target == SyncTarget.Strava ? "Strava" : "intervals.icu", "Unit"); target.CustomMinimumSize = new Vector2(96, 0);
    var (text, color) = e.State switch {
      UploadState.Done => ("Uploaded ✓", Ui.Ok),
      UploadState.Failed => ($"Failed: {e.LastError}", Ui.Bad),
      UploadState.NeedsAuth => ("Needs reconnect", Ui.Warn),
      _ => ("Pending", Colors.White),
    };
    var state = Ui.Label(text, color: color, wrap: true); state.SizeFlagsHorizontal = SizeFlags.ExpandFill;
    var row = Row(date, target, state); row.CustomMinimumSize = new Vector2(0, Ui.MinTap);
    foreach (var l in new[] { date, target, state }) l.VerticalAlignment = VerticalAlignment.Center;
    if (e is { State: UploadState.Failed } or { State: UploadState.Pending, Attempts: > 0 }) // a pending retry: now, not after its backoff
      row.AddChild(Ui.Button("Retry", () => { App.I.RetryUpload(e.RideId, e.Target); Refresh(); }, minW: 110));
    return row;
  }

  /// <summary>Connect and Reconnect: saves the app credentials, opens Strava's sign-in in the browser and waits (3 min) for the loopback
  /// redirect with a fresh state; on success the Needs-reconnect uploads are requeued and sync runs.</summary>
  async Task ConnectStrava() {
    if (_oauthCts is not null || _stravaBusy) return;
    var (id, secret) = (_id.Text.Trim(), _secret.Text.Trim());
    _stravaMsg.Text = id == "" || secret == "" ? "Paste the Client ID and Client Secret first" : "";
    if (_stravaMsg.Text != "") { Refresh(); return; }
    using var cts = _oauthCts = new CancellationTokenSource();
    try {
      var strava = App.I.SetStravaApp(id, secret);
      using var oauth = LoopbackOAuth.Start(); // disposed (port released) however the wait ends
      Refresh();
      var state = Convert.ToHexString(System.Security.Cryptography.RandomNumberGenerator.GetBytes(16)).ToLowerInvariant();
      OpenBrowser(StravaClient.AuthorizeUrl(id, oauth.Port, state, App.I.StravaOAuthBase));
      var code = await Task.Run(() => oauth.WaitForCodeAsync(state, OAuthTimeout, cts.Token));
      await Task.Run(() => strava.ExchangeCodeAsync(code, cts.Token));
      App.I.SetSyncEnabled(SyncTarget.Strava, true);
      Message?.Invoke("Strava connected", false);
    }
    catch (Exception) when (cts.IsCancellationRequested) { } // [Cancel]
    catch (OAuthDeniedException) { _stravaMsg.Text = "Strava connection cancelled"; }
    catch (TimeoutException) { _stravaMsg.Text = "Timed out waiting for Strava"; }
    catch (IOException e) { _stravaMsg.Text = e.Message; }
    catch (System.Net.Http.HttpRequestException e) when (e.StatusCode is System.Net.HttpStatusCode.BadRequest or System.Net.HttpStatusCode.Unauthorized) {
      _stravaMsg.Text = "Strava rejected the Client ID or Secret"; // the token exchange: a mistyped ID or secret
    }
    catch (Exception e) { _stravaMsg.Text = "Couldn't connect to Strava: " + e.Message; }
    finally { _oauthCts = null; }
    Refresh();
  }

  /// <summary>Stops uploads at once, then revokes and deletes the tokens (bounded wait). The app credentials stay for a later Connect.</summary>
  async Task DisconnectStrava() {
    if (App.I.Strava is not { } strava || _stravaBusy) return;
    App.I.SetSyncEnabled(SyncTarget.Strava, false);
    _stravaBusy = true; Refresh();
    try {
      using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(15));
      await Task.Run(() => strava.DisconnectAsync(cts.Token));
    } catch (Exception e) { GD.PushWarning($"Strava revoke failed (tokens deleted anyway): {e.Message}"); }
    _stravaBusy = false; _stravaMsg.Text = ""; Refresh();
  }

  async Task TestIntervals() {
    if (_ivBusy) return;
    var key = _key.Text.Trim();
    _ivError = key == "" ? "Paste your API key first" : null;
    if (_ivError is not null) { Refresh(); return; }
    _ivBusy = true; Refresh();
    try {
      var client = App.I.SetIntervalsKey(key)!;
      if (await Task.Run(() => client.TestKeyAsync(CancellationToken.None))) App.I.SetSyncEnabled(SyncTarget.Intervals, true); // bounded by the 100 s HttpClient timeout
      else _ivError = "Test failed: check the API key and your internet connection";
    } catch (Exception e) { _ivError = "Couldn't save the key: " + e.Message; }
    _ivBusy = false; Refresh();
  }

  void RemoveIntervals() {
    try { App.I.SetIntervalsKey(null); _key.Text = ""; _ivError = null; }
    catch (Exception e) { _ivError = "Couldn't remove the key: " + e.Message; }
    App.I.SetSyncEnabled(SyncTarget.Intervals, false);
    Refresh();
  }

  /// <summary>Dev harness (--connections-shot, --e2e-sync; with --sync-base): connects both services to the stub with dummy credentials.
  /// Instead of opening a browser it answers the sign-in itself: hits the real loopback callback with code "stubcode" and the URL's state.</summary>
  internal async Task DevConnect(System.Net.Http.HttpClient http) {
    OpenBrowser = url => {
      var q = System.Web.HttpUtility.ParseQueryString(new Uri(url).Query);
      _ = http.GetAsync($"{q["redirect_uri"]}?code=stubcode&state={Uri.EscapeDataString(q["state"] ?? "")}");
    };
    _id.Text = "12345"; _secret.Text = "stub-secret"; await ConnectStrava();
    _key.Text = "stub-key"; await TestIntervals();
  }
}
