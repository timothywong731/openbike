using System.Text.Json;

namespace OpenBike.Core.World;

/// <summary>One street item from OSM (street_furniture.json, worldbuild/street_furniture.py), BNG metres. K: post_box, bus_stop (Shelter
/// 1 when OSM says shelter=yes), bicycle_parking and bicycle_rental (Cap: OSM's capacity, 0 unknown), sign (Sign: 20, 30, no_entry,
/// one_way, cycle_route or parking; Face: the bearing its face looks along, radians clockwise from north, when known).
/// v2 (furniture 1.4, docs/superpowers/specs/2026-12-14-street-furniture-layers.md) adds kinds and these optional fields: B borough
/// code, Rc road class, V variant hint, St state hint, Osm source id, Role and Brg (signals: primary|secondary|ped|cycle, approach
/// bearing in radians clockwise from north), Txt (name plates, direction signs), Bollard (OSM bollard=*), Parking (supermarket: the
/// adjoining car park's centroid [e, n]), Ln (a primary signal: its approach's lanes in its direction, where OSM counts them). Cons: in
/// a conservation area (StreetRules' own items, from street_context).</summary>
public sealed record StreetItem(string K, double E, double N, int Cap = 0, int Shelter = 0, string? Sign = null, double? Face = null,
    string? B = null, string? Rc = null, string? V = null, string? St = null, string? Osm = null, string? Role = null, double? Brg = null,
    string? Txt = null, string? Bollard = null, double[]? Parking = null, bool Cons = false, int? Ln = null, double? H = null);

/// <summary>One stretch of street_furniture.json's street_context: a graph edge's side (l or r looking from its From node), from S0 to
/// S1 metres along graph.json's polyline, with what fronts it (shop|residential|civic|park|industrial|blank), its road class, borough,
/// whether it is a TfL road (Tlrn) and in a conservation area (Cons). Drives the Core street rules (R-LAMP, R-BIN, R-CAB...).</summary>
public sealed record StreetStretch(double S0, double S1, string Side, string Frontage, string Rc, string? B = null, bool Tlrn = false,
    bool Cons = false);

/// <summary>The area's street_furniture.json; absent or unreadable: Empty (no OSM street furniture is placed).</summary>
public sealed class StreetFurnitureData
{
    sealed record File(string[]? Attribution, StreetItem?[]? Items, Dictionary<string, StreetStretch[]>? StreetContext);
    static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower, PropertyNameCaseInsensitive = true };
    public static readonly StreetFurnitureData Empty = new([], [], new Dictionary<string, StreetStretch[]>());

    public IReadOnlyList<string> Attribution { get; }
    public IReadOnlyList<StreetItem> Items { get; }
    /// <summary>graph.json edge id -> its stretches (v2; empty in a v1 file).</summary>
    public IReadOnlyDictionary<string, StreetStretch[]> Context { get; }

    StreetFurnitureData(string[] attribution, StreetItem[] items, IReadOnlyDictionary<string, StreetStretch[]> context) =>
        (Attribution, Items, Context) = (attribution, items, context);

    public static StreetFurnitureData Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return Empty;
        try
        {
            var f = JsonSerializer.Deserialize<File>(json, Options);
            return f is null ? Empty : new(f.Attribution ?? [], [.. (f.Items ?? []).Where(i => i?.K is not null).Select(i => i!)],
                f.StreetContext ?? []);
        }
        catch (JsonException) { return Empty; } // a damaged optional file is the same as an absent one
    }
}

/// <summary>Where kerbside furniture must not stand at the crossings of markings.json (RoadMarkings lays them out): the mouth of each
/// crossing (its dropped kerb, MouthHalfM either side of its line, and the blister behind it, out to MouthReachM past the line's ends),
/// and for a controlled crossing (zebra, signals) its zig-zag zone along the road it crosses, where no bus stops.</summary>
public sealed class CrossingZones
{
    /// <summary>Half the mouth's width along the kerb: the dropped kerb's flush stretch (RoadMarkings.DropHalfM).</summary>
    public const double MouthHalfM = RoadMarkings.DropHalfM;
    /// <summary>How far past each end of the crossing's line the mouth reaches: the kerb and the deepest blister (KerbW + BlisterRedM) and
    /// a margin, as OSM's lines mostly stop at the kerbs.</summary>
    public const double MouthReachM = 2.0;
    const double LookM = 40; // crossings are short lines: one this far away cannot reach a point

    readonly MarkingsData _data;
    public CrossingZones(MarkingsData data) => _data = data;

    /// <summary>The zig-zag zone's reach either side of a controlled crossing's centre line (1001.3: the give way or stop line, then 8 zig-zags).</summary>
    public static double ZigReachM(string kind) =>
        RoadMarkings.CrossingHalfM + (kind == "zebra" ? RoadMarkings.ZebraGiveWayM : RoadMarkings.StopBackM) + 0.1 + RoadMarkings.Zigs * RoadMarkings.ZigM;

    /// <summary>Would something <paramref name="r"/> m in radius at (e, n) stand in a crossing's mouth?</summary>
    public bool InMouth(double e, double n, double r) =>
        _data.CrossingsNear(e - LookM, n - LookM, e + LookM, n + LookM).Any(c => Distance(c.Points, e, n) < MouthHalfM + r);

    /// <summary>Would it stand in the zig-zag zone of a controlled crossing over the road running along (te, tn) here?</summary>
    public bool InZigZag(double e, double n, double r, double te, double tn) =>
        _data.CrossingsNear(e - LookM, n - LookM, e + LookM, n + LookM).Any(c => c.Kind is "zebra" or "signals" && Across(c.Points, te, tn)
            && Distance(c.Points, e, n) < ZigReachM(c.Kind) + r);

    /// <summary>The nearest of 0, ±step, ±2 step ... ±max (along the kerb) where <paramref name="ok"/> holds, or null.</summary>
    public static double? Slide(Func<double, bool> ok, double maxM, double stepM = 0.5)
    {
        for (var s = 0.0; s <= maxM + 1e-9; s += stepM)
            foreach (var t in s == 0 ? [0.0] : new[] { s, -s })
                if (ok(t)) return t;
        return null;
    }

