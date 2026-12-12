using Godot;

namespace OpenBike;

/// <summary>The HUD's small icons, drawn as plain geometry in OpenBike's own simple style (the font has no such glyphs): the power
/// card's readings, the banner's units, the grade chip, the action bar's tiles. One control per icon, redrawn only when resized or
/// recoloured.</summary>
public partial class HudIcon : Control {
  public enum Kind { Bolt, Cadence, Heart, Avg, Flame, Speed, Distance, Climb, Clock, Flag, Slope, UTurn, Camera, View, Graph, Riders, Skip, Stop, Down }

  Kind _kind; Color _color; int _dir = 1;
  public HudIcon(Kind kind, Color color, float size) {
    _kind = kind; _color = color; CustomMinimumSize = new Vector2(size, size);
    SizeFlagsVertical = SizeFlags.ShrinkCenter; MouseFilter = MouseFilterEnum.Ignore;
  }

  public Color Color { get => _color; set { if (_color != value) { _color = value; QueueRedraw(); } } }
  /// <summary>The slope's way: +1 up, -1 down.</summary>
  public int Dir { get => _dir; set { if (_dir != value) { _dir = value; QueueRedraw(); } } }

  public override void _Draw() => Paint(this, _kind, new Rect2(Vector2.Zero, Size), _color, _dir);

