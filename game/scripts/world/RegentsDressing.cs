using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Regent's Park's Nash terraces, Park Crescent and lodges (tools/assets/regents.py, game/assets/manifest/regents.json): each
/// GLB stands at its site with its heights in metres OD, as the landmarks do, under the stucco shader. Each keeps its own mesh and its
/// import LODs: merged into one mesh a batch, they drew fewer calls but every triangle into every shadow cascade, and the 1% low fell
/// 3-4 fps (M11 perf). SceneryBuilder leaves out the buildings they replace (RegentsSet).</summary>
public partial class RegentsDressing : Node3D {
  const string ManifestPath = "res://assets/manifest/regents.json";
  const float RangeM = 2000; // the landmarks' range: a terrace stays on the skyline across the park

  /// <summary>The origin the sites are placed against: the legacy world's when SceneryBuilder builds it (M1's loop, its screenshots,
  /// the lane check), else the ride's world (london_p1's chunks, game/world/london_p1/regents.tscn).</summary>
  internal (double E, double N)? Origin { get; init; }

  /// <summary>The kit's set (WorldKit.Regents, parsed once at load): SceneryBuilder passes it; in the network the ChunkStreamer, this
  /// scene's parent, holds it. Load() only when neither does.</summary>
  internal RegentsSet? Regents { get; init; }

  internal static RegentsSet Load() => OS.GetCmdlineUserArgs().Contains("--nearby-off") || !Godot.FileAccess.FileExists(ManifestPath)
    ? RegentsSet.Empty : RegentsSet.Parse(Godot.FileAccess.GetFileAsString(ManifestPath), path => ResourceLoader.Exists(path));

  bool _made;
  public override void _Ready() => Make();

  /// <summary>Stands the terraces, once: in _Ready, or before, out of the tree and off the main thread (as HeritageDressing.Make).</summary>
  internal void Make() {
    if (_made) return;
    _made = true;
    var set = Regents ?? (GetParent() as ChunkStreamer)?.Kit.Regents ?? Load();
    if (set.Sites.Count == 0) return;
    var origin = Origin ?? (App.I.World.World.Origin.E, App.I.World.World.Origin.N);
    var material = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/regents_stucco.gdshader") };
    material.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
    RichMaterials.Bind(material);
    foreach (var s in set.Sites) {
      AssetLibrary.CheckAbandon();
      var at = WorldFrame.ToLocal(s.E, s.N, 0, origin.E, origin.N);
      var root = GD.Load<PackedScene>(set.Dir + s.Name + ".glb").Instantiate<Node3D>();
      root.Name = s.Name;
      void Dress(Node n) {
        if (n is MeshInstance3D mi) { mi.MaterialOverride = material; mi.VisibilityRangeEnd = RangeM; mi.VisibilityRangeEndMargin = 50; }
        foreach (var c in n.GetChildren()) Dress(c);
      }
      Dress(root);
      AddChild(root);
      HeritageDressing.SetWorldPosition(root, new Vector3(at.X, 0, at.Z));
    }
    GD.Print($"[regents] {string.Join(", ", set.Sites.Select(s => s.Name))}");
  }
}
