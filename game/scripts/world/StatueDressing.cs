using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Stands the sited statues of one manifest (game/assets/manifest/&lt;Manifest&gt;.json, StatueSite): LOD0 to NearM, the far
/// LOD from there out to the landmarks' 1500 m. Vertex colour is the finish, as the kit's.</summary>
public partial class StatueDressing : Node3D {
  const float NearM = 150, FadeM = 10, FarM = 1500;

  [Export] public string Manifest { get; set; } = "";

  bool _made;
  public override void _Ready() => Make();

  /// <summary>Stands the statues, once: in _Ready, or before, out of the tree and off the main thread (as HeritageDressing.Make).</summary>
  internal void Make() {
    if (_made) return;
    _made = true;
    if (OS.GetCmdlineUserArgs().Contains("--nearby-off")) return; // as HeritageDressing
    var (dir, sites) = StatueSite.Parse(Godot.FileAccess.GetFileAsString($"res://assets/manifest/{Manifest}.json"));
    var origin = App.I.World.World.Origin;
    foreach (var s in sites) {
      if (!ResourceLoader.Exists(dir + s.Name + ".glb")) continue;
      var p = WorldFrame.ToLocal(s.E, s.N, s.H, origin.E, origin.N);
      var xf = new Transform3D(new Basis(Vector3.Up, (float)s.Yaw).Scaled(Vector3.One * (float)s.Scale), new Vector3(p.X, p.Y, p.Z));
      Add(s.Name, AssetLibrary.Load(s.Name, centreXZ: false, urban: true, dir: dir), xf, 0, s.Lod1 ? NearM : FarM);
      if (s.Lod1) Add(s.Name + "-lod1", AssetLibrary.Load(s.Name + "-lod1", centreXZ: false, urban: true, dir: dir), xf, NearM, FarM);
      GD.Print($"[statue] {s.Name}");
    }
  }

  void Add(string name, Mesh mesh, Transform3D xf, float begin, float end) {
    var mi = new MeshInstance3D { Name = name, Mesh = mesh, VisibilityRangeBegin = begin, VisibilityRangeEnd = end,
      VisibilityRangeBeginMargin = begin > 0 ? FadeM : 0, VisibilityRangeEndMargin = end < FarM ? FadeM : 50 };
    AddChild(mi);
    HeritageDressing.SetWorldXf(mi, xf);
  }
}
