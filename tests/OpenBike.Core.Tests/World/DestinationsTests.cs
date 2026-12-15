using System.Text.Json;
using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class DestinationsTests
{
    [Fact] public void Parse_ReadsEntries()
    {
        var d = Destinations.Parse("""{"destinations":[{"id":"trafalgar-square","name":"Trafalgar Square","e":529989,"n":180525,"importance":3,"cameo":null}]}""");
        Assert.Equal(new Destination("trafalgar-square", "Trafalgar Square", 529989, 180525, 3, null), d.Single());
    }

    [Fact] public void Parse_AcceptsItsOwnCameo()
    {
        var d = Destinations.Parse("""{"destinations":[{"id":"a","name":"A","e":1,"n":2,"importance":1,"cameo":"res://assets/cameos/a.webp"}]}""");
        Assert.Equal("res://assets/cameos/a.webp", d.Single().Cameo);
    }

    [Theory]
    [InlineData("""{"destinations":[{"id":"a","name":"A","e":1,"n":2,"importance":4,"cameo":null}]}""", "a")]   // importance 1-3
    [InlineData("""{"destinations":[{"id":"a","name":"A","e":1,"n":2,"importance":1,"cameo":null},{"id":"a","name":"B","e":1,"n":2,"importance":1,"cameo":null}]}""", "a")] // duplicate
    [InlineData("""{"destinations":[{"id":"a","name":"A","e":1,"n":2,"importance":1,"cameo":"res://assets/cameos/b.webp"}]}""", "a")] // cameo names another id
    [InlineData("""{"destinations":[{"id":"a","name":"A","n":2,"importance":1,"cameo":null}]}""", "a")]           // no e
    [InlineData("""{"destinations":[{"id":"a","name":"A","e":1,"importance":1,"cameo":null}]}""", "a")]           // no n
    [InlineData("""{"destinations":[{"id":"a","e":1,"n":2,"importance":1,"cameo":null}]}""", "a")]               // no name
    public void Parse_RejectsBadEntries(string json, string named) =>
        Assert.Contains(named, Assert.Throws<JsonException>(() => Destinations.Parse(json)).Message);

    [Fact] public void Parse_RejectsMissingId() =>
        Assert.Throws<JsonException>(() => Destinations.Parse("""{"destinations":[{"name":"A","e":1,"n":2,"importance":1,"cameo":null}]}"""));

    [Fact] public void ShippedManifest_ParsesAndCameosExist()
    {
        var root = RepoHygieneTests.Root();
        var d = Destinations.Parse(File.ReadAllText(Path.Combine(root, "game/assets/manifest/destinations.json")));
        Assert.True(d.Count >= 20);
        foreach (var x in d.Where(x => x.Cameo is not null))
        {
            var f = new FileInfo(Path.Combine(root, "game", x.Cameo!["res://".Length..]));
            Assert.True(f.Exists && f.Length < 100_000, x.Id);
        }
    }
}
