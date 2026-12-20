using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

internal sealed class FrontageDressing : IDisposable {
  const string Manifest = "res://assets/manifest/frontages.json";   // tools/assets/frontages.py (F1): families, files, heights, signs
  const float TileSize = 500;   // F2: a chunk's (500 m) bays of one elevation share a batch, so the styled streets add few draw calls
  // Every bay draws out to its shell's BuildingRange (SceneryBuilder). Godot measures a batch's range from its bounds' centre, so
  // each batch adds its farthest bay's distance from it (WorldLoader.SideRangeM grows its 500 m tiles' range alike).
  const float Range = 1500;
  readonly Dictionary<LondonBay, (Mesh?[] Meshes, Aabb[] Bounds, FrontageFile[] Files, float Width)> _meshes = [];
  readonly (Mesh Mesh, Aabb Bounds, float Reach)? _turret;   // F1: the lead-dome corner turret
  readonly ShaderMaterial? _finish;
  readonly ShaderMaterial? _localFinish;
  internal Material? LocalFinish => _localFinish;
  readonly Dictionary<LondonBay, FrontageFamily> _families = [];   // M12: the loaded kit's heights and storeys, which LondonFrontages fits by

  public bool Available => _meshes.Count > 0;

  /// <summary>facades.json (worldbuild.facades, F2): each building's street, materials, roof and trade; empty when absent.</summary>
  public LondonFacadeData Facades { get; }

