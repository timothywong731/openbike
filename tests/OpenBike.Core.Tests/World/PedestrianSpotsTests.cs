using System.Numerics;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class PedestrianSpotsTests {
  [Fact] public void In_WithManySpots_AgreesWithAScan() {
    var rng = new Random(15);
    var spots = Enumerable.Range(0, 300).Select(_ => (new Vector2(rng.NextSingle() * 4000 - 2000, rng.NextSingle() * 4000 - 2000), 20f + rng.NextSingle() * 70)).ToList();
    for (var i = 0; i < 5000; i++) {
      var p = new Vector2(rng.NextSingle() * 4400 - 2200, rng.NextSingle() * 4400 - 2200);
      var scan = spots.Any(s => Vector2.DistanceSquared(p, s.Item1) < s.Item2 * s.Item2);
      Assert.Equal(scan, Pedestrians.In(spots, p));
    }
  }
}
