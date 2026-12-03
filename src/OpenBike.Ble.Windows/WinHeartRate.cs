using System.Diagnostics;
using OpenBike.Core.Devices;
using OpenBike.Core.Diagnostics;
using OpenBike.Core.Sensors;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;

namespace OpenBike.Ble.Windows;

/// <summary>
/// Holds the device + GATT session (MaintainConnection) for its whole lifetime so no other app can take the watch.
/// A drop only marks the link stale; the moment Windows reports the link up again the service is re-read from the Windows GATT cache
/// (uncached fallback) and the CCCD rewritten (unbonded devices forget subscriptions).
/// </summary>
/// <param name="linkPreset">BLE link parameters to request on every attach; None (default) leaves the negotiated ones (settings HrLinkPreset, for A/B rides).</param>
public sealed class WinHeartRate(ulong address, LinkPreset linkPreset = LinkPreset.None) : IHeartRateConnector {
  static readonly TimeSpan ConnectWait = TimeSpan.FromSeconds(10);

  readonly SemaphoreSlim _gate = new(1, 1); // serializes create / attach / dispose
  readonly object _stateLock = new();
  readonly CancellationTokenSource _life = new(); // cancelled first thing in DisposeAsync
  BluetoothLEDevice? _dev;
  GattSession? _session;
  GattDeviceService? _svc;
  GattCharacteristic? _hr;
  BluetoothLEPreferredConnectionParametersRequest? _linkReq; // held while connected; disposed on teardown
  volatile bool _stale = true; // subscriptions don't reflect the current link
  long _osUpTs; // OS Connected event not yet consumed by an attach (Stopwatch ticks, 0 = none)
  bool _useCache; // services known and the cache hasn't failed: re-attach may use the Windows GATT cache
  volatile bool _disposed;
  LinkState _state;
  readonly string _tag = $"[HR {address:X12}]";
  readonly DiagLog.GapWatch _gap = new($"[HR {address:X12}]");

  public LinkState State { get { lock (_stateLock) return _state; } }
  public event Action<HeartRateReading>? Reading;
  public event Action<LinkState>? StateChanged;

  /// <summary>Atomic with the drop handler: publishes Connected only if no drop landed since the attach began.</summary>
  bool TryPublishConnected() {
    lock (_stateLock) { if (_stale) { DiagLog.Write($"{_tag} publish Connected refused: link dropped during attach"); return false; } _state = LinkState.Connected; }
    DiagLog.Write($"{_tag} state -> Connected"); StateChanged?.Invoke(LinkState.Connected); return true;
  }

  void Set(LinkState s) { lock (_stateLock) { if (_state == s) return; _state = s; } DiagLog.Write($"{_tag} state -> {s}"); StateChanged?.Invoke(s); }

  public async Task ConnectAsync(CancellationToken callerCt) {
    ObjectDisposedException.ThrowIf(_disposed, this);
    DiagLog.Write($"{_tag} ConnectAsync called (state={State}, deviceCreated={_dev is not null})");
    using var linked = CancellationTokenSource.CreateLinkedTokenSource(callerCt, _life.Token);
    var ct = linked.Token;
    BluetoothLEDevice dev;
    await _gate.WaitAsync(ct);
    try {
      if (_disposed) throw new ObjectDisposedException(nameof(WinHeartRate));
      if (_dev is null) {
        Set(LinkState.Connecting);
        try {
          _dev = await WinGatt.OpenAsync(address, _tag);
          _session = await WinGatt.OpenSessionAsync(_dev, _tag);
          _dev.ConnectionStatusChanged += OnConnectionStatus;
          if (WinGatt.HasLinkParams) _dev.ConnectionParametersChanged += OnLinkParams;
        } catch { Teardown(); Set(LinkState.Disconnected); throw; }
      }
      dev = _dev!;
    } finally { _gate.Release(); }

    try {
      await WinGatt.WaitConnectedAsync(dev, ConnectWait, ct, _tag);
      await EnsureAttachedAsync(ct);
    } catch (Exception ex) { DiagLog.Write($"{_tag} ConnectAsync failed: {ex.GetType().Name} {ex.Message}"); if (State == LinkState.Connecting) Set(LinkState.Disconnected); throw; }
  }

