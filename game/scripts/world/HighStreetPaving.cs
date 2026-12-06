using Godot;
using OpenBike.Core.World;
using V3 = System.Numerics.Vector3;

namespace OpenBike.World;

internal sealed class HighStreetPaving(Heightmap ground, Origin origin, LineIndex roads, LineIndex crossings) {
  readonly List<MeshData> _slabs = [];

  public void Add((double E, double N) a, (double E, double N) b,
      (double E, double N) outerA, (double E, double N) outerB,
      double aH, double bH, float width, float from, float to) {
    var mid = ((a.E + b.E) / 2, (a.N + b.N) / 2);
    var far = ((outerA.E + outerB.E) / 2, (outerA.N + outerB.N) / 2);
    if (roads.Near(a.E, a.N, .12) || roads.Near(b.E, b.N, .12) ||
        roads.Near(outerA.E, outerA.N, .20) || roads.Near(outerB.E, outerB.N, .20) ||
        roads.Near(mid.Item1, mid.Item2, .14) || roads.Near(far.Item1, far.Item2, .20) ||
        crossings.Near(mid.Item1, mid.Item2, .68)) return;
    V3 Point((double E, double N) x, double height) => WorldFrame.ToLocal(x.E, x.N, height, origin.E, origin.N);
    var baseA = ground.HeightAt(a.E, a.N);
    var baseB = ground.HeightAt(b.E, b.N);
    // Meet the toe of the existing kerb, retain the terrain's crossfall and avoid elevated decks.
    if (Math.Abs(baseA - aH) > .36 || Math.Abs(baseB - bH) > .36) return;
    V3 Sample((double E, double N) inside, (double E, double N) outside, double fraction) {
      var site = (E: double.Lerp(inside.E, outside.E, fraction), N: double.Lerp(inside.N, outside.N, fraction));
      return Point(site, ground.HeightAt(site.E, site.N) + .067);
    }
    const int strips = 4;
    var start = Sample(a, outerA, 0);
    var end = Sample(b, outerB, 0);
    for (var i = 1; i <= strips; i++) {
      var nextStart = Sample(a, outerA, (double)i / strips);
      var nextEnd = Sample(b, outerB, (double)i / strips);
      _slabs.Add(MeshBuilders.PavementQuad(start, nextStart, end, nextEnd, width * (i-1) / strips, width * i / strips, from, to));
      (start, end) = (nextStart, nextEnd);
    }
  }

  public void Emit(Steps steps, Material material) {
    if (_slabs.Count == 0) return;
    var arrays = MeshConvert.Arrays(MeshBuilders.Merge(_slabs), out var centre);
    steps.Add(parent => WorldLoader.Instance(parent, "HighStreetPaving", arrays, centre, material, 520));
  }
}
