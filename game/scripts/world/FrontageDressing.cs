using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

internal sealed class FrontageDressing : IDisposable {
  const string Dir = "res://assets/models/frontages/";
  const float TileSize = 125;
  const float Range = 1500;
  static readonly (LondonBay Type, float Width, float Height, (string File, int SignBase)[] Files)[] Bays = [
    (LondonBay.BrickShop, 4.5f, 15.2f, [("baker-brick", 56), ("baker-cream-bakery", 8), ("baker-tiled-public-house", 0), ("baker-cafe-terrace", 8)]),
    (LondonBay.StoneArch, 5.2f, 17.4f, [("baker-arch", 0), ("marylebone-venetian", 0), ("marylebone-brasserie", 16), ("portman-restaurant", 16)]),
    (LondonBay.DepartmentStore, 6.6f, 22f, [("orchard-stone", 32), ("oxford-beaux-arts", 40), ("oxford-strand-dining", 16), ("oxford-silk-emporium", 32)]),
    (LondonBay.BrickRetail, 5.25f, 22.2f, [("oxford-brick", 32), ("oxford-polychrome-brick", 40), ("oxford-terracotta-grill", 16), ("oxford-books-arcade", 40)]),
    (LondonBay.CurtainWall, 5f, 25.9f, [("oxford-glass", 32), ("oxford-smoked-glass", 32), ("oxford-modern-plate-glass", 8), ("oxford-modernes-fin", 32)]),
    (LondonBay.Townhouse, 4.42f, 13.3f, [("marylebone-terrace", 0), ("marylebone-stock-terrace", 0), ("marylebone-terrace-fanlight", 0), ("marylebone-home-oriel", 0)]),
    (LondonBay.OrielTerrace, 4.9f, 15.65f, [("baker-bay", 40), ("baker-red-oriel", 48), ("baker-coffee-oriel", 8), ("baker-florist-lantern", 48)]),
    (LondonBay.BalconyRetail, 6.1f, 21.8f, [("oxford-arcade", 32), ("oxford-iron-balconies", 40), ("oxford-balcony-tea-room", 24), ("oxford-stone-market", 56)]),
    (LondonBay.NashTerrace, 4.65f, 15.7f, [("nash-terrace", 0), ("regents-stucco-pediment", 0), ("regents-paired-terrace", 0), ("regents-arched-terrace", 0)]),
    (LondonBay.ParkMansion, 5.3f, 19.4f, [("park-mansion", 0), ("park-lane-oriel", 0), ("park-lane-hotel-entry", 0), ("park-lane-terrace-flower", 0)]),
    (LondonBay.CarltonTerrace, 5.25f, 22.3f, [("carlton-terrace", 0), ("carlton-ionic", 0), ("carlton-classical-arches", 0), ("carlton-parapet-balconies", 0)]),
    (LondonBay.CarltonPavilion, 5.25f, 22.3f, [("carlton-pavilion", 0), ("carlton-ornate-gable", 0), ("carlton-arched-pavilion", 0), ("carlton-slate-pavilion", 0)]),
    (LondonBay.AdmiraltyOffice, 6f, 20.2f, [("admiralty-office", 0), ("whitehall-red-civic", 0), ("whitehall-terracotta-office", 0), ("whitehall-banded-office", 0)]),
    (LondonBay.Mews, 4.35f, 7.4f, [("london-mews", 0), ("mews-coach-doors", 0), ("mews-studio-fanlight", 0), ("mews-brick-coach-house", 0)]),
    (LondonBay.TudorCourt, 4.6f, 13.25f, [("tudor-court", 0), ("tudor-gabled-court", 0), ("tudor-stone-mullions", 0), ("tudor-gabled-oriel", 0)]),
    (LondonBay.StockGrocer, 5.15f, 16.9f, [("stock-grocer", 56), ("marylebone-florist", 48), ("marylebone-greengrocer", 56), ("marylebone-flower-rooms", 48)]),
    (LondonBay.EdwardianBay, 5.32f, 15.85f, [("edwardian-bay", 0), ("edwardian-double-bay", 0), ("edwardian-fanlight-terrace", 0), ("edwardian-stone-oriel", 0)]),
    (LondonBay.TerracottaRetail, 6.48f, 22.26f, [("terracotta-retail", 40), ("oxford-green-faience", 8), ("oxford-cream-tile-tearoom", 24), ("oxford-oxblood-tavern", 0)]),
  ];
  readonly Dictionary<LondonBay, (Mesh?[] Meshes, int[] SignBases, float Width, float Height)> _meshes = [];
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
    foreach (var (type, width, height, files) in Bays) {
      if (LoadMesh(files[0].File) is not { } primary) continue;
      _meshes[type] = ([primary, .. files.Skip(1).Select(asset => LoadMesh(asset.File))],
        files.Select(asset => asset.SignBase).ToArray(), width, height);
    }
    GD.Print($"[frontages] {_meshes.Values.Sum(m => m.Meshes.Count(mesh => mesh is not null))} London facade models, {Facades.Count} buildings styled from facades.json");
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
    readonly Dictionary<(int X, int Z, LondonBay Bay, int Variant), List<(Transform3D Transform, Color Finish)>> _tiles = [];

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
          var (variant, paint, sign, display) = LondonFrontages.Appearance(seed, wall, i, wall.Roof);
          var style = kit._meshes[type];
          if (style.Meshes[variant] is null) variant = 0;
          var signBase = style.SignBases[variant];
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
