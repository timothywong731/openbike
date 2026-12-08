using Godot;

namespace OpenBike;

/// <summary>A past effort on the road: the rider model with a translucent, tinted body on a solid bike, casting no shadow, under a billboard
/// tag ("PB", "PREV" or the race opponent's label) that shows through scenery. Set Tag before adding it to the tree; call Advance each frame.</summary>
public partial class GhostRider : RiderAvatar {
  static readonly Color Cyan = new("7fe3ff"), Lilac = new("c9a7ff");
  /// <summary>A ghost's colour, shared by its body, its tag, its rider-list chip and its elevation-strip marker.</summary>
  public static Color TintFor(string tag) => tag == "PREV" ? Lilac : Cyan;

  public string Tag = "PB";
  Color _tint;
  double _lastD = double.NaN, _speed;
  readonly List<(StandardMaterial3D M, float A)> _looks = []; // each material with its own alpha (the body 0.4, the bike solid)
  float _shown = 1;

  public override void _Ready() {
    _tint = TintFor(Tag);
    base._Ready();
    foreach (var n in FindChildren("*", "MeshInstance3D", true, false)) ((MeshInstance3D)n).CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
    AddChild(new Label3D {
      Text = Tag, Font = Ui.Theme.DefaultFont, FontSize = 48, OutlineSize = 14, Modulate = _tint, OutlineModulate = new Color(0.047f, 0.086f, 0.149f, 0.85f),
      Billboard = BaseMaterial3D.BillboardModeEnum.Enabled, NoDepthTest = true, FixedSize = true, PixelSize = 0.0008f, Position = new Vector3(0, 2.05f, 0),
    });
  }

  protected override StandardMaterial3D NewMat(Color c) {
    var m = c == Frame || c == Tyre || c == Metal ? base.NewMat(c) : new() {
      AlbedoColor = Albedo(_tint) with { A = 0.4f }, Transparency = BaseMaterial3D.TransparencyEnum.Alpha, DepthDrawMode = BaseMaterial3D.DepthDrawModeEnum.Always,
      EmissionEnabled = true, Emission = _tint, EmissionEnergyMultiplier = 0.5f, Roughness = 0.7f,
    };
    _looks.Add((m, m.AlbedoColor.A));
    return m;
  }

  /// <summary>Eases the whole ghost toward <paramref name="target"/> of its own opacity (1 = as built) over about 0.3 s. While it stays
  /// as built nothing is touched. The computer riders can steer the rider across the road onto a ghost's line (RideScene).</summary>
  public void FadeTo(float target, double dtS) {
    var f = Mathf.MoveToward(_shown, target, (float)dtS / 0.3f);
    if (f == _shown) return;
    _shown = f;
    foreach (var (m, a) in _looks) {
      if (a >= 1) { // the solid bike goes see-through only while faded
        m.Transparency = f < 1 ? BaseMaterial3D.TransparencyEnum.Alpha : BaseMaterial3D.TransparencyEnum.Disabled;
        m.DepthDrawMode = f < 1 ? BaseMaterial3D.DepthDrawModeEnum.Always : BaseMaterial3D.DepthDrawModeEnum.OpaqueOnly;
      }
      m.AlbedoColor = m.AlbedoColor with { A = a * f };
    }
  }

  /// <summary>Pedals and turns the wheels at the speed implied by the ghost's distance change since the last frame.</summary>
  public void Advance(double distanceM, double dtS) {
    var v = dtS > 0 ? (distanceM - _lastD) / dtS : double.NaN; _lastD = distanceM;
    if (v is >= 0 and < 30) _speed += (v - _speed) * (1 - Math.Exp(-dtS / 0.5)); // a lap restart jumps the distance: keep the old speed
    Apply(Math.Min(_speed * 9.5, 100), _speed, dtS); // ~50x17 gearing: 10 m/s -> 95 rpm
  }
}
