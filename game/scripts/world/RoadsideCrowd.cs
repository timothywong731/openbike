using System.Collections.Concurrent;
using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Cheering crowds along the network's roads (1.5), built with each streamed chunk (SceneryBuilder.Chunk, on its worker; the
/// nodes go in as steps): the sites and their layout come from RoadsideCrowds (more on the high streets, round the landmarks and at
/// junctions, all clear of the lane rule), the people are the gantry crowd's (People, spectator-*.glb, crowd.gdshader) in one MultiMesh
/// per variant, behind OpenBike barriers lettered on their road side. A third of the front row hold up a handheld sign; the lamp posts
/// beside a site fly banners; a few busy sites put a banner over the road, wholly above OverheadM, on posts outside the lanes.
/// Static scenery, so the lane check reads every triangle of it. Everyone shares one material per variant: RoadsideCheer moves the
/// rider in it each frame, and the shader makes those near the rider cheer harder.</summary>
internal static class RoadsideCrowd {
  const float PeopleRangeM = 200, SignRangeM = 110, TextRangeM = 75, BannerRangeM = 220;
  const float NunitoCap = 0.705f; const int FontPx = 64;
  static readonly Color Navy = new("1a3354"), Orange = Ui.Orange, White = new("f4f1ea"), Yellow = new("f6c945"), Pole = new("3b4048");
  /// <summary>The handheld signs' words: original, short, readable at a pass.</summary>
  internal static readonly string[] SignWords = ["GO GO GO", "ALLEZ!", "KEEP\nPUSHING", "YOU'VE\nGOT THIS", "LONDON\nLOVES BIKES", "ONE MORE\nKM",
    "ALLEZ\nALLEZ", "SMASH IT!", "NEARLY\nTHERE", "GO ON!"];
  static readonly string[] BarrierWords = ["OPENBIKE", "GO LONDON", "ALLEZ ALLEZ", "RIDE ON"];
  static readonly string[] OverheadWords = ["LONDON LOVES BIKES", "GO GO GO", "KEEP PUSHING", "ALLEZ ALLEZ ALLEZ"];
  static readonly string[] LampWords = ["GO\nLONDON", "ALLEZ", "RIDE\nON", "GO GO"];
  static readonly (Color Board, Color Ink)[] SignLooks = [(White, Navy), (Ui.Orange, Navy), (Yellow, Navy), (Navy, White)];

  /// <summary>Every site's centre (local, a metre up) by chunk: RoadsideCheer cheers as the rider passes one.</summary>
  // ponytail: a dropped chunk's sites stay listed (a few per chunk) and are only ever near the rider again when it is back
  internal static readonly ConcurrentDictionary<string, Vector3[]> Sites = new();

  static ShaderMaterial[]? _mats; static Mesh[]? _bodies; static ArrayMesh? _barrier; static ArrayMesh[]? _boards; static ArrayMesh? _navy, _orange, _pole;
  static FontVariation? _font;

  /// <summary>The shared materials (RoadsideCheer sets the rider in them); null before the first site went in.</summary>
  internal static IReadOnlyList<ShaderMaterial> Materials => _mats ?? [];

