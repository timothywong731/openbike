using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class TreeSizingTests
{
    [Fact] public void TreeSize_ClampsMergedCanopyGiants()
    {
        (string Species, float Lo, float Hi)[] ranges = [(TreeSizing.Plane, 10, 24), (TreeSizing.Lime, 8, 20), (TreeSizing.Chestnut, 9, 20),
            (TreeSizing.Oak, 9, 20), (TreeSizing.Poplar, 14, 26), (TreeSizing.Cherry, 4, 9), (TreeSizing.Beech, 10, 22)];
        for (var seed = 0; seed < 5000; seed += 37)
            foreach (var (species, lo, hi) in ranges)
            {
                Assert.InRange(TreeSizing.Size(31, seed, species), lo, hi);   // a merged 31 m canopy is no 2x giant
                Assert.InRange(TreeSizing.Size(3, seed, species), lo, hi);
            }
        Assert.Throws<ArgumentException>(() => TreeSizing.Size(10, 1, "willow"));
    }

    [Fact] public void TreeSize_DeterministicPerPosition()
    {
        // Two chunks that both see a tree on their shared edge hash the same position: same seed, model and size.
        var seed = TreeSizing.Seed(528600.25, 179810.5);
        Assert.Equal(seed, TreeSizing.Seed(528600.25, 179810.5));
        Assert.Equal(TreeSizing.Size(14, seed, TreeSizing.Plane), TreeSizing.Size(14, TreeSizing.Seed(528600.25, 179810.5), TreeSizing.Plane));
        Assert.Equal(TreeSizing.Model(TreeSizing.Plane, seed), TreeSizing.Model(TreeSizing.Plane, seed));
        // The seeded variation stays within ±10 % of the canopy height and is not one fixed factor.
        var sizes = Enumerable.Range(0, 200).Select(i => TreeSizing.Size(14, TreeSizing.Seed(528000 + i * 7.3, 180000 + i * 3.1), TreeSizing.Plane)).ToArray();
        Assert.All(sizes, s => Assert.InRange(s, 14 * 0.9f - 1e-4f, 14 * 1.1f + 1e-4f));
        Assert.True(sizes.Max() - sizes.Min() > 2f);
    }

    [Fact] public void Model_PicksEachVariantOfTheSpeciesMesh()
    {
        foreach (var species in TreeSizing.Species)
        {
            var models = Enumerable.Range(0, 300).Select(i => TreeSizing.Model(species, TreeSizing.Seed(i * 11.7, i * 5.3))).ToHashSet();
            Assert.Equal(Enumerable.Range(0, 3).Select(i => $"tree-{species}-{i}").ToHashSet(), models);
        }
        var blossom = Enumerable.Range(0, 3000).Count(i => TreeSizing.Model(TreeSizing.Cherry, TreeSizing.Seed(i * 11.7, i * 5.3)) == "tree-cherry-2");
        Assert.InRange(blossom / 3000.0, 0.12, 0.21);   // pink blossom is an accent: about one cherry in six
        Assert.Equal(21, TreeSizing.Models.Length);
        Assert.Equal(TreeSizing.Models.Length, TreeSizing.Models.Distinct().Count());
    }
}
