using System.Text.Json;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class AssetManifestTests
{
    const string Kit = """
        { "dir": "res://assets/models/urban/", "assets": [
          { "name": "laurel-shrub", "group": "shrub", "kit_row": 8 },
          { "name": "yew-shrub", "group": "shrub", "kit_row": 8 },
          { "name": "rail-end", "kit_only": true, "kit_row": 2 },
          { "name": "street-planter" } ] }
        """;
    const string Lamps = """{ "dir": "res://assets/models/street/", "assets": [ { "name": "mall-crown-lamp", "group": "shrub", "lod1": true, "kit_row": 2 } ] }""";

    [Fact] public void Parse_GivesEveryEntryItsFamilyAndDir()
    {
        var m = AssetManifest.Parse([("urban-kit.json", Kit)]);
        Assert.Equal(["laurel-shrub", "yew-shrub", "rail-end", "street-planter"], m.Assets.Select(a => a.Name));
        Assert.All(m.Assets, a => Assert.Equal(("urban-kit", "res://assets/models/urban/"), (a.Family, a.Dir)));
        var planter = m.Find("street-planter")!;
        Assert.Equal((null, false, null, false), (planter.Group, planter.KitOnly, planter.KitRow, planter.Lod1)); // the defaults
        Assert.Equal("res://assets/models/urban/street-planter.glb", planter.Path);
        Assert.Null(m.Find("nothing"));
    }

    [Fact] public void Files_JoinInNameOrder_WhateverOrderTheyAreListed()
    {
        // A later stream adds a file: its entries come after the earlier files' (by file name), so a group's order is stable.
        var m = AssetManifest.Parse([("z-street.json", Lamps), ("urban-kit.json", Kit)]);
        Assert.Equal(["laurel-shrub", "yew-shrub", "mall-crown-lamp"], m.Group("shrub"));
        Assert.Equal("res://assets/models/street/mall-crown-lamp.glb", m.Find("mall-crown-lamp")!.Path);
        Assert.Equal(["rail-end", "mall-crown-lamp"], m.KitRow(2));
        Assert.Empty(m.Group("none"));
    }

    [Fact] public void LoadNames_SkipKitOnlyUnlessAll_AndAddTheFarLod()
    {
        var m = AssetManifest.Parse([("urban-kit.json", Kit), ("z-street.json", Lamps)]);
        Assert.Equal(["laurel-shrub", "yew-shrub", "street-planter", "mall-crown-lamp", "mall-crown-lamp-lod1"], m.LoadNames(all: false).Select(x => x.Name));
        Assert.Contains("rail-end", m.LoadNames(all: true).Select(x => x.Name));
        Assert.Equal("res://assets/models/street/", m.LoadNames(false).Single(x => x.Name == "mall-crown-lamp-lod1").Dir);
    }

    [Theory]
    [InlineData("""{ "dir": "res://a/", "assets": [ { "name": "x" }, { "name": "x" } ] }""", "x")]           // a name twice
    [InlineData("""{ "assets": [ { "name": "x" } ] }""", "dir")]                                            // no dir
    [InlineData("""{ "dir": "res://a", "assets": [ { "name": "x" } ] }""", "dir")]                          // dir without its slash
    [InlineData("""{ "dir": "res://a/", "assets": [ { "name": "Bad Name" } ] }""", "Bad Name")]             // not kebab-case
    [InlineData("""{ "dir": "res://a/", "assets": [ { "group": "shrub" } ] }""", "name")]                   // no name
    [InlineData("""{ "dir": "res://a/", "assets": [ { "name": "x", "kit_row": -1 } ] }""", "kit_row")]      // negative row
    public void Parse_RejectsBrokenFiles_NamingTheFile(string json, string why)
    {
        var e = Assert.ThrowsAny<Exception>(() => AssetManifest.Parse([("bad.json", json)]));
        Assert.Contains("bad.json", e.Message);
        Assert.Contains(why, e.Message);
    }

    [Fact] public void Parse_RejectsANameListedByTwoFiles()
    {
        var e = Assert.ThrowsAny<Exception>(() => AssetManifest.Parse([("a.json", Kit), ("b.json", Kit)]));
        Assert.Contains("laurel-shrub", e.Message);
        Assert.Contains("a.json", e.Message);
        Assert.Contains("b.json", e.Message);
    }

    // The shipped manifests, against the C# lists they replaced (UrbanDressing.Names, Shrubs, Groundcover, the kit-only set and
    // KitView's rows at 0.11.0): the migration changes no name, order or flag.
    static readonly string[] Shrubs = ["laurel-shrub", "hawthorn-shrub", "rose-shrub", "lavender-shrub", "yew-shrub", "hydrangea-shrub"];
    static readonly string[] Groundcover = ["fern-clump", "bluebell-clump", "daisy-clump", "poppy-clump", "ornamental-grass"];
    static readonly string[] Names = [
        .. Shrubs, .. Groundcover, "park-lantern", "ceremonial-lantern", "modern-lamp", "flagpole",
        "iron-rail", "rail-end", "rail-corner", "iron-gate", "black-bollard", "keep-left-bollard", "park-bench", "park-bin", "street-bin",
        "road-signal", "pedestrian-signal", "signal-button", "signal-cabinet", "k6-kiosk", "hydrant-cover", "hydrant-marker",
        "kerb-straight", "kerb-return", "kerb-dropped", "paving-slab", "drain-grate", "tactile-patch", "utility-cover",
        "cycle-stands", "street-planter", "cafe-table", "flag-span", "park-meadow", "park-wildflowers", "mall-garden-wall",
        "swan-neck-lamp", "crown-lantern", "compact-road-signal", "cycle-road-signal", "stone-bollard", "banded-bollard",
        "round-manhole", "split-manhole", "hoop-fence", "finial-fence", "crowd-barrier", "works-barrier"];
    static readonly string[] KitOnly = ["rail-end", "rail-corner", "iron-gate", "keep-left-bollard", "signal-button", "pedestrian-signal",
        "signal-cabinet", "kerb-straight", "kerb-return", "kerb-dropped", "paving-slab", "utility-cover"];   // the kerbs: RoadMarks sweeps them; the K6 rides since D P2 (OSM's kiosks, ParkKitDressing)
    static readonly Dictionary<int, string[]> KitRows = new() {
        [0] = ["k6-kiosk", "road-signal", "pedestrian-signal", "signal-button", "signal-cabinet", "street-bin", "hydrant-marker", "hydrant-cover"],
        [1] = ["park-lantern", "ceremonial-lantern", "modern-lamp", "flagpole"],
        [2] = ["iron-rail", "rail-end", "rail-corner", "iron-gate", "black-bollard", "keep-left-bollard", "park-bench", "park-bin"],
        [3] = ["kerb-straight", "kerb-return", "kerb-dropped", "paving-slab", "drain-grate", "tactile-patch", "utility-cover"],
        [5] = ["swan-neck-lamp", "crown-lantern", "compact-road-signal", "cycle-road-signal"],
        [6] = ["stone-bollard", "banded-bollard", "round-manhole", "split-manhole", "hoop-fence", "finial-fence", "crowd-barrier", "works-barrier"],
        [8] = [.. Shrubs, .. Groundcover],
    };

    static AssetManifest Shipped() => AssetManifest.Parse(Directory.GetFiles(Path.Combine(Root(), "game/assets/manifest"), "*.json")
        .Select(f => (Path.GetFileName(f), File.ReadAllText(f))));

    [Fact] public void ShippedUrbanKit_IsTheOldLists()
    {
        var m = Shipped();
        var kit = m.Assets.Where(a => a.Family == "urban-kit").ToArray();
        Assert.Equal(Names, kit.Select(a => a.Name));
        Assert.All(kit, a => Assert.Equal("res://assets/models/urban/", a.Dir));
        Assert.Equal(Shrubs, m.Group("shrub"));
        Assert.Equal(Groundcover, m.Group("groundcover"));
        Assert.Equal(KitOnly.Order(), kit.Where(a => a.KitOnly).Select(a => a.Name).Order());
        Assert.All(kit, a => Assert.False(a.Lod1));
        foreach (var (row, names) in KitRows) Assert.Equal(names.Order(), m.KitRow(row).Where(n => kit.Any(a => a.Name == n)).Order());
        Assert.DoesNotContain(kit, a => a.KitRow is 4 or 7 or 9); // the tree rows (trees.json)
    }

    [Fact] public void ShippedParkKit_RidesWithFarLodsOnRowsEighteenToTwenty()
    {
        var kit = Shipped().Assets.Where(a => a.Family == "park-kit").ToArray();
        Assert.Equal(11, kit.Length);
        Assert.All(kit, a => Assert.True(a.Lod1 && !a.KitOnly && a.KitRow is 18 or 19 or 20 && a.Dir == "res://assets/models/urban/", a.Name));
        Assert.All(ParkKit.Kinds.Select(ParkKit.Model).Where(m => m != "k6-kiosk"), m => Assert.Contains(kit, a => a.Name == m));
    }

    [Fact] public void ShippedManifests_ParseAndEveryFileHasAnEntry()
    {
        var m = Shipped();
        Assert.All(m.Assets.GroupBy(a => a.Family), g => Assert.NotEmpty(g));
        Assert.All(m.Assets, a => Assert.StartsWith("res://assets/models/", a.Dir));
    }

    [Fact] public void Far_SharesAnotherEntrysLod1_AndLoadNamesLoadsItOnce()
    {
        const string trees = """
            { "dir": "res://u/", "assets": [ { "name": "tree-a-0", "group": "a", "lod1": true },
              { "name": "tree-a-1", "group": "a", "far": "tree-a-0-lod1" }, { "name": "tree-b-0" } ] }
            """;
        var m = AssetManifest.Parse([("trees.json", trees), ("urban-kit.json", Kit)]);
        Assert.Equal("tree-a-0-lod1", m.Find("tree-a-1")!.FarName);
        Assert.Equal("tree-a-0-lod1", m.Find("tree-a-0")!.FarName);
        Assert.Null(m.Find("tree-b-0")!.FarName);
        Assert.Equal(["tree-a-0", "tree-a-0-lod1", "tree-a-1", "tree-b-0"], m.LoadNames(false, f => f == "trees").Select(x => x.Name));
        Assert.DoesNotContain(m.LoadNames(false, f => f != "trees"), x => x.Name.StartsWith("tree-"));
        // a far LOD must be some entry's own: not a missing one, nor one without lod1
        foreach (var far in new[] { "tree-x-0-lod1", "tree-b-0-lod1" })
        {
            var e = Assert.ThrowsAny<JsonException>(() => AssetManifest.Parse([("trees.json", trees.Replace("tree-a-0-lod1", far))]));
            Assert.Contains("tree-a-1", e.Message);
        }
    }

    // The trees and the understorey moved out of C# lists (TreeSizing.Models, Planting.Names at 0.12.0) into their manifests: the same
    // names in the same order, so what is loaded and placed does not change.
    static readonly string[] Species = [TreeSizing.Plane, TreeSizing.Lime, TreeSizing.Chestnut, TreeSizing.Oak, TreeSizing.Poplar, TreeSizing.Cherry, TreeSizing.Beech, TreeSizing.Birch];

    [Fact] public void ShippedTrees_AreEveryModelTreeSizingPicks_WithAFarLodPerLook()
    {
        var m = Shipped();
        var trees = m.Assets.Where(a => a.Family == "trees").ToArray();
        Assert.Equal(Species.SelectMany(s => Enumerable.Range(0, 3).Select(i => $"tree-{s}-{i}")), trees.Select(a => a.Name));
        foreach (var species in Species)
        {
            var picked = Enumerable.Range(0, 3000).Select(i => TreeSizing.Model(species, TreeSizing.Seed(i * 11.7, i * 5.3))).ToHashSet();
            Assert.Equal(picked.Order(), m.Group(species).Order());
        }
        Assert.Equal(["tree-cherry-2"], m.Group("cherry-blossom"));   // the summer scene never places it: the kit view's spring look
        // one far LOD per look (a species' variants share variant 0's; the blossoming cherry keeps its own), so far trees batch by species
        Assert.Equal(Species.Select(s => $"tree-{s}-0-lod1").Append("tree-cherry-2-lod1").Order(), trees.Select(a => a.FarName!).Distinct().Order());
        Assert.All(trees, a => Assert.StartsWith(a.Name[..a.Name.LastIndexOf('-')], a.FarName));
        Assert.Equal(["tree-cherry-2"], trees.Where(a => a.KitOnly).Select(a => a.Name)); // a ride never loads the spring look (WorldKit.Trees)
        Assert.Equal([4, 7, 10, 11, 12, 13, 14], trees.Select(a => a.KitRow!.Value).Distinct());
    }

    [Fact] public void ShippedUnderstorey_IsPlantingsOldList_InItsGroups()
    {
        var m = Shipped();
        Assert.Equal(["hedge-0", "hedge-1", "flowerbed-red", "flowerbed-pink", "flowerbed-yellow", "flowerbed-purple", "grass-tuft-0", "grass-tuft-1", "grass-tuft-2"],
            m.Assets.Where(a => a.Family == "understorey").Select(a => a.Name));
        Assert.Equal(["hedge-0", "hedge-1"], m.Group("hedge"));
        Assert.Equal(["flowerbed-red", "flowerbed-pink", "flowerbed-yellow", "flowerbed-purple"], m.Group("flowerbed"));
        Assert.Equal(["grass-tuft-0", "grass-tuft-1", "grass-tuft-2"], m.Group("grass-tuft"));
        Assert.Equal(m.Assets.Where(a => a.Family == "understorey").Select(a => a.Name), m.KitRow(15));
    }

    [Fact] public void ShippedManifests_EveryEntryAndItsFarLodIsOnDisk()
    {
        // AssetLibrary.LoadKit leaves out an entry whose GLB is missing, silently: catch it here instead.
        string OnDisk(string res) => Path.Combine(Root(), "game", res["res://".Length..]);
        var missing = Shipped().Assets.SelectMany(a => a.Lod1 ? new[] { a.Path, a.Dir + a.Name + "-lod1.glb" } : [a.Path])
            .Where(p => !File.Exists(OnDisk(p))).ToArray();
        Assert.Empty(missing);
    }

    [Fact] public void RequiredGroup_NamesTheGroupWhenItIsShort()
    {
        var m = AssetManifest.Parse([("urban-kit.json", Kit)]);
        Assert.Equal(["laurel-shrub", "yew-shrub"], m.RequiredGroup("shrub"));
        var e = Assert.Throws<InvalidOperationException>(() => m.RequiredGroup("groundcover"));
        Assert.Contains("groundcover", e.Message);
        Assert.Contains("game/assets/manifest", e.Message);
        Assert.Throws<InvalidOperationException>(() => m.RequiredGroup("shrub", 3));
    }

    static string Root()
    {
        var dir = AppContext.BaseDirectory;
        while (dir != null && !File.Exists(Path.Combine(dir, "OpenBike.sln"))) dir = Path.GetDirectoryName(dir);
        Assert.NotNull(dir);
        return dir;
    }

    [Fact] public void Parse_IgnoresUnknownKeys()
    {
        // Later streams may add fields (credits, budgets) before the game reads them.
        var m = AssetManifest.Parse([("x.json", """{ "dir": "res://a/", "note": "n", "assets": [ { "name": "x", "credit": "CC0" } ] }""")]);
        Assert.Equal("x", m.Assets.Single().Name);
        Assert.Throws<JsonException>(() => AssetManifest.Parse([("x.json", "[]")]));
    }
}
