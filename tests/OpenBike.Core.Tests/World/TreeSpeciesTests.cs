using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class TreeSpeciesTests
{
    static IEnumerable<int> Seeds(int n = 2000) => Enumerable.Range(0, n).Select(i => TreeSizing.Seed(527000 + i * 7.31, 180000 + i * 3.17));

    [Theory]
    [InlineData("platanus", TreeSizing.Plane)] [InlineData("Platanus", TreeSizing.Plane)] [InlineData("tilia", TreeSizing.Lime)]
    [InlineData("aesculus", TreeSizing.Chestnut)] [InlineData("castanea", TreeSizing.Chestnut)] [InlineData("quercus", TreeSizing.Oak)]
    [InlineData("populus", TreeSizing.Poplar)] [InlineData("prunus", TreeSizing.Cherry)] [InlineData("pyrus", TreeSizing.Cherry)]
    [InlineData("malus", TreeSizing.Cherry)] [InlineData("sorbus", TreeSizing.Cherry)] [InlineData("crataegus", TreeSizing.Cherry)]
    [InlineData("magnolia", TreeSizing.Cherry)] [InlineData("fagus", TreeSizing.Beech)] [InlineData("needleleaved", TreeSizing.Poplar)]
    public void FromOsm_MapsGenusToTheNearestSpecies(string genus, string species) => Assert.Equal(species, TreeSpecies.FromOsm(genus));

    [Theory] [InlineData("acer")] [InlineData("fraxinus")] [InlineData("")] [InlineData(null)]
    public void FromOsm_UnknownGenusGivesNone(string? genus) => Assert.Null(TreeSpecies.FromOsm(genus));

    [Fact] public void Pick_OsmTagBeatsEveryPlace()
    {
        foreach (var site in Enum.GetValues<TreeSite>())
            foreach (var seed in Seeds(200))
            {
                Assert.Equal(TreeSizing.Oak, TreeSpecies.Pick("quercus", site, 15, seed));
                Assert.Equal(TreeSizing.Plane, TreeSpecies.Pick("platanus", site, 4, seed));   // a young plane is still a plane
            }
    }

    [Fact] public void Pick_AvenuesArePlanesEvenSmall()
    {
        foreach (var seed in Seeds(500))
        {
            Assert.Equal(TreeSizing.Plane, TreeSpecies.Pick(null, TreeSite.Avenue, 16, seed));
            Assert.Equal(TreeSizing.Plane, TreeSpecies.Pick("acer", TreeSite.Avenue, 5, seed));
        }
    }

    [Fact] public void Pick_SmallCanopiesAreCherries()
    {
        foreach (var site in new[] { TreeSite.Street, TreeSite.Park, TreeSite.Garden, TreeSite.Waterside })
            foreach (var seed in Seeds(300))
                Assert.Equal(TreeSizing.Cherry, TreeSpecies.Pick(null, site, TreeSpecies.SmallM - 0.1, seed));
    }

    [Theory]
    [InlineData(TreeSite.Street, new[] { TreeSizing.Plane })]
    [InlineData(TreeSite.Park, new[] { TreeSizing.Lime, TreeSizing.Oak, TreeSizing.Chestnut, TreeSizing.Beech, TreeSizing.Plane })]
    [InlineData(TreeSite.Waterside, new[] { TreeSizing.Poplar, TreeSizing.Lime, TreeSizing.Chestnut })]
    [InlineData(TreeSite.Garden, new[] { TreeSizing.Cherry, TreeSizing.Plane, TreeSizing.Lime, TreeSizing.Beech })]
    public void Pick_EachPlaceGivesAllOfItsSpeciesAndOnlyThose(TreeSite site, string[] species)
    {
        var seen = Seeds().Select(s => TreeSpecies.Pick(null, site, 15, s)).ToList();
        Assert.Equal(species.ToHashSet(), seen.ToHashSet());
    }

    [Fact] public void Pick_SharesFollowTheWeights()
    {
        var park = Seeds(4000).Select(s => TreeSpecies.Pick(null, TreeSite.Park, 15, s)).ToList();
        Assert.InRange(park.Count(s => s == TreeSizing.Lime) / 4000.0, 0.25, 0.35);       // limes, oaks and chestnuts lead in the parks
        Assert.InRange(park.Count(s => s == TreeSizing.Beech) / 4000.0, 0.05, 0.11);      // the copper beech is a specimen tree
        var water = Seeds(4000).Select(s => TreeSpecies.Pick(null, TreeSite.Waterside, 15, s)).ToList();
        Assert.InRange(water.Count(s => s == TreeSizing.Poplar) / 4000.0, 0.5, 0.6);      // poplars line the water
    }

    [Fact] public void Pick_DeterministicPerPosition()
    {
        // Two chunks that both see a tree hash its position alike: the same species, whatever order they ask in.
        var seed = TreeSizing.Seed(526761.42, 179994.07);
        var first = TreeSpecies.Pick(null, TreeSite.Park, 14, seed);
        foreach (var _ in Seeds(50)) Assert.Equal(first, TreeSpecies.Pick(null, TreeSite.Park, 14, TreeSizing.Seed(526761.42, 179994.07)));
    }
}
