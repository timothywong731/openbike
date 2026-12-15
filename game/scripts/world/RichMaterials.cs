using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The rich-materials pilot (docs/art/rich-materials-pilot.md), dev flag --rich-materials: CC0 tiling scans, relief and
/// weathering (style/shaders/rich.gdshaderinc) on the landmarks, buildings, frontages and ground of the Trafalgar Square, Whitehall,
/// Westminster, Birdcage Walk, The Mall and Buckingham Palace corridor. Without the flag the box stays empty and nothing changes.</summary>
public static class RichMaterials {
  public static readonly bool On = OS.GetCmdlineUserArgs().Contains("--rich-materials");
  // ponytail: one BNG box round the corridor; a per-chunk list in the world data if the look rolls out area by area
  const double E0 = 528900, N0 = 179300, E1 = 530450, N1 = 180650;

  static readonly Lazy<Resource> albedo = new(() => GD.Load<Resource>("res://assets/textures/rich/rich-albedo.webp"));
  static readonly Lazy<Resource> nrm = new(() => GD.Load<Resource>("res://assets/textures/rich/rich-nrm.webp"));

  /// <summary>Is BNG (e, n) in the pilot corridor, with the flag on.</summary>
  public static bool Inside(double e, double n) => On && e > E0 && e < E1 && n > N0 && n < N1;

  /// <summary>Sets the shaders' rich_box in the game frame of <paramref name="origin"/> (empty without the flag).</summary>
  public static void Begin(Origin origin) {
    var box = On ? new Vector4((float)(E0 - origin.E), (float)(origin.N - N1), (float)(E1 - origin.E), (float)(origin.N - N0)) : new Vector4(1, 1, 0, 0);
    RenderingServer.GlobalShaderParameterSet("rich_box", box);
  }

  /// <summary>Gives a material whose shader includes rich.gdshaderinc the texture arrays; nothing without the flag.</summary>
  public static void Bind(Material? m) {
    if (!On || m is not ShaderMaterial s) return;
    s.SetShaderParameter("rich_albedo", albedo.Value);
    s.SetShaderParameter("rich_nrm", nrm.Value);
  }

  /// <summary>The pilot's finish for a landmark's vertex-coloured glTF material (rich_finish.gdshader), with its roughness, metal and
  /// sheen; null for one it leaves alone (emissive or see-through).</summary>
  public static ShaderMaterial? Finish(BaseMaterial3D source) {
    if (source.EmissionEnabled || source.Transparency != BaseMaterial3D.TransparencyEnum.Disabled) return null;
    var m = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/rich_finish.gdshader") };
    m.SetShaderParameter("roughness", source.Roughness);
    m.SetShaderParameter("metallic", source.Metallic);
    m.SetShaderParameter("specular", source.MetallicSpecular);
    var name = source.ResourceName.ToLowerInvariant();
    m.SetShaderParameter("glazing", name.Contains("glazing") || name.Contains("window") || name.Contains("glass"));
    m.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
    Bind(m);
    return m;
  }
}