  // Main thread (a step): the meshes and materials, made once.
  static QuadMesh? _flag;
  static void Warm() {
    if (_mats is not null) return;
    var shader = GD.Load<Shader>("res://style/shaders/crowd.gdshader");
    _mats = [.. People.Variants.Select((_, v) => { var m = new ShaderMaterial { Shader = shader }; m.SetShaderParameter("skin", People.Skin(v)); m.SetShaderParameter("near_cheer", 1.6f); return m; })];
    _bodies = [.. People.Variants.Select(v => Crowd.Spectator(v.Body))];
    _flag = UrbanDressing.FlagCloth(barrier: true);
    const float u = (float)RoadsideCrowds.UnitM;
    _barrier = new SceneryBuilder.Kit()
      .Box(new Vector3(0.05f, 0.9f, u - 0.1f), new Vector3(0, 0.6f, 0), Navy)
      .Box(new Vector3(0.07f, 0.12f, u - 0.1f), new Vector3(0, 1.1f, 0), Orange)
      .Box(new Vector3(0.6f, 0.05f, 0.08f), new Vector3(0, 0.025f, u / 2 - 0.25f), Navy)
      .Box(new Vector3(0.6f, 0.05f, 0.08f), new Vector3(0, 0.025f, -u / 2 + 0.25f), Navy)
      .Build(SceneryBuilder.KitMat);
    // a board on a stick, held up in front of its holder: x across, z toward the road
    float low = (float)RoadsideCrowds.SignLowM, top = (float)RoadsideCrowds.SignTopM, w = 2 * (float)RoadsideCrowds.SignHalfM;
    _boards = [.. SignLooks.Select(l => new SceneryBuilder.Kit()
      .Box(new Vector3(w, top - low, 0.025f), new Vector3(0, (low + top) / 2, 0), l.Board)
      .Box(new Vector3(0.03f, 0.75f, 0.03f), new Vector3(0, low - 0.3f, -0.03f), new Color("c9a46a"))
      .Build(SceneryBuilder.KitMat))];
    _navy = new SceneryBuilder.Kit().Box(Vector3.One, Vector3.Zero, Navy).Build(SceneryBuilder.KitMat);
    _orange = new SceneryBuilder.Kit().Box(Vector3.One, Vector3.Zero, Orange).Build(SceneryBuilder.KitMat);
    _pole = new SceneryBuilder.Kit().Box(Vector3.One, Vector3.Zero, Pole).Build(SceneryBuilder.KitMat);
    _font = Hud.Heavy;
  }

