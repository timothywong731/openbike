using System.Text.Json;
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

    static string Root()
    {
        var dir = AppContext.BaseDirectory;
        while (dir != null && !File.Exists(Path.Combine(dir, "OpenBike.sln"))) dir = Path.GetDirectoryName(dir);
        Assert.NotNull(dir);
        return dir;
    }

    [Fact]
    public void Golden_json_is_current()
    {
        var path = Path.Combine(Root(), "tools/worldbuild/local_types.json");
        if (Environment.GetEnvironmentVariable("OPENBIKE_WRITE_GOLDEN") == "1") File.WriteAllText(path, LocalDistricts.Json());
        Assert.True(File.ReadAllText(path).ReplaceLineEndings("\n") == LocalDistricts.Json(),
            "local_types.json is stale; regenerate with: dotnet test --filter Golden_json_is_current -e OPENBIKE_WRITE_GOLDEN=1");
    }

    /// <summary>With OPENBIKE_WRITE_LOCAL_WALLS=1, writes build/coverage/london_p1_local_walls.json for worldbuild.coverage: each
    /// building of the built london_p1 world (game/world_data) with at least one wall of its district's families, and its walls'
    /// bays, as the game fits them (FrontageDressing.Site per chunk: every graph edge, the chunk's roads, facades.json and the
    /// frontages.json kit). A no-op without the variable.</summary>
    [Fact]
    public void Write_local_walls()
    {
        if (Environment.GetEnvironmentVariable("OPENBIKE_WRITE_LOCAL_WALLS") != "1") return;
        Assert.True(London.Available, $"no london_p1 world at {London.Dir}");
        var root = Root();
        var ix = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")));
        var edges = RoadGraph.Load(ix.World(File.ReadAllText(Path.Combine(London.Dir, "graph.json")),
            File.ReadAllText(Path.Combine(London.Dir, "routes.json")))).Edges.Values.ToArray();
        var facadesPath = Path.Combine(London.Dir, "facades.json");
        var facades = LondonFacadeData.Parse(File.Exists(facadesPath) ? File.ReadAllText(facadesPath) : null);
        var kit = FrontageKit.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/frontages.json"))).Families;
        var bays = new SortedDictionary<string, SortedSet<string>>(StringComparer.Ordinal);
        foreach (var c in ix.Chunks)
        {
            var chunk = WorldData.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", c.Id, "world.json")));
            var site = new LondonFrontages(edges, chunk.Roads, facades, kit);
            foreach (var b in chunk.Buildings)
            {
                if (b.Footprint.Length < 3 || LocalDistricts.At(b.Footprint[0][0], b.Footprint[0][1]) is not { } district) continue;
                var walls = site.Walls(b).Select(w => w.Bay).ToArray();
                if (!walls.Any(district.Families.Contains)) continue;
                if (!bays.TryGetValue(b.Id, out var set)) bays[b.Id] = set = new(StringComparer.Ordinal);
                set.UnionWith(walls.Select(w => w.ToString()));
            }
        }
        var path = Path.Combine(root, "build", "coverage", "london_p1_local_walls.json");
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllText(path, JsonSerializer.Serialize(bays, new JsonSerializerOptions { WriteIndented = true }) + "\n");
        Assert.NotEmpty(bays);
    }
}
