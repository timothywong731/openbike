using System.Diagnostics;
using HttpClient = System.Net.Http.HttpClient;
using Environment = System.Environment;
using Godot;
using Microsoft.Win32;
using OpenBike.Core.Updates;

namespace OpenBike;

public partial class Main {
  bool _rideRequested, _updateOpen;

  async Task CheckForUpdate() {
    if (!OperatingSystem.IsWindows()) return;
    using var cancel = new CancellationTokenSource();
    void Stop() => cancel.Cancel();
    TreeExiting += Stop;
    try {
      // MSI installs only. A copied export must never replace another installation.
      if (Registry.GetValue(@"HKEY_CURRENT_USER\Software\OpenBike", "InstallLocation", null) is not string folder ||
          !string.Equals(Environment.ProcessPath, Path.Combine(folder, "OpenBike.exe"), StringComparison.OrdinalIgnoreCase)) return;
      var current = typeof(Main).Assembly.GetName().Version!;
      using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(8), MaxResponseContentBufferSize = 8192 };
      http.DefaultRequestHeaders.UserAgent.ParseAdd("OpenBike/" + current.ToString(3));
      var json = await http.GetStringAsync(ReleaseUpdate.Feed, cancel.Token);
      if (cancel.IsCancellationRequested || _rideRequested || ReleaseUpdate.Read(json, current) is not { } update) return;

      _updateOpen = true;
      var prompt = new ConfirmationDialog {
        Title = "OpenBike update", OkButtonText = "Update now", CancelButtonText = "Not now",
        DialogText = $"OpenBike {update.Version} is available  ·  {update.Size / 1_000_000.0:0} MB\n\n" +
          "Download and install the update now?\nOpenBike will close after the download. Your rides and settings will stay on this PC."
      };
      var choice = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
      prompt.Confirmed += () => choice.TrySetResult(true);
      prompt.Canceled += () => choice.TrySetResult(false);
      AddChild(prompt);
      prompt.PopupCentered();
      bool accepted = await choice.Task.WaitAsync(cancel.Token);
      prompt.QueueFree();
      if (!accepted) return;
      await DownloadUpdate(update, http, cancel);
    }
    catch (Exception ex) {
      // An unavailable feed must not block an offline ride.
      if (!cancel.IsCancellationRequested) GD.Print($"[updates] Check unavailable ({ex.GetType().Name})");
    }
    finally {
      if (IsInstanceValid(this)) TreeExiting -= Stop;
      _updateOpen = false;
    }
  }

  async Task DownloadUpdate(ReleaseUpdate update, HttpClient http, CancellationTokenSource cancel) {
    var dialog = new AcceptDialog { Title = $"Updating OpenBike to {update.Version}", OkButtonText = "Cancel",
      DialogText = "Downloading from GitHub…  0%", MinSize = new Vector2I(380, 140) };
    dialog.Confirmed += () => cancel.Cancel();
    dialog.Canceled += () => cancel.Cancel();
    AddChild(dialog);
    dialog.PopupCentered();
    try {
      var progress = new Progress<int>(p => {
        if (IsInstanceValid(dialog) && dialog.Visible) dialog.DialogText = $"Downloading from GitHub…  {p}%";
      });
      using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancel.Token);
      limit.CancelAfter(TimeSpan.FromMinutes(45));
      var cache = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "OpenBike", "Updates");
      var path = await update.Download(http, cache, progress, limit.Token);
      if (cancel.IsCancellationRequested) return;
      var start = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "msiexec.exe")) {
        UseShellExecute = false, WorkingDirectory = Environment.SystemDirectory,
        ArgumentList = { "/i", path, "/norestart", "OPENBIKEUPDATE=1" }
      };
      using var process = System.Diagnostics.Process.Start(start) ?? throw new IOException("Windows Installer could not start.");
      App.QuitQuietly(GetTree());
    }
    catch (Exception) {
      if (!cancel.IsCancellationRequested) Toast("Update failed. Keep riding and try again next time you start OpenBike.", true);
    }
    finally { if (IsInstanceValid(dialog)) dialog.QueueFree(); }
  }
}
