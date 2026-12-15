using OpenBike.Core.World;

namespace OpenBike.Core.Tests.World;

public class VegetationDataTests
{
    const string Json = """
    {"genera": {"platanus": [[528000.12, 183000.46], [528010.5, 183010.0]], "quercus": [[528100.0, 183100.0]]},
     "hedges": [[[528000, 183000], [528050, 183000]], [[529000, 184000], [529010, 184000]]],
     "flowerbeds": [[[528200, 183200], [528210, 183200], [528210, 183210], [528200, 183210], [528200, 183200]]],
     "gardens": [[[528300, 183300], [528360, 183300], [528360, 183340], [528300, 183340], [528300, 183300]]]}
    """;

    [Fact] public void Genus_MatchesATreeByItsWorldJsonPosition()
    {
        var v = VegetationData.Parse(Json);
        Assert.Equal("platanus", v.Genus(528000.12, 183000.46));
        Assert.Equal("platanus", v.Genus(528010.5, 183010));
        Assert.Equal("quercus", v.Genus(528100, 183100));
        Assert.Null(v.Genus(528000.15, 183000.46));   // a scattered park tree a few cm off is not the tagged one
    }

    [Fact] public void InGarden_InsideTheRingOnly()
    {
        var v = VegetationData.Parse(Json);
        Assert.True(v.InGarden(528330, 183320));
        Assert.False(v.InGarden(528370, 183320));
        Assert.False(v.InGarden(528205, 183205));   // a flowerbed is not a garden
    }

    [Fact] public void InPavedPark_InsideAPavedParkRingOnly_AndNeverForAnOlderFile()
    {
        // vegetation.py's paved_parks: Canada Gate's apron, where a park lantern stands on paving
        var v = VegetationData.Parse(Json[..Json.LastIndexOf('}')] +
            """, "paved_parks": [[[529040, 179780], [529070, 179780], [529070, 179800], [529040, 179800], [529040, 179780]]]}""");
        Assert.True(v.InPavedPark(529056, 179788));
        Assert.False(v.InPavedPark(529080, 179788));
        Assert.False(VegetationData.Parse(Json).InPavedPark(529056, 179788));
        Assert.False(VegetationData.Empty.InPavedPark(529056, 179788));
    }

    [Fact] public void Holes_AreOutOfTheirGardenAndBed_AndFoundFromTheRingMeetingGives()
    {
        // vegetation.py's *_holes line up with the rings: the garden has a pond, the bed none
        var v = VegetationData.Parse(Json[..Json.LastIndexOf('}')] +
            """, "garden_holes": [[[[528320, 183310], [528330, 183310], [528330, 183320], [528320, 183320], [528320, 183310]]]], "flowerbed_holes": [[]]}""");
        Assert.False(v.InGarden(528325, 183315));   // in the pond
        Assert.True(v.InGarden(528340, 183330));
        var garden = Assert.Single(v.Meeting(v.Gardens, 528300, 183300, 528400, 183400));
        Assert.Single(v.HolesOf(garden));
        Assert.True(v.InHole(garden, 528325, 183315)); Assert.False(v.InHole(garden, 528340, 183330));
        Assert.Empty(v.HolesOf(v.Flowerbeds[0]));
        var old = VegetationData.Parse(Json);
        Assert.Empty(old.HolesOf(old.Gardens[0]));   // an older file: no holes
    }

    [Fact] public void InWoodScrubAndHeath_InsideTheirRingsOutOfTheirHoles_AndNoneForAnOlderFile()
    {
        // vegetation.py's woods, scrubs and heaths (1.4): Barnes Common's woods with a clearing, its scrub and its heath
        var v = VegetationData.Parse(Json[..Json.LastIndexOf('}')] + """
            , "woods": [[[521800, 175500], [521900, 175500], [521900, 175600], [521800, 175600], [521800, 175500]]],
            "wood_holes": [[[[521840, 175540], [521860, 175540], [521860, 175560], [521840, 175560], [521840, 175540]]]],
            "scrubs": [[[522000, 175500], [522050, 175500], [522050, 175550], [522000, 175500]]],
            "heaths": [[[522100, 175500], [522200, 175500], [522200, 175600], [522100, 175600], [522100, 175500]]], "heath_holes": [[]]}
            """);
        Assert.True(v.InWood(521810, 175510)); Assert.False(v.InWood(521850, 175550)); Assert.False(v.InWood(522150, 175550));
        Assert.True(v.InScrub(522040, 175510)); Assert.False(v.InScrub(522010, 175540));
        Assert.True(v.InHeath(522150, 175550)); Assert.False(v.InHeath(521810, 175510));
        var wood = Assert.Single(v.Meeting(v.Woods, 521700, 175400, 521850, 175550));
        Assert.Single(v.HolesOf(wood));
        var old = VegetationData.Parse(Json);
        Assert.Empty(old.Woods); Assert.False(old.InWood(521810, 175510)); Assert.False(old.InHeath(522150, 175550));
    }

    [Fact] public void Meeting_KeepsTheShapesWhoseBoundsMeetTheBox()
    {
        var v = VegetationData.Parse(Json);
        Assert.Single(v.Meeting(v.Hedges, 528000, 182900, 528500, 183500));
        Assert.Equal(2, v.Meeting(v.Hedges, 527000, 182000, 530000, 185000).Count());
        Assert.Empty(v.Meeting(v.Flowerbeds, 528211, 183000, 528300, 183500));
    }

    [Fact] public void Parse_MissingOrPartialFileIsEmpty()
    {
        foreach (var v in new[] { VegetationData.Parse(null), VegetationData.Parse("{}"), VegetationData.Empty })
        {
            Assert.Null(v.Genus(528000.12, 183000.46));
            Assert.False(v.InGarden(528330, 183320));
            Assert.Empty(v.Hedges); Assert.Empty(v.Flowerbeds); Assert.Empty(v.Gardens);
        }
    }
}