    // A crossing's line runs across the road: within 60 degrees of the road's normal.
    static bool Across(double[][] p, double te, double tn)
    {
        double de = p[^1][0] - p[0][0], dn = p[^1][1] - p[0][1], len = double.Hypot(de, dn);
        return len > 1e-6 && Math.Abs((de * te + dn * tn) / len) < 0.5;
    }

    // Distance from (e, n) to the line, its ends carried on MouthReachM.
    static double Distance(double[][] p, double e, double n)
    {
        var best = double.MaxValue;
        for (var i = 0; i + 1 < p.Length; i++)
        {
            double ae = p[i][0], an = p[i][1], be = p[i + 1][0], bn = p[i + 1][1], len = double.Hypot(be - ae, bn - an);
            if (len < 1e-9) continue;
            double ue = (be - ae) / len, un = (bn - an) / len;
            if (i == 0) { ae -= ue * MouthReachM; an -= un * MouthReachM; }
            if (i + 2 == p.Length) { be += ue * MouthReachM; bn += un * MouthReachM; }
            double de = be - ae, dn = bn - an, t = Math.Clamp(((e - ae) * de + (n - an) * dn) / (de * de + dn * dn), 0, 1);
            best = Math.Min(best, double.Hypot(e - ae - de * t, n - an - dn * t));
        }
        return best;
    }
}

/// <summary>A placed street item: the kit model, its foot (BNG) and the unit direction (BNG) its front faces (the art bible's +Y), and
/// the item it stands for (its variation's context).</summary>
public sealed record StreetPlacement(string Model, double E, double N, double FaceE, double FaceN, StreetItem? Item = null);

/// <summary>How each kind stands: its model, its centre's setback behind the kerb face, its radius (kept off every carriageway, crossing
/// mouth, other piece and whatever <c>free</c> rules out), the spacing between two of a model, how far it may slide along the kerb to find
/// room, for racks and docks the module length, the most modules and the bikes a module holds, and for a long model the half length along
/// the kerb it is checked along, end to end. Anchor: how it stands: by a kerb (Kerb), at its own point (Node: a barrier across a
/// side way, a stall in a square; kept by <c>free</c> and the lane guard), or on a wall (Wall: a name plate on a building; the lane
/// guard only).</summary>
public sealed record StreetSpec(string? Model, double SetbackM, double RadiusM, double GapM, double SlideM,
    double ModuleM = 0, int MaxModules = 1, int CapPerModule = 0, double HalfLenM = 0, StreetAnchor Anchor = StreetAnchor.Kerb);

public enum StreetAnchor { Kerb, Node, Wall }

/// <summary>D P1's street furniture, placed from OSM's own points (never invented where OSM has none), by rule: snapped to the footway
/// side of the nearest carriageway's kerb (within MaxFromKerbM), facing the road (a sign faces its traffic when OSM or the road says
/// which), slid along the kerb out of crossing mouths, bus stops out of zig-zags, never on any carriageway nor on another piece, a model's
/// spacing kept.</summary>
public static class StreetFurniture
{
    public const double MaxFromKerbM = 8, OnCentreM = 0.3, SampleM = 0.5;
    /// <summary>A shelter's centre this far along the kerb past its half length from the stop's flag (the flag at its front end).</summary>
    public const double ShelterFlagM = 1.5;
    /// <summary>The shelters (WP-C's three beside the kit's own): setback, radius and half length by their outlines (3.84 x 1.52, 5.4 x 1.4,
    /// the cantilever 3.6 x 1.0 for a narrow footway).</summary>
    static readonly Dictionary<string, StreetSpec> Shelters = new()
    {
        ["bus-shelter"] = new("bus-shelter", 1.75, 0.75, 12, 0, HalfLenM: 1.5),
        ["bus-shelter-2bay"] = new("bus-shelter-2bay", 1.75, 0.7, 12, 0, HalfLenM: 2.3),
        ["bus-shelter-countdown"] = new("bus-shelter-countdown", 1.75, 0.7, 12, 0, HalfLenM: 2.3),
        ["bus-shelter-cantilever"] = new("bus-shelter-cantilever", 1.3, 0.5, 12, 0, HalfLenM: 1.4),
    };
    /// <summary>The shelter a stop takes where the caller names none.</summary>
    public static readonly IReadOnlyList<string> DefaultShelters = ["bus-shelter"];

