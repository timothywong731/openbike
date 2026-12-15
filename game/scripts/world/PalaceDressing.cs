using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The hand-authored Palace site; missing exports leave the generated world in place.</summary>
public partial class PalaceDressing : Node3D {
  const string Dir = "res://assets/models/landmarks/";
  static readonly string[] Models = ["buckingham-palace", "victoria-memorial", "palace-furniture"];
  public static bool Available => !OS.GetCmdlineUserArgs().Contains("--palace-off") && Models.All(n => ResourceLoader.Exists(Dir + n + ".glb")); // dev A/B captures

  bool _made;
  readonly List<(AnimationPlayer Anim, double At)> _poses = [];
  public override void _Ready() {
    Make();
    foreach (var (anim, at) in _poses) { anim.Play("idle"); anim.Advance(at); anim.Pause(); } // a player poses in the tree
    _poses.Clear();
  }

  /// <summary>Places the site, once: in _Ready, or before, out of the tree and off the main thread (as HeritageDressing.Make); the gate
  /// visitors take their pose when it enters the tree.</summary>
  internal void Make() {
    if (_made) return;
    _made = true;
    if (!Available) return;
    Node3D? furniture = null, memorial = null;
    foreach (var name in Models) {
      AssetLibrary.CheckAbandon();
      var scene = GD.Load<PackedScene>(Dir + name + ".glb");
      var model = scene.Instantiate<Node3D>();
      AddChild(model);
      if (name == "palace-furniture") furniture = model;
      if (name == "victoria-memorial") memorial = model;
      if (name != "palace-furniture") NightLights.Landmark(name, model, model.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>()); // floodlit at night
      foreach (var mesh in model.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>()) {
        HeritageDressing.StoneFinish(mesh);
        mesh.VisibilityRangeEnd = name == "palace-furniture" ? 650 : 1500;
        mesh.VisibilityRangeEndMargin = 50;
        mesh.VisibilityRangeFadeMode = GeometryInstance3D.VisibilityRangeFadeModeEnum.Self;
        if (mesh.Name.ToString().EndsWith("_water")) mesh.MaterialOverride = GD.Load<Material>("res://style/materials/water.tres");
      }
    }
    // The avenue's trees are markers (palace.py): the plane meshes every other tree uses, at the marker's yaw and scale (its height).
    int trees = 0, statues = 0;
    if (furniture is not null && GetParent() is ChunkStreamer { Kit: var kit }) {
      var inverse = HeritageDressing.WorldXf(this).AffineInverse();
      foreach (var g in furniture.FindChildren("Tree_*", "Node3D", true, false).OfType<Node3D>()
                 .GroupBy(t => $"tree-{TreeSizing.Plane}-{int.Parse(t.Name.ToString()[5..]) % 3}")) {
        var xf = g.Select(t => inverse * HeritageDressing.WorldXf(t)).ToList();
        trees += xf.Count;
        foreach (var step in SceneryBuilder.TreeSteps("Trees_" + g.Key, kit.Trees[g.Key], xf, xf.Aggregate(Vector3.Zero, (s, t) => s + t.Origin) / xf.Count, kit.Detail > 0))
          step(this);
      }
      // The forecourt's lamps are markers too: The Mall's ship-topped standard (its LOD pair), its front to the road as the marker faces.
      var lamps = furniture.FindChildren("Lamp_*", "Node3D", true, false).OfType<Node3D>().Select(t => inverse * HeritageDressing.WorldXf(t)).ToList();
      if (lamps.Count > 0 && kit.Urban.TryGetValue(SceneryBuilder.MallLamp, out var near) && kit.Urban.TryGetValue(SceneryBuilder.MallLamp + "-lod1", out var far))
        foreach (var step in SceneryBuilder.LodPropSteps("Lamps_forecourt", near, far, lamps, lamps.Aggregate(Vector3.Zero, (s, t) => s + t.Origin) / lamps.Count, kit.Detail == 2))
          step(this);
      // The memorial's statues are markers (Statue_<name>_<k>): the ring-fenced statues (statues-palace-group.json), each name one
      // LOD pair, front (+Z) as the marker faces, drawn as far as the memorial is.
      foreach (var g in (memorial?.FindChildren("Statue_*", "Node3D", true, false).OfType<Node3D>() ?? [])
                 .GroupBy(t => t.Name.ToString()[7..t.Name.ToString().LastIndexOf('_')])) {
        if (!kit.Urban.TryGetValue(g.Key, out var nearStatue) || !kit.Urban.TryGetValue(g.Key + "-lod1", out var farStatue)) continue;
        var xf = g.Select(t => inverse * HeritageDressing.WorldXf(t)).ToList();
        statues += xf.Count;
        foreach (var step in SceneryBuilder.LodPropSteps("Statues_" + g.Key, nearStatue, farStatue, xf, xf.Aggregate(Vector3.Zero, (s, t) => s + t.Origin) / xf.Count, kit.Detail > 0, 1500))
          step(this);
      }
    }
    var markers = furniture?.FindChildren("Visitor_*", "Node3D", true, false).OfType<Node3D>().OrderBy(n => n.Name.ToString()).ToArray() ?? [];
    var visitors = Math.Min(markers.Length, PalaceSite.Visitors(WorldDetailLevel.For(App.I.Settings.WorldDetail).Walkers));
    var people = new Node3D { Name = "Walkers" }; AddChild(people); // people, not scenery: LaneCorridor.IsDynamic skips them by name
    for (var i = 0; i < visitors; i++) {
      var (body, _) = People.Variants[i % People.Variants.Length];
      var person = GD.Load<PackedScene>($"{People.Dir}walker-{body}.glb").Instantiate<Node3D>();
      person.Rotation = new Vector3(0, (float)(-0.96 + (i % 3 - 1) * 0.5), 0);
      people.AddChild(person);
      HeritageDressing.SetWorldPosition(person, HeritageDressing.WorldXf(markers[i]).Origin);
      var mesh = person.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>().First();
      using var skin = new StandardMaterial3D { AlbedoTexture = People.Skin(i % People.Variants.Length), Roughness = 1 };
      mesh.MaterialOverride = skin;
      mesh.VisibilityRangeEnd = Walkers.VisibleM;
      _poses.Add((person.FindChildren("*", "AnimationPlayer", true, false).OfType<AnimationPlayer>().First(), (i % 5) * 0.15));
    }
    GD.Print($"[palace] 3 authored models, {statues} statues, {trees} avenue trees, {visitors} gate visitors reserved from walker budget");
  }
}
