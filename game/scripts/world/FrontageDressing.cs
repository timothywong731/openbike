using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

internal sealed class FrontageDressing : IDisposable {
  const string Manifest = "res://assets/manifest/frontages.json";   // tools/assets/frontages.py (F1): families, files, heights, signs
  const float TileSize = 125;
  const float Range = 1500;
  readonly Dictionary<LondonBay, (Mesh?[] Meshes, FrontageFile[] Files, float Width)> _meshes = [];
  readonly ShaderMaterial? _finish;

  public bool Available => _meshes.Count > 0;

  /// <summary>facades.json (worldbuild.facades, F2): each building's street, materials, roof and trade; empty when absent.</summary>
  public LondonFacadeData Facades { get; }

  /// <summary>The frontage site for a chunk's edges and roads, styled from facades.json.</summary>
  public LondonFrontages Site(IEnumerable<GraphEdge> edges, IEnumerable<Road> roads) => new(edges, roads, Facades);

  public FrontageDressing() {
    var facades = $"res://world_data/{WorldLoader.NetworkArea}/facades.json";
    Facades = LondonFacadeData.Parse(Godot.FileAccess.FileExists(facades) ? Godot.FileAccess.GetFileAsString(facades) : null);
    if (OS.GetCmdlineUserArgs().Contains("--frontages-off")) return;
    const string atlas = "res://assets/textures/urban/frontage-signs.png";
    if (!ResourceLoader.Exists(atlas)) return;
    var signs = GD.Load<Texture2D>(atlas);
    if (signs is null) return;
    _finish = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/frontages.gdshader") };
    _finish.SetShaderParameter("signs", signs);
    _finish.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
    if (!Godot.FileAccess.FileExists(Manifest)) return;
    var (dir, families) = FrontageKit.Parse(Godot.FileAccess.GetFileAsString(Manifest));
    foreach (var family in families) {
      if (LoadMesh(dir, family.Files[0].File) is not { } primary) continue;
      _meshes[family.Bay] = ([primary, .. family.Files.Skip(1).Select(asset => LoadMesh(dir, asset.File))], [.. family.Files], family.Width);
    }
    GD.Print($"[frontages] {_meshes.Values.Sum(m => m.Meshes.Count(mesh => mesh is not null))} London facade models, {Facades.Count} buildings styled from facades.json");
  }

  static Mesh? LoadMesh(string dir, string file) {
    var path = dir + file + ".glb";
    if (!ResourceLoader.Exists(path)) return null;
    using var scene = GD.Load<PackedScene>(path);
    var node = scene.Instantiate<Node3D>();
    // Keep imported LODs and the shadow mesh on the shared, origin-aligned bay.
    var mesh = (node as MeshInstance3D ?? node.GetChildren().OfType<MeshInstance3D>().SingleOrDefault())?.Mesh;
    var copy = mesh?.Duplicate() as Mesh;
    node.Free();
    return copy;
  }

  public sealed class Chunk(FrontageDressing kit, LondonFrontages site, Heightmap ground) {
    readonly Dictionary<(int X, int Z, LondonBay Bay, int Variant), List<(Transform3D Transform, Color Finish)>> _tiles = [];

    public HashSet<int>? Fit(Building b, WorldData world) {
      HashSet<int>? fitted = null;
      foreach (var wall in site.Walls(b)) {
        if (!kit._meshes.ContainsKey(wall.Bay)) continue;
        var pavement = ground.HeightAt(wall.East + wall.OutEast * .55, wall.North + wall.OutNorth * .55);
        var baseH = Math.Clamp(pavement, b.BaseH - .5, b.BaseH + Math.Min(5, b.HeightM * .24));
        var height = b.BaseH + b.HeightM - baseH;
        var p = WorldFrame.ToLocal(wall.East, wall.North, baseH, world.Origin.E, world.Origin.N);
        var origin = new Vector3(p.X, p.Y, p.Z);
        var normal = new Vector3((float)wall.OutEast, 0, (float)-wall.OutNorth);
        var along = new Vector3(-normal.Z, 0, normal.X);
        var width = (float)(wall.Width / wall.Count);
        var seed = LondonFrontages.AppearanceSeed(b.Id);
        for (var i = 0; i < wall.Count; ++i) {
          var type = wall.Bay == LondonBay.CarltonTerrace && wall.Count > 6 && (i == 1 || i == wall.Count - 2)
            && kit._meshes.ContainsKey(LondonBay.CarltonPavilion) ? LondonBay.CarltonPavilion : wall.Bay;
          var (variant, paint, sign, display) = LondonFrontages.Appearance(seed, wall, i, wall.Roof);
          var style = kit._meshes[type];
          if (style.Meshes[variant] is null) variant = 0;
          // Each elevation fits its roofline's top (a mansard's ridge, a parapet's coping) to the building's height.
          var basis = new Basis(along * (width / style.Width), Vector3.Up * ((float)height / style.Files[variant].Height), -normal);
          var signBase = style.Files[variant].SignBase;
          var signRow = (uint)signBase + sign % 8;
          var tile = ((int)MathF.Floor(p.X / TileSize), (int)MathF.Floor(p.Z / TileSize), type, variant);
          if (!_tiles.TryGetValue(tile, out var bays)) _tiles[tile] = bays = [];
          var pos = origin + along * ((i + .5f - wall.Count / 2f) * width);
          var pattern = new Color((seed & 255) / 255f, (paint + .5f) / 12, (signRow + .5f) / 64, display / 255f);
          bays.Add((new(basis, pos), pattern));
        }
        (fitted ??= []).Add(wall.Index);
      }
      return fitted;
    }

    public void Add(Steps steps) {
      foreach (var (tile, bays) in _tiles) {
        var model = kit._meshes[tile.Bay];
        var mesh = model.Meshes[tile.Variant]!;
        var centre = new Vector3((tile.X + .5f) * TileSize, 0, (tile.Z + .5f) * TileSize);
        steps.Add(parent => {
          using var mm = new MultiMesh {
            Mesh = mesh, TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
            UseCustomData = true, InstanceCount = bays.Count,
          };
          for (var i = 0; i < bays.Count; i++) {
            var (xf, finish) = bays[i];
            mm.SetInstanceTransform(i, new(xf.Basis, xf.Origin - centre));
            mm.SetInstanceCustomData(i, finish);
          }
          parent.AddChild(new MultiMeshInstance3D {
            Name = $"Fronts_{tile.X}_{tile.Z}_{tile.Bay}_{tile.Variant}", Multimesh = mm, MaterialOverride = kit._finish,
            Position = centre, VisibilityRangeEnd = Range,
            // Keep the replacement walls in the caster silhouette of their original block.
            CastShadow = GeometryInstance3D.ShadowCastingSetting.On,
          });
        });
      }
    }
  }


  public void Dispose() {
    foreach (var model in _meshes.Values)
      foreach (var mesh in model.Meshes) mesh?.Dispose();
    _finish?.Dispose();
  }
}