    static readonly Dictionary<string, StreetSpec> Specs = new()
    {
        ["post_box"] = new("pillar-box", 0.75, 0.35, 10, 3),
        ["bus_stop"] = new("bus-stop-flag", 0.5, 0.25, 12, 24), // far enough to leave a zig-zag zone
        ["sign"] = new(null, 0.6, 0.3, 6, 2),
        ["bicycle_parking"] = new("cycle-stands", 1.3, 0.6, 3, 3, 3.2, 3, 6, 1.2),
        ["bicycle_rental"] = new("cycle-hire-dock", 1.2, 0.7, 6, 3, 6.4, 4, 6, 2.6),
        // furniture 1.4 (v2 kinds and StreetRules' own; the model from StreetRules.Model): kerbside
        ["lamp"] = new(null, 0.6, 0.35, 12, 8), ["bin"] = new(null, 0.6, 0.3, 20, 3), ["waste_basket"] = new(null, 0.6, 0.3, 4, 3),
        ["cabinet"] = new(null, 2.2, 0.35, 10, 4, HalfLenM: 0.5), ["signal_cabinet"] = new(null, 2.0, 0.35, 10, 6, HalfLenM: 0.5),
        ["hydrant"] = new(null, 1.5, 0.15, 40, 3), ["utility_pole"] = new(null, 0.5, 0.2, 20, 4),
        ["hvm_bollard"] = new(null, 0.6, 0.15, 1.2, 0.3), ["hvm_planter"] = new(null, 0.9, 0.5, 8, 2, HalfLenM: 0.75),
        ["signal"] = new(null, 0.6, 0.2, 2.5, 3), ["ads"] = new(null, 1.2, 0.3, 30, 6, HalfLenM: 1.5),
        ["give_way"] = new(null, 0.6, 0.3, 6, 2), ["stop"] = new(null, 0.6, 0.3, 6, 2), ["restriction"] = new(null, 0.6, 0.3, 6, 2),
        ["bus_lane"] = new(null, 0.6, 0.3, 6, 2), ["cycle_lane"] = new(null, 0.6, 0.3, 6, 2), ["red_route"] = new(null, 0.6, 0.3, 6, 2),
        ["school"] = new(null, 0.6, 0.3, 6, 2), ["hump"] = new(null, 0.6, 0.3, 6, 2), ["zone20"] = new(null, 0.6, 0.3, 6, 2),
        ["recycling"] = new(null, 1.8, 0.8, 2, 3), ["telephone_hub"] = new(null, 1.0, 0.3, 3, 3, HalfLenM: 0.5),
        ["phone_kiosk"] = new(null, 1.2, 0.7, 3, 3), ["parcel_locker"] = new(null, 2.4, 0.35, 5, 3, HalfLenM: 1.0),
        ["charging"] = new(null, 0.5, 0.25, 2, 3), ["cctv"] = new(null, 0.6, 0.2, 10, 3), ["advert"] = new(null, 1.5, 0.3, 6, 3, HalfLenM: 0.6),
        ["grit_bin"] = new(null, 1.2, 0.5, 10, 3), ["newsstand"] = new(null, 1.8, 0.7, 10, 4, HalfLenM: 0.6),
        ["name_plate"] = new(null, 2.2, 0.4, 8, 3, HalfLenM: 0.5), ["eurobin"] = new(null, 0.9, 0.7, 1.4, 4),
        ["a_board"] = new(null, 2.0, 0.4, 5, 1.5), ["trolley_row"] = new(null, 2.0, 0.45, 10, 4, HalfLenM: 1.5),
        // at their own point: barriers across side ways, stalls, car-park bays
        ["bollard"] = new(null, 0, 0.15, 1.0, 0, Anchor: StreetAnchor.Node), ["rising_bollard"] = new(null, 0, 0.15, 1.0, 0, Anchor: StreetAnchor.Node),
        ["block"] = new(null, 0, 0.9, 1.5, 0, Anchor: StreetAnchor.Node), ["planter_block"] = new(null, 0, 0.75, 1.5, 0, Anchor: StreetAnchor.Node),
        ["jersey"] = new(null, 0, 1.5, 3, 0, Anchor: StreetAnchor.Node), ["lift_gate"] = new(null, 0, 3.2, 3, 0, Anchor: StreetAnchor.Node),
        ["cycle_barrier"] = new(null, 0, 1.0, 2, 0, Anchor: StreetAnchor.Node), ["island"] = new(null, 0, 1.0, 3, 0, Anchor: StreetAnchor.Node),
        ["billboard"] = new(null, 0, 3.1, 8, 0, Anchor: StreetAnchor.Node), ["market"] = new(null, 0, 1.6, 4, 0, Anchor: StreetAnchor.Node),
        ["trolley_bay"] = new(null, 0, 2.5, 10, 0, Anchor: StreetAnchor.Node),
    };
    /// <summary>A name plate mapped on a building's face (v wall): it stands where it is mapped.</summary>
    static readonly StreetSpec WallPlate = new(null, 0, 0.1, 8, 0, HalfLenM: 0.6, Anchor: StreetAnchor.Wall);   // a plate up to 1.2 m long
    /// <summary>On a building's face (v wall, WallAhead found it): a hydrant plate, a wall lantern; and a dolphin lamp on the river
    /// wall's parapet. Kept by the lane guard and their spacing only, as a wall plate.</summary>
    static readonly StreetSpec WallFixture = new(null, 0, 0.1, 4, 0, Anchor: StreetAnchor.Wall), WallLamp = new(null, 0, 0.1, 12, 0, Anchor: StreetAnchor.Wall),
        Dolphin = new(null, 0, 0.3, 10, 0, Anchor: StreetAnchor.Wall);

    /// <summary>The TSRGD signs the kit has, by street_furniture.json's code.</summary>
    public static readonly IReadOnlyDictionary<string, string> Signs = new Dictionary<string, string>
    {
        ["20"] = "sign-20-mph", ["30"] = "sign-30-mph", ["no_entry"] = "sign-no-entry", ["one_way"] = "sign-one-way",
        ["cycle_route"] = "sign-cycle-route", ["parking"] = "sign-parking",
    };

    public static StreetSpec Spec(string kind) => Specs[kind];

    /// <summary>The model an item takes without a resolver: its spec's, a sign's by its code; null for the v2 kinds (StreetRules.Model).</summary>
    public static string? DefaultModel(StreetItem item) => item.K == "sign" ? Signs.GetValueOrDefault(item.Sign ?? "") : SpecFor(item)?.Model;

    static StreetSpec? SpecFor(StreetItem item) => item.K switch
    {
        // a lettered plate is as long as its name (StreetRules.PlateScale): the lane rule tests its whole length
        "name_plate" => (item.V == "wall" ? WallPlate : Specs["name_plate"]) is var p ? p with { HalfLenM = p.HalfLenM * StreetRules.PlateScale(item.Txt) } : null,
        "hydrant" when item.V == "wall" => WallFixture,
        "wall_lamp" => WallLamp,
        "dolphin" => Dolphin,
        _ => Specs.GetValueOrDefault(item.K),
    };

    /// <summary>Every model a placement can choose (StreetRules' too, and their extras).</summary>
    public static IEnumerable<string> Models => Specs.Values.Concat(Shelters.Values).Select(s => s.Model).OfType<string>().Concat(Signs.Values)
        .Concat(StreetRules.AllModels).Distinct();

