using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class PropVariationTests
{
    static readonly StreetPalette Palette = StreetPalette.Parse(File.ReadAllText(
        Path.Combine(RepoHygieneTests.Root(), "game/assets/manifest/street-palettes.json")));

    [Fact]
    public void SameSpotAndKindGiveTheSameVariantWhateverTheOrder()
    {
        var spots = Enumerable.Range(0, 200).Select(i => (E: 520000 + i * 7.31, N: 180000 + i * 3.17)).ToArray();
        var ctx = new PropContext(Palette, "wcc", "residential", Conservation: true);
        var forward = spots.Select(s => PropVariation.For("lamp", s.E, s.N, ctx)).ToArray();
        var backward = spots.Reverse().AsParallel().AsOrdered().Select(s => PropVariation.For("lamp", s.E, s.N, ctx)).Reverse().ToArray();
        for (var i = 0; i < spots.Length; i++)
            Assert.Equivalent(forward[i], backward[i], strict: true);
        // a quarter-metre cell: a re-snapped kerb position a few centimetres off is the same prop
        Assert.Equal(PropVariation.Seed("bin", 530000.01, 180000.02), PropVariation.Seed("bin", 530000.06, 179999.98));
        Assert.NotEqual(PropVariation.Seed("bin", 530000, 180000), PropVariation.Seed("lamp", 530000, 180000));
        Assert.True(forward.Select(v => v.Model).Distinct().Count() > 1);   // the 0.3 / 0.7 heritage mix shows
    }

    [Fact]
    public void SeedIsPinnedAcrossRuns() =>   // FNV + PCG, not string.GetHashCode, which changes per process
        Assert.Equal(PinnedSeed, PropVariation.Seed("lamp", 530000.0, 180000.0));

    const uint PinnedSeed = 3592543053u;

    [Fact]
    public void PaletteLayersRoadClassOverBoroughOverDefault()
    {
        Assert.Equal("lamp-column-5", Assert.Single(Palette.Models("lamp", "wcc", "residential", false)).Model);
        Assert.All(Palette.Models("lamp", "wcc", "trunk", true), m => Assert.StartsWith("lamp-column-1", m.Model));  // TfL beats conservation
        Assert.Equal(StreetPalette.Hex("#a3a7a8"), Assert.Single(Palette.Paint("lamp", 1, "wcc", "trunk")));
        Assert.Equal(StreetPalette.Hex("#b48a3c"), Assert.Single(Palette.Paint("bin", 2, "wcc", null)));
        Assert.Empty(Palette.Paint("bin", 2, "lbhf", null));
        Assert.Equal("district-red", Palette.Plate("wcc"));
        Assert.Equal("plain", Palette.Plate("nowhere"));
        var v = PropVariation.For("bin", 530000, 180000, new PropContext(Palette, "wcc"));
        Assert.InRange(v.Wear, 0, PropVariation.MaxWear);
        Assert.InRange(v.YawRad, -4 * MathF.PI / 180, 4 * MathF.PI / 180);
        Assert.InRange(v.Scale, 0.97f, 1.03f);
        var gold = v.Paint[1]!.Value;
        Assert.InRange(gold.R, 0.65f, 0.76f);                                   // #b48a3c within ±6 % value
        Assert.Equal(PropVariation.For("x", 1, 2, new PropContext(StreetPalette.Empty)).Paint, new Rgb?[3]);
    }

    [Fact]
    public void ShowsReadsTheFrontagesStateCode()
    {
        var v = new PropVariant(null, new Rgb?[3], 0, States: 1 << 2 * 3, 0, 1, 0, 0);   // state slot 3 in state 1
        Assert.True(v.Shows(0));
        Assert.True(v.Shows(1 + 8 * 3 + 0b010));
        Assert.False(v.Shows(1 + 8 * 3 + 0b001));
        Assert.True(v.Shows(1 + 8 * 0 + 0b001));    // slot 0 still in state 0
    }

    [Fact]
    public void StreetFurnitureV2FieldsAndContextParse()
    {
        var d = StreetFurnitureData.Parse("""
            {"items": [{"k": "signal", "e": 1, "n": 2, "role": "primary", "brg": 1.5, "b": "wcc", "rc": "trunk", "osm": "node/9"},
                       {"k": "supermarket", "e": 3, "n": 4, "parking": [5, 6]}],
             "street_context": {"e12": [{"s0": 0, "s1": 85.5, "side": "l", "frontage": "shop", "rc": "primary", "b": "wcc", "tlrn": true}]}}
            """);
        Assert.Equal(("primary", 1.5, "wcc", "trunk"), (d.Items[0].Role, d.Items[0].Brg!.Value, d.Items[0].B, d.Items[0].Rc));
        Assert.Equal([5.0, 6.0], d.Items[1].Parking!);
        var s = Assert.Single(d.Context["e12"]);
        Assert.Equal((85.5, "shop", true, false), (s.S1, s.Frontage, s.Tlrn, s.Cons));
        var b = BoundariesData.Parse("""
            {"runs": [{"t": "dwarf-wall", "h": 0.9, "pts": [[0, 0, 5], [4, 0, 5]], "src": "rule:front", "gaps": [[1, 2]]},
                      {"t": "hedge", "pts": [[0, 0, 0]], "src": "osm/way/1"}]}
            """);
        Assert.Equal("dwarf-wall", Assert.Single(b.Runs).T);   // a one-point run is dropped
    }
}
