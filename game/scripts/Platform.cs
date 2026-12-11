using OpenBike.Ble.Windows;
using OpenBike.Core.Devices;
using OpenBike.Core.Display;
using OpenBike.Core.Sync;

namespace OpenBike;

/// <summary>Composition root for platform types: the only game file that references OpenBike.Ble.Windows.</summary>
public static class Platform {
  public static IDeviceScanner CreateScanner() => new WinBleScanner();
  public static IBikeConnector CreateBike(ulong address) => new WinFtmsBike(address);
  public static IHeartRateConnector CreateHeartRate(ulong address, LinkPreset linkPreset) => new WinHeartRate(address, linkPreset);
  /// <summary>DPAPI (CurrentUser) secrets file; <paramref name="warning"/> is set when an unreadable file was moved aside and the store starts empty.</summary>
  public static ISecretStore CreateSecretStore(string path, out string? warning) { var s = new DpapiSecretStore(path); warning = s.LoadWarning; return s; }
  /// <summary>The Windows double-click time (Mouse settings), read each time it is asked for: a double tap's window. 500 ms when it can't be
  /// read (DoubleTap.WindowMs).</summary>
  public static uint DoubleClickMs { get { try { return DoubleTap.WindowMs(GetDoubleClickTime()); } catch (Exception) { return DoubleTap.WindowMs(null); } } }
  [System.Runtime.InteropServices.DllImport("user32.dll"), System.Runtime.InteropServices.DefaultDllImportSearchPaths(System.Runtime.InteropServices.DllImportSearchPath.System32)]
  static extern uint GetDoubleClickTime();

  static bool _guarded;
  /// <summary>The app is quitting (App.QuitQuietly, App.Shutdown: the close request or the tree exiting): from now on the main window
  /// ignores further closes, drags and timers, and no window message reaches Godot, whose 4.7.2 window procedure can crash the shutdown
  /// (QuitWindowGuard). Once per process: a second call does nothing (no second thunk). Main thread.</summary>
  public static void GuardWindowForQuit() {
    if (_guarded) return;
    _guarded = true;
    if (!QuitWindowGuard.Install((nint)Godot.DisplayServer.WindowGetNativeHandle(Godot.DisplayServer.HandleType.WindowHandle)))
      OpenBike.Core.Diagnostics.DiagLog.Write("quit guard not installed"); // not x64, or SetWindowLongPtrW failed: a crash at exit is unguarded
  }
  /// <summary>Opens the file's folder in Explorer with the file selected; just the folder if Explorer can't be started.</summary>
  public static void RevealFile(string path) {
    try { System.Diagnostics.Process.Start("explorer.exe", $"/select,\"{path}\"")?.Dispose(); }
    catch (Exception) { Godot.OS.ShellOpen(System.IO.Path.GetDirectoryName(path)!); }
  }
}