    /// <summary>Where a fixture behind the kerb point (e, n) meets a building: walking away from the road along (de, dn) (a unit vector)
    /// up to maxM, the point WallGapM in front of the first face (<paramref name="clear"/>(e, n, 0) false: within BuildingClearM of a
    /// face or inside a footprint, as ClearOfBuildings), or null where no building is that near (or the point is already against one).</summary>
    public static (double E, double N)? WallAhead(double e, double n, double de, double dn, double maxM, Func<double, double, double, bool> clear)
    {
        if (!clear(e, n, 0)) return null;
        for (var k = 1; k * WallStepM <= maxM + 1e-9; k++)
        {
            if (clear(e + de * k * WallStepM, n + dn * k * WallStepM, 0)) continue;
            // the face lies BuildingClearM past where clear() starts refusing: found to a millimetre between the last two steps
            double lo = (k - 1) * WallStepM, hi = k * WallStepM;
            while (hi - lo > 1e-3)
                if (clear(e + de * (lo + hi) / 2, n + dn * (lo + hi) / 2, 0)) lo = (lo + hi) / 2; else hi = (lo + hi) / 2;
            var at = lo + BuildingClearM - WallGapM;
            return (e + de * at, n + dn * at);
        }
        return null;
    }

    const double WallStepM = 0.05, WallGapM = 0.02;

    /// <summary>How far a name plate worldbuild marks for a wall (v wall: a building within its NAME_WALL_M of the corner) may move onto it.</summary>
    public const double NamePlateReachM = 4.0;

    public static LineIndex DrawnWalls(IEnumerable<Building> buildings)
    {
        var walls = new LineIndex();
        foreach (var b in buildings)
            if (b.Footprint.Length > 2 && b.HeightM >= 2.4 && b.Name is not ("BT Tower" or "London Central Mosque"))
                walls.Add([.. b.Footprint, b.Footprint[0]], 0);
        return walls;
    }

    /// <summary>Puts a wall fixture on the face behind it: R-LAMP-WALL's lamps (V Wallable), every hydrant (its plate) and the name plates
    /// worldbuild marks for a wall (v wall, mapped at the corner up to NamePlateReachM off the building) go on the first face found by
    /// walking away from the nearest carriageway (WallAhead), facing the road. Only a face drawn from its own outline holds one
    /// (<paramref name="walls"/>). A landmark model's face is not, because it stands somewhere up to FaceM proud of the outline it
    /// replaces. Nor is a building nothing draws. Without a face the lamp stays a column, the hydrant a marker by the kerb, and the plate
    /// goes on posts. <paramref name="clear"/>: every building's keep-off (ClearOfBuildings with FaceM); <paramref name="walls"/>:
    /// ClearOfBuildings of the buildings drawn from their outlines (not ModelStandsIn).</summary>
    public static StreetItem OnWall(StreetItem i, LineIndex carriageways, Func<double, double, double, bool> clear, LineIndex walls)
    {
        bool lamp = i.K == "lamp" && i.V == StreetRules.Wallable, plate = i.K == "name_plate" && i.V == "wall";
        if (!lamp && !plate && i.K != "hydrant") return i;
        var reach = lamp ? StreetRules.WallLampReachM : plate ? NamePlateReachM : StreetRules.HydrantReachM;
        if (carriageways.Nearest(i.E, i.N, 30) is { D: > 1e-6 } k
            && WallAhead(i.E, i.N, (i.E - k.Pe) / k.D, (i.N - k.Pn) / k.D, reach, clear) is { } w && walls.Nearest(w.E, w.N, BuildingClearM) is { } wall)
        {
            // The wall can be oblique to the street. Both ends of the stretched plate need backing.
            var sign = (k.Pe - wall.Pe) * wall.Tn - (k.Pn - wall.Pn) * wall.Te >= 0 ? 1 : -1;
            var (fe, fn) = (sign * wall.Tn, -sign * wall.Te);
            var half = plate ? .46 * StreetRules.PlateScale(i.Txt) : .08;
            bool Backed(double s) => walls.Near(wall.Pe + s * wall.Te, wall.Pn + s * wall.Tn, .012);
            if (Backed(-half) && Backed(half))
                return i with { K = lamp ? "wall_lamp" : i.K, E = wall.Pe + .002 * fe, N = wall.Pn + .002 * fn,
                    V = "wall", Face = Math.Atan2(fe, fn) };
        }
        return lamp ? i with { V = null } : plate ? i with { V = "posts", Face = null } : i;
    }

    /// <summary>Does a model stand in a building's stead, so the game draws no wall on its outline? A hero (NearbySite.ReplacedBy, its
    /// GLB present), a Regent's model, the Palace's authored site, a park kiosk or pavilion (SceneryBuilder leaves each out).</summary>
    public static bool ModelStandsIn(string area, string buildingId, IReadOnlySet<string> heroes, RegentsSet regents, bool palace, ParkKitData parkKit) =>
        PalaceSite.ReplacesBuilding(area, buildingId, palace) || NearbySite.Replaces(area, buildingId, heroes) || parkKit.Replaces(buildingId)
        || regents.Replaces(area, buildingId);

    /// <summary>How far a piece keeps off a building's face (its radius beyond): a plain building's face is its OSM outline; a landmark's,
    /// a model standing on OSM footprints the game leaves out (a hero, NearbySite.ReplacedBy, or a Regent's model, RegentsSet.ReplacedBy),
    /// stands FaceM proud of them (its bases, steps, porticos, area railings): LandmarkFaceM unless measured further.</summary>
    public const double BuildingClearM = 0.1, LandmarkFaceM = 0.3;

