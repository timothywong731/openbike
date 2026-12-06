using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

internal sealed class FrontageDressing : IDisposable {
  const string Dir = "res://assets/models/frontages/";
  const float TileSize = 125;
  const float Range = 1500;
  static readonly (LondonBay Type, string File, float Width, float Height, string Alternate)[] Bays = [
    (LondonBay.BrickShop, "baker-brick", 4.5f, 15.2f, "baker-cream-bakery"),
    (LondonBay.StoneArch, "baker-arch", 5.2f, 17.4f, "marylebone-venetian"),
    (LondonBay.DepartmentStore, "orchard-stone", 6.6f, 22f, "oxford-beaux-arts"),
    (LondonBay.BrickRetail, "oxford-brick", 5.25f, 22.2f, "oxford-polychrome-brick"),
    (LondonBay.CurtainWall, "oxford-glass", 5f, 25.9f, "oxford-smoked-glass"),
    (LondonBay.Townhouse, "marylebone-terrace", 4.42f, 13.3f, "marylebone-stock-terrace"),
    (LondonBay.OrielTerrace, "baker-bay", 4.9f, 15.65f, "baker-red-oriel"),
    (LondonBay.BalconyRetail, "oxford-arcade", 6.1f, 21.8f, "oxford-iron-balconies"),
    (LondonBay.NashTerrace, "nash-terrace", 4.65f, 15.7f, "regents-stucco-pediment"),
    (LondonBay.ParkMansion, "park-mansion", 5.3f, 19.4f, "park-lane-oriel"),
    (LondonBay.CarltonTerrace, "carlton-terrace", 5.25f, 22.3f, "carlton-ionic"),
    (LondonBay.CarltonPavilion, "carlton-pavilion", 5.25f, 22.3f, "carlton-ornate-gable"),
    (LondonBay.AdmiraltyOffice, "admiralty-office", 6f, 20.2f, "whitehall-red-civic"),
    (LondonBay.Mews, "london-mews", 4.35f, 7.4f, "mews-coach-doors"),
    (LondonBay.TudorCourt, "tudor-court", 4.6f, 13.25f, "tudor-gabled-court"),
    (LondonBay.StockGrocer, "stock-grocer", 5.15f, 16.9f, "marylebone-florist"),
    (LondonBay.EdwardianBay, "edwardian-bay", 5.32f, 15.85f, "edwardian-double-bay"),
    (LondonBay.TerracottaRetail, "terracotta-retail", 6.48f, 22.26f, "oxford-green-faience"),
  ];
  readonly Dictionary<LondonBay, (Mesh Mesh, Mesh? Alternate, float Width, float Height)> _meshes = [];
  readonly ShaderMaterial? _finish;

  public bool Available => _meshes.Count > 0;

  public FrontageDressing() {
    if (OS.GetCmdlineUserArgs().Contains("--frontages-off")) return;
    const string atlas = "res://assets/textures/urban/frontage-signs.png";
    if (!ResourceLoader.Exists(atlas)) return;
    var signs = GD.Load<Texture2D>(atlas);
    if (signs is null) return;
    _finish = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/frontages.gdshader") };
    _finish.SetShaderParameter("signs", signs);
    _finish.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
    foreach (var (type, file, width, height, alternate) in Bays)
      if (LoadMesh(file) is { } mesh) _meshes[type] = (mesh, LoadMesh(alternate), width, height);
    GD.Print($"[frontages] {_meshes.Values.Sum(m => m.Alternate is null ? 1 : 2)} London facade models");
  }

  static Mesh? LoadMesh(string file) {
    var path = Dir + file + ".glb";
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
    readonly Dictionary<(int X, int Z, LondonBay Bay, bool Alternate), List<(Transform3D Transform, Color Finish)>> _tiles = [];

    public HashSet<int>? Fit(Building b, WorldData world) {
      HashSet<int>? fitted = null;
      foreach (var wall in site.Walls(b)) {
        if (!kit._meshes.TryGetValue(wall.Bay, out var model)) continue;
        var pavement = ground.HeightAt(wall.East + wall.OutEast * .55, wall.North + wall.OutNorth * .55);
        var baseH = Math.Clamp(pavement, b.BaseH - .5, b.BaseH + Math.Min(5, b.HeightM * .24));
        var height = b.BaseH + b.HeightM - baseH;
        var p = WorldFrame.ToLocal(wall.East, wall.North, baseH, world.Origin.E, world.Origin.N);
        var origin = new Vector3(p.X, p.Y, p.Z);
        var normal = new Vector3((float)wall.OutEast, 0, (float)-wall.OutNorth);
        var along = new Vector3(-normal.Z, 0, normal.X);
        var width = (float)(wall.Width / wall.Count);
        var basis = new Basis(along * (width / model.Width), Vector3.Up * ((float)height / model.Height), -normal);
        var seed = LondonFrontages.AppearanceSeed(b.Id);
        for (var i = 0; i < wall.Count; ++i) {
          var type = wall.Bay == LondonBay.CarltonTerrace && wall.Count > 6 && (i == 1 || i == wall.Count - 2)
            && kit._meshes.ContainsKey(LondonBay.CarltonPavilion) ? LondonBay.CarltonPavilion : wall.Bay;
          var (alternate, paint, sign, display) = LondonFrontages.Appearance(seed, wall, i);
          alternate &= kit._meshes[type].Alternate is not null;
          var tile = ((int)MathF.Floor(p.X / TileSize), (int)MathF.Floor(p.Z / TileSize), type, alternate);
          if (!_tiles.TryGetValue(tile, out var bays)) _tiles[tile] = bays = [];
          var pos = origin + along * ((i + .5f - wall.Count / 2f) * width);
          var pattern = new Color((seed & 255) / 255f, (paint + .5f) / 12, (sign + .5f) / 32, display / 255f);
          bays.Add((new(basis, pos), pattern));
        }
        (fitted ??= []).Add(wall.Index);
      }
      return fitted;
    }

    public void Add(Steps steps) {
      foreach (var (tile, bays) in _tiles) {
        var model = kit._meshes[tile.Bay];
        var mesh = tile.Alternate ? model.Alternate! : model.Mesh;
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
            Name = $"Fronts_{tile.X}_{tile.Z}_{tile.Bay}_{tile.Alternate}", Multimesh = mm, MaterialOverride = kit._finish,
            Position = centre, VisibilityRangeEnd = Range,
            // Keep the replacement walls in the caster silhouette of their original block.
            CastShadow = GeometryInstance3D.ShadowCastingSetting.On,
          });
        });
      }
    }
  }


  public void Dispose() {
    foreach (var model in _meshes.Values) {
      model.Mesh.Dispose();
      model.Alternate?.Dispose();
    }
    _finish?.Dispose();
  }
}
