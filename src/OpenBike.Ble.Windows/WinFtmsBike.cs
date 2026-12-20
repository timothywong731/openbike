using System.Diagnostics;
using OpenBike.Core.Devices;
using OpenBike.Core.Diagnostics;
using OpenBike.Core.Sensors;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;

namespace OpenBike.Ble.Windows;

/// <param name="linkPreset">BLE link parameters to request on every attach. Balanced: measured on the Atom, 50 ms / latency 10 / 6 s -> 60 ms / 0 / 4 s,
/// so commands no longer wait for a latency-10 wake-up (task-17a report).</param>
public sealed class WinFtmsBike(ulong address, LinkPreset linkPreset = LinkPreset.Balanced) : IBikeConnector {
  static readonly TimeSpan CommandTimeout = TimeSpan.FromSeconds(2);

  static readonly TimeSpan ConnectWait = TimeSpan.FromSeconds(10);

  readonly SemaphoreSlim _cmdLock = new(1, 1);
  readonly SemaphoreSlim _gate = new(1, 1); // serializes create / attach / dispose
  readonly object _stateLock = new();
  readonly CancellationTokenSource _life = new(); // cancelled first thing in DisposeAsync
  BluetoothLEDevice? _dev;
  GattSession? _session;
  GattDeviceService? _ftms, _cps;
  GattCharacteristic? _data, _cp, _status, _cpsMeas;
  GattDeviceService? _wattbike;
  GattCharacteristic? _shifter;
  volatile WattbikeButtons? _buttons;
  TaskCompletionSource<ControlPointResponse>? _pending;
  byte _pendingOp;
  double _balance = double.NaN; // latest CPS left-balance %, NaN = none
  byte[]? _lastTarget;          // last grade / target-power command, resent after a re-attach
  readonly LinkPrefs _link = new(linkPreset, $"[FTMS {address:X12}]"); // preferred link parameters, held while connected
  volatile bool _stale = true;  // subscriptions don't reflect the current link
  long _osUpTs;                 // OS Connected event not yet consumed by an attach (Stopwatch ticks, 0 = none)
  bool _useCache;           // services known and the cache hasn't failed: re-attach may use the Windows GATT cache
  volatile bool _disposed;
  LinkState _state;
  readonly string _tag = $"[FTMS {address:X12}]";
  readonly DiagLog.GapWatch _gap = new($"[FTMS {address:X12}]");

  public LinkState State { get { lock (_stateLock) return _state; } }
  public BikeLimits Limits { get; private set; } = new();
  public event Action<BikeReading>? Reading;
  public event Action<LinkState>? StateChanged;
  public BikeButton? ReadButton() => _buttons?.Read();
  public int? Gear => _buttons?.Gear;

  /// <summary>Atomic with the drop handler: publishes Connected only if no drop landed since the attach began.</summary>
  bool TryPublishConnected() {
    lock (_stateLock) { if (_stale) { DiagLog.Write($"{_tag} publish Connected refused: link dropped during attach"); return false; } _state = LinkState.Connected; }
    DiagLog.Write($"{_tag} state -> Connected"); StateChanged?.Invoke(LinkState.Connected); return true;
  }

  void Set(LinkState s) { lock (_stateLock) { if (_state == s) return; _state = s; } DiagLog.Write($"{_tag} state -> {s}"); StateChanged?.Invoke(s); }