  /// <summary>The chunk's crowds, as steps. Worker thread. <paramref name="perSite"/>: spectators at a quiet site (World detail);
  /// <paramref name="lamps"/>: the chunk's lamp posts (local), for the banners; <paramref name="standable"/>(e, n): off every other road
  /// and building.</summary>
  public static void Chunk(Steps steps, IReadOnlyCollection<GraphEdge> edges, ChunkInfo c, Heightmap hm, Func<double, double, bool> inside,
      Func<double, double, bool> standable, IReadOnlyList<Vector3> lamps, double oe, double on, int perSite, bool banners) {
    if (perSite <= 0) return;
    var guard = LaneGuard.For(edges);
    var landmarks = Pedestrians.London.Select(l => (l.E, l.N, l.RadiusM)).ToArray();
    var sites = RoadsideCrowds.Sites(edges, RoadDressings.For, landmarks, inside);
    if (sites.Count == 0) { Sites.TryRemove(c.Id, out _); return; }
    var decks = edges.Where(e => e.Points.Any(q => q.E >= c.E0 - 30 && q.E < c.E1 + 30 && q.N >= c.N0 - 30 && q.N < c.N1 + 30)).ToList();
    double Ground(double e, double n) => StreetRules.Ground(decks, hm.HeightAt, e, n, WorldLoader.RideableLift);
    Vector3 L(double e, double n, double up = 0) { var v = WorldFrame.ToLocal(e, n, Ground(e, n) + up, oe, on); return new(v.X, v.Y, v.Z); }
    static Basis Facing(double yaw) => Basis.LookingAt(new Vector3((float)Math.Sin(yaw), 0, (float)-Math.Cos(yaw)), Vector3.Up, true);

    var words = new List<(string Text, Transform3D Xf, float CapM, float RoomM, Color Ink, float RangeM)>();
    var cloth = new List<(Transform3D Xf, bool Orange)>();   // unit boxes scaled: banners, their stripes and posts
    var centres = new List<Vector3>();
    int placed = 0, overheads = 0, lampBanners = 0, panels = 0;
    foreach (var s in sites) {
      // one group of nodes per site, at its centre: a node's visibility range is measured from its origin
      var people = People.Variants.Select(_ => new List<Transform3D>()).ToArray();
      var custom = People.Variants.Select(_ => new List<Color>()).ToArray();
      var boards = SignLooks.Select(_ => new List<Transform3D>()).ToArray();
      var bars = new List<Transform3D>();
      var flags = new List<Transform3D>();
      var rng = new Random(s.Seed);
      var n = (int)Math.Round(perSite * (s.Busy ? 1.5 : 1) * (s.Junction ? 1.3 : 1));
      var lay = RoadsideCrowds.Lay(s, n, guard.Blocks, standable);
      if (lay.People.Count == 0) continue;
      centres.Add(L(s.E, s.N, 1));
      var toRoad = s.HeadingRad + s.Side * Math.PI / 2;   // square to the road (the people turn a little either way)
      for (var i = 0; i < lay.People.Count; i++) {
        var p = lay.People[i];
        var v = rng.Next(People.Variants.Length);
        var basis = Facing(p.YawRad).Scaled(Vector3.One * (0.94f + 0.12f * (float)rng.NextDouble()));
        people[v].Add(new Transform3D(basis, L(p.E, p.N)));
        custom[v].Add(new Color((float)rng.NextDouble(), (float)rng.NextDouble(), rng.Next(2), 0));   // phase, tempo, clapper or waver
        if (!lay.Signs.Contains(i)) continue;
        // the sign square to the road, a little in front of its holder
        var look = rng.Next(SignLooks.Length);
        var at = L(p.E + Math.Sin(toRoad) * 0.25, p.N + Math.Cos(toRoad) * 0.25);
        var xf = new Transform3D(Facing(toRoad), at);
        boards[look].Add(xf);
        words.Add((SignWords[rng.Next(SignWords.Length)], xf * new Transform3D(Basis.Identity, new Vector3(0, (float)(RoadsideCrowds.SignLowM + RoadsideCrowds.SignTopM) / 2, 0.02f)),
          0.13f, 2 * (float)RoadsideCrowds.SignHalfM - 0.08f, SignLooks[look].Ink, TextRangeM));
      }
      placed += lay.People.Count; panels += lay.Barriers.Count;
      var w0 = rng.Next(BarrierWords.Length);
      for (var b = 0; b < lay.Barriers.Count; b++) {
        var bp = lay.Barriers[b];
        var xf = new Transform3D(Basis.FromEuler(new Vector3(0, (float)-bp.YawRad, 0)), L(bp.E, bp.N));
        bars.Add(xf);
        // the lettering on the road side of the panel
        var face = new Transform3D(Facing(toRoad), L(bp.E + Math.Sin(toRoad) * 0.035, bp.N + Math.Cos(toRoad) * 0.035, 0.6));
        if (banners && b % 3 == 1) {
          flags.Add(face.Translated(face.Basis.Z * .012f + Vector3.Up * .065f));
          continue;
        }
        words.Add((BarrierWords[(w0 + b) % BarrierWords.Length], face, 0.26f, (float)RoadsideCrowds.UnitM - 0.4f, b % 2 == 0 ? Orange : White, TextRangeM));
      }
      if (banners) {
        if (lay.Overhead is { } o) { Overhead(s, o, cloth, words, L, rng); overheads++; }
        var mid = L(s.E, s.N);
        foreach (var lamp in lamps.Where(l => new Vector2(l.X - mid.X, l.Z - mid.Z).Length() < 30)) { if (LampBanner(s, lamp, oe, on, cloth, words, rng, (c, lo, hi) => { double e = c.X + oe, n = on - c.Z, g = L(e, n).Y; return !guard.Blocks(e, n, 0.35, lo - g, hi - g); })) lampBanners++; }
      }
      var centre = centres[^1] with { Y = 0 }; var name = $"Roadside{centres.Count}";
      steps.Add(root => {
        Warm();
        var node = new Node3D { Name = name, Position = centre }; root.AddChild(node);
        for (var v = 0; v < people.Length; v++) {
          if (people[v].Count == 0) continue;
          var mm = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseCustomData = true, Mesh = _bodies![v], InstanceCount = people[v].Count };
          for (var i = 0; i < people[v].Count; i++) { mm.SetInstanceTransform(i, people[v][i].Translated(-centre)); mm.SetInstanceCustomData(i, custom[v][i]); }
          node.AddChild(new MultiMeshInstance3D { Name = $"Spectators{v}", Multimesh = mm, MaterialOverride = _mats![v], VisibilityRangeEnd = PeopleRangeM,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.On });
        }
        if (flags.Count > 0) SceneryBuilder.Multi(root, name + "UnionFlags", _flag!, flags, centre, SignRangeM);
        if (bars.Count > 0) SceneryBuilder.Multi(root, name + "Barriers", _barrier!, bars, centre, PeopleRangeM);
        for (var k = 0; k < boards.Length; k++) if (boards[k].Count > 0) SceneryBuilder.Multi(root, $"{name}Signs{k}", _boards![k], boards[k], centre, SignRangeM);
      });
    }
    Sites[c.Id] = [.. centres];
    if (placed == 0) return;
    GD.Print($"[roadside] chunk {c.Id}: {placed} spectators at {centres.Count} sites, {panels} barrier panels, {words.Count} words, {overheads} overhead and {lampBanners} lamp banners");
    steps.Add(root => {   // the banners' cloth, then the lettering: Label3Ds in Nunito Heavy, on the boards, the barriers and the banners
      Warm();
      var node = new Node3D { Name = "RoadsideText" }; root.AddChild(node);
      foreach (var (xf, orange) in cloth)
        node.AddChild(new MeshInstance3D { Name = "Banner", Mesh = orange ? _orange : _navy, Transform = xf, VisibilityRangeEnd = BannerRangeM,
          CastShadow = GeometryInstance3D.ShadowCastingSetting.On });
      var fade = RenderingServer.GetCurrentRenderingMethod() == "forward_plus";
      foreach (var (text, xf, cap, room, ink, range) in words) {
        var px = cap / (FontPx * NunitoCap);
        var wide = _font!.GetMultilineStringSize(text, HorizontalAlignment.Center, -1, FontPx).X * px;
        if (wide > room && wide > 0) px *= room / wide;
        node.AddChild(new Label3D {
          Text = text, Font = _font, FontSize = FontPx, PixelSize = px, Modulate = ink, OutlineSize = 0, DoubleSided = false, Shaded = true,
          HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center, Transform = xf, LineSpacing = -8,
          TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmapsAnisotropic, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
          VisibilityRangeEnd = range, VisibilityRangeEndMargin = 5,
          VisibilityRangeFadeMode = fade ? GeometryInstance3D.VisibilityRangeFadeModeEnum.Self : GeometryInstance3D.VisibilityRangeFadeModeEnum.Disabled,
        });
      }
    });
  }

  /// <summary>The basis with its own axes stretched (a unit box to the size given along them).</summary>
  static Basis Sized(Basis b, float x, float y, float z) => new(b.X * x, b.Y * y, b.Z * z);

  /// <summary>A banner over the road at the site: navy cloth with orange hems from OverheadM over the road's surface, on two poles.</summary>
  static void Overhead(RoadsideCrowds.Site s, (RoadsideCrowds.Spot A, RoadsideCrowds.Spot B) o, List<(Transform3D, bool)> cloth,
      List<(string, Transform3D, float, float, Color, float)> words, Func<double, double, double, Vector3> L, Random rng) {
    var road = L(s.E, s.N, 0);
    var (a, b) = (L(o.A.E, o.A.N, 0), L(o.B.E, o.B.N, 0));
    var bottom = Math.Max(road.Y, Math.Max(a.Y, b.Y)) + (float)RoadsideCrowds.OverheadM;
    const float H = 1.0f, Hem = 0.12f, Thick = 0.06f;
    var mid = new Vector3((a.X + b.X) / 2, bottom + H / 2, (a.Z + b.Z) / 2);
    var span = new Vector2(b.X - a.X, b.Z - a.Z).Length();
    var across = Basis.LookingAt(new Vector3((float)Math.Sin(s.HeadingRad), 0, (float)-Math.Cos(s.HeadingRad)), Vector3.Up, true); // x across the road
    cloth.Add((new Transform3D(Sized(across, span, H - 2 * Hem, Thick), mid), false));
    cloth.Add((new Transform3D(Sized(across, span, Hem, Thick + 0.01f), mid + Vector3.Up * (H - Hem) / 2), true));
    cloth.Add((new Transform3D(Sized(across, span, Hem, Thick + 0.01f), mid - Vector3.Up * (H - Hem) / 2), true));
    foreach (var p in new[] { a, b }) {
      var top = bottom + H + 0.15f;
      cloth.Add((new Transform3D(Sized(Basis.Identity, 0.14f, top - p.Y + 0.2f, 0.14f), new Vector3(p.X, (p.Y - 0.2f + top) / 2, p.Z)), false));
    }
    var text = OverheadWords[rng.Next(OverheadWords.Length)];
    foreach (var way in new[] { 1, -1 }) {   // both faces, each read by the riders coming at it
      var face = way > 0 ? across.Rotated(Vector3.Up, MathF.PI) : across;
      words.Add((text, new Transform3D(face, mid + face.Z * (Thick / 2 + 0.01f)), 0.42f, span - 1.2f, White, BannerRangeM));
    }
  }

  /// <summary>A banner on a lamp post: cloth hanging from 2.7 m to 4.0 m, from the post toward the road, its faces to the traffic.</summary>
  /// <paramref name="clear"/>(cloth centre, bottom y, top y): false where the cloth would stand in a lane (a road above the lamp's foot, a
  /// crossing road's lamp at a junction), and the banner is left off.
  static bool LampBanner(RoadsideCrowds.Site s, Vector3 post, double oe, double on, List<(Transform3D, bool)> cloth,
      List<(string, Transform3D, float, float, Color, float)> words, Random rng, Func<Vector3, float, float, bool> clear) {
    var road = WorldFrame.ToLocal(s.E, s.N, 0, oe, on);
    var toRoad = new Vector3(road.X - post.X, 0, road.Z - post.Z);
    var along = new Vector3((float)Math.Sin(s.HeadingRad), 0, (float)-Math.Cos(s.HeadingRad));
    toRoad -= along * toRoad.Dot(along);   // square to the road
    if (toRoad.Length() < 1) return false;
    toRoad = toRoad.Normalized();
    const float W = 0.6f, Low = 2.7f, High = 4.0f;
    var basis = Basis.LookingAt(along, Vector3.Up, true);   // +z along the road: the cloth's faces look up and down it
    var centre = post + toRoad * (0.18f + W / 2) + Vector3.Up * (Low + High) / 2;
    if (!clear(centre, post.Y + Low, post.Y + High)) return false;
    var orange = rng.Next(2) == 0;
    cloth.Add((new Transform3D(Sized(basis, W, High - Low, 0.03f), centre), orange));
    var text = LampWords[rng.Next(LampWords.Length)];
    foreach (var way in new[] { 1, -1 }) {
      var face = way > 0 ? basis : basis.Rotated(Vector3.Up, MathF.PI);
      words.Add((text, new Transform3D(face, centre + face.Z * 0.025f), 0.14f, W - 0.1f, orange ? Navy : White, TextRangeM));
    }
    return true;
  }
}

