using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Rich materials (docs/art/rich-materials-pilot.md; network-wide from 1.4): CC0 tiling scans, relief and light weathering
/// (style/shaders/rich.gdshaderinc) on London's buildings, frontages, landmarks, Nash terraces, bridges, viaducts, structure walls and
/// ground. On with the Graphics preset (GraphicsPreset.RichMaterials: Ultra); the dev flags --rich-materials and --no-rich-materials
/// override it. Off, the global rich_on is false and nothing changes. The shaders only change, so no draw call is added.</summary>
public static class RichMaterials {
  static readonly bool? Override = OS.GetCmdlineUserArgs() is var a && a.Contains("--rich-materials") ? true : a.Contains("--no-rich-materials") ? false : null;
  public static bool On => Override ?? GraphicsPreset.For(App.I.Settings.WorldDetail).RichMaterials;

  static readonly Lazy<Resource> albedo = new(() => GD.Load<Resource>("res://assets/textures/rich/rich-albedo.webp"));
  static readonly Lazy<Resource> nrm = new(() => GD.Load<Resource>("res://assets/textures/rich/rich-nrm.webp"));

  /// <summary>Sets the shaders' rich_on for a new world kit (the preset may have changed since the last ride).</summary>
  public static void Begin() => RenderingServer.GlobalShaderParameterSet("rich_on", On);

  /// <summary>Gives a material whose shader includes rich.gdshaderinc the texture arrays; nothing when off.</summary>
  public static void Bind(Material? m) {
    if (!On || m is not ShaderMaterial s) return;
    s.SetShaderParameter("rich_albedo", albedo.Value);
    s.SetShaderParameter("rich_nrm", nrm.Value);
  }

  /// <summary>The rich finish (rich_finish.gdshader) for a vertex-coloured glTF material, with its roughness, metal and sheen; null for
  /// one it leaves alone (emissive, see-through or with sRGB vertex colours) or when off. <paramref name="structure"/>: a bridge's,
  /// viaduct's or wall's, whose pale faces are concrete.</summary>
  public static ShaderMaterial? Finish(BaseMaterial3D source, bool structure = false) {
    if (!On || source.VertexColorIsSrgb || source.EmissionEnabled || source.Transparency != BaseMaterial3D.TransparencyEnum.Disabled) return null;
    var m = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/rich_finish.gdshader"), ResourceName = source.ResourceName };
    m.SetShaderParameter("roughness", source.Roughness);
    m.SetShaderParameter("metallic", source.Metallic);
    m.SetShaderParameter("specular", source.MetallicSpecular);
    var name = source.ResourceName.ToLowerInvariant();
    m.SetShaderParameter("glazing", name.Contains("glazing") || name.Contains("window") || name.Contains("glass"));
    m.SetShaderParameter("structure", structure);
    m.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
    Bind(m);
    return m;
  }

  /// <summary>A merged structure kit's finish swapped for the rich one in place (its index stays, so the chunks' surfaces are as many).</summary>
  internal static void Structure(Material[] mats, int finish) {
    if (finish >= 0 && finish < mats.Length && mats[finish] is BaseMaterial3D b && Finish(b, structure: true) is { } rich) mats[finish] = rich;
  }
}