    /// <summary>How far each landmark stands proud of the OSM outlines it replaces at street-kit height (0-3 m over the ground), where
    /// measured beyond LandmarkFaceM: london_p1's outlines against the GLBs (openbike-research evidence/wave-g/g-hygiene), not counting
    /// what UrbanDressing.InMonument keeps the street kit off, a whole piece (StreetKit tests its centre and the four points r out):
    /// Nelson's podium, the Gallery's steps, Horse Guards' yard, the barracks' wall, the Serpentine Lido's lakeside terrace (Apsley Gate,
    /// with no outline, is ByApsleyGate's). ponytail: one allowance all round a landmark, so where a part stands further out than its
    /// front by a mapped item, the allowance is that front's, or the item would be left out: Chester Terrace 1.35 (its area railings,
    /// 0.18 m from its pillar box; its free-standing porticos stand 2.5 m out, its end arches 4.2 m), Cumberland Terrace 3.5 (its porticos;
    /// the arches between its blocks 6.4 m, its pillar box 0.28 m off the south one), Clarence Terrace 2.6 (2.85), Serpentine North 5.4
    /// (5.8, its west terrace), Park Crescent East 2.9 (2.92), and Royal Crescent's two halves 2.35 (their area railings 2.5-2.7 m out,
    /// their porches 3.46 and 3.47 m; the one-way and no-entry signs at the mouth between them, whose posts stand 0.26 and 0.19 m off the
    /// railings, would be left out even at the railings' own allowance). There a new item could stand in a part: per-side allowances, or
    /// the models' own outlines at street-kit height, if one is ever mapped by one.</summary>
    static readonly Dictionary<string, double> FaceMs = new()
    {
        // Trafalgar Square and The Mall (trafalgar_buildings.py: South Africa House's entrance base, Canada House's front, St Martin's
        // steps beyond its keep-out)
        ["south-africa-house"] = 2.37, ["canada-house"] = 1.35, ["st-martin-in-the-fields"] = 0.72, ["grand-buildings"] = 0.43,
        ["duke-of-york-column"] = 0.8, ["mall-artillery-memorial"] = 3.82,
        // W5 palace-tottenham-court-road: the GLBs 0-3 m over their survey ground_min (tools/assets/palace_tottenham_court_road_survey.json)
        // against the union of the OSM outlines each replaces (NearbySite), rounded up. Gwydyr House's is its paved apron over the
        // basement area's dip, 6.5 m out on Whitehall, where the footway is 10 m deep (3.4 m left to the kerb); with Dover House's
        // area railings (1.48), they keep the OSM railings along those fronts from doubling the models' own.
        ["gwydyr-house"] = 6.51, ["outernet"] = 2.05, ["dover-house"] = 1.48, ["london-hippodrome"] = 1.37,
        ["west-strand-pepperpots"] = 1.32, ["phoenix-theatre"] = 1.27, ["st-giles-in-the-fields"] = 0.57, ["wyndhams-theatre"] = 0.48,
        ["leicester-square-station"] = 0.37, ["charing-cross-road-books"] = 0.31,
        // Hyde Park (the lido's sides but its lakeside terrace)
        ["apsley-house"] = 7.71, ["serpentine-north"] = 5.4, ["serpentine-south"] = 2.2, ["serpentine-lido"] = 1.95, ["hyde-park-barracks"] = 0.45,
        // Regent's Park (regents.py: the fronts' area railings 1.3 m out, their porches, porticos and colonnades)
        ["park-crescent-west"] = 2.71, ["park-crescent-east"] = 2.9, ["park-square-west"] = 1.84, ["park-square-east"] = 1.9,
        ["st-andrews-place"] = 1.93, ["ulster-terrace"] = 1.87, ["york-terrace-west"] = 2.5, ["york-terrace-east"] = 2.5,
        ["doric-villa"] = 0.84, ["cornwall-terrace"] = 2.86, ["clarence-terrace"] = 2.6, ["sussex-place"] = 2.39,
        ["hanover-terrace"] = 2.31, ["cambridge-terrace"] = 2.05, ["gloucester-gate"] = 1.83, ["park-square-garden-office"] = 0.43,
        ["hanover-gate-lodge"] = 0.35, ["chester-terrace"] = 1.35, ["cumberland-terrace"] = 3.5,
        // W5 ealing (Ealing Broadway to Notting Hill Gate): the GLBs 0-3 m over their survey ground (tools/assets/ealing_survey.json)
        // against the OSM outlines they replace (Royal Crescent's halves at their signs' allowance, above)
        ["christ-the-saviour-ealing"] = 0.86, ["acton-police-station"] = 3.75, ["acton-hill-church"] = 2.97,
        ["old-fire-station-acton"] = 0.47, ["acton-supermarket"] = 2.52, ["st-mary-acton"] = 1.35, ["george-and-dragon-acton"] = 0.37,
        ["acton-library"] = 1.8, ["former-dominion-cinema-acton"] = 9.79, ["bush-theatre"] = 0.67, ["royal-crescent"] = 2.35,
        ["royal-crescent-east"] = 2.35,
    };

    /// <summary>Apsley Gate's screen has no OSM outline: UrbanDressing.InMonument keeps the street kit off a band along it (south edge
    /// n = 179861 + (e - 528310) * 0.364), and its piers' and lodges' bases stand up to 1.94 m south of that edge (apsley-gate.glb at
    /// street-kit height, 0-3 m over the ground; evidence/wave-g/g-hygiene/t5/measure/screen.py). Each base is a box in the band's frame:
    /// u along the edge from e 528310, from its measured south face V0 to the edge (v, m north of it).</summary>
    static readonly (double U0, double U1, double V0)[] ApsleyBases =
        [(8.43, 9.60, -0.53), (16.20, 17.37, -0.52), (26.54, 28.89, -1.94), (35.19, 37.56, -1.92), (46.03, 48.27, -0.82), (53.25, 55.49, -0.80)];

    /// <summary>For the street kit's <c>free</c>: does a piece r in radius at (e, n) come within BuildingClearM of an Apsley Gate base?</summary>
    public static bool ByApsleyGate(double e, double n, double r)
    {
        double c = 1 / double.Hypot(1, .364), s = .364 * c, de = e - 528310, dn = n - 179861, u = de * c + dn * s, v = -de * s + dn * c;
        return ApsleyBases.Any(b => double.Hypot(Math.Max(0, Math.Max(b.U0 - u, u - b.U1)), Math.Max(0, Math.Max(b.V0 - v, v))) < r + BuildingClearM);
    }

