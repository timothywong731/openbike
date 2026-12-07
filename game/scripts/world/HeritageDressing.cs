using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

public partial class HeritageDressing : Node3D {
  const string Dir = "res://assets/models/landmarks/";
  static readonly (string Model, double E, double N)[] Sites = [
    ("admiralty-arch", 529967.8, 180310.29),
    ("apsley-gate", 528321.14, 179867.14),
    ("marble-arch", 527852, 180968),
    ("wellington-arch", 528445.05, 179799.05),
    ("apsley-house", 528380.25, 179901.14),
    ("serpentine-south", 526761, 179994),
    ("serpentine-north", 527008.5, 180269),
    ("memorial-gates", 528565, 179795),
    ("achilles-pedestal", 528307.0, 180014.0),
    ("nelson-column", 530018.74, 180419.57),
    ("trafalgar-square", 529989, 180525),
    ("serpentine-bridge", 526919.5, 180172.8),
    ("duke-of-york-column", 529758.75, 180251.88),
    ("mall-artillery-memorial", 529809.61, 180158.84),
    ("horse-guards", 530088.6, 180090),
    ("st-martin-in-the-fields", 530102.7, 180541.3),
    ("national-gallery", 529970.0, 180557.0),
    ("canada-house", 529919.7, 180433.01),
    ("south-africa-house", 530094.86, 180466.32),
    ("grand-buildings", 530142.23, 180389.0),
    ("london-central-mosque", 527382, 182715.23),
    ("hyde-park-barracks", 527420, 179720),   // Hyde Park west (M11): tools/assets/hyde_west.py
    ("serpentine-lido", 527140, 179995),
    ("joy-of-life-fountain", 528076.5, 180452.6),
    ("cumberland-gate-lodge", 527675, 180885.5),
  ];

  [Export] public bool Mall { get; set; }

  internal static HashSet<string> Available() => OS.GetCmdlineUserArgs().Contains("--nearby-off")
    ? [] : Sites.Select(site => site.Model).Where(model => ResourceLoader.Exists(Dir + model + ".glb")).ToHashSet();

  public override void _Ready() {
    var available = Available();
    var origin = App.I.World.World.Origin;
    for (var i = 0; i < Sites.Length; i++) {
      var (model, e, n) = Sites[i];
      if ((model == "admiralty-arch") != Mall || !available.Contains(model)) continue;
      using var scene = GD.Load<PackedScene>(Dir + model + ".glb");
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