  /// <summary>Draws <paramref name="k"/> into <paramref name="r"/> on <paramref name="c"/>'s canvas (tiles draw theirs this way too), as one
  /// triangle array: one draw call an icon, where a line, an arc and a polygon apiece would cost one each.</summary>
  internal static void Paint(CanvasItem c, Kind k, Rect2 r, Color col, int dir = 1) {
    var s = Math.Min(r.Size.X, r.Size.Y); var o = r.Position + (r.Size - new Vector2(s, s)) / 2;
    Vector2 P(float x, float y) => o + new Vector2(x * s, y * s);
    Vector2[] Ps(params float[] xy) {
      var a = new Vector2[xy.Length / 2];
      for (var i = 0; i < a.Length; i++) a[i] = P(xy[2 * i], xy[2 * i + 1]);
      return a;
    }
    var w = Math.Max(1.5f, s * 0.11f); var t = new Tris();
    void Arc(float cx, float cy, float rad, float from, float to) => t.Arc(P(cx, cy), rad * s, from, to, w, col);
    void Line(params float[] xy) => t.Line(Ps(xy), w, col);
    void Fill(params float[] xy) => t.Poly(Ps(xy), col);
    void Disc(float cx, float cy, float rad, Color? cc = null) => t.Circle(P(cx, cy), rad * s, cc ?? col);
    void Box(float x, float y, float bw, float bh) => t.Rect(new Rect2(P(x, y), new Vector2(bw, bh)), col);
    switch (k) {
      case Kind.Bolt: Fill(0.62f, 0f, 0.14f, 0.58f, 0.46f, 0.58f, 0.36f, 1f, 0.86f, 0.40f, 0.54f, 0.40f); break;
      case Kind.Avg: // a small bolt over a bar: the average of the power
        Fill(0.6f, 0.02f, 0.22f, 0.46f, 0.46f, 0.46f, 0.38f, 0.78f, 0.78f, 0.32f, 0.54f, 0.32f); Box(0.1f, 0.86f, 0.8f * s, w); break;
      case Kind.Cadence: // a turning crank: a three-quarter circle with its arrowhead
        Arc(0.5f, 0.5f, 0.36f, -Mathf.Pi * 0.35f, Mathf.Pi * 1.25f); Fill(0.86f, 0.06f, 0.92f, 0.42f, 0.58f, 0.28f); Disc(0.5f, 0.5f, 0.09f); break;
      case Kind.Heart: Disc(0.3f, 0.36f, 0.23f); Disc(0.7f, 0.36f, 0.23f); Fill(0.08f, 0.44f, 0.92f, 0.44f, 0.5f, 0.94f); break;
      case Kind.Flame: // a drop of flame, a lick of it inside
        Disc(0.5f, 0.64f, 0.3f); Fill(0.22f, 0.6f, 0.46f, 0f, 0.78f, 0.6f); Disc(0.5f, 0.72f, 0.12f, new Color(0, 0, 0, 0.35f)); break;
      case Kind.Speed: Arc(0.5f, 0.62f, 0.4f, Mathf.Pi, Mathf.Tau); Line(0.5f, 0.62f, 0.78f, 0.34f); Disc(0.5f, 0.62f, 0.1f); break; // a gauge, its needle
      case Kind.Distance: // two stops and the road between them
        Disc(0.2f, 0.78f, 0.14f); Disc(0.8f, 0.22f, 0.14f); Line(0.2f, 0.78f, 0.5f, 0.62f, 0.5f, 0.38f, 0.8f, 0.22f); break;
      case Kind.Climb: Fill(0f, 0.92f, 0.36f, 0.24f, 0.56f, 0.56f, 0.68f, 0.42f, 1f, 0.92f); break; // two peaks
      case Kind.Clock: Arc(0.5f, 0.5f, 0.4f, 0, Mathf.Tau); Line(0.5f, 0.24f, 0.5f, 0.5f, 0.7f, 0.62f); break;
      case Kind.Flag: // a pole and a chequered flag
        Box(0.14f, 0.08f, w, 0.86f * s);
        for (var y = 0; y < 2; y++) for (var x = 0; x < 3; x++) {
          var cell = new Rect2(P(0.14f + w / s + x * 0.24f, 0.1f + y * 0.22f), new Vector2(0.24f * s, 0.22f * s));
          if ((x + y) % 2 == 0) t.Rect(cell, col); else t.Frame(cell, 1, col);
        }
        break;
      case Kind.Slope: // a wedge rising (or falling) to the right
        if (dir >= 0) Fill(0f, 0.9f, 1f, 0.9f, 1f, 0.2f); else Fill(0f, 0.2f, 1f, 0.9f, 0f, 0.9f); break;
      case Kind.UTurn: { // up the right, over the top, down the left to the head
        var pts = new List<float> { 0.72f, 0.94f, 0.72f, 0.42f };
        for (var i = 0; i <= 10; i++) { var a = Mathf.Pi * i / 10; pts.Add(0.5f + 0.22f * MathF.Cos(a)); pts.Add(0.42f - 0.22f * MathF.Sin(a)); }
        pts.Add(0.28f); pts.Add(0.62f); Line([.. pts]);
        Fill(0.28f, 0.96f, 0.08f, 0.6f, 0.48f, 0.6f); break;
      }
      case Kind.Camera:
        t.Frame(new Rect2(P(0.06f, 0.28f), new Vector2(0.88f * s, 0.6f * s)), w, col);
        Fill(0.32f, 0.28f, 0.4f, 0.14f, 0.62f, 0.14f, 0.7f, 0.28f); Arc(0.5f, 0.58f, 0.17f, 0, Mathf.Tau); break;
      case Kind.View: // an eye: the way the camera looks
        Line(0.04f, 0.5f, 0.2f, 0.32f, 0.38f, 0.23f, 0.5f, 0.22f, 0.62f, 0.23f, 0.8f, 0.32f, 0.96f, 0.5f, 0.8f, 0.68f, 0.62f, 0.77f, 0.5f, 0.78f, 0.38f, 0.77f, 0.2f, 0.68f, 0.04f, 0.5f);
        Disc(0.5f, 0.5f, 0.16f); break;
      case Kind.Graph: { // power bars, as the graph along the bottom draws them
        float[] h = [0.35f, 0.6f, 0.45f, 0.85f];
        for (var i = 0; i < h.Length; i++) Box(0.06f + i * 0.24f, 0.94f - h[i], 0.17f * s, h[i] * s);
        break;
      }
      case Kind.Riders: // two riders' heads and shoulders, one behind the other
        Disc(0.66f, 0.3f, 0.15f, col with { A = col.A * 0.6f }); Disc(0.38f, 0.36f, 0.17f);
        Fill(0.5f, 0.98f, 0.52f, 0.72f, 0.66f, 0.6f, 0.82f, 0.62f, 0.96f, 0.98f);
        Fill(0.04f, 0.98f, 0.08f, 0.74f, 0.24f, 0.6f, 0.52f, 0.6f, 0.68f, 0.74f, 0.72f, 0.98f); break;
      case Kind.Skip: Fill(0.1f, 0.14f, 0.7f, 0.5f, 0.1f, 0.86f); Box(0.74f, 0.14f, 0.14f * s, 0.72f * s); break;
      case Kind.Stop: Box(0.16f, 0.16f, 0.68f * s, 0.68f * s); break;
      case Kind.Down: Fill(0.1f, 0.25f, 0.9f, 0.25f, 0.5f, 0.85f); break;
    }
    t.Emit(c);
  }