    /// <summary>A building's face allowance for ClearOfBuildings: the FaceM of the model standing in its stead (a hero whose GLB is there,
    /// or a Regent's model), else 0 (a plain building, drawn from its outline).</summary>
    public static double FaceM(string area, string buildingId, IReadOnlySet<string> heroes, RegentsSet regents) =>
        Model(area, buildingId, heroes, regents) is { } model ? FaceMs.GetValueOrDefault(model, LandmarkFaceM) : 0;

    static string? Model(string area, string buildingId, IReadOnlySet<string> heroes, RegentsSet regents) =>
        NearbySite.ReplacedBy(area, buildingId) is { } hero && heroes.Contains(hero) ? hero : regents.ReplacedBy(area, buildingId);

    /// <summary>Where an OSM railing (a run of sections at 0-1.5 m) keeps off a model otherwise than the street kit does, its parts at
    /// railing height measured against the GLB: Cumberland Terrace's arches between its blocks stand 6.42 m proud, further than its
    /// porticos (FaceM 3.5), and Apsley House stands 0.99 m proud but for its forecourt screens (ApsleyFront), which its 7.71 m is for:
    /// a railing along its east elevation, where the model has none, stays.</summary>
    static readonly Dictionary<string, double> RailFaceMs = new()
    {
        ["cumberland-terrace"] = 6.5, ["apsley-house"] = 1.0,

        // W5 albert-hall
        // The Royal Geographical Society's OSM barrier across the notch in its outline on Kensington Gore stands in the model's own
        // boundary wall, up to 3.53 m off the outline (its FaceM stays 0.3: its forecourt railings stand 11-17.7 m out, and an
        // allowance that wide would empty the pavements). ponytail: one allowance all round, so one more 2.2 m section of the garden
        // railing south of the house's SW corner goes too; a notch polygon like ApsleyFront if that ever matters.
        ["royal-geographical-society"] = 3.6,
    };

    /// <summary>Apsley House's forecourt front (apsley-house.glb 0-3 m over the ground): a screen wall between two gate piers each side
    /// of the portico, all in one line 5.1-7.7 m proud of its OSM outline, from the SW pier's west face to the SE pier's east face.</summary>
    static readonly double[][] ApsleyFront = [[528372.72, 179876.30], [528372.41, 179877.12], [528402.15, 179888.54], [528402.46, 179887.72]];

    /// <summary>For ClearOfBuildings, what an OSM railing keeps off on a building's footprint: nothing on a plain building; where a model
    /// stands in its stead, the footprint its RailFaceMs proud (else its FaceM), and Apsley House's forecourt front.</summary>
    public static IEnumerable<(double[][] Footprint, double FaceM)> RailOutlines(string area, string buildingId, double[][] footprint,
        IReadOnlySet<string> heroes, RegentsSet regents)
    {
        if (Model(area, buildingId, heroes, regents) is not { } model) yield break;
        yield return (footprint, RailFaceMs.TryGetValue(model, out var rail) ? rail : FaceMs.GetValueOrDefault(model, LandmarkFaceM));
        if (model == "apsley-house") yield return (ApsleyFront, 0);
    }

    /// <summary>For <c>free</c>: may a piece r in radius stand at (e, n) as far as the buildings go? Never inside a footprint (where a
    /// kerb's footway side runs into a building, the footway is not there), and BuildingClearM off each building's face, FaceM proud of
    /// its outline.</summary>
    public static Func<double, double, double, bool> ClearOfBuildings(IEnumerable<(double[][] Footprint, double FaceM)> buildings)
    {
        var outlines = new LineIndex();
        var rings = new List<(double[][] Ring, double E0, double N0, double E1, double N1)>();
        foreach (var (fp, face) in buildings.Where(b => b.Footprint.Length > 2))
        {
            outlines.Add([.. fp, fp[0]], face);
            rings.Add((fp, fp.Min(p => p[0]), fp.Min(p => p[1]), fp.Max(p => p[0]), fp.Max(p => p[1])));
        }
        // ponytail: a scan of the chunk's footprint boxes (hundreds); a grid if a chunk ever holds tens of thousands
        return (e, n, r) => !outlines.Near(e, n, r + BuildingClearM)
            && !rings.Any(b => e >= b.E0 && e <= b.E1 && n >= b.N0 && n <= b.N1 && VegetationData.Inside(b.Ring, e, n));
    }

    /// <summary>A no-entry sign this near a ridden road's carriageway (past its kerb), facing along it (within GateRad of its line), would
    /// bar the rider's own lane, which is ridden both ways: it is left out.</summary>
    public const double GateM = 3, GateRad = Math.PI / 4;

    /// <summary>A piece with no room by its kerb, mapped within this of a pedestrian street's paving (its half width), stands on that
    /// paving beside its node instead: as near the node as it stands clear, moved toward the street's middle PavedStepM at a time.</summary>
    public const double OnPavingM = 1.0, PavedStepM = 0.25;

