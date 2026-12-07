using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class TreeSizingTests
{
    [Fact] public void TreeSize_ClampsMergedCanopyGiants()
    {
        for (var seed = 0; seed < 5000; seed += 37)
        {
            Assert.InRange(TreeSizing.Size(31, seed, TreeSizing.Plane), 10f, 24f);   // a merged 31 m canopy is no 2x giant
            Assert.InRange(TreeSizing.Size(31, seed, TreeSizing.Lime), 8f, 20f);
            Assert.InRange(TreeSizing.Size(3, seed, TreeSizing.Plane), 10f, 24f);
            Assert.InRange(TreeSizing.Size(6.5, seed, TreeSizing.Ornamental), 4f, 8f);
        }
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
        var plane = Enumerable.Range(0, 300).Select(i => TreeSizing.Model(TreeSizing.Plane, TreeSizing.Seed(i * 11.7, i * 5.3))).ToHashSet();
        Assert.Equal(new HashSet<string> { "tree-london-plane-0", "tree-london-plane-1", "tree-london-plane-2" }, plane);
        // The small ornamentals use the lime meshes, scaled down.
        Assert.StartsWith("tree-lime-", TreeSizing.Model(TreeSizing.Ornamental, 12345));
    }
}