/// <summary>The roadside crowds' cheering (1.5): each frame the rider's place goes to their shared materials (crowd.gdshader: those within
/// about 30 m bounce and wave harder), and passing a site plays a quieter crowd_cheer from it, once per site until the rider is 120 m away.</summary>
public partial class RoadsideCheer : Node {
  const float NearM = 22, ResetM = 120, CheerDb = -12;
  readonly Func<AmbientField?> _ambient;
  readonly HashSet<Vector3> _cheered = [];
  public RoadsideCheer(Func<AmbientField?> ambient) { Name = "RoadsideCheer"; _ambient = ambient; }

  public override void _Process(double delta) {
    if (GetViewport().GetCamera3D() is not { } cam) return;
    var r = cam.GlobalPosition;
    foreach (var m in RoadsideCrowd.Materials) m.SetShaderParameter("rider", r);
    foreach (var (_, sites) in RoadsideCrowd.Sites) // not .Values: that locks and copies the dictionary every frame
      foreach (var s in sites) {
        var d = new Vector2(s.X - r.X, s.Z - r.Z).Length();
        if (d > ResetM) _cheered.Remove(s);
        else if (d < NearM && _cheered.Add(s)) _ambient()?.PlayAt("crowd_cheer", s, CheerDb);
      }
  }
}
