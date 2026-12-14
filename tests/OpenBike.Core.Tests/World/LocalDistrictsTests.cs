using OpenBike.Core.World;
using Xunit;

namespace OpenBike.Core.Tests.World;

public class LocalDistrictsTests
{
    [Fact]
    public void West_matches_WestLondon_InDistrict()
    {
        var rng = new Random(7);
        for (var i = 0; i < 200; i++)
        {
            var e = 516450 + rng.NextDouble() * (525940 - 517450 + 2000);
            var n = 178650 + rng.NextDouble() * (181150 - 179650 + 2000);
            Assert.Equal(WestLondon.InDistrict(e, n), LocalDistricts.At(e, n)?.Name == "west");
        }
    }

    [Fact]
    public void Boxes_do_not_overlap()
    {
        var all = LocalDistricts.All;
        for (var i = 0; i < all.Count; i++)
            for (var j = i + 1; j < all.Count; j++)
                Assert.True(all[i].E1 <= all[j].E0 || all[j].E1 <= all[i].E0 || all[i].N1 <= all[j].N0 || all[j].N1 <= all[i].N0,
                    $"{all[i].Name} overlaps {all[j].Name}");
    }

    [Fact]
    public void Golden_json_is_current()
    {
        var dir = AppContext.BaseDirectory;
        while (dir != null && !File.Exists(Path.Combine(dir, "OpenBike.sln"))) dir = Path.GetDirectoryName(dir);
        Assert.NotNull(dir);
        var path = Path.Combine(dir, "tools/worldbuild/local_types.json");
        if (Environment.GetEnvironmentVariable("OPENBIKE_WRITE_GOLDEN") == "1") File.WriteAllText(path, LocalDistricts.Json());
        Assert.True(File.ReadAllText(path).ReplaceLineEndings("\n") == LocalDistricts.Json(),
            "local_types.json is stale; regenerate with: dotnet test --filter Golden_json_is_current -e OPENBIKE_WRITE_GOLDEN=1");
    }
}
