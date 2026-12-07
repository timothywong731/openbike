namespace OpenBike.Core.Camera;

/// <summary>The ride camera: behind the rider (the default), or the rider's own view over the handlebars.</summary>
public enum CameraView { Chase, FirstPerson }

public static class CameraViews {
  /// <summary>Case-insensitive name (AppSettings.CameraView); null, blank or unknown is Chase.</summary>
  public static CameraView Parse(string? s) =>
    Enum.TryParse<CameraView>(s?.Trim(), ignoreCase: true, out var v) && Enum.IsDefined(v) ? v : CameraView.Chase;

  /// <summary>The other view (the ride's camera key).</summary>
  public static CameraView Toggle(CameraView v) => v == CameraView.Chase ? CameraView.FirstPerson : CameraView.Chase;
}