  /// <summary>
  /// First call creates the device + GATT session (MaintainConnection) and keeps them until DisposeAsync.
  /// Later calls (ReconnectLoop) just wait for the OS to re-attach, then re-discover and re-subscribe.
  /// </summary>
  public async Task ConnectAsync(CancellationToken callerCt) {
    ObjectDisposedException.ThrowIf(_disposed, this);
    DiagLog.Write($"{_tag} ConnectAsync called (state={State}, deviceCreated={_dev is not null})");
    using var linked = CancellationTokenSource.CreateLinkedTokenSource(callerCt, _life.Token);
    var ct = linked.Token;
    BluetoothLEDevice dev;
    await _gate.WaitAsync(ct);
    try {
      if (_disposed) throw new ObjectDisposedException(nameof(WinFtmsBike));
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
      if (_disposed || _dev is null) throw new ObjectDisposedException(nameof(WinFtmsBike));
      if (State == LinkState.Connected && !_stale) return;
      Set(LinkState.Connecting);
      var t0 = Stopwatch.GetTimestamp(); DiagLog.Write($"{_tag} attach start (osStatus={_dev.ConnectionStatus})"); _gap.Reset(Interlocked.Exchange(ref _osUpTs, 0));
      try {
        _stale = false; // first: a drop during anything below is seen by TryPublishConnected
        _link.Request(_dev); // per link, before discovery: the attach itself benefits
        var cached = _useCache;
        Detach(); // fresh objects: a CCCD write through an unchanged subscription may never reach the radio
        _ftms = await WinGatt.GetServiceAsync(_dev, GattIds.Ftms, cached, ct, _tag) ?? throw new IOException("FTMS service not found.");
        _data = await WinGatt.GetCharAsync(_ftms, GattIds.IndoorBikeData, _tag, cached) ?? throw new IOException("Indoor Bike Data not found.");
        _cp = await WinGatt.GetCharAsync(_ftms, GattIds.FtmsControlPoint, _tag, cached) ?? throw new IOException("FTMS Control Point not found.");
        _status = await WinGatt.GetCharAsync(_ftms, GattIds.FtmsStatus, _tag, cached);

        if (!cached) Limits = await ReadLimitsAsync(_ftms); // fixed per bike: read once

        _data.ValueChanged += OnData;
        _cp.ValueChanged += OnControlPoint;
        await WinGatt.SubscribeAsync(_data, indicate: false, _tag);
        await WinGatt.SubscribeAsync(_cp, indicate: true, _tag);
        if (_status is not null) { _status.ValueChanged += OnStatus; await WinGatt.SubscribeAsync(_status, indicate: false, _tag); }

        // CPS is optional: it only adds the left/right balance.
        _cps = await WinGatt.GetServiceAsync(_dev, GattIds.CyclingPower, cached, ct, _tag);
        if (_cps is not null && await WinGatt.GetCharAsync(_cps, GattIds.CyclingPowerMeasurement, _tag, cached) is { } m) {
          _cpsMeas = m; m.ValueChanged += OnCps; await WinGatt.SubscribeAsync(m, indicate: false, _tag);
        }

        await TakeControlAsync(ct); // also resends the last grade / target power
        await AttachButtonsAsync(_dev, cached, ct);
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

  async Task AttachButtonsAsync(BluetoothLEDevice dev, bool cached, CancellationToken ct) {
    try {
      if (!dev.Name.StartsWith("Wattbike", StringComparison.OrdinalIgnoreCase)) return;
      _wattbike = await WinGatt.GetServiceAsync(dev, GattIds.Wattbike, cached, ct, _tag);
      if (_wattbike is null) return;
      _shifter = await WinGatt.GetCharAsync(_wattbike, GattIds.WattbikeNotify, _tag, cached);
      if (_shifter is null) return;
      _shifter.ValueChanged += OnShifter;
      await WinGatt.SubscribeAsync(_shifter, indicate: false, _tag);
      _buttons = new WattbikeButtons();
    } catch (Exception e) when (!ct.IsCancellationRequested) {
      DiagLog.Write($"{_tag} optional Wattbike buttons unavailable: {e.Message}");
    }
  }

  void OnShifter(GattCharacteristic sender, GattValueChangedEventArgs e) {
    var buttons = _buttons;
    if (sender == _shifter && !_stale) buttons?.Receive(WinGatt.Bytes(e.CharacteristicValue), Environment.TickCount64);
  }

  async Task<BikeLimits> ReadLimitsAsync(GattDeviceService ftms) {
    var l = new BikeLimits();
    try {
      if (await WinGatt.GetCharAsync(ftms, GattIds.SupportedPowerRange, _tag) is { } p && await WinGatt.ReadAsync(p) is { } pb) {
        var (min, max, step) = FtmsCodec.ParseSupportedPowerRange(pb); l = l with { MinPowerW = min, MaxPowerW = max, PowerStepW = step > 0 ? step : l.PowerStepW };
      }
      if (await WinGatt.GetCharAsync(ftms, GattIds.SupportedInclinationRange, _tag) is { } i && await WinGatt.ReadAsync(i) is { } ib) {
        var (min, max, _) = FtmsCodec.ParseSupportedInclinationRange(ib); l = l with { MinGradePct = min, MaxGradePct = max };
      }
    } catch (FormatException e) { Debug.WriteLine($"Range frame ignored: {e.Message}"); }
    DiagLog.Write($"{_tag} limits: power {l.MinPowerW}-{l.MaxPowerW} W step {l.PowerStepW}, grade {l.MinGradePct}..{l.MaxGradePct} %");
    return l;
  }

  async Task TakeControlAsync(CancellationToken ct) {
    var rc = await SendAsync(FtmsCodec.RequestControl(), ct);
    var st = await SendAsync(FtmsCodec.Start(), ct);
    var last = _lastTarget;
    var re = last is null || await SendAsync(last, ct);
    Debug.WriteLine($"FTMS request-control={rc} start={st} resend={re}");
  }

  /// <summary>Writes a control-point command and waits (2 s) for its indication. True when Result == 0x01.</summary>
  async Task<bool> SendAsync(byte[] cmd, CancellationToken ct) {
    var cp = _cp;
    if (cp is null) return false;
    await _cmdLock.WaitAsync(ct);
    try {
      var tcs = new TaskCompletionSource<ControlPointResponse>(TaskCreationOptions.RunContinuationsAsynchronously);
      _pendingOp = cmd[0]; _pending = tcs; // registered before the write: the indication can beat the write result
      var w = await cp.WriteValueWithResultAsync(WinGatt.Buffer(cmd));
      if (w.Status != GattCommunicationStatus.Success) return false;
      if (await Task.WhenAny(tcs.Task, Task.Delay(CommandTimeout, ct)) != tcs.Task) return false;
      return tcs.Task.Result.Result == 0x01;
    } finally { _pending = null; _cmdLock.Release(); }
  }

  async Task<bool> TrySendAsync(Func<byte[]> encode, CancellationToken ct) {
    try { var cmd = encode(); _lastTarget = cmd; return await SendAsync(cmd, ct); }
    catch (Exception e) { Debug.WriteLine($"FTMS command failed: {e.Message}"); return false; } // never throw out of the connector (unencodable value, link drop, cancel, disposed)
  }

  public Task<bool> SetGradeAsync(double gradePct, CancellationToken ct) => TrySendAsync(() => FtmsCodec.SetSimulation(gradePct), ct);
  public Task<bool> SetTargetPowerAsync(int watts, CancellationToken ct) => TrySendAsync(() => FtmsCodec.SetTargetPower(watts), ct);

  void OnData(GattCharacteristic sender, GattValueChangedEventArgs e) {
    _gap.Tick();
    try {
      var d = FtmsCodec.ParseIndoorBikeData(WinGatt.Bytes(e.CharacteristicValue));
      var bal = Volatile.Read(ref _balance);
      Reading?.Invoke(new(DateTime.UtcNow, d.PowerW ?? 0, d.CadenceRpm ?? 0, double.IsNaN(bal) ? null : bal));
    } catch (FormatException ex) { Debug.WriteLine($"Indoor Bike Data frame skipped: {ex.Message}"); }
  }

  void OnCps(GattCharacteristic sender, GattValueChangedEventArgs e) {
    try { Volatile.Write(ref _balance, CyclingPowerCodec.Parse(WinGatt.Bytes(e.CharacteristicValue)).BalanceLeftPct ?? double.NaN); }
    catch (FormatException ex) { Debug.WriteLine($"CPS frame skipped: {ex.Message}"); }
  }

  void OnControlPoint(GattCharacteristic sender, GattValueChangedEventArgs e) {
    try {
      var r = FtmsCodec.ParseControlPointResponse(WinGatt.Bytes(e.CharacteristicValue));
      if (_pending is { } p && r.RequestOpCode == _pendingOp) p.TrySetResult(r);
    } catch (FormatException ex) { Debug.WriteLine($"Control Point frame skipped: {ex.Message}"); }
  }

  void OnStatus(GattCharacteristic sender, GattValueChangedEventArgs e) {
    try { if (!FtmsCodec.IsControlLost(WinGatt.Bytes(e.CharacteristicValue))) return; }
    catch (Exception ex) { Debug.WriteLine($"Status frame skipped: {ex.Message}"); return; }
    _ = Task.Run(async () => { try { await TakeControlAsync(CancellationToken.None); } catch (Exception ex) { Debug.WriteLine($"Re-take control failed: {ex.Message}"); } });
  }

  void OnLinkParams(BluetoothLEDevice d, object _) => _link.OnChanged(d);

  void OnConnectionStatus(BluetoothLEDevice d, object _) {
    DiagLog.Write($"{_tag} BluetoothLEDevice.ConnectionStatusChanged -> {d.ConnectionStatus} (disposed={_disposed}, state={State})");
    if (_disposed) return;
    if (WinGatt.Map(d.ConnectionStatus) == LinkState.Disconnected) {
      bool wasConnected;
      lock (_stateLock) { _stale = true; wasConnected = _state == LinkState.Connected; if (wasConnected) _state = LinkState.Disconnected; }
      _gap.Dropped(); Interlocked.Exchange(ref _osUpTs, 0);
      _buttons = null;
      DiagLog.Write($"{_tag} link dropped (wasConnected={wasConnected})");
      if (wasConnected) StateChanged?.Invoke(LinkState.Disconnected); // the OS keeps retrying; objects are kept
    } else {
      Interlocked.Exchange(ref _osUpTs, Stopwatch.GetTimestamp()); // consumed only by an attach that actually runs
      // attach right away: the OS-maintained session is already back, no need to wait for the ReconnectLoop tick
      _ = Task.Run(async () => { try { await EnsureAttachedAsync(CancellationToken.None); } catch (Exception e) { DiagLog.Write($"{_tag} re-attach (from status event) failed: {e.GetType().Name} {e.Message}"); } });
    }
  }

  /// <summary>Drops the service objects only; the device and session stay.</summary>
  void Detach() {
    _buttons = null;
    if (_shifter is not null) _shifter.ValueChanged -= OnShifter;
    _wattbike?.Dispose(); _shifter = null; _wattbike = null;
    if (_data is not null) _data.ValueChanged -= OnData;
    if (_cp is not null) _cp.ValueChanged -= OnControlPoint;
    if (_status is not null) _status.ValueChanged -= OnStatus;
    if (_cpsMeas is not null) _cpsMeas.ValueChanged -= OnCps;
    _ftms?.Dispose(); _cps?.Dispose();
    _data = null; _cp = null; _status = null; _cpsMeas = null; _ftms = null; _cps = null;
    Volatile.Write(ref _balance, double.NaN);
  }

  void Teardown() {
    Detach();
    if (_dev is not null) { _dev.ConnectionStatusChanged -= OnConnectionStatus; if (WinGatt.HasLinkParams) _dev.ConnectionParametersChanged -= OnLinkParams; }
    _link.Release();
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
