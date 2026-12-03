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

  public override void _Ready() {
    _tint = TintFor(Tag);
    base._Ready();
    foreach (var n in FindChildren("*", "MeshInstance3D", true, false)) ((MeshInstance3D)n).CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
    AddChild(new Label3D {
      Text = Tag, Font = Ui.Theme.DefaultFont, FontSize = 48, OutlineSize = 14, Modulate = _tint, OutlineModulate = new Color(0.047f, 0.086f, 0.149f, 0.85f),
      Billboard = BaseMaterial3D.BillboardModeEnum.Enabled, NoDepthTest = true, FixedSize = true, PixelSize = 0.0008f, Position = new Vector3(0, 2.05f, 0),
    });
  }

  protected override StandardMaterial3D NewMat(Color c) => c == Frame || c == Tyre || c == Metal ? base.NewMat(c) : new() {
    AlbedoColor = new Color(_tint, 0.4f), Transparency = BaseMaterial3D.TransparencyEnum.Alpha, DepthDrawMode = BaseMaterial3D.DepthDrawModeEnum.Always,
    EmissionEnabled = true, Emission = _tint, EmissionEnergyMultiplier = 0.5f, Roughness = 0.7f,
  };

  /// <summary>Pedals and turns the wheels at the speed implied by the ghost's distance change since the last frame.</summary>
  public void Advance(double distanceM, double dtS) {
    var v = dtS > 0 ? (distanceM - _lastD) / dtS : double.NaN; _lastD = distanceM;
    if (v is >= 0 and < 30) _speed += (v - _speed) * (1 - Math.Exp(-dtS / 0.5)); // a lap restart jumps the distance: keep the old speed
    Apply(Math.Min(_speed * 9.5, 100), _speed, dtS); // ~50x17 gearing: 10 m/s -> 95 rpm
  }
}