    /// <param name="roads">Every carriageway, its half width as reach.</param>
    /// <param name="free">May something r m in radius stand at (e, n) (no building, water, monument, lamp, tree...)?</param>
    /// <param name="ridden">The ridden roads, their half width as reach: a no-entry sign mapped within GateM of one's kerb and facing along
    /// it is left out (one at a side road's mouth faces across and stays).</param>
    /// <param name="took">Gets each placed piece's capsule (its ends along the kerb, its radius), for what is placed after it.</param>
    /// <param name="paved">The pedestrian streets, their half width as reach: a piece by a kerb keeps off their paving; one with no room by
    /// its kerb, mapped on or by their paving (OnPavingM), stands on it beside its node, facing the street's middle.</param>
    /// <param name="model">The model an item takes (StreetRules.Model: its variant, what the kit has), null: left out. Default: the
    /// spec's, a sign's by its code.</param>
    /// <param name="lane">The lane rule (LaneGuard): no piece reaches into a ridden road's corridor; a kerb piece slides along the kerb
    /// out of it first, as out of a crossing's mouth.</param>
    /// <param name="foot">A model's footprint radius for the lane rule (its manifest's foot), null: the spec's radius.</param>
    /// <param name="shelters">A stop's shelters in order of preference (each tried either side of its flag; the last a narrow footway's),
    /// default DefaultShelters.</param>
    /// <param name="atNode">May a piece standing at its own point (StreetAnchor.Node: a bollard across a side way) stand there? Default
    /// <paramref name="free"/>, which may rule out every way.</param>
    /// <remarks>Every piece keeps clear of every other item's pieces: each is a capsule (its HalfLenM along the kerb either side of its
    /// centre, RadiusM round that), and two never come closer than their radii; a rack's or dock's own modules only keep their module
    /// spacing.</remarks>
    public static List<StreetPlacement> Place(IEnumerable<StreetItem> items, LineIndex roads, CrossingZones zones, Func<double, double, double, bool> free,
        LineIndex? ridden = null, Action<(double E, double N), (double E, double N), double>? took = null, LineIndex? paved = null,
        Func<StreetItem, string?>? model = null, LaneGuard? lane = null, Func<double, double, double, bool>? atNode = null,
        Func<string, double?>? foot = null, Func<StreetItem, IEnumerable<string>>? shelters = null)
    {
        var placed = new List<StreetPlacement>();
        // ponytail: a linear scan of the chunk's pieces (a few hundred at most); a LineIndex if a chunk ever holds thousands
        var taken = new List<((double E, double N) A, (double E, double N) B, double R, int Item)>();
        // a model's spacing runs along a kerb: one across a carriageway (their midpoint on it: a one-way street's no-entry pair) is apart
        bool Spaced(string model, double e, double n, double gap) => !placed.Any(p => p.Model == model && double.Hypot(p.E - e, p.N - n) < gap
            && !roads.Near((p.E + e) / 2, (p.N + n) / 2, 0));
        var index = -1;
        foreach (var item in items)
        {
            index++;
            if (SpecFor(item) is not { } spec) continue;
            var chosen = model is not null ? model(item) : DefaultModel(item);
            if (chosen is null) continue;
            // the model's own footprint for the lane rule, where its manifest gives one (a lettered plate's stretched to its name)
            var laneR = foot?.Invoke(chosen) * (item.K == "name_plate" ? StreetRules.PlateScale(item.Txt) : 1);
            if (spec.Anchor != StreetAnchor.Kerb)
            {   // at its own point: a node's piece kept by atNode, off the ridden carriageways and out of the mouths, a wall's by the lane rule only
                var (fe0, fn0) = item.Face is { } f0 ? (Math.Sin(f0), Math.Cos(f0)) : Toward(roads, item.E, item.N);
                // its length runs along the wall (across its face): a corner plate facing along the road reaches toward it, so both ends
                // are tested as well as its middle
                bool InLane(double along) => lane?.Blocks(item.E + fn0 * along, item.N - fe0 * along, laneR ?? spec.RadiusM) == true;
                if (InLane(0) || spec.HalfLenM > 0 && (InLane(spec.HalfLenM) || InLane(-spec.HalfLenM)) || !Spaced(chosen, item.E, item.N, spec.GapM)
                    || spec.Anchor == StreetAnchor.Node && (!(atNode ?? free)(item.E, item.N, spec.RadiusM) || zones.InMouth(item.E, item.N, spec.RadiusM)
                        || ridden?.Near(item.E, item.N, spec.RadiusM) == true
                        || taken.Any(t => Apart((item.E, item.N), (item.E, item.N), t.A, t.B) < spec.RadiusM + t.R))) continue;
                placed.Add(new(chosen, item.E, item.N, fe0, fn0, item));
                taken.Add(((item.E, item.N), (item.E, item.N), spec.RadiusM, index));
                took?.Invoke((item.E, item.N), (item.E, item.N), spec.RadiusM);
                continue;
            }
            var model1 = chosen;
            var kerb = roads.Nearest(item.E, item.N, MaxFromKerbM + 20);
            var paving = paved?.Nearest(item.E, item.N, OnPavingM + 20);
            if (paving is { } q && q.D > q.Reach + OnPavingM) paving = null;
            if (kerb is null && paving is null) continue;
            if (item.Sign == "no_entry" && item.Face is { } gate && ridden?.Nearest(item.E, item.N, 40) is { } r && r.D <= r.Reach + GateM
                && Math.Abs(Math.Sin(gate) * r.Te + Math.Cos(gate) * r.Tn) >= Math.Cos(GateRad)) continue;
            // the line the piece stands beside: a kerb (reach: its half width), or a pedestrian street's middle (reach 0)
            double pe = 0, pn = 0, te = 0, tn = 0, reach = 0, ne = 0, nn = 0;
            var onPaving = false;
            void Beside((double Pe, double Pn, double Te, double Tn, double D, double Reach, int Tag) l, bool middle)
            {
                (pe, pn, te, tn, reach, onPaving) = (l.Pe, l.Pn, l.Te, l.Tn, middle ? 0 : l.Reach, middle);
                var side = (item.E - pe) * tn - (item.N - pn) * te >= 0 ? 1 : -1;   // right of the line's direction is (tn, -te)
                (ne, nn) = (side * tn, -side * te);
            }
            (double E, double N) At(double along, double setback) => (pe + te * along + ne * (reach + setback), pn + tn * along + nn * (reach + setback));
            bool Clear(double e, double n, double r, bool busStop) => !roads.Near(e, n, r) && !zones.InMouth(e, n, r)
                && !(busStop && zones.InZigZag(e, n, r, te, tn)) && free(e, n, r) && (onPaving || paved?.Near(e, n, r) != true)
                && lane?.Blocks(e, n, laneR ?? r) != true;
            var bus = item.K == "bus_stop";
            // Does a piece of s stand clear here: every point along its length (SampleM apart at most, as free() and the zones are point
            // tests: between two, an obstacle may reach SampleM^2 / 8r inside, a few cm) off the roads, the mouths, a stop's zig-zags
            // and what free() rules out, and its capsule off every other item's pieces?
            bool Stands(double along, StreetSpec s, bool busStop)
            {
                var k = (int)Math.Ceiling(2 * s.HalfLenM / SampleM);
                return Enumerable.Range(0, k + 1).All(i => At(along + (k == 0 ? 0 : s.HalfLenM * (2.0 * i / k - 1)), s.SetbackM) is var (e, n)
                        && Clear(e, n, s.RadiusM, busStop))
                    && taken.All(t => t.Item == index || Apart(At(along - s.HalfLenM, s.SetbackM), At(along + s.HalfLenM, s.SetbackM), t.A, t.B) >= s.RadiusM + t.R);
            }
            void Put(string m, double along, StreetSpec s, double fe, double fn)
            {
                var (e, n) = At(along, s.SetbackM);
                placed.Add(new(m, e, n, fe, fn, item));
                taken.Add((At(along - s.HalfLenM, s.SetbackM), At(along + s.HalfLenM, s.SetbackM), s.RadiusM, index));
                took?.Invoke(taken[^1].A, taken[^1].B, s.RadiusM);
            }
            double? Room(StreetSpec s) => CrossingZones.Slide(a => Stands(a, s, bus) && At(a, s.SetbackM) is var (e, n) && Spaced(model1, e, n, s.GapM), s.SlideM);
            double? slide = null;
            if (kerb is { } k0 && k0.D >= OnCentreM && k0.D - k0.Reach <= MaxFromKerbM)
            {
                Beside(k0, false);
                slide = Room(spec);
            }
            if (slide is null && paving is { } p0)
            {
                Beside(p0, true);
                for (var setback = p0.D; setback >= 0 && slide is null; setback -= PavedStepM)
                    slide = Room(spec = spec with { SetbackM = setback });
            }
            if (slide is not { } at) continue;
            // A posted street name runs parallel to the kerb that actually accepted it.
            var (fe, fn) = item.K != "name_plate" && item.Face is { } f ? (Math.Sin(f), Math.Cos(f))
                : item.K == "sign" && item.Sign != "parking" ? (-nn, ne) : (-ne, -nn); // face approaching left-hand traffic
            Put(model1, at, spec, fe, fn);
            var modules = spec.CapPerModule > 0 ? Math.Clamp((item.Cap + spec.CapPerModule - 1) / spec.CapPerModule, 1, spec.MaxModules) : 1;
            for (int k = 1, count = 1; count < modules && k <= 2 * modules; k++)
            {
                var along = at + (k + 1) / 2 * spec.ModuleM * (k % 2 == 1 ? 1 : -1);   // +m, -m, +2m, ...
                var (e, n) = At(along, spec.SetbackM);
                if (Stands(along, spec, bus) && Spaced(model1, e, n, spec.ModuleM - 0.01)) { Put(model1, along, spec, fe, fn); count++; }
            }
            if (bus && item.Shelter == 1)
                foreach (var sh in (shelters?.Invoke(item) ?? DefaultShelters).Select(m => Shelters.GetValueOrDefault(m)).OfType<StreetSpec>())
                {   // the first that stands either side of the flag (the narrow cantilever last, where a footway takes no other)
                    var along = sh.HalfLenM + ShelterFlagM;
                    var put = false;
                    foreach (var a in new[] { along, -along })
                    {
                        var (e, n) = At(at + a, sh.SetbackM);
                        if (!Spaced(sh.Model!, e, n, sh.GapM) || !Stands(at + a, sh, true)) continue;
                        Put(sh.Model!, at + a, sh, -ne, -nn);
                        put = true;
                        break;
                    }
                    if (put) break;
                }
        }
        return placed;
    }

