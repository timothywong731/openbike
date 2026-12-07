using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class TreeSpeciesTests
{
    // Tree positions scattered over a few square kilometres (a fixed Random: the same every run).
    static IEnumerable<(double E, double N)> At(int n = 2000)
    {
        var rng = new Random(7);
        return Enumerable.Range(0, n).Select(_ => (527000 + rng.NextDouble() * 3000, 180000 + rng.NextDouble() * 3000)).ToArray();
    }

    [Theory]
    [InlineData("platanus", TreeSizing.Plane)] [InlineData("Platanus", TreeSizing.Plane)] [InlineData("tilia", TreeSizing.Lime)]
    [InlineData("aesculus", TreeSizing.Chestnut)] [InlineData("castanea", TreeSizing.Chestnut)] [InlineData("quercus", TreeSizing.Oak)]
    [InlineData("populus", TreeSizing.Poplar)] [InlineData("prunus", TreeSizing.Cherry)] [InlineData("pyrus", TreeSizing.Cherry)]
    [InlineData("malus", TreeSizing.Cherry)] [InlineData("sorbus", TreeSizing.Cherry)] [InlineData("crataegus", TreeSizing.Cherry)]
    [InlineData("magnolia", TreeSizing.Cherry)] [InlineData("needleleaved", TreeSizing.Poplar)]
    public void FromOsm_MapsGenusToTheNearestSpecies(string genus, string species) => Assert.Equal(species, TreeSpecies.FromOsm(genus));

    // a beech: most are green, and the kit has only the copper beech, which stands as a scattered specimen (Pick)
    [Theory] [InlineData("acer")] [InlineData("fraxinus")] [InlineData("fagus")] [InlineData("")] [InlineData(null)]
    public void FromOsm_UnknownGenusGivesNone(string? genus) => Assert.Null(TreeSpecies.FromOsm(genus));

    [Fact] public void Pick_OsmTagBeatsEveryPlace()
    {
        foreach (var site in Enum.GetValues<TreeSite>())
            foreach (var (e, n) in At(200))
            {
                Assert.Equal(TreeSizing.Oak, TreeSpecies.Pick("quercus", site, 15, e, n));
                Assert.Equal(TreeSizing.Plane, TreeSpecies.Pick("platanus", site, 4, e, n));   // a young plane is still a plane
            }
    }

    [Fact] public void Pick_AvenuesArePlanesEvenSmall()
    {
        foreach (var (e, n) in At(500))
        {
            Assert.Equal(TreeSizing.Plane, TreeSpecies.Pick(null, TreeSite.Avenue, 16, e, n));
            Assert.Equal(TreeSizing.Plane, TreeSpecies.Pick("acer", TreeSite.Avenue, 5, e, n));
        }
    }

    [Fact] public void Pick_SmallCanopiesAreCherries()
    {
        foreach (var site in new[] { TreeSite.Street, TreeSite.Park, TreeSite.Garden, TreeSite.Waterside })
            foreach (var (e, n) in At(300))
                Assert.Equal(TreeSizing.Cherry, TreeSpecies.Pick(null, site, TreeSpecies.SmallM - 0.1, e, n));
    }

    [Theory]
    [InlineData(TreeSite.Street, new[] { TreeSizing.Plane })]
    [InlineData(TreeSite.Park, new[] { TreeSizing.Lime, TreeSizing.Oak, TreeSizing.Chestnut, TreeSizing.Beech, TreeSizing.Plane })]
    [InlineData(TreeSite.Waterside, new[] { TreeSizing.Poplar, TreeSizing.Lime, TreeSizing.Chestnut })]
    [InlineData(TreeSite.Garden, new[] { TreeSizing.Cherry, TreeSizing.Plane, TreeSizing.Lime, TreeSizing.Beech })]
    public void Pick_EachPlaceGivesAllOfItsSpeciesAndOnlyThose(TreeSite site, string[] species)
    {
        var seen = At(20000).Select(p => TreeSpecies.Pick(null, site, 15, p.E, p.N)).ToList();
        Assert.Equal(species.ToHashSet(), seen.ToHashSet());
    }

    [Fact] public void Pick_SharesFollowTheWeights()
    {
        var park = At(20000).Select(p => TreeSpecies.Pick(null, TreeSite.Park, 15, p.E, p.N)).ToList();
        Assert.InRange(park.Count(s => s == TreeSizing.Lime) / 20000.0, 0.25, 0.35);      // limes, oaks and chestnuts lead in the parks
        Assert.InRange(park.Count(s => s == TreeSizing.Beech) / 20000.0, 0.006, 0.018);   // copper beech: about 1 beech in 10 (~1 %)
        var garden = At(20000).Select(p => TreeSpecies.Pick(null, TreeSite.Garden, 15, p.E, p.N)).ToList();
        Assert.InRange(garden.Count(s => s == TreeSizing.Beech) / 20000.0, 0.006, 0.018);
        var water = At(4000).Select(p => TreeSpecies.Pick(null, TreeSite.Waterside, 15, p.E, p.N)).ToList();
        Assert.InRange(water.Count(s => s == TreeSizing.Poplar) / 4000.0, 0.5, 0.6);      // poplars line the water
    }

    [Fact] public void Pick_CopperBeechesAreScatteredSpecimens_NeverRowsOrClumps()
    {
        // A park planted every 5 m over a square kilometre: copper beeches stand far apart (a tight pair at most, where two trees share a
        // specimen spot), so no row or clump of them forms, wherever the trees are.
        List<(double E, double N)> copper = [];
        for (var e = 526000.0; e < 527000; e += 5)
            for (var n = 179000.0; n < 180000; n += 5)
                if (TreeSpecies.Pick(null, TreeSite.Park, 15, e, n) == TreeSizing.Beech) copper.Add((e, n));
        Assert.InRange(copper.Count / 40000.0, 0.006, 0.018);
        foreach (var a in copper)
        {
            var near = copper.Where(b => b != a && double.Hypot(a.E - b.E, a.N - b.N) < 18).ToList();
            Assert.True(near.Count <= 1, $"{near.Count + 1} copper beeches within 18 m at {a}");
            Assert.All(near, b => Assert.True(double.Hypot(a.E - b.E, a.N - b.N) <= 2 * TreeSpecies.SpecimenM));
        }
    }

    [Fact] public void Pick_CopperBeechOnlyOnASpecimenSpot()
    {
        foreach (var (e, n) in At(4000))
            foreach (var site in new[] { TreeSite.Park, TreeSite.Garden })
                Assert.Equal(TreeSpecies.Specimen(e, n), TreeSpecies.Pick(null, site, 15, e, n) == TreeSizing.Beech);
    }

    [Fact] public void Pick_DeterministicPerPosition()
    {
        // Two chunks that both see a tree hash its position alike: the same species, whatever order they ask in.
        var first = TreeSpecies.Pick(null, TreeSite.Park, 14, 526761.42, 179994.07);
        foreach (var _ in At(50)) Assert.Equal(first, TreeSpecies.Pick(null, TreeSite.Park, 14, 526761.42, 179994.07));
    }
}