  /// <summary>Triangles gathered for one RenderingServer triangle array (lines as quads with round joints, arcs as ring strips).</summary>
  sealed class Tris {
    readonly List<Vector2> _p = new(); readonly List<Color> _c = new(); readonly List<int> _i = new();
    void Add(Vector2 p, Color c) { _p.Add(p); _c.Add(c); }
    public void Poly(Vector2[] pts, Color c) {
      var b = _p.Count; foreach (var p in pts) Add(p, c);
      foreach (var i in Geometry2D.TriangulatePolygon(pts)) _i.Add(b + i);
    }
    public void Quad(Vector2 a, Vector2 b, Vector2 d, Vector2 e, Color c) {
      var n = _p.Count; Add(a, c); Add(b, c); Add(d, c); Add(e, c); _i.AddRange([n, n + 1, n + 2, n, n + 2, n + 3]);
    }
    public void Rect(Rect2 r, Color c) => Quad(r.Position, new Vector2(r.End.X, r.Position.Y), r.End, new Vector2(r.Position.X, r.End.Y), c);
    public void Frame(Rect2 r, float w, Color c) {
      Rect(new Rect2(r.Position, new Vector2(r.Size.X, w)), c); Rect(new Rect2(r.Position.X, r.End.Y - w, r.Size.X, w), c);
      Rect(new Rect2(r.Position.X, r.Position.Y + w, w, r.Size.Y - 2 * w), c); Rect(new Rect2(r.End.X - w, r.Position.Y + w, w, r.Size.Y - 2 * w), c);
    }
    public void Circle(Vector2 o, float rad, Color c, int n = 16) {
      var b = _p.Count; Add(o, c);
      for (var k = 0; k <= n; k++) { var a = Mathf.Tau * k / n; Add(o + new Vector2(MathF.Cos(a), MathF.Sin(a)) * rad, c); if (k > 0) _i.AddRange([b, b + k, b + k + 1]); }
    }
    public void Line(Vector2[] pts, float w, Color c) {
      for (var k = 0; k + 1 < pts.Length; k++) {
        var d = (pts[k + 1] - pts[k]).Normalized().Orthogonal() * (w / 2);
        Quad(pts[k] + d, pts[k + 1] + d, pts[k + 1] - d, pts[k] - d, c);
        if (k > 0) Circle(pts[k], w / 2, c, 8); // the joint
      }
    }
    public void Arc(Vector2 o, float rad, float from, float to, float w, Color c, int n = 24) {
      Vector2 At(float a, float rr) => o + new Vector2(MathF.Cos(a), MathF.Sin(a)) * rr;
      for (var k = 0; k < n; k++) {
        float a0 = from + (to - from) * k / n, a1 = from + (to - from) * (k + 1) / n;
        Quad(At(a0, rad + w / 2), At(a1, rad + w / 2), At(a1, rad - w / 2), At(a0, rad - w / 2), c);
      }
    }
    public void Emit(CanvasItem ci) {
      if (_i.Count > 0) RenderingServer.CanvasItemAddTriangleArray(ci.GetCanvasItem(), [.. _i], [.. _p], [.. _c]);
    }
  }
}