    /// <summary>The unit direction (BNG) from (e, n) to the nearest road's centreline: a node piece's face when none is mapped.</summary>
    static (double E, double N) Toward(LineIndex roads, double e, double n) =>
        roads.Nearest(e, n, 40) is { D: > 1e-6 } k ? ((k.Pe - e) / k.D, (k.Pn - n) / k.D) : (0, 1);

    /// <summary>A kerb lamp keeps RowGapM along the kerb between its footprint (LampR: a hanging-basket lamp's baskets) and a stand row's
    /// ends, and never stands beside the row (in front of the stands): a lamp on the row's own footway, within RowAcrossM of its line.</summary>
    public const double RowGapM = 1.5, LampR = 0.9, RowAcrossM = 2.5;

    /// <summary>Is a kerb lamp at (e, n) beside the stand row from <paramref name="a"/> to <paramref name="b"/> (its ends along the kerb), or
    /// within <paramref name="gapM"/> plus its own radius of either end along it?</summary>
    public static bool InRowGap(double e, double n, (double E, double N) a, (double E, double N) b, double gapM = RowGapM + LampR,
        double acrossM = RowAcrossM)
    {
        double de = b.E - a.E, dn = b.N - a.N, len = double.Hypot(de, dn);
        if (len < 1e-9) return double.Hypot(e - a.E, n - a.N) < Math.Min(gapM, acrossM);
        double along = ((e - a.E) * de + (n - a.N) * dn) / len, across = Math.Abs((e - a.E) * dn - (n - a.N) * de) / len;
        return along > -gapM && along < len + gapM && across < acrossM;
    }

    // The distance between segments ab and cd: 0 when they cross, else the nearest of each one's ends to the other.
    static double Apart((double E, double N) a, (double E, double N) b, (double E, double N) c, (double E, double N) d)
    {
        static double Side((double E, double N) p, (double E, double N) q, (double E, double N) x) => (q.E - p.E) * (x.N - p.N) - (q.N - p.N) * (x.E - p.E);
        if (Side(a, b, c) * Side(a, b, d) < 0 && Side(c, d, a) * Side(c, d, b) < 0) return 0;
        return Math.Min(Math.Min(ArchGeometry.SegDist(a, b, c.E, c.N), ArchGeometry.SegDist(a, b, d.E, d.N)),
            Math.Min(ArchGeometry.SegDist(c, d, a.E, a.N), ArchGeometry.SegDist(c, d, b.E, b.N)));
    }
}