  async Task EnsureAttachedAsync(CancellationToken callerCt) {
    using var linked = CancellationTokenSource.CreateLinkedTokenSource(callerCt, _life.Token);
    var ct = linked.Token;
    await _gate.WaitAsync(ct);
    try {
      if (_disposed || _dev is null) throw new ObjectDisposedException(nameof(WinHeartRate));
      if (State == LinkState.Connected && !_stale) return;
      Set(LinkState.Connecting);
      var t0 = Stopwatch.GetTimestamp(); DiagLog.Write($"{_tag} attach start (osStatus={_dev.ConnectionStatus})"); _gap.Reset(Interlocked.Exchange(ref _osUpTs, 0));
      try {
        _stale = false; // first: a drop during anything below is seen by TryPublishConnected
        WinGatt.RequestLinkParams(_dev, linkPreset, ref _linkReq, _tag); // per link, before discovery: the attach itself benefits
        Detach(); // fresh objects: a CCCD write through an unchanged subscription may never reach the radio
        _svc = await WinGatt.GetServiceAsync(_dev, GattIds.HeartRate, _useCache, ct, _tag) ?? throw new IOException("Heart Rate service not found.");
        _hr = await WinGatt.GetCharAsync(_svc, GattIds.HeartRateMeasurement, _tag, _useCache) ?? throw new IOException("Heart Rate Measurement not found.");
        _hr.ValueChanged += OnHr;
        await WinGatt.SubscribeAsync(_hr, indicate: false, _tag);
        if (!TryPublishConnected()) throw new IOException("Link dropped during attach.");
        _useCache = true;
        DiagLog.Write($"{_tag} attach success in {Stopwatch.GetElapsedTime(t0).TotalMilliseconds:F0}ms");
        WinGatt.LogLinkParams(_dev, _tag, "after attach");
      } catch (Exception ex) {
        DiagLog.Write($"{_tag} attach FAILED after {Stopwatch.GetElapsedTime(t0).TotalMilliseconds:F0}ms: {ex.GetType().Name} {ex.Message}");
        if (!_stale && _useCache) { _useCache = false; DiagLog.Write($"{_tag} failed on a live link: next attach discovers uncached"); } // e.g. a stale GATT cache
        _stale = true; Detach(); Set(LinkState.Disconnected); throw; }
    } finally { _gate.Release(); }
  }

  void OnLinkParams(BluetoothLEDevice d, object _) => WinGatt.LogLinkParams(d, _tag, "changed");

  void OnConnectionStatus(BluetoothLEDevice d, object _) {
    DiagLog.Write($"{_tag} BluetoothLEDevice.ConnectionStatusChanged -> {d.ConnectionStatus} (disposed={_disposed}, state={State})");
    if (_disposed) return;
    if (WinGatt.Map(d.ConnectionStatus) == LinkState.Disconnected) {
      bool wasConnected;
      lock (_stateLock) { _stale = true; wasConnected = _state == LinkState.Connected; if (wasConnected) _state = LinkState.Disconnected; }
      _gap.Dropped(); Interlocked.Exchange(ref _osUpTs, 0);
      DiagLog.Write($"{_tag} link dropped (wasConnected={wasConnected})");
      if (wasConnected) StateChanged?.Invoke(LinkState.Disconnected); // the OS keeps retrying; objects are kept
    } else {
      Interlocked.Exchange(ref _osUpTs, Stopwatch.GetTimestamp()); // consumed only by an attach that actually runs
      // attach right away: the OS-maintained session is already back, no need to wait for the ReconnectLoop tick
      _ = Task.Run(async () => { try { await EnsureAttachedAsync(CancellationToken.None); } catch (Exception e) { DiagLog.Write($"{_tag} re-attach (from status event) failed: {e.GetType().Name} {e.Message}"); } });
    }
  }

  void OnHr(GattCharacteristic sender, GattValueChangedEventArgs e) {
    _gap.Tick();
    try { Reading?.Invoke(new(DateTime.UtcNow, HeartRateCodec.Parse(WinGatt.Bytes(e.CharacteristicValue)).Bpm)); }
    catch (FormatException ex) { Debug.WriteLine($"HR frame skipped: {ex.Message}"); }
  }

  /// <summary>Drops the service objects only; the device and session stay.</summary>
  void Detach() {
    if (_hr is not null) _hr.ValueChanged -= OnHr;
    _svc?.Dispose();
    _hr = null; _svc = null;
  }

  void Teardown() {
    Detach();
    if (_dev is not null) { _dev.ConnectionStatusChanged -= OnConnectionStatus; if (WinGatt.HasLinkParams) _dev.ConnectionParametersChanged -= OnLinkParams; }
    _linkReq?.Dispose(); _linkReq = null;
    _session?.Dispose(); _session = null;
    _dev?.Dispose(); _dev = null;
  }

  public async ValueTask DisposeAsync() {
    _disposed = true;
    _life.Cancel(); // aborts an in-flight attach so shutdown doesn't block
    await _gate.WaitAsync();
    try { Teardown(); } finally { _gate.Release(); }
    _life.Dispose();
  }
}
