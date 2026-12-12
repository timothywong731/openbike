using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>The start/finish gantry: an arch over the route at the start line (poi.json) in OpenBike's colours, with "OpenBike" banners on
/// the beam, a digital board (SetText: GantryBoard's LAP n / READY / GO / FINISH) and two flags on the pillar tops (flag_wave). The pillars
/// are open aluminium truss towers, as event gantries are built (solid 0.7 m posts read as two dark slabs beside the rider in first person
/// at an out-and-back route's start, where the arch stands ahead); they stand outside the carriageway, on a navy foot, and the beam clears
/// the road by 5.4 m, so the rider's path is never blocked. The arch stands BehindM before
/// the line: the chase camera starts 4.5 m behind the rider, so at the start it is just behind the arch and sees neither pillar nor beam
/// (at the line itself the left pillar filled a third of the start view). Node -Z is the direction of travel; its +Z face greets the
/// approaching rider.</summary>
public partial class Gantry : Node3D {
  const float ClearM = 5.4f, BeamH = 1.2f, Pillar = 0.7f, PoleM = 2.6f, Truss = 0.44f, Chord = 0.07f, Rung = 0.035f, RungM = 0.55f;
  const double BehindM = 3;
  static readonly Color Navy = new("0b1626"), Orange = new("f96d0d"), Led = new("ffc23d"), Board = new("101317"), Alu = new("c3cad3"); // Ui.Orange
  readonly List<Label3D> _board = [];

  /// <summary>Where the flags' flapping sound sits (parent space, which is world space: the ride scene is at the origin).</summary>
  public Vector3 FlagSound => Transform * new Vector3(0, ClearM + BeamH + PoleM, 0);

  /// <summary>Null when the world data has no start line (an older pipeline run). M1's loop: BehindM straight back from the line, across
  /// its road, as M5a placed it.</summary>
  public static Gantry? Build(LifeData life, WorldData world) {
    if (life.Pois.Start is not { } s) return null;
    var road = world.Roads.FirstOrDefault(r => r.Rideable && r.Closed);
    var p = WorldFrame.ToLocal(s.E - Math.Sin(s.HeadingRad) * BehindM, s.N - Math.Cos(s.HeadingRad) * BehindM, s.Z, world.Origin.E, world.Origin.N);
    var g = new Gantry { Name = "Gantry", Position = new Vector3(p.X, p.Y, p.Z), Rotation = new Vector3(0, (float)-s.HeadingRad, 0) };
    g.Dress((float)(road?.WidthM > 0 ? road.WidthM : 7) / 2 + 1f);
    return g;
  }

  /// <summary>A network route's gantry, where GantryPlacement put it: across the road the rider comes in on, both pillars clear of every
  /// road.</summary>
  public static Gantry Build(GantryPlacement.Arch a, WorldData world) {
    var p = WorldFrame.ToLocal(a.E, a.N, a.H, world.Origin.E, world.Origin.N);
    var g = new Gantry { Name = "Gantry", Position = new Vector3(p.X, p.Y, p.Z), Rotation = new Vector3(0, (float)-a.HeadingRad, 0) };
    g.Dress((float)a.HalfSpanM);
    return g;
  }

  public void SetText(string text) {
    if (_board[0].Text != text) foreach (var l in _board) l.Text = text;
  }

  void Dress(float x) { // x: pillar centres, a metre outside the kerb
    var beamY = ClearM + BeamH / 2;
    var k = new SceneryBuilder.Kit();
    var topY = ClearM + BeamH;
    foreach (var sx in new[] { -x, x }) {
      k.Box(new Vector3(Pillar, 1.1f, Pillar), new Vector3(sx, -0.45f, 0), Navy);                                    // the foot, a metre into the verge
      var h = Truss / 2 - Chord / 2;
      foreach (var (cx, cz) in new[] { (-h, -h), (h, -h), (-h, h), (h, h) })                                          // four chords
        k.Box(new Vector3(Chord, topY, Chord), new Vector3(sx + cx, topY / 2, cz), Alu);
      for (var y = RungM / 2; y < topY; y += RungM)                                                                   // a rung each face
        k.Box(new Vector3(Truss, Rung, Rung), new Vector3(sx, y, -h), Alu).Box(new Vector3(Truss, Rung, Rung), new Vector3(sx, y, h), Alu)
         .Box(new Vector3(Rung, Rung, Truss), new Vector3(sx - h, y, 0), Alu).Box(new Vector3(Rung, Rung, Truss), new Vector3(sx + h, y, 0), Alu);
      k.Box(new Vector3(Truss + 0.06f, 0.08f, Truss + 0.06f), new Vector3(sx, topY + 0.04f, 0), Alu)                  // cap plate
       .Cyl(0.05f, 0.05f, PoleM, new Vector3(sx, topY + PoleM / 2, 0), Alu, 6);                                      // flag pole on top
    }
    k.Box(new Vector3(2 * x + Pillar, BeamH, 0.6f), new Vector3(0, beamY, 0), Orange)
     .Box(new Vector3(3.6f, 1.0f, 0.72f), new Vector3(0, beamY, 0), Board);                                         // board, proud of the beam
    AddChild(new MeshInstance3D { Name = "Arch", Mesh = k.Build(SceneryBuilder.KitMat) });

    var font = new FontVariation { BaseFont = GD.Load<FontFile>("res://assets/fonts/Nunito.ttf"), VariationOpentype = new() { { 2003265652, 900.0 } } }; // 'wght'
    Label3D Text(string t, Color c, int size, float bx, float face) {
      var l = new Label3D { Text = t, Font = font, FontSize = size, PixelSize = 0.01f, Modulate = c, OutlineSize = 0, DoubleSided = false,
        Position = new Vector3(bx, beamY, face * 0.37f), RotationDegrees = new Vector3(0, face > 0 ? 0 : 180, 0) };
      AddChild(l);
      return l;
    }
    foreach (var face in new[] { 1f, -1f }) { // front (approaching riders) and back
      _board.Add(Text("LAP 1", Led, 64, 0, face));
      foreach (var bx in new[] { -1, 1 }) Text("OpenBike", Colors.White, 52, bx * (x + 1.8f + Pillar / 2) / 2, face);
    }

    var cloth = SceneryBuilder.Cloth(1.8f, 1.1f, 12, 4, 0.18f);
    var flagY = ClearM + BeamH + PoleM - 0.1f - 0.55f;
    AddChild(new MeshInstance3D { Name = "FlagR", Mesh = cloth, Position = new Vector3(x + 0.06f + 0.9f, flagY, 0) });                   // flying outward,
    AddChild(new MeshInstance3D { Name = "FlagL", Mesh = cloth, Position = new Vector3(-x - 0.06f - 0.9f, flagY, 0), RotationDegrees = new Vector3(0, 180, 0) }); // away from the road
  }
}
