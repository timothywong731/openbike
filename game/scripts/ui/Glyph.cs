using Godot;

namespace OpenBike;

/// <summary>OpenBike's own icons, drawn as plain geometry in a square (no fonts, no images): the stat rows, the pairing tiles and the
/// workout cards. One colour each (<see cref="Tint"/>), strokes scaled with the size, so they stay crisp on a TV.</summary>
public partial class Glyph : Control {
  public enum Kind { Bolt, Heart, Crank, Shifter, Clock, Stopwatch, Road, Climb, Flame, Gauge, Tick, Back }

  Kind _icon; Color _tint = Colors.White;
  public Kind Icon { get => _icon; set { _icon = value; QueueRedraw(); } }
  public Color Tint { get => _tint; set { _tint = value; QueueRedraw(); } }

  public Glyph() { MouseFilter = MouseFilterEnum.Ignore; }

  public override void _Draw() {
    var s = Math.Min(Size.X, Size.Y); var o = (Size - new Vector2(s, s)) / 2; var c = _tint; var w = Math.Max(2f, s * 0.1f);
    Vector2 P(float x, float y) => o + new Vector2(x, y) * s;
    void Line(params Vector2[] pts) => DrawPolyline(pts, c, w, true);
    void Ring(Vector2 at, float r, float from = 0, float to = Mathf.Tau) => DrawArc(at, r, from, to, 40, c, w, true);
    switch (_icon) {
      case Kind.Bolt: DrawColoredPolygon([P(0.58f, 0.04f), P(0.2f, 0.56f), P(0.46f, 0.56f), P(0.38f, 0.96f), P(0.8f, 0.4f), P(0.54f, 0.4f)], c); break;
      case Kind.Heart:
        DrawCircle(P(0.3f, 0.36f), s * 0.22f, c); DrawCircle(P(0.7f, 0.36f), s * 0.22f, c);
        DrawColoredPolygon([P(0.09f, 0.44f), P(0.91f, 0.44f), P(0.5f, 0.9f)], c);
        DrawPolyline([P(0.12f, 0.5f), P(0.36f, 0.5f), P(0.44f, 0.34f), P(0.54f, 0.68f), P(0.62f, 0.5f), P(0.88f, 0.5f)], new Color(0, 0, 0, 0.35f), Math.Max(2, s * 0.05f), true);
        break;
      case Kind.Crank: // a chainring, the crank arm and its pedal
        Ring(P(0.42f, 0.58f), s * 0.24f);
        DrawCircle(P(0.42f, 0.58f), s * 0.07f, c);
        DrawLine(P(0.42f, 0.58f), P(0.78f, 0.2f), c, w * 1.3f, true);
        DrawLine(P(0.66f, 0.14f), P(0.92f, 0.28f), c, w * 1.3f, true);
        break;
      case Kind.Shifter: // a cog: the gears change inside the bike
        for (var i = 0; i < 8; i++) { var a = i * Mathf.Tau / 8; DrawLine(P(0.5f, 0.5f) + Vector2.FromAngle(a) * s * 0.28f, P(0.5f, 0.5f) + Vector2.FromAngle(a) * s * 0.46f, c, s * 0.14f); }
        DrawArc(P(0.5f, 0.5f), s * 0.25f, 0, Mathf.Tau, 40, c, s * 0.16f, true);
        break;
      case Kind.Clock: Ring(P(0.5f, 0.5f), s * 0.42f); Line(P(0.5f, 0.24f), P(0.5f, 0.5f), P(0.7f, 0.62f)); break;
      case Kind.Stopwatch:
        Ring(P(0.5f, 0.58f), s * 0.36f); Line(P(0.5f, 0.58f), P(0.64f, 0.42f));
        DrawLine(P(0.4f, 0.1f), P(0.6f, 0.1f), c, w * 1.2f, true); DrawLine(P(0.5f, 0.1f), P(0.5f, 0.22f), c, w, true);
        break;
      case Kind.Road: // a road running away, its centre line dashed
        Line(P(0.12f, 0.94f), P(0.4f, 0.08f)); Line(P(0.88f, 0.94f), P(0.6f, 0.08f));
        foreach (var (y0, y1) in new[] { (0.84f, 0.66f), (0.5f, 0.38f), (0.26f, 0.18f) }) DrawLine(P(0.5f, y0), P(0.5f, y1), c, w * 0.8f, true);
        break;
      case Kind.Climb: DrawColoredPolygon([P(0.02f, 0.88f), P(0.36f, 0.3f), P(0.5f, 0.52f), P(0.66f, 0.16f), P(0.98f, 0.88f)], c); break;
      case Kind.Flame:
        DrawCircle(P(0.5f, 0.68f), s * 0.27f, c); // a round base under three tongues: a flame, not a drop
        DrawColoredPolygon([P(0.23f, 0.66f), P(0.27f, 0.4f), P(0.38f, 0.5f), P(0.43f, 0.22f), P(0.54f, 0.02f), P(0.6f, 0.3f), P(0.71f, 0.16f), P(0.79f, 0.5f), P(0.77f, 0.66f)], c);
        break;
      case Kind.Gauge: // a dial and its needle: training stress
        Ring(P(0.5f, 0.66f), s * 0.4f, Mathf.Pi, Mathf.Tau);
        DrawLine(P(0.5f, 0.66f), P(0.74f, 0.4f), c, w, true); DrawCircle(P(0.5f, 0.66f), s * 0.08f, c);
        break;
      case Kind.Tick: DrawPolyline([P(0.1f, 0.52f), P(0.38f, 0.8f), P(0.9f, 0.22f)], c, w * 1.6f, true); break;
      case Kind.Back: Line(P(0.86f, 0.5f), P(0.16f, 0.5f)); Line(P(0.46f, 0.18f), P(0.14f, 0.5f), P(0.46f, 0.82f)); break;
    }
  }
}