  /// <summary>The frontage site for a chunk's edges and roads, styled from facades.json.</summary>
  public LondonFrontages Site(IEnumerable<GraphEdge> edges, IEnumerable<Road> roads) => new(edges, roads, Facades, _families.Count > 0 ? _families.Values : null);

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
    RichMaterials.Bind(_finish);
    if (RichMaterials.On) {
      _localFinish = new ShaderMaterial { Shader = GD.Load<Shader>("res://style/shaders/rich_finish.gdshader") };
      _localFinish.SetShaderParameter("local_front", true);
      _localFinish.SetShaderParameter("detail", GD.Load<Texture2D>("res://assets/textures/urban/surface-detail.png"));
      RichMaterials.Bind(_localFinish);
    }
    if (!Godot.FileAccess.FileExists(Manifest)) return;
    var (dir, families, turret) = FrontageKit.Parse(Godot.FileAccess.GetFileAsString(Manifest));
    foreach (var family in families) {
      if (LoadMesh(dir, family.Files[0].File) is not { } primary) continue;
      Mesh?[] meshes = [primary, .. family.Files.Skip(1).Select(asset => LoadMesh(dir, asset.File))];
      _meshes[family.Bay] = (meshes, [.. meshes.Select(m => m?.GetAabb() ?? default)], [.. family.Files], family.Width);
      _families[family.Bay] = family;
    }
    if (turret is not null && LoadMesh(dir, turret.File) is { } dome) _turret = (dome, dome.GetAabb(), turret.Reach);
    GD.Print($"[frontages] {_meshes.Values.Sum(m => m.Meshes.Count(mesh => mesh is not null))} London facade models{(_turret is null ? "" : " and the corner turret")}, {Facades.Count} buildings styled from facades.json");
  }

  static Mesh? LoadMesh(string dir, string file) {
    var path = dir + file + ".glb";
    if (!ResourceLoader.Exists(path)) return null;
    var scene = GD.Load<PackedScene>(path);
    var node = scene.Instantiate<Node3D>();
    // The imported mesh itself, with its LODs and shadow mesh, shared by every bay (never changed): a Duplicate would read its surfaces
    // back from the RenderingServer, a GPU stall of about a frame each (the menu flyover makes the kit while the menu shows).
    var mesh = (node as MeshInstance3D ?? node.GetChildren().OfType<MeshInstance3D>().SingleOrDefault())?.Mesh;
    node.Free();
    return mesh;
  }

  public sealed class Chunk(FrontageDressing kit, LondonFrontages site, Heightmap ground, Func<double, double, double> frontageHeight, int quality) {
    readonly Dictionary<(int X, int Z, LondonBay Bay, int Variant), List<(Transform3D Transform, Color Finish)>> _tiles = [];
    readonly Dictionary<(int X, int Z), List<(Transform3D Transform, Color Finish)>> _turrets = [];

    readonly List<WestElevation> _locals = [];
    readonly List<MeshData> _gardens = [];
    readonly LineIndex _planted = new();
    Func<double,double,double,bool>? _clear;
    public List<double[]> GardenTrees { get; } = [];

    bool Clear(WorldData world, double e, double n, double radius) {
      _clear ??= StreetFurniture.ClearOfBuildings(world.Buildings.Select(other => (other.Footprint, 0d)));
      return _clear(e,n,radius);
    }

    public HashSet<int>? Fit(Building b, WorldData world) {
      HashSet<int>? fitted = null;
      _gardens.AddRange(WestElevation.Boundary(b, world.Origin, ground.HeightAt, site, quality));
      foreach (var (index, front) in WestElevation.Fit(b, world.Origin, frontageHeight)
          .Concat(WestElevation.Trade(b, kit.Facades.Tags(b.Id), world.Origin, frontageHeight, site, quality,
              (e,n,r) => Clear(world,e,n,r)))) {
        _locals.Add(front);
        (fitted ??= []).Add(index);
      }
      var walls = site.Walls(b).Where(w => fitted?.Contains(w.Index) != true).ToList();
      foreach (var wall in walls) {
        if (!kit._meshes.ContainsKey(wall.Bay)) continue;
        var top = b.BaseH + (wall.Height ?? b.HeightM);
        var baseH = LondonFrontages.Threshold(b, frontageHeight, wall.East, wall.North, wall.OutEast, wall.OutNorth, wall.Width);
        if (!LondonFrontages.CanFitDoors(b, wall, frontageHeight, baseH, out var stepped)) continue;
        var height = top - baseH;
        var p = WorldFrame.ToLocal(wall.East, wall.North, baseH, world.Origin.E, world.Origin.N);
        var origin = new Vector3(p.X, p.Y, p.Z);
        var normal = new Vector3((float)wall.OutEast, 0, (float)-wall.OutNorth);
        var along = new Vector3(-normal.Z, 0, normal.X);
        var width = (float)(wall.Width / wall.Count);
        var seed = LondonFrontages.AppearanceSeed(b.Id);
        if (wall.Bay == LondonBay.WestHouse || quality > 0 && wall.Bay is LondonBay.Townhouse
            or LondonBay.NarrowTownhouse or LondonBay.CastelnauVilla or LondonBay.KewRoadVilla or LondonBay.RichmondGeorgian) {
          foreach (var (garden, tree) in WestElevation.Gardens(wall, seed, world.Origin, ground, site, (e,n,r) => Clear(world,e,n,r))) {
            _gardens.Add(garden);
            if (tree is null || _planted.Near(tree[0], tree[1], 4) ||
                world.Trees.Any(t => double.Hypot(t[0]-tree[0], t[1]-tree[1]) < 4)) continue;
            GardenTrees.Add(tree);
            _planted.Add([tree, tree], 0);
          }
        }
        if (!stepped && WestElevation.StreetFront(b, wall, kit.Facades.Tags(b.Id), p, (float)height) is { } local) {
          _locals.Add(local);
          (fitted ??= []).Add(wall.Index);
          continue;
        }
        var i = 0;
        foreach (var look in LondonFrontages.Looks(wall, seed, kit.Facades.Tags(b.Id), kit._families, walls)) {
          var style = kit._meshes[look.Bay];
          var variant = style.Meshes[look.Variant] is null ? 0 : look.Variant;
          var shift = (i++ + .5f - wall.Count / 2f) * width;
          var pos = origin + along * shift;
          if (wall.Count > 1) {
            var foot = LondonFrontages.Threshold(b, frontageHeight, world.Origin.E + pos.X,
              world.Origin.N - pos.Z, wall.OutEast, wall.OutNorth, width);
            pos.Y = (float)foot;
            height = top - foot;
          }
          // Each elevation fits its roofline's top (a mansard's ridge, a parapet's coping) to the building's height.
          var basis = new Basis(along * (width / style.Width), Vector3.Up * ((float)height / style.Files[variant].Height), -normal);
          var tile = ((int)MathF.Floor(p.X / TileSize), (int)MathF.Floor(p.Z / TileSize), look.Bay, variant);
          if (!_tiles.TryGetValue(tile, out var bays)) _tiles[tile] = bays = [];
          // The sign row's 64 rows; a plain fascia (no name) 64 on (frontages.gdshader).
          var pattern = new Color((seed & 255) / 255f, (look.Paint + .5f) / 12, (look.SignRow + (look.Lettered ? 0 : 64) + .5f) / 64,
            look.Display / 255f);
          bays.Add((new(basis, pos), pattern));
        }
        (fitted ??= []).Add(wall.Index);
      }
      // F1: a lead dome over a domed corner block's corner, standing on its roofline behind both fronts.
      if (kit._turret is { } turret && fitted is not null)
        foreach (var t in site.Turrets(b, walls, turret.Reach)) {
          var p = WorldFrame.ToLocal(t.East, t.North, b.BaseH + b.HeightM, world.Origin.E, world.Origin.N);
          var normal = new Vector3((float)t.OutEast, 0, (float)-t.OutNorth);
          var tile = ((int)MathF.Floor(p.X / TileSize), (int)MathF.Floor(p.Z / TileSize));
          if (!_turrets.TryGetValue(tile, out var domes)) _turrets[tile] = domes = [];
          domes.Add((new(new Basis(new Vector3(-normal.Z, 0, normal.X), Vector3.Up, -normal), new Vector3(p.X, p.Y, p.Z)),
            new Color((LondonFrontages.AppearanceSeed(b.Id) & 255) / 255f, .5f / 12, .5f / 64, 0)));
        }
      return fitted;
    }

    public void Add(Steps steps) {
      if (_gardens.Count > 0) {
        var beds = MeshConvert.Arrays(MeshBuilders.Merge(_gardens), out var centre);
        steps.Add(parent => WorldLoader.Instance(parent, "FrontGardens", beds, centre, kit._localFinish ?? SceneryBuilder.KitMat, 690, shadow: true));
      }
      if (_locals.Count > 0) {
        var arrays = MeshConvert.Arrays(MeshBuilders.Merge(_locals.Select(f => f.Mesh)), out var centre);
        steps.Add(parent => {
          WorldLoader.Instance(parent, "LocalFronts", arrays, centre, kit._localFinish ?? SceneryBuilder.KitMat, Range, shadow: true);
          foreach (var front in _locals)
            foreach (var sign in front.Signs) {
              var pos = sign.Position;
              var n = front.Normal;
              var text = new Label3D {
                Text = sign.Name, FontSize = 80, TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmapsAnisotropic, OutlineSize = 0, VisibilityRangeEnd = 190,
                Position = new(pos.X, pos.Y, pos.Z), Rotation = new(0, MathF.Atan2(n.X, n.Z), 0),
                Modulate = new Color((uint)(sign.Colour << 8 | 255)), DoubleSided = false,
                PixelSize = Math.Min(sign.Height / 80, sign.Width / (sign.Name.Length * 56f)),
              };
              parent.AddChild(text);
            }
        });
      }
      foreach (var (tile, bays) in _tiles) {
        var model = kit._meshes[tile.Bay];
        Batch(steps, $"Fronts_{tile.X}_{tile.Z}_{tile.Bay}_{tile.Variant}", model.Meshes[tile.Variant]!, model.Bounds[tile.Variant], tile.X, tile.Z, bays);
      }
      if (kit._turret is { } turret)
        foreach (var (tile, domes) in _turrets) Batch(steps, $"Turrets_{tile.X}_{tile.Z}", turret.Mesh, turret.Bounds, tile.X, tile.Z, domes);
    }

    void Batch(Steps steps, string name, Mesh mesh, Aabb bounds, int x, int z, List<(Transform3D Transform, Color Finish)> bays) {
      var centre = new Vector3((x + .5f) * TileSize, 0, (z + .5f) * TileSize);
      // Packed here, off the main thread: per instance the transform's three rows (SceneryBuilder.Packed) and the custom data.
      var buffer = new float[bays.Count * 16];
      Aabb? aabb = null;   // the batch's bounds, so the main thread need not walk its instances
      for (var i = 0; i < bays.Count; i++) {
        var box = new Transform3D(bays[i].Transform.Basis, bays[i].Transform.Origin - centre) * bounds;
        aabb = aabb is { } sum ? sum.Merge(box) : box;
        var ((m, o), f, k) = ((bays[i].Transform.Basis, bays[i].Transform.Origin - centre), bays[i].Finish, i * 16);
        (buffer[k], buffer[k + 1], buffer[k + 2], buffer[k + 3]) = (m.X.X, m.Y.X, m.Z.X, o.X);
        (buffer[k + 4], buffer[k + 5], buffer[k + 6], buffer[k + 7]) = (m.X.Y, m.Y.Y, m.Z.Y, o.Y);
        (buffer[k + 8], buffer[k + 9], buffer[k + 10], buffer[k + 11]) = (m.X.Z, m.Y.Z, m.Z.Z, o.Z);
        (buffer[k + 12], buffer[k + 13], buffer[k + 14], buffer[k + 15]) = (f.R, f.G, f.B, f.A);
      }
      var mid = (aabb ?? default).GetCenter();
      var farthest = bays.Max(bay => (bay.Transform.Origin - centre - mid).Length());
      steps.Add(parent => {
        using var mm = new MultiMesh {
          Mesh = mesh, TransformFormat = MultiMesh.TransformFormatEnum.Transform3D,
          UseCustomData = true, InstanceCount = bays.Count, Buffer = buffer, CustomAabb = aabb ?? default,
        };
        parent.AddChild(new MultiMeshInstance3D {
          Name = name, Multimesh = mm, MaterialOverride = kit._finish,
          Position = centre, VisibilityRangeEnd = Range + farthest,
          // Keep the replacement walls in the caster silhouette of their original block.
          CastShadow = GeometryInstance3D.ShadowCastingSetting.On,
        });
      });
    }
  }


  public void Dispose() {
    foreach (var model in _meshes.Values)
      foreach (var mesh in model.Meshes) mesh?.Dispose();
    _turret?.Mesh.Dispose();
    _finish?.Dispose();
    _localFinish?.Dispose();
  }
}
