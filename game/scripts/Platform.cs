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
  /// <summary>The app is quitting (GuardWindowForQuit has run): no new work on a worker thread, which would run into the engine's shutdown.</summary>
  public static bool Quitting => _guarded;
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

  /// <summary>Opens the first file's folder in Explorer with every one of the files in it selected (a ride's FIT and its screenshots,
  /// ready to drag into a browser). explorer.exe /select takes one file, so this asks the shell (SHOpenFolderAndSelectItems) on a
  /// background STA thread; if the shell refuses, RevealFile on the first.</summary>
  public static void RevealFiles(IReadOnlyList<string> paths) {
    if (paths.Count == 0) return;
    if (paths.Count == 1) { RevealFile(paths[0]); return; }
    var all = paths.Select(System.IO.Path.GetFullPath).ToArray(); // backslashes: the shell won't parse C:/...
    var t = new Thread(() => { if (!SelectInFolder(all)) RevealFile(all[0]); }) { IsBackground = true, Name = "RevealFiles" };
    t.SetApartmentState(ApartmentState.STA); t.Start();
  }

  static bool SelectInFolder(string[] paths) {
    nint folder = 0; var items = new List<nint>();
    try {
      if (SHParseDisplayName(System.IO.Path.GetDirectoryName(paths[0])!, 0, out folder, 0, out _) != 0) return false;
      foreach (var p in paths) if (SHParseDisplayName(p, 0, out var pidl, 0, out _) == 0) items.Add(pidl);
      var children = items.Select(ILFindLastID).ToArray(); // each file relative to the folder (a pointer into its own absolute ID)
      return children.Length > 0 && SHOpenFolderAndSelectItems(folder, (uint)children.Length, children, 0) == 0;
    } catch (Exception) { return false; }
    finally {
      foreach (var i in items) CoTaskMemFree(i);
      if (folder != 0) CoTaskMemFree(folder);
    }
  }
  [System.Runtime.InteropServices.DllImport("shell32.dll", CharSet = System.Runtime.InteropServices.CharSet.Unicode), System.Runtime.InteropServices.DefaultDllImportSearchPaths(System.Runtime.InteropServices.DllImportSearchPath.System32)]
  static extern int SHParseDisplayName(string name, nint bindCtx, out nint pidl, uint sfgaoIn, out uint sfgaoOut);
  [System.Runtime.InteropServices.DllImport("shell32.dll"), System.Runtime.InteropServices.DefaultDllImportSearchPaths(System.Runtime.InteropServices.DllImportSearchPath.System32)] static extern int SHOpenFolderAndSelectItems(nint folder, uint count, nint[] items, uint flags);
  [System.Runtime.InteropServices.DllImport("shell32.dll"), System.Runtime.InteropServices.DefaultDllImportSearchPaths(System.Runtime.InteropServices.DllImportSearchPath.System32)] static extern nint ILFindLastID(nint pidl);
  [System.Runtime.InteropServices.DllImport("ole32.dll"), System.Runtime.InteropServices.DefaultDllImportSearchPaths(System.Runtime.InteropServices.DllImportSearchPath.System32)] static extern void CoTaskMemFree(nint p);
}
