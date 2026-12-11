using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public partial class HeritageDressing : Node3D {
  /// <summary>The hero landmarks' sites (game/assets/manifest/heritage.json, art bible section 6); none with --nearby-off.</summary>
  static readonly Lazy<(string Dir, HeritageSite[] Sites)> shipped = new(() =>
    HeritageSite.Parse(Godot.FileAccess.GetFileAsString("res://assets/manifest/heritage.json")));
  static readonly Lazy<(string Dir, HeritageSite[] Sites)> manifest = new(() => OS.GetCmdlineUserArgs().Contains("--nearby-off") ? ("", []) : shipped.Value);

  /// <summary>A hero's site in the shipped manifest, whatever --nearby-off says (the legacy world's mosque and the kit's keep-outs read it).</summary>
  internal static HeritageSite Site(string name) => shipped.Value.Sites.Single(s => s.Name == name);

  [Export] public bool Mall { get; set; }

  internal static HashSet<string> Available() {
    var (dir, sites) = manifest.Value;
    return sites.Select(site => site.Name).Where(model => ResourceLoader.Exists(dir + model + ".glb")).ToHashSet();
  }

  public override void _Ready() {
    var available = Available();
    var origin = App.I.World.World.Origin;
    var (dir, sites) = manifest.Value;
    foreach (var (model, e, n, mall) in sites) {
      if (mall != Mall || !available.Contains(model)) continue;
      var scene = GD.Load<PackedScene>(dir + model + ".glb");
      var node = scene.Instantiate<Node3D>();
      var p = WorldFrame.ToLocal(e, n, 0, origin.E, origin.N);
      AddChild(node);
      node.GlobalPosition = new Vector3(p.X, p.Y, p.Z);
      foreach (var mesh in node.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>()) {
        mesh.VisibilityRangeEnd = 1500;
        mesh.VisibilityRangeEndMargin = 50;
        StoneFinish(mesh);
      }
      GD.Print($"[heritage] {model}");
    }
  }

  internal static void StoneFinish(MeshInstance3D mesh) {
    if (mesh.Mesh is not ArrayMesh array) return;
    for (var i = 0; i < array.GetSurfaceCount(); i++) {
      if (array.SurfaceGetMaterial(i) is not BaseMaterial3D source) continue;
      var name = source.ResourceName.ToLowerInvariant();
      var paving = name.Contains("paving") || name.Contains("slab");
      var brick = name == "brick";
      if (name == "water") {
        var water = GD.Load<ShaderMaterial>("res://style/materials/water.tres");
        mesh.SetSurfaceOverrideMaterial(i, water);
        continue;
      }
      if (!brick && !paving && !name.Contains("stone") && !name.Contains("marble") && !name.Contains("soffit")) {
        if ((array.SurfaceGetFormat(i) & Mesh.ArrayFormat.FormatColor) != 0 && !source.VertexColorUseAsAlbedo) {
          using var coloured = (BaseMaterial3D)source.Duplicate();
          coloured.VertexColorUseAsAlbedo = true;
          coloured.VertexColorIsSrgb = false;
          mesh.SetSurfaceOverrideMaterial(i, coloured);
        }
        continue;
      }
      using var material = new ShaderMaterial {
        Shader = GD.Load<Shader>("res://style/shaders/landmark_stone.gdshader")
      };
      material.SetShaderParameter("stone", source.AlbedoColor);
      material.SetShaderParameter("paving", paving);
      material.SetShaderParameter("brick", brick);
      material.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
      mesh.SetSurfaceOverrideMaterial(i, material);
    }
  }
}
