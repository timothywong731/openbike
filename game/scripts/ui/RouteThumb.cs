using Godot;
using OpenBike.Core.World;

namespace OpenBike;

/// <summary>The start screen's route picture: the route's shape seen from above (north up, start dot) over its elevation profile.</summary>
public partial class RouteThumb : Control {
  Vector2[] _shape = []; (double D, double H)[] _profile = []; // the route in metres, sampled once per Set

  public RouteThumb() { MouseFilter = MouseFilterEnum.Ignore; }

  public void Set(RouteTrack t) {
    const int n = 240;
    _shape = [.. Enumerable.Range(0, n + 1).Select(i => t.Sample(t.LengthM * i / n)).Select(p => new Vector2((float)p.E, (float)-p.N))];
    _profile = [.. RouteMapModel.Profile(t, 120)];
    QueueRedraw();
  }

  public override void _Notification(int what) { if (what == NotificationResized) QueueRedraw(); }

  public override void _Draw() {
    DrawStyleBox(Ui.Flat(Ui.TitleBar, 10), new Rect2(Vector2.Zero, Size));
    if (_shape.Length < 2 || Size.X < 20 || Size.Y < 60) return;
    var profH = Math.Min(70, Size.Y * 0.22f);
    var box = new Rect2(16, 16, Size.X - 32, Size.Y - profH - 40);
    var lo = _shape.Aggregate((a, b) => new Vector2(Math.Min(a.X, b.X), Math.Min(a.Y, b.Y)));
    var hi = _shape.Aggregate((a, b) => new Vector2(Math.Max(a.X, b.X), Math.Max(a.Y, b.Y)));
    var span = hi - lo; var k = Math.Min(box.Size.X / Math.Max(span.X, 1), box.Size.Y / Math.Max(span.Y, 1));
    var off = box.Position + (box.Size - span * k) / 2;
    var pts = _shape.Select(p => off + (p - lo) * k).ToArray();
    DrawPolyline(pts, new Color(1, 1, 1, 0.25f), 9, true);
    DrawPolyline(pts, Ui.Orange, 4, true);
    DrawCircle(pts[0], 8, Colors.White); DrawCircle(pts[0], 5, Ui.Orange);
    if (_profile.Length < 2) return;
    double hLo = _profile.Min(p => p.H), hHi = _profile.Max(p => p.H), hSpan = Math.Max(hHi - hLo, 10), len = _profile[^1].D;
    var top = Size.Y - profH - 12; var w = Size.X - 32;
    var line = _profile.Select(p => new Vector2(16 + (float)(p.D / len) * w, top + profH - (float)((p.H - hLo) / hSpan) * (profH - 8))).ToArray();
    DrawColoredPolygon([.. line, new Vector2(16 + w, top + profH), new Vector2(16, top + profH)], new Color(1, 0.541f, 0.165f, 0.3f));
    DrawPolyline(line, Ui.Orange, 2, true);
  }
}
