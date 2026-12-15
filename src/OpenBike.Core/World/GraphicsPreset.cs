namespace OpenBike.Core.World;

/// <summary>What a Graphics setting (AppSettings.WorldDetail: Low | Medium | High | Ultra) switches in the renderer. The game maps the
/// numbers onto Godot (RideLook.cs): quality levels are RenderingServer's enums (SSAO/SSIL 0 very low..4 ultra, soft shadows 0 hard..5 ultra).
/// Low runs the Mobile renderer for weak PCs (it applies at the next start, RendererSwitch); the rest run Forward+.</summary>
/// <param name="ShadowDistanceM">The sun's shadow reach; the golden-hour sun throws shadows about twice an object's height.</param>
/// <param name="Msaa">MSAA samples: 0, 2, 4 or 8.</param>
/// <param name="Fxaa">Screen-space FXAA, for the presets without MSAA.</param>
/// <param name="LodThreshold">Viewport mesh LOD threshold in pixels (Godot's default 1; higher drops detail sooner).</param>
/// <param name="BushDensity">Share of the decorative verge bushes drawn (the OSM trees are real and always drawn).</param>
/// <param name="RichMaterials">The scanned surfaces, relief and light weathering on London's walls, roofs, structures and ground
/// (docs/art/rich-materials-pilot.md): Ultra (and any preset above it) only.</param>
public sealed record GraphicsPreset(string Renderer, bool Ssao, int SsaoQuality, bool Ssil, int SsilQuality, bool Glow, bool VolumetricFog,
    float ShadowDistanceM, int ShadowSplits, int SoftShadowQuality, int ShadowAtlas, int Msaa, bool Fxaa, bool Taa, float LodThreshold, float BushDensity,
    bool RichMaterials = false) {
  public const string Mobile = "mobile", ForwardPlus = "forward_plus";

  public static GraphicsPreset For(string? setting) => WorldDetailLevel.IndexOf(setting) switch {
    0 => new(Mobile, false, 0, false, 0, false, false, 120, 2, 1, 2048, 0, true, false, 2f, 0.5f),
    1 => new(ForwardPlus, true, 1, false, 0, true, false, 200, 4, 2, 4096, 2, false, false, 1.5f, 0.75f),
    // Ultra, the default on a discrete GPU (graphics before frame rate: no stall over 100 ms, a 1% low of 30 FPS, docs/perf). MSAA 8x and
    // no TAA: TAA blurred the facets and ghosted the London Eye's spokes; SDFGI muddied the shade and SSR showed nothing (1.4 screenshots).
    3 => new(ForwardPlus, true, 4, true, 4, true, true, 500, 4, 5, 8192, 8, false, false, 0.25f, 1f, RichMaterials: true),
    _ => new(ForwardPlus, true, 2, true, 1, true, true, 280, 4, 3, 4096, 4, false, false, 1f, 1f),
  };

  /// <summary>The Graphics setting a first start picks (no WorldDetail saved): Ultra on a discrete GPU, Medium on anything else (integrated,
  /// virtual, software or unknown). <paramref name="adapterType"/> is Godot's RenderingServer.GetVideoAdapterType (RenderingDevice.DeviceType).</summary>
  public static string DefaultSetting(GpuType adapterType) => adapterType == GpuType.Discrete ? "Ultra" : "Medium";
}

/// <summary>Godot's RenderingDevice.DeviceType, same order (Core has no Godot reference).</summary>
public enum GpuType { Other, Integrated, Discrete, Virtual, Cpu }

/// <summary>Godot picks its renderer at start-up (project.godot: Forward+). A preset that wants the other one relaunches the game once with
/// Godot's own --rendering-method flag. Any explicit flag on the command line wins, so a relaunch can never loop.</summary>
public static class RendererSwitch {
  public const string Flag = "--rendering-method", RelaunchedEnv = "OPENBIKE_RELAUNCHED";

  /// <summary>The arguments to relaunch with, or null to carry on as running. <paramref name="args"/> is the whole command line after the
  /// executable (Godot strips the engine flags it consumed from its own list, so the caller passes the process's): the flag goes before
  /// the "--" that starts the user arguments. A fallback renderer (gl_compatibility: no Vulkan or D3D12) is never switched.</summary>
  public static string[]? RelaunchArgs(string running, string wanted, IReadOnlyList<string> args, bool relaunched = false) {
    if (relaunched || args.Any(IsHarness)) return null;
    if (running == wanted || running is not (Mobile or ForwardPlus) || args.Contains(Flag)) return null;
    var user = args.ToList().IndexOf("--") is var i and >= 0 ? i : args.Count;
    return [.. args.Take(user), Flag, wanted, .. args.Skip(user)];
  }

  /// <summary>A flag of a run that quits by itself (a scripted check, a capture, a perf run, a Ride.tscn --auto-lap). Such a run is never
  /// relaunched: it must be the process that does the work, or a script would read the parent's exit 0 and empty output while a child did
  /// the work. With a saved Low it therefore runs on Forward+; pass --rendering-method mobile to check Low.</summary>
  public static bool IsHarness(string arg) => arg.StartsWith("--e2e") || arg.EndsWith("-shot")
    || arg is "--perf" or "--auto-lap" or "--lane-check" or "--input-check" or "--junction-check" or "--screenshot" or "--cam-strip";

  const string Mobile = GraphicsPreset.Mobile, ForwardPlus = GraphicsPreset.ForwardPlus;
}

/// <summary>Verge bushes sit on one fixed grid; a preset keeps a candidate when its independent position hash falls under the density,
/// so a lower preset's bushes are always a subset of a higher one's (the lane gate checks High).</summary>
public static class BushThinning {
  public static bool Keep(int hash, float density) => (hash & 0xFFFF) / 65535.0 <= density;
}
