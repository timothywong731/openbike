using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The crowd at the start/finish gantry: rows of cheering people behind OpenBike barriers either side of the road, centred on the
/// arch, the count from the World detail setting. The barrier line is BarrierM outside the kerb, beyond the pavement (2 m outside the
/// kerb), so walkers pass between the road and the crowd. People face the road, turned a little toward the rider coming in. One MultiMesh
/// per People variant, with crowd.gdshader bouncing them and waving or clapping their raised arms (no AnimationPlayer). Cheer() (the rider
/// crossing the line, with the crowd_cheer sting) makes them cheer harder for CrowdExcitement.CheerS.</summary>
public partial class Crowd : Node3D {
  const double ArchM = 3;   // Gantry: the arch stands 3 m before the start line
  const double SpanM = 7, BarrierM = 3, FirstRowM = 0.6, RowM = 0.8, UnitM = 2.3;
  const float RangeM = 250;
  static readonly Color Navy = new("0b1626"), Orange = new("ff8a2a");

  readonly CrowdExcitement _excite = new();
  readonly List<ShaderMaterial> _mats = [];
  double _level = 1;

  /// <summary>Null without a start line in the world data (no gantry) or with a count of 0.</summary>
  /// <param name="heightAt">Ground height at BNG (e, n): the M1 heightmap, or the network's loaded chunks.</param>
  /// <param name="arch">A network route's arch (GantryPlacement): the crowd stands along its straight line, across the road under it, so its
  /// two sides never cross over (an out-and-back route's track turns back at its line). Null on the M1 loop: along the track.</param>
  /// <param name="standable">A network: whether a person or barrier may stand at BNG (e, n). A route starts at a junction, where another
  /// road can pass beside the crowd; nobody stands on it. Null on the M1 loop.</param>
  public static Crowd? Build(LifeData life, WorldData world, RouteTrack track, Func<double, double, double> heightAt, int count, GantryPlacement.Arch? arch = null,
      Func<double, double, bool>? standable = null) {
    if (life.Pois.Start is null || count <= 0) return null;
    var road = world.Roads.FirstOrDefault(r => r.Rideable && r.Closed);
    var kerb = arch?.RoadWidthM / 2 ?? (road?.WidthM > 0 ? road.WidthM / 2 : 3.5);
    var crowd = new Crowd { Name = "Crowd" };
    var rng = new Random(11);
    Vector3 L(double e, double n) { var v = WorldFrame.ToLocal(e, n, heightAt(e, n), world.Origin.E, world.Origin.N); return new(v.X, v.Y, v.Z); }
    // A point `lat` metres to the side (left of travel +1, right -1) of the road `a` metres past the arch, and the road's heading there.
    (double E, double N, double H) At(double a, double lat, int side) {
      if (arch is { } g) { var (ge, gn) = g.At(a, lat * side); return (ge, gn, g.HeadingRad); }
      var s = track.Sample(-ArchM + a);
      return (s.E - Math.Cos(s.HeadingRad) * lat * side, s.N + Math.Sin(s.HeadingRad) * lat * side, s.HeadingRad);
    }

    var places = People.Variants.Select(_ => new List<Transform3D>()).ToArray();
    var custom = People.Variants.Select(_ => new List<Color>()).ToArray();
    foreach (var side in new[] { 1, -1 }) {
      var n = side == 1 ? count / 2 : count - count / 2;
      var rows = n > 8 ? 2 : 1;
      var perRow = (n + rows - 1) / rows;
      for (var k = 0; k < n; k++) {
        int row = k / perRow, j = k % perRow;
        var gap = 2 * SpanM / perRow;
        var a = -SpanM + (j + 0.5 + 0.5 * row) * gap + (rng.NextDouble() - 0.5) * 0.4;   // the back row stands in the gaps
        var (e, nn, h) = At(a, kerb + BarrierM + FirstRowM + row * RowM + (rng.NextDouble() - 0.5) * 0.2, side);
        // facing the road (local x = e, z = -n), turned toward the rider coming in, +-15 degrees
        var toRoad = new Vector2((float)Math.Cos(h) * side, (float)Math.Sin(h) * side);
        var toRider = new Vector2((float)-Math.Sin(h), (float)Math.Cos(h));
        var face = (toRoad + toRider * 0.45f).Normalized().Rotated((float)(rng.NextDouble() - 0.5) * 0.5f);
        var basis = Basis.LookingAt(new Vector3(face.X, 0, face.Y), Vector3.Up, true).Scaled(Vector3.One * (0.94f + 0.12f * (float)rng.NextDouble()));
        var v = rng.Next(People.Variants.Length);
        var c = new Color((float)rng.NextDouble(), (float)rng.NextDouble(), rng.Next(2), 0); // phase, tempo, clapper or waver
        if (standable?.Invoke(e, nn) == false) continue;
        places[v].Add(new Transform3D(basis, L(e, nn)));
        custom[v].Add(c);
      }
    }
    var shader = GD.Load<Shader>("res://style/shaders/crowd.gdshader");
    for (var v = 0; v < People.Variants.Length; v++) {
      if (places[v].Count == 0) continue;
      var mm = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseCustomData = true,
        Mesh = Spectator(People.Variants[v].Body), InstanceCount = places[v].Count };
      for (var i = 0; i < places[v].Count; i++) { mm.SetInstanceTransform(i, places[v][i]); mm.SetInstanceCustomData(i, custom[v][i]); }
      var mat = new ShaderMaterial { Shader = shader };
      mat.SetShaderParameter("skin", People.Skin(v));
      crowd._mats.Add(mat);
      crowd.AddChild(new MultiMeshInstance3D { Name = $"Crowd{v}", Multimesh = mm, MaterialOverride = mat, VisibilityRangeEnd = RangeM,
        CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
    }

    // Barriers: navy panels with an orange top rail, end to end along both sides; the unit's long axis is z (Rotation y = -heading).
    var unit = new SceneryBuilder.Kit()
      .Box(new Vector3(0.05f, 0.9f, (float)UnitM - 0.1f), new Vector3(0, 0.6f, 0), Navy)
      .Box(new Vector3(0.07f, 0.12f, (float)UnitM - 0.1f), new Vector3(0, 1.1f, 0), Orange)
      .Box(new Vector3(0.6f, 0.05f, 0.08f), new Vector3(0, 0.025f, (float)UnitM / 2 - 0.25f), Navy)
      .Box(new Vector3(0.6f, 0.05f, 0.08f), new Vector3(0, 0.025f, -(float)UnitM / 2 + 0.25f), Navy)
      .Build(SceneryBuilder.KitMat);
    var bars = new List<Transform3D>();
    var units = (int)Math.Ceiling((2 * SpanM + 2) / UnitM);
    foreach (var side in new[] { 1, -1 })
      for (var u = 0; u < units; u++) {
        var (e, nn, h) = At(-units * UnitM / 2 + (u + 0.5) * UnitM, kerb + BarrierM, side);
        if (standable?.Invoke(e, nn) == false) continue;
        bars.Add(new Transform3D(Basis.FromEuler(new Vector3(0, (float)-h, 0)), L(e, nn)));
      }
    var bm = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, Mesh = unit, InstanceCount = bars.Count };
    for (var i = 0; i < bars.Count; i++) bm.SetInstanceTransform(i, bars[i]);
    crowd.AddChild(new MultiMeshInstance3D { Name = "Barriers", Multimesh = bm, VisibilityRangeEnd = RangeM, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
    GD.Print($"[crowd] {places.Sum(p => p.Count)} spectators, {bars.Count} barrier panels at the gantry");
    return crowd;
  }

  internal static Mesh Spectator(string body) {
    var scene = GD.Load<PackedScene>($"{People.Dir}spectator-{body}.glb").Instantiate<Node3D>();
    var mesh = scene.FindChildren("*", "MeshInstance3D", true, false).OfType<MeshInstance3D>().First().Mesh;
    scene.Free();
    return mesh;
  }

  /// <summary>The rider crossed the line: the crowd cheers harder for CrowdExcitement.CheerS.</summary>
  public void Cheer() { _excite.Cheer(); GD.Print("[crowd] cheer"); }

  public override void _Process(double delta) {
    var l = _excite.Tick(delta);
    if (l == _level) return;
    _level = l;
    foreach (var m in _mats) m.SetShaderParameter("excite", l);
  }
}
