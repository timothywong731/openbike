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
        foreach (var x in d) CheckCameo(x);
        Assert.Equal(d.Count, d.Select(x => x.Id).Distinct().Count());
        Assert.All(Destinations.OwnerPicks, id => Assert.Contains(d, x => x.Id == id));
    }

    static void CheckCameo(Destination x)
    {
        Assert.Equal($"res://assets/cameos/{x.Id}.webp", x.Cameo);
        var f = new FileInfo(Path.Combine(RepoHygieneTests.Root(), "game/assets/cameos", x.Id + ".webp"));
        Assert.True(f.Exists && f.Length is > 0 and < 60_000, x.Id);
    }

    [LondonData] public void London_EveryJunctionExitHasADistinctLocalPreview()
    {
        var g = RoadGraph.Load(ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")))
            .World(File.ReadAllText(Path.Combine(London.Dir, "graph.json")), File.ReadAllText(Path.Combine(London.Dir, "routes.json"))));
        var r = new DestinationRanking(g, Destinations.Parse(File.ReadAllText(Path.Combine(RepoHygieneTests.Root(), "game/assets/manifest/destinations.json"))));
        Assert.Equal("oxford-circus", r.AnchorOf("oxford-circus").EdgeId);
        Assert.Equal("coventry-street", r.AnchorOf("leicester-square").EdgeId);
        foreach (var id in new[] { "parliament-square", "bfi-imax", "trafalgar-square" })
            Assert.NotEqual(0, g.Edges[r.AnchorOf(id).EdgeId].RoundaboutDir);
        foreach (var road in r.RoadCards) CheckCameo(road.Destination);
        foreach (var edge in g.Edges.Values)
            foreach (var dir in new[] { 1, -1 })
            {
                if (edge.RoundaboutDir == -dir) continue;
                var node = dir == 1 ? edge.To : edge.From;
                var ways = g.Exits(node, edge, dir);
                if (ways.Count < 2) continue;
                var p = new NetworkCursor(g, edge, dir, edge.LengthM - 1, r).Prompt!;
                Assert.Equal(ways.Count, p.Options.Count);
                var names = new HashSet<string>();
                foreach (var option in p.Options)
                {
                    Assert.NotEmpty(option.Cards);
                    var card = option.Cards[0];
                    CheckCameo(card.Destination);
                    Assert.InRange(card.DistanceM, 1, DestinationRanking.MaxCardM);
                    Assert.True(names.Add(card.Destination.Name), $"{node} duplicates {card.Destination.Name}");
                }
                if (edge.Id == "tower-hill" && dir == 1) Assert.Contains("Tower Bridge", names);
                if (edge.Id == "upper-thames-street-b" && dir == 1) Assert.Contains("Upper Thames Street east", names);
                if (edge.Id == "uxbridge-road-west" && dir == 1)
                {
                    Assert.Contains("Uxbridge Road east", names);
                    Assert.Contains("Gunnersbury Avenue", names);
                    Assert.DoesNotContain("Ealing Broadway", names);
                }
            }
    }

    [Theory]
    [InlineData("Oxford Street", "Oxford St")]
    [InlineData("Trafalgar Square", "Trafalgar Sq")]
    [InlineData("Kensington High Street", "Kensington High St")]
    [InlineData("Ealing Broadway", "Ealing Broadway")]
    [InlineData("Old Kent Road", "Old Kent Rd")]
    [InlineData("Streetly Roadhouse", "Streetly Roadhouse")]      // whole words only
    [InlineData("Supermarket, King Street, Acton", "Supermarket, King St, Acton")]
    public void ShortName_AbbreviatesRoadWords(string name, string expected) => Assert.Equal(expected, Destinations.ShortName(name));

    [Fact] public void OwnerPicks_SnapWithin300mOfARideableRoad()
    {
        if (!London.Available) return; // the world data is built locally (gitignored)
        var w = ChunkIndex.Parse(File.ReadAllText(Path.Combine(London.Dir, "chunks", "index.json")))
            .World(File.ReadAllText(Path.Combine(London.Dir, "graph.json")), File.ReadAllText(Path.Combine(London.Dir, "routes.json")));
        var all = Destinations.Parse(File.ReadAllText(Path.Combine(RepoHygieneTests.Root(), "game/assets/manifest/destinations.json")));
        var r = new DestinationRanking(RoadGraph.Load(w), all.Where(d => Destinations.OwnerPicks.Contains(d.Id)).ToList());
        Assert.Equal(Destinations.OwnerPicks.Order(), r.Reachable.Select(d => d.Id).Order());
        foreach (var d in r.Reachable)
        {
            var a = r.AnchorOf(d.Id); // a point along an edge, not a node
            Assert.True(double.Hypot(a.E - d.E, a.N - d.N) <= DestinationRanking.MaxAnchorM, d.Id);
        }
    }
}
