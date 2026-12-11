using Godot;
using OpenBike.Core.Rides;

namespace OpenBike;

/// <summary>In-ride screenshots: the action bar's camera button and the screenshot key. Kept with the ride they were taken on: JPGs named
/// after it in its folder (RideShotFiles), so a crash keeps them with the recovered ride and a discarded ride deletes them.</summary>
public static class RideShots {
  static string? _stem; static int _next; static Task _saving = Task.CompletedTask;

  /// <summary>RideScene.StartRide: shots from now on are this ride's (RideSession.FilesStem).</summary>
  public static void Begin(string stem) { End(); _stem = stem; _next = RideShotFiles.NextNumber(stem); }

  /// <summary>The ride is over (finished, or its scene left the tree): waits for the shots being encoded and written, so the summary lists
  /// them and a discarded ride's go with it. Capture saves nothing after this. ponytail: a shot taken in the last two frames before the
  /// ride ends is still on its way back from the GPU, so it lands after the summary has listed the shots (it is in the folder all the
  /// same); count the read-backs in flight and pump frames here if that ever matters.</summary>
  public static void End() {
    _stem = null;
    try { _saving.Wait(); } catch (Exception e) { GD.PushWarning($"Screenshot save failed: {e.Message}"); }
  }

  /// <summary>Saves the current frame, HUD included, at the window's size, for the ride in progress. Returns the file's path (written a
  /// few frames later), or null if nothing is saved (no ride, or the ride already has RideShotFiles.Max shots).</summary>
  /// <remarks>Never hitches the ride: a plain Texture.GetImage stalls the main thread ~33 ms at 1080p while the GPU finishes and copies
  /// the frame, so the frame comes back asynchronously (RenderingDevice.TextureGetDataAsync, a couple of frames later) and is encoded
  /// (JPG, quality 90) and written on a worker, one at a time, in the order taken. Without a RenderingDevice (headless) it reads the
  /// frame the slow way. Measured at 1080p: 0.3-0.5 ms on the main thread per shot; the frame is back from the GPU in ~30-36 ms and
  /// written ~25 ms later. ponytail: the session's first shot costs ~10 ms once (JIT and first use of the read-back, the sound and the
  /// flash); warm those up in Begin if a dropped frame there is ever noticed.</remarks>
  public static string? Capture(Viewport viewport) {
    if (_stem is not { } stem || _next is < 1 or > RideShotFiles.Max) return null;
    var path = RideShotFiles.PathFor(stem, _next++);
    var tex = viewport.GetTexture();
    if (RenderingServer.GetRenderingDevice() is { } rd)
      RenderingServer.CallOnRenderThread(Callable.From(() => { // the copy is recorded before this frame draws: the frame on screen now
        var rid = RenderingServer.TextureGetRdTexture(tex.GetRid());
        var f = rd.TextureGetFormat(rid); var (w, h, fmt) = ((int)f.Width, (int)f.Height, f.Format); var t0 = Time.GetTicksMsec();
        rd.TextureGetDataAsync(rid, 0, Callable.From<byte[]>(data => Queue(path, () => FromGpu(data, w, h, fmt), $"back from the GPU after {Time.GetTicksMsec() - t0} ms")));
      }));
    else { var img = tex.GetImage(); Queue(path, () => img, "read on the main thread"); }
    Ui.Sfx("ui_click"); // the shutter: no sound of its own
    Flash(viewport);
    return path;
  }

  static void Queue(string path, Func<Image?> image, string how) => _saving = _saving.ContinueWith(_ => {
    Image? img = null;
    try {
      var t0 = Time.GetTicksUsec();
      if ((img = image()) is null) return;
      RideShotFiles.Write(path, img.SaveJpgToBuffer(0.9f));
      GD.Print($"[shots] {System.IO.Path.GetFileName(path)} {img.GetWidth()}x{img.GetHeight()}: {how}, encoded and written in {(Time.GetTicksUsec() - t0) / 1000.0:0} ms off the main thread");
    } catch (Exception e) { GD.PushWarning($"Screenshot {path} not saved: {e.Message}"); }
    finally { img?.Dispose(); }
  }, TaskScheduler.Default);

  // The viewport's colour target as an 8-bit RGBA image (RGBA8 on Forward+ and Mobile; BGRA8 swizzled). Another format: not saved, said so.
  static Image? FromGpu(byte[] data, int w, int h, RenderingDevice.DataFormat fmt) {
    var bgra = fmt is RenderingDevice.DataFormat.B8G8R8A8Unorm or RenderingDevice.DataFormat.B8G8R8A8Srgb;
    if (!bgra && fmt is not (RenderingDevice.DataFormat.R8G8B8A8Unorm or RenderingDevice.DataFormat.R8G8B8A8Srgb)) {
      GD.PushWarning($"Screenshot: the frame's format {fmt} isn't 8-bit RGBA; not saved"); return null;
    }
    if (bgra) for (var i = 0; i + 3 < data.Length; i += 4) (data[i], data[i + 2]) = (data[i + 2], data[i]);
    var img = Image.CreateFromData(w, h, false, Image.Format.Rgba8, data);
    img.Convert(Image.Format.Rgb8); // a JPG has no alpha: the frame's is not always opaque
    return img;
  }

  // A short white flash over everything, as a camera's: the rider sees the shot was taken. It starts with the next frame, after the one saved.
  static void Flash(Viewport viewport) {
    var layer = new CanvasLayer { Layer = 100 };
    var white = new ColorRect { Color = new Color(1, 1, 1, 0.45f), MouseFilter = Control.MouseFilterEnum.Ignore };
    white.SetAnchorsPreset(Control.LayoutPreset.FullRect); layer.AddChild(white);
    viewport.AddChild(layer);
    var tw = layer.CreateTween(); tw.TweenProperty(white, "color:a", 0f, 0.25); tw.TweenCallback(Callable.From(layer.QueueFree));
  }
}
