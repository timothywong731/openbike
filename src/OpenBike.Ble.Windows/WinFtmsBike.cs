using System.Diagnostics;
using OpenBike.Core.Devices;
using OpenBike.Core.Sensors;
using Windows.Devices.Bluetooth;
using Windows.Devices.Bluetooth.GenericAttributeProfile;

namespace OpenBike.Ble.Windows;

public sealed class WinFtmsBike(ulong address) : IBikeConnector {
  static readonly TimeSpan CommandTimeout = TimeSpan.FromSeconds(2);

  readonly SemaphoreSlim _cmdLock = new(1, 1);
  BluetoothLEDevice? _dev;
  GattSession? _session;
  GattDeviceService? _ftms, _cps;
  GattCharacteristic? _data, _cp, _status, _cpsMeas;
  TaskCompletionSource<ControlPointResponse>? _pending;
  byte _pendingOp;
  double _balance = double.NaN; // latest CPS left-balance %, NaN = none

  public LinkState State { get; private set; }
  public BikeLimits Limits { get; private set; } = new();
  public event Action<BikeReading>? Reading;
  public event Action<LinkState>? StateChanged;

  void Set(LinkState s) { if (State == s) return; State = s; StateChanged?.Invoke(s); }

  public async Task ConnectAsync(CancellationToken ct) {
    Teardown();
    Set(LinkState.Connecting);
    try {
      _dev = await WinGatt.OpenAsync(address);
      _session = await WinGatt.OpenSessionAsync(_dev);
      _dev.ConnectionStatusChanged += OnConnectionStatus;
      _ftms = await WinGatt.GetServiceAsync(_dev, GattIds.Ftms, ct) ?? throw new IOException("FTMS service not found.");
      _data = await WinGatt.GetCharAsync(_ftms, GattIds.IndoorBikeData) ?? throw new IOException("Indoor Bike Data not found.");
      _cp = await WinGatt.GetCharAsync(_ftms, GattIds.FtmsControlPoint) ?? throw new IOException("FTMS Control Point not found.");
      _status = await WinGatt.GetCharAsync(_ftms, GattIds.FtmsStatus);

      Limits = await ReadLimitsAsync(_ftms);

      _data.ValueChanged += OnData;
      _cp.ValueChanged += OnControlPoint;
      await WinGatt.SubscribeAsync(_data, indicate: false);
      await WinGatt.SubscribeAsync(_cp, indicate: true);
      if (_status is not null) { _status.ValueChanged += OnStatus; await WinGatt.SubscribeAsync(_status, indicate: false); }

      // CPS is optional: it only adds the left/right balance.
      _cps = await WinGatt.GetServiceAsync(_dev, GattIds.CyclingPower, ct);
      if (_cps is not null && await WinGatt.GetCharAsync(_cps, GattIds.CyclingPowerMeasurement) is { } m) {
        _cpsMeas = m; m.ValueChanged += OnCps; await WinGatt.SubscribeAsync(m, indicate: false);
      }

      await TakeControlAsync(ct);
      Set(LinkState.Connected);
    } catch { Teardown(); Set(LinkState.Disconnected); throw; }
  }

  async Task<BikeLimits> ReadLimitsAsync(GattDeviceService ftms) {
    var l = new BikeLimits();
    try {
      if (await WinGatt.GetCharAsync(ftms, GattIds.SupportedPowerRange) is { } p && await WinGatt.ReadAsync(p) is { } pb) {
        var (min, max, _) = FtmsCodec.ParseSupportedPowerRange(pb); l = l with { MinPowerW = min, MaxPowerW = max };
      }
      if (await WinGatt.GetCharAsync(ftms, GattIds.SupportedInclinationRange) is { } i && await WinGatt.ReadAsync(i) is { } ib) {
        var (min, max, _) = FtmsCodec.ParseSupportedInclinationRange(ib); l = l with { MinGradePct = min, MaxGradePct = max };
      }
    } catch (FormatException e) { Debug.WriteLine($"Range frame ignored: {e.Message}"); }
    return l;
  }

  async Task TakeControlAsync(CancellationToken ct) {
    var rc = await SendAsync(FtmsCodec.RequestControl(), ct);
    var st = await SendAsync(FtmsCodec.Start(), ct);
    Debug.WriteLine($"FTMS request-control={rc} start={st}");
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
    try { return await SendAsync(encode(), ct); }
    catch (Exception e) { Debug.WriteLine($"FTMS command failed: {e.Message}"); return false; } // never throw out of the connector (unencodable value, link drop, cancel, disposed)
  }

  public Task<bool> SetGradeAsync(double gradePct, CancellationToken ct) => TrySendAsync(() => FtmsCodec.SetSimulation(gradePct), ct);
  public Task<bool> SetTargetPowerAsync(int watts, CancellationToken ct) => TrySendAsync(() => FtmsCodec.SetTargetPower(watts), ct);

  void OnData(GattCharacteristic sender, GattValueChangedEventArgs e) {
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

  void OnConnectionStatus(BluetoothLEDevice d, object _) { var s = WinGatt.Map(d.ConnectionStatus); if (s == LinkState.Disconnected && State == LinkState.Connected) Set(s); } // ignore the transient pre-connect "Disconnected"

  void Teardown() {
    if (_data is not null) _data.ValueChanged -= OnData;
    if (_cp is not null) _cp.ValueChanged -= OnControlPoint;
    if (_status is not null) _status.ValueChanged -= OnStatus;
    if (_cpsMeas is not null) _cpsMeas.ValueChanged -= OnCps;
    if (_dev is not null) _dev.ConnectionStatusChanged -= OnConnectionStatus;
    _session?.Dispose(); _session = null;
    _ftms?.Dispose(); _cps?.Dispose(); _dev?.Dispose();
    _data = null; _cp = null; _status = null; _cpsMeas = null; _ftms = null; _cps = null; _dev = null;
    Volatile.Write(ref _balance, double.NaN);
  }

  public ValueTask DisposeAsync() { Teardown(); return ValueTask.CompletedTask; }
}
