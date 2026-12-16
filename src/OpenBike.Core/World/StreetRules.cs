namespace OpenBike.Core.World;

/// <summary>Furniture plan §4.2: the street furniture OSM leaves out, by rule along the network's town roads, as StreetItems at their
/// kerb points for StreetFurniture.Place to legalise (kerb snap, crossing mouths, buildings, spacing, the lane guard). Every candidate
/// comes from its edge and street_context alone (pitch and phase seeded per edge, choices per position), never from the chunk, so a
/// streamed seam or a reload gives the same street. Rules: R-LAMP (lamp columns at a pitch by road class: one side under 8 m, staggered
/// to 12 m, opposite pairs beyond), R-BIN, R-CAB, R-HYD, R-POLE, R-EV (a socket on 1 in 6 residential lamps in three boroughs), R-HVM
/// (the security streets), R-SHOP (A-boards), R-COMMERCIAL (eurobins at side-street mouths off shop streets), R-PGR (guard rail at
/// signalised junctions, as boundary runs) and R-TROLLEY (from OSM's supermarkets). R-SIG, R-NAME and R-ADS are WP-D's items, placed
/// as mapped (Model picks their variant). OSM's own items win over the rules' (OsmWins).</summary>
public static class StreetRules
{
    /// <summary>A kind's palette family (PropVariation's kind), whether the palette's models pick its variant, the variant GLBs (WP-A to
    /// WP-C) and an existing kit model to stand in while none of them is in the kit.</summary>
    sealed record KindModels(string? Family, string[] Variants, string? Fallback = null, bool PaletteModels = false);

    static readonly Dictionary<string, KindModels> Kinds = new()
    {
        ["lamp"] = new("lamp", ["lamp-column-5", "lamp-column-8"], "modern-lamp", PaletteModels: true),
        ["bin"] = new("bin", ["litter-bin-square", "litter-bin-city"], "street-bin", PaletteModels: true),
        ["waste_basket"] = new("bin", ["litter-bin-square", "litter-bin-city"], "street-bin", PaletteModels: true),
        ["cabinet"] = new("cabinet", ["telecom-cabinet-pcp", "telecom-cabinet-fibre", "telecom-cabinet-tv"]),
        ["signal_cabinet"] = new("cabinet", ["signal-cabinet", "signal-cabinet-large"]),
        ["hydrant"] = new(null, ["hydrant-marker"]),
        // R-LAMP-WALL's lanterns on a building face (the palette's wall-lamp models pick: StreetKit.VariantOf), the Embankment's dolphins
        ["wall_lamp"] = new("lamp", ["wall-lantern"], PaletteModels: true),
        ["dolphin"] = new(null, ["embankment-dolphin-lamp"]),
        ["utility_pole"] = new("utility-pole", ["utility-pole", "utility-pole-crossarm"]),
        ["hvm_bollard"] = new("bollard", ["hvm-bollard", "hvm-bollard-black"], "black-bollard"),
        ["hvm_planter"] = new("planter", ["planter-block"]),
        ["bollard"] = new("bollard", ["black-bollard"], PaletteModels: true),
        ["rising_bollard"] = new(null, ["rising-bollard"]),
        ["block"] = new("block", ["anti-ram-block-1200", "anti-ram-block-1800", "anti-ram-block-2400"]),
        ["planter_block"] = new("planter", ["planter-block"]),
        ["jersey"] = new("jersey", ["jersey-barrier", "jersey-barrier-plastic"]),
        ["lift_gate"] = new(null, ["lift-gate-3"]),
        ["cycle_barrier"] = new(null, ["cycle-chicane"]),
        ["island"] = new(null, ["island-nose-bollards", "island-nose"], "keep-left-bollard"),
        ["give_way"] = new("sign", ["sign-give-way"]), ["stop"] = new("sign", ["sign-stop"]),
        ["red_route"] = new("sign", ["sign-red-route"]), ["school"] = new("sign", ["sign-school"]),
        ["hump"] = new("sign", ["sign-hump"]), ["zone20"] = new("sign", ["sign-zone-20"], "sign-20-mph"),
        ["recycling"] = new("recycling", ["recycling-bank-glass"]),
        ["telephone_hub"] = new(null, ["phone-hub"]), ["phone_kiosk"] = new(null, ["phone-kiosk-glass"]),
        ["parcel_locker"] = new("locker", ["parcel-locker", "parcel-locker-wide"]),
        ["charging"] = new("charger", ["ev-charger-bollard", "ev-charger-bollard-twin"]),
        ["cctv"] = new("cctv", ["cctv-pole", "cctv-pole-ptz"]),
        ["advert"] = new("advert", ["ad-panel-6sheet"]),
        ["billboard"] = new("advert", ["billboard-48sheet"]),
        ["grit_bin"] = new("grit", ["grit-bin"]),
        ["market"] = new("market", ["market-stall-fruit", "market-stall-flowers", "market-stall-general"]),
        ["newsstand"] = new("market", ["newsstand", "newsstand-flower"]),
        ["name_plate"] = new("plate", ["street-name-plate-posts"]),
        ["ads"] = new(null, ["ads-sign"]),   // the stack type: its rows lettered by the game (the map and small types' legends are fixed)
        ["eurobin"] = new("eurobin", ["eurobin-1100", "eurobin-1100-dome"]),
        ["a_board"] = new("a-board", ["a-board-chalk", "a-board-poster", "a-board-menu"]),
        ["trolley_row"] = new("trolley", ["trolley-row-4", "trolley-row-8"]),
        ["trolley_bay"] = new("trolley-bay", ["trolley-bay-4", "trolley-bay-2"]),
    };

    /// <summary>The models chosen by an item's own field (a signal's role, a sign's code, a variant hint), with their stand-ins.</summary>
    static readonly Dictionary<string, (string[] Variants, string? Fallback)> ByField = new()
    {
        ["signal:primary"] = (["signal-pole-primary", "signal-pole-primary-plain"], "road-signal"),
        // R-SIG: a mast arm over an approach of MastLanes lanes or more (its heads over the lanes), two heads from MastTwinLanes
        ["signal:mast"] = (["signal-mast-arm"], "signal-pole-primary"), ["signal:mast2"] = (["signal-mast-arm-twin"], "signal-mast-arm"),
        ["signal:secondary"] = (["signal-pole-secondary", "signal-pole-secondary-b2b"], "compact-road-signal"),
        ["signal:ped"] = (["signal-pole-primary-puffin"], "pedestrian-signal"),
        ["signal:cycle"] = (["signal-pole-cycle"], "cycle-road-signal"),
        ["restriction:no_right_turn"] = (["sign-no-right-turn"], null), ["restriction:no_left_turn"] = (["sign-no-left-turn"], null),
        ["restriction:no_u_turn"] = (["sign-no-u-turn"], null), ["restriction:only_left"] = (["sign-turn-left-ahead"], null),
        ["restriction:only_right"] = (["sign-turn-right-ahead"], null), ["restriction:only_straight"] = (["sign-ahead-only"], null),
        ["bus_lane:ahead"] = (["sign-bus-lane-ahead"], null), ["bus_lane:start"] = (["sign-bus-lane"], null),
        ["cycle_lane:lane"] = (["sign-cycle-lane"], "sign-cycle-route"), ["cycle_lane:track"] = (["sign-cycle-track"], "sign-cycle-route"),
        ["cycle_lane:shared"] = (["sign-shared-route"], "sign-cycle-route"),
        ["recycling:paper"] = (["recycling-bank-paper"], null),
        ["advert:digital"] = (["ad-panel-6sheet-digital"], null), ["billboard:wall"] = (["billboard-48sheet-wall"], null),
        ["name_plate:wall"] = (["street-name-plate", "street-name-plate-cast"], null),
        ["hydrant:wall"] = (["hydrant-plate-wall"], "hydrant-marker"),
        ["hvm_bollard:col"] = (["hvm-bollard-city"], "black-bollard"),
    };

    /// <summary>A supplementary plate stacked under the sign on its post (sign-plate-time: the bus lane's, the red route's hours; the
    /// school sign carries its own 546 plate).</summary>
    public static IReadOnlyList<string> Extras(string model) =>
        model is "sign-bus-lane" or "sign-bus-lane-ahead" or "sign-red-route" ? ["sign-plate-time"] : [];

    /// <summary>R-SIG's mast arm: an approach with this many lanes its way (OSM lanes), and two heads on the arm from MastTwinLanes.</summary>
    public const int MastLanes = 3, MastTwinLanes = 4;

    /// <summary>Every model the rules and the v2 kinds may place, their extras and stand-ins (StreetKit warms them, the kit keeps them).</summary>
    public static IEnumerable<string> AllModels => Kinds.Values.SelectMany(k => k.Variants.Append(k.Fallback))
        .Concat(ByField.Values.SelectMany(v => v.Variants.Append(v.Fallback))).Append("sign-plate-time")
        .Concat(["lamp-column-5-posttop", "lamp-column-5-sleeve", "lamp-column-8-cobra", "lamp-column-8-banner", "lamp-column-10",
            "lamp-column-10-twin", "lamp-column-12", "heritage-bishops-crook", "heritage-bishops-crook-double", "heritage-windsor",
            "litter-bin-westminster", "litter-bin-westminster-dent", "litter-bin-dual", "litter-bin-square-dent", "park-bin",
            "bollard-doric", "bollard-timber", "bollard-concrete", "wall-bracket-led", "heritage-windsor-wall"]).OfType<string>().Distinct();

    /// <summary>The states a rule forces over the palette's roll (state slot 0 of each): R-EV's socket box on a lamp, and a name plate's
    /// red postal district where its borough's plates carry one (palette plate district-red), a lift gate's arm raised one time in four
    /// (it has no palette family: its state is the rule's alone).</summary>
    /// A lettered plate (its Txt) blanks its name stand-in (slot 1), and a lettered direction sign its legend (slot 0): the game writes them.
    public static int States(StreetItem item, int rolled, StreetPalette palette) =>
        item.St == "socket" ? rolled & ~3 | 1
        : item.K == "lift_gate" ? (PropVariation.Pcg(PropVariation.Seed("lift_gate", item.E, item.N)) & 3) == 0 ? 1 : 0
        : item.K == "name_plate" ? rolled & ~15 | (palette.Plate(item.B) == "district-red" ? 1 : 0) | (string.IsNullOrWhiteSpace(item.Txt) ? 0 : 1 << 2)
        : item.K == "ads" ? (string.IsNullOrWhiteSpace(item.Txt) ? 0 : 1)
        : rolled;

    /// <summary>A name plate's lettering (street-name plates read in capitals): its cap height, the length it takes a letter (the font's
    /// mean capital advance and spacing), and the lettering's room on the plate as built (between its frame and the district code).</summary>
    public const double PlateCapM = 0.065, PlateLetterM = 0.058, PlateRoomM = 0.45, PlateMaxScale = 2.8;

    /// <summary>How much longer than built a plate is drawn for its name (1 for none or a short one, PlateMaxScale at most: longer
    /// names are lettered smaller).</summary>
    public static double PlateScale(string? txt) =>
        string.IsNullOrWhiteSpace(txt) ? 1 : Math.Clamp(txt.Trim().Length * PlateLetterM / PlateRoomM, 1, PlateMaxScale);

    /// <summary>An advance direction sign's rows from its Txt: 'arrow|words|route' rows (arrow ^ ahead, &lt; left, &gt; right, as
    /// worldbuild's ads_rows writes them), or OSM destinations (words alone, ahead first) joined with ';'. At most three, the stack's.</summary>
    public static IReadOnlyList<(char Arrow, string Words, string Route)> AdsRows(string? txt)
    {
        var rows = new List<(char, string, string)>();
        foreach (var part in (txt ?? "").Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries).Take(3))
        {
            var f = part.Split('|');
            rows.Add(f.Length == 3 && f[0] is "^" or "<" or ">" ? (f[0][0], f[1].Trim(), f[2].Trim()) : ("^<>"[rows.Count], part, ""));
        }
        return rows;
    }

    /// <summary>The palette family a kit model paints as (docs/art/street-furniture-names.md's column): a rule kind's family where it is
    /// one of the kind's models, else by its name (the masked existing lamps, signals and sign posts); null for none. Its far LOD's too.</summary>
    public static string? ModelFamily(string model)
    {
        if (model.EndsWith("-lod1", StringComparison.Ordinal)) model = model[..^5];
        if (Kinds.Values.FirstOrDefault(k => k.Family is not null && (k.Fallback == model || k.Variants.Contains(model))) is { } kind) return kind.Family;
        bool Has(string s) => model.Contains(s, StringComparison.Ordinal);
        bool Starts(string s) => model.StartsWith(s, StringComparison.Ordinal);
        return model switch
        {
            _ when Has("signal") && !Has("cabinet") => "signal",
            _ when Starts("sign-") => "sign",
            _ when Starts("street-name-plate") => "plate",
            _ when Has("lamp") || Has("lantern") || Starts("heritage-") || Starts("wall-bracket") => "lamp",
            _ when Starts("guard-rail") => "pgr",
            _ when model is "iron-rail" or "hoop-fence" or "finial-fence" or "rail-end" or "rail-corner" or "iron-gate" => "railing",
            _ when Starts("heras-") => "heras",
            _ when Starts("fence-") => "fence",
            _ when Starts("front-hedge") => "hedge",
            _ when Starts("dwarf-wall") || Starts("wall-pier") || Starts("railing-on-wall") || Starts("brick-wall") || Starts("stone-parapet") => "wall",
            _ when Has("bollard") => "bollard",
            _ when Starts("litter-bin") || model == "street-bin" => "bin",
            _ when Starts("bus-shelter") => "shelter",
            _ when Starts("cycle-hangar") => "hangar",
            _ when Starts("wheelie-bin") => "wheelie",
            _ when Starts("cafe-barrier") => "cafe-barrier",
            _ when Starts("planter-") => "planter",
            _ => null,
        };
    }

    /// <summary>An item's palette family (PropVariation's kind), null for none: a pillar box, a bus stop.</summary>
    public static string? Family(string kind) => Kinds.TryGetValue(kind, out var k) ? k.Family : null;

    /// <summary>The model an item stands as: the palette's (borough, road class, conservation) where it picks the family's model and
    /// the kit has it, else one of the kind's variants the kit has (by the item's position), else its stand-in; null: none in the kit,
    /// the item is left out. <paramref name="variant"/> is PropVariation.For(Family, item) (its Model the palette's pick).</summary>
    public static string? Model(StreetItem item, PropVariant? variant, Func<string, bool> has)
    {
        if (item.K == "cctv" && item.V == "wall") return null;   // ponytail: no wall-mounted camera model; the pole only
        if (item.K == "bollard" && item.Bollard == "rising") item = item with { K = "rising_bollard" };
        var key = item.K switch
        {
            "signal" when (item.Role ?? "primary") == "primary" && item.Ln >= MastLanes => item.Ln >= MastTwinLanes ? "signal:mast2" : "signal:mast",
            "signal" => $"signal:{item.Role ?? "primary"}",
            "restriction" or "bus_lane" or "cycle_lane" => $"{item.K}:{item.Sign}",
            "hvm_bollard" => $"hvm_bollard:{item.B}",
            _ => $"{item.K}:{item.V}",
        };
        if (ByField.TryGetValue(key, out var own)) return Pick(own.Variants, own.Fallback, item, has);
        if (!Kinds.TryGetValue(item.K, out var k)) return null;
        if (k.PaletteModels && variant?.Model is { } m && has(m)) return m;
        return Pick(k.Variants, k.Fallback, item, has);
    }

    static string? Pick(string[] variants, string? fallback, StreetItem item, Func<string, bool> has)
    {
        var there = variants.Where(has).ToArray();
        if (there.Length == 0) return fallback is not null && has(fallback) ? fallback : null;
        return there[(int)(PropVariation.Pcg(PropVariation.Seed(item.K + "#model", item.E, item.N)) / 4294967296.0 * there.Length)];
    }

    /// <summary>A uniform [0, 1) draw for a rule's choice at a spot.</summary>
    static double U(string what, double e, double n) => PropVariation.Pcg(PropVariation.Seed(what, e, n)) / 4294967296.0;

    /// <summary>A uniform [0, 1) draw for an edge's own choices (pitch, phase, side): its id's hash, as chunks agree on an edge.</summary>
    static double U(string what, string edge) => U(what + "@" + edge, 0, 0);

    /// <summary>The stretches of an edge's sides, in its own metres from its From node: WP-D's street_context (by the edge's id, else
    /// its base road's, shifted by its offset), else from markings.json's OSM ways (road class from highway=*, frontage shop on the
    /// classified roads and residential on the rest; none on a cycle track or path).</summary>
    public static IReadOnlyList<StreetStretch> Context(GraphEdge e, StreetFurnitureData data, MarkingsData markings)
    {
        if (data.Context.TryGetValue(e.Id, out var own)) return own;
        if (e.Id != e.BaseId && data.Context.TryGetValue(e.BaseId, out var whole))
            return [.. whole.Select(s => s with { S0 = s.S0 - e.BaseOffsetM, S1 = s.S1 - e.BaseOffsetM }).Where(s => s.S1 > 0 && s.S0 < e.LengthM)];
        // markings' runs by OSM way, each stretched to the next so the whole edge is covered (the runs stop short of junctions and
        // where no lane line is drawn: 280 of Chiswick High Road's 1,513 m); an edge with none a residential street
        var runs = (markings.Edges.GetValueOrDefault(e.Id) ?? []).Select(r => (r.From, Rc: RoadClass(markings.Way(r.Way).Hw)))
            .Where(r => r.Rc is not null).OrderBy(r => r.From).ToList();
        if (runs.Count == 0) runs.Add((0, "residential"));
        var list = new List<StreetStretch>();
        for (var i = 0; i < runs.Count; i++)
        {
            var (from, rc) = runs[i];
            double s0 = i == 0 ? 0 : from, s1 = i + 1 < runs.Count ? runs[i + 1].From : e.LengthM;
            if (s1 <= s0) continue;
            foreach (var side in new[] { "l", "r" })
                list.Add(new(s0, s1, side, rc is "residential" or "service" ? "residential" : "shop", rc!, Tlrn: rc == "trunk"));
        }
        return list;
    }

    /// <summary>The ground a street piece stands on at (e, n): the terrain, or the nearest network road's deck plus <paramref name="lift"/>
    /// where that runs a metre or more above it within its half width + 8 m: on a bridge or a viaduct the DTM is the river or the street
    /// below (a lamp there stood on Waterloo Bridge's riverbank, its arm through the deck).</summary>
    public static double Ground(IEnumerable<GraphEdge> near, Func<double, double, double> terrain, double e, double n, double lift = 0)
    {
        var t = terrain(e, n);
        var (d, h, w) = (double.MaxValue, 0.0, 0.0);
        foreach (var g in near)
            for (var i = 0; i + 1 < g.Points.Count; i++)
            {
                var (a, b) = (g.Points[i], g.Points[i + 1]);
                double de = b.E - a.E, dn = b.N - a.N, len2 = de * de + dn * dn;
                var f = len2 > 0 ? Math.Clamp(((e - a.E) * de + (n - a.N) * dn) / len2, 0, 1) : 0;
                if (double.Hypot(a.E + f * de - e, a.N + f * dn - n) is var dq && dq < d) (d, h, w) = (dq, a.H + f * (b.H - a.H), g.WidthM);
            }
        return d <= w / 2 + 8 && h + lift > t + 1 ? h + lift : t;
    }

    /// <summary>Would a piece r in radius at (e, n) hang in the air beside a bridge? Ground lifts it onto the deck anywhere within the
    /// road's half width + 8 m, but a deck road_structures.json draws (RoadDeck) stops at its parapets, Half off its line: past them,
    /// with a deck that near, nothing stands under the piece but the river, the railway or the street below. A deck a landmark model
    /// draws (Westminster Bridge, Tower Bridge) has no RoadDeck and is the model's to judge. <paramref name="lift"/>: as Ground's.</summary>
    public static bool OverVoid(IEnumerable<GraphEdge> near, IReadOnlyList<RoadDeck> decks, Func<double, double, double> terrain, double e, double n, double r,
        double lift = 0)
    {
        var (inside, close) = (false, false);
        foreach (var d in decks)
            for (var i = 0; i + 1 < d.Line.Length && !inside; i++)
            {
                double[] a = d.Line[i], b = d.Line[i + 1];
                double de = b[0] - a[0], dn = b[1] - a[1], len2 = de * de + dn * dn;
                var f = len2 > 0 ? Math.Clamp(((e - a[0]) * de + (n - a[1]) * dn) / len2, 0, 1) : 0;
                var q = double.Hypot(a[0] + f * de - e, a[1] + f * dn - n);
                inside = q <= d.Half - r;
                close |= q <= d.Half + 8;
            }
        return close && !inside && Ground(near, terrain, e, n, lift) != terrain(e, n);   // lifted off the terrain onto a deck that is not there
    }

    /// <summary>OSM highway=* as street_context's road class; null for ways that are not streets.</summary>
    public static string? RoadClass(string hw) => hw switch
    {
        "motorway" or "motorway_link" or "trunk" or "trunk_link" => "trunk",
        "primary" or "primary_link" => "primary",
        "secondary" or "secondary_link" => "secondary",
        "tertiary" or "tertiary_link" => "tertiary",
        "residential" or "unclassified" or "living_street" => "residential",
        "service" => "service",
        _ => null,
    };

    /// <summary>The stretch of a side at s metres along the edge, or null.</summary>
    public static StreetStretch? At(IReadOnlyList<StreetStretch> ctx, double s, string side) =>
        ctx.FirstOrDefault(c => c.Side == side && s >= c.S0 && s < c.S1);

    /// <summary>Which rules an edge takes: Lamps where the street has none of its own (a Town road; the Street and Mall styles keep
    /// theirs), Bins likewise, Kit everywhere a town road runs (cabinets, hydrants, poles, A-boards, the security bollards).</summary>
    [Flags] public enum Rules { None = 0, Lamps = 1, Bins = 2, Kit = 4, All = 7 }

    /// <summary>The roads where a hostile vehicle could reach a crowd, guarded by bollard lines (R-HVM): Whitehall and Parliament Square's
    /// approaches, Westminster Bridge, Bank's junction and Canary Wharf's estate streets. ponytail: by road name, the network's own; a
    /// polygon list beside UrbanDressing.InMonument if the security sites ever cover side streets.</summary>
    public static bool Hvm(string roadName) => roadName is "Whitehall" or "Parliament Street" or "Great George Street" or "Westminster Bridge"
        or "Mansion House Street" or "Poultry" or "Cornhill" or "Bank Street" or "Upper Bank Street" or "Canada Square" or "Cabot Square"
        or "Churchill Place" or "North Colonnade" or "South Colonnade";

    const double PgrSetbackM = 0.45, HvmPitchM = 1.4;

    /// <summary>R-LAMP-WALL: a lamp the game moves onto the building face behind it, as a wall lantern, where one stands within
    /// WallLampReachM of its kerb point (StreetFurniture.WallAhead); else it stays a column.</summary>
    public const string Wallable = "wallable";
    public const double WallLampReachM = 3.0, HydrantReachM = 2.5;

    /// <summary>Which lamps may go on a wall: in a conservation area on a built-up stretch, in the City (its lanes and streets are lit
    /// from the buildings) or on a narrow street (under 8 m).</summary>
    public static bool WallLampWanted(StreetStretch c, double widthM) =>
        c.Cons && c.Frontage is "shop" or "residential" or "civic" && (c.B == "col" || widthM < 8);

    /// <summary>The OSM lamp density override: where OSM maps OsmLampsPer of them within OsmLampReachM (about 3 a 100 m), its
    /// lamps light the stretch and no rule lamp stands there.</summary>
    public const int OsmLampsPer = 3;
    public const double OsmLampReachM = 50;

    /// <summary>The roads along the Thames with the cast-iron dolphin standards on their river wall (1870 onward): Victoria, Albert and
    /// Chelsea Embankments.</summary>
    public static bool Embankment(string roadName) => roadName is "Victoria Embankment" or "Albert Embankment" or "Chelsea Embankment";

    /// <summary>The dolphin standards' pitch along the river wall. ponytail: a nominal 24 m (the LiDAR DSM does not resolve the columns
    /// and OSM maps none); measure it from open data if a source turns up.</summary>
    public const double WallLevelM = 0.5;   // a run within this of the road's height is drawn at its level (a dolphin on its coping)
    public const double DolphinPitchM = 24, DolphinReachM = 35, ParapetM = 1.0;

    /// <summary>R-DOLPHIN: the dolphin standards along an Embankment's river wall: every DolphinPitchM along each stone-parapet run
    /// (boundaries.json) that runs within DolphinReachM of an Embankment edge and along it (within 30 degrees: not a bridge's parapet),
    /// standing on the wall's line (StreetKit lifts them onto its ParapetM coping), facing the road. Positions run from each run's
    /// start, so every chunk agrees.</summary>
    public static List<StreetItem> Dolphins(IEnumerable<BoundaryRun> runs, IReadOnlyCollection<GraphEdge> edges)
    {
        var items = new List<StreetItem>();
        var banks = edges.Where(e => Embankment(e.RoadName) && e.Points.Count >= 2).Select(e => (W: new Walk(e.Points), e.Points)).ToList();
        if (banks.Count == 0) return items;
        foreach (var run in runs.Where(r => r.T == "stone-parapet" && r.Pts.Length >= 2))
        {
            var pts = run.Pts.Select(p => new TrackSample(p[0], p[1], 0, 0, 0, 0, "", 0, 1)).ToList();
            var w = new Walk(pts);
            for (var s = DolphinPitchM / 2; s < w.Length; s += DolphinPitchM)
            {
                var (pe, pn, te, tn) = w.At(s);
                var hit = banks.Select(b => (B: b, Near: b.W.Nearest(pe, pn))).MinBy(x => x.Near.D);
                if (hit.Near.D > DolphinReachM) continue;
                var (qe, qn, be, bn) = hit.B.W.At(hit.Near.S);
                if (Math.Abs(te * be + tn * bn) < Math.Cos(Math.PI / 6)) continue;
                // at the road's level, as the Embankments' footway and wall are (the DTM at a river wall is often the river), on the wall's
                // coping where the run stands there too (BoundaryDressing draws it at the run's heights), else on the footway beside it
                var h = hit.B.Points.MinBy(p => (p.E - pe) * (p.E - pe) + (p.N - pn) * (p.N - pn))!.H;
                var wallH = run.Pts.MinBy(p => (p[0] - pe) * (p[0] - pe) + (p[1] - pn) * (p[1] - pn))!;
                var onWall = wallH.Length > 2 && Math.Abs(wallH[2] - h) < WallLevelM;
                items.Add(new("dolphin", pe, pn, Face: Math.Atan2(qe - pe, qn - pn), H: h + (onWall ? ParapetM : 0)));
            }
        }
        return items;
    }

    /// <summary>Granite or concrete kerbs (furniture plan §3.6, P3): the palette's kerb stone by borough (kerb), granite in a
    /// conservation area (kerb.2), linear; null where the palette has none (RoadMarkingMesh keeps its granite).</summary>
    public static System.Numerics.Vector3? KerbColour(StreetPalette palette, string? borough, bool conservation)
    {
        var l = conservation && palette.Paint("kerb", 2, borough, null) is { Count: > 0 } heritage ? heritage : palette.Paint("kerb", 1, borough, null);
        if (l.Count == 0) return null;
        static float Lin(float c) => c <= 0.04045f ? c / 12.92f : MathF.Pow((c + 0.055f) / 1.055f, 2.4f);
        return new(Lin(l[0].R), Lin(l[0].G), Lin(l[0].B));
    }
    static readonly HashSet<string> Poles = ["eal", "hou", "rich", "wand", "lbhf"], Sockets = ["lbhf", "rbkc", "wcc"];

    /// <summary>The rules' candidates along one edge, each at its kerb point (half the width plus the kind's setback out from the
    /// centreline; Place snaps it to whichever kerb is nearest). Positions run along the edge's base road (BaseOffsetM), so a cut road's
    /// pieces continue its pitch.</summary>
    public static List<StreetItem> Edge(GraphEdge e, IReadOnlyList<StreetStretch> ctx, Rules rules)
    {
        var items = new List<StreetItem>();
        if (ctx.Count == 0 || rules == Rules.None || e.Points.Count < 2) return items;
        var line = new Walk(e.Points);
        var half = (e.WidthM > 0 ? e.WidthM : 7) / 2;
        var id = e.BaseId;
        void Add(string kind, double s, string side, double setback, StreetStretch c, string? st = null, double along = 0, string? v = null)
        {
            var (pe, pn, te, tn) = line.At(s - e.BaseOffsetM + along);
            var k = side == "r" ? 1 : -1;   // right of the points' order is (tn, -te)
            var off = half + setback;
            items.Add(new(kind, pe + k * tn * off, pn - k * te * off, B: c.B, Rc: c.Rc, St: st, Cons: c.Cons, V: v));
        }
        // the base road's metres this piece covers, and each rule's positions on a grid from a per-edge phase along it
        double s0 = e.BaseOffsetM, s1 = e.BaseOffsetM + line.Length;
        // (k: the grid index along the whole base road, for what alternates)
        IEnumerable<(double S, long K)> Grid(string rule, double pitch, double jitter = 0)
        {
            var phase = U(rule + ":phase", id) * pitch;
            for (var k = (long)Math.Floor((s0 - phase) / pitch) - 1; phase + (k - 1) * pitch < s1; k++)
            {
                var s = phase + k * pitch + (jitter > 0 ? (U(rule + ":j" + k, id) - 0.5) * jitter : 0);
                if (s >= s0 && s < s1) yield return (s, k);
            }
        }
        StreetStretch? Town(double s, string side) => At(ctx, s - e.BaseOffsetM, side) is { Frontage: not "park" } c ? c : null;

        if (rules.HasFlag(Rules.Lamps))
        {   // R-LAMP: pitch by road class; one side (the one with more frontage), staggered or opposite pairs by width
            var rc = ctx.GroupBy(c => c.Rc).MaxBy(g => g.Sum(c => c.S1 - c.S0))!.Key;
            var (lo, hi) = rc switch { "primary" or "trunk" => (35.0, 45.0), "secondary" or "tertiary" => (30.0, 35.0), _ => (28.0, 35.0) };
            var pitch = lo + (hi - lo) * U("lamp:pitch", id);
            var oneSide = ctx.Where(c => c.Frontage is "shop" or "residential" or "civic").GroupBy(c => c.Side)
                .OrderByDescending(g => g.Sum(c => c.S1 - c.S0)).ThenBy(g => g.Key).FirstOrDefault()?.Key ?? (U("lamp:side", id) < 0.5 ? "l" : "r");
            foreach (var (s, k) in Grid("lamp", pitch))
            {
                var sides = e.WidthM < 8 ? [oneSide] : e.WidthM <= 12 ? [k % 2 == 0 ? "l" : "r"] : new[] { "l", "r" };
                foreach (var side in sides)
                    if (Town(s, side) is { } c)
                    {
                        var setback = 0.5 + 0.3 * U("lamp:off", id);
                        var socket = c.Rc == "residential" && c.B is { } b && Sockets.Contains(b) && U("lamp:ev", s, k) < 1 / 6.0;
                        Add("lamp", s, side, setback, c, socket ? "socket" : null, v: WallLampWanted(c, e.WidthM) ? Wallable : null);
                    }
            }
        }
        foreach (var side in new[] { "l", "r" })
        {
            if (rules.HasFlag(Rules.Bins))
                foreach (var (s, _) in Grid("bin:" + side, 65, 30))   // R-BIN: 50-80 m on shop streets, every third on the rest (150-250 m)
                    if (Town(s, side) is { Frontage: not "blank" } c && (c.Frontage is "shop" or "civic" || U("bin:res", s, 0) < 0.33))
                        Add("bin", s, side, 0.6, c);
            if (!rules.HasFlag(Rules.Kit)) continue;
            foreach (var (s, _) in Grid("cab:" + side, 200, 100))   // R-CAB: 150-250 m, a pair 30 % of the time
                if (Town(s, side) is { Frontage: "shop" or "residential" } c)
                {
                    Add("cabinet", s, side, 2.2, c);
                    if (U("cab:pair", s, 0) < 0.3) Add("cabinet", s, side, 2.2, c, along: 1.2);
                }
            foreach (var (s, _) in Grid("hyd:" + side, 120, 60))   // R-HYD: a plate every 90-150 m
                if (Town(s, side) is { } c) Add("hydrant", s, side, 1.5, c);
            if (U("pole:side", id) < 0.5 == (side == "l"))   // R-POLE: one side, outer residential streets
                foreach (var (s, _) in Grid("pole", 50, 20))
                    if (Town(s, side) is { Rc: "residential", B: { } b } c && Poles.Contains(b)) Add("utility_pole", s, side, 0.5, c);
            foreach (var (s, _) in Grid("aboard:" + side, 8))   // R-SHOP: an A-board outside about 1 in 4 shop units
                if (Town(s, side) is { Frontage: "shop" } c && U("aboard", s, side == "l" ? 1 : 2) < 0.25) Add("a_board", s, side, 2.0, c);
            if (Hvm(e.RoadName))   // R-HVM: bollards every 1.4 m along the kerb, an anti-ram planter in place of every 11th-18th
                foreach (var (s, k) in Grid("hvm:" + side, HvmPitchM))
                    if (Town(s, side) is { } c)
                        if (k % (11 + (long)(U("hvm:every" + side, id) * 7)) == 0) Add("hvm_planter", s, side, 0.9, c);
                        else Add("hvm_bollard", s, side, 0.6, c);
        }
        return items;
    }

    /// <summary>R-COMMERCIAL: one to three 1100 L eurobins 4-10 m into a side street, at its kerb, where it leaves a shop stretch of a
    /// network road. <paramref name="sideStreets"/>: the chunk's non-ridden roads (BNG polylines, half widths).</summary>
    public static List<StreetItem> Eurobins(IEnumerable<(double[][] Points, double HalfM)> sideStreets, IEnumerable<GraphEdge> edges,
        Func<GraphEdge, IReadOnlyList<StreetStretch>> context)
    {
        var items = new List<StreetItem>();
        var network = edges.Select(e => (Edge: e, Walk: new Walk(e.Points))).ToList();
        foreach (var (pts, halfM) in sideStreets)
        {
            if (pts.Length < 2) continue;
            foreach (var atEnd in new[] { false, true })
            {
                var p = atEnd ? pts[^1] : pts[0];
                var hit = network.Select(x => (x.Edge, x.Walk, Near: x.Walk.Nearest(p[0], p[1])))
                    .Where(x => x.Near.D <= x.Edge.WidthM / 2 + halfM + 2).OrderBy(x => x.Near.D).FirstOrDefault();
                if (hit.Edge is null) continue;
                var side = hit.Near.Side;
                if (At(context(hit.Edge), hit.Near.S, side) is not { Frontage: "shop" } c) continue;
                var into = new Walk([.. (atEnd ? pts.Reverse() : pts).Select(q => new TrackSample(q[0], q[1], 0, 0, 0, 0, "", 0, 1))]);
                var count = 1 + (int)(U("eurobin:n", p[0], p[1]) * 3);
                var k = U("eurobin:side", p[0], p[1]) < 0.5 ? 1 : -1;
                // metres into the side street past the main road's kerb and the side street's own footway (OSM starts it on the
                // main road's centreline: 4 m from there is still on the main carriageway)
                var kerb = Math.Max(0, hit.Edge.WidthM / 2 - hit.Near.D) + halfM + 2;
                for (var i = 0; i < count; i++)
                {
                    var s = kerb + 4 + 6 * U("eurobin:s" + i, p[0], p[1]);
                    if (s > into.Length) break;
                    var (e0, n0, te, tn) = into.At(s);
                    items.Add(new("eurobin", e0 + k * tn * (halfM + 0.9), n0 - k * te * (halfM + 0.9), B: c.B, Rc: c.Rc));
                }
            }
        }
        return items;
    }

    /// <summary>OSM items the rules expand: a supermarket's trolleys (a nested row outside, its bay in the adjoining car park), a signal
    /// head's face from its approach (it looks back along the traffic, brg + pi). The rest pass as they are.</summary>
    public static IEnumerable<StreetItem> Expand(IEnumerable<StreetItem> osm)
    {
        foreach (var i in osm)
            switch (i.K)
            {
                case "supermarket":
                    yield return i with { K = "trolley_row" };
                    if (i.Parking is [var pe, var pn, ..]) yield return i with { K = "trolley_bay", E = pe, N = pn };
                    break;
                case "signal" when i.Face is null && i.Brg is { } brg:
                    yield return i with { Face = brg + Math.PI };
                    break;
                default:
                    yield return i;
                    break;
            }
    }

    /// <summary>OSM's items win: a rule's candidate within its kind's spacing of a mapped item of the same family (a litter bin by a
    /// mapped waste basket, a hydrant plate by a mapped hydrant) is left out, and a rule lamp wherever OSM maps the street's lamps
    /// (OsmLampsPer within OsmLampReachM: highway=street_lamp's own positions light it).</summary>
    public static IEnumerable<StreetItem> OsmWins(IEnumerable<StreetItem> rule, IReadOnlyList<StreetItem> osm)
    {
        static string Group(string k) => k switch { "waste_basket" => "bin", "bollard" => "hvm_bollard", _ => k };
        var mapped = osm.GroupBy(i => Group(i.K)).ToDictionary(g => g.Key, g => g.ToList());
        var lamps = mapped.GetValueOrDefault("lamp") ?? [];
        return rule.Where(r => !(mapped.TryGetValue(Group(r.K), out var l)
            && l.Any(o => double.Hypot(o.E - r.E, o.N - r.N) < StreetFurniture.Spec(r.K).GapM))
            && !(r.K == "lamp" && lamps.Count(o => double.Hypot(o.E - r.E, o.N - r.N) < OsmLampReachM) >= OsmLampsPer));
    }

    /// <summary>R-PGR: pedestrian guard rail at the corners of a signalised junction (a signal item within 30 m of the node) on primary and
    /// trunk roads: on each side of each such road a run 6-20 m long, starting 1 m past the junction's mouth (the widest road's half width
    /// and 4 m), 0.45 m behind the kerb; 60 % of the runs kept (much was taken out after 2010). Boundary runs (t guard-rail, src rule:pgr),
    /// cut into sections and kept out of the lanes as any boundary (BoundarySections).</summary>
    public static List<BoundaryRun> GuardRails(IReadOnlyCollection<GraphEdge> edges, IEnumerable<StreetItem> signals,
        Func<GraphEdge, IReadOnlyList<StreetStretch>> context)
    {
        var runs = new List<BoundaryRun>();
        var heads = signals.Where(s => s.K == "signal").Select(s => (s.E, s.N)).ToList();
        if (heads.Count == 0) return runs;
        var ends = new Dictionary<string, List<(GraphEdge E, bool AtTo)>>();
        foreach (var e in edges)
            foreach (var (node, atTo) in new[] { (e.From, false), (e.To, true) })
            {
                if (!ends.TryGetValue(node, out var l)) ends[node] = l = [];
                l.Add((e, atTo));
            }
        foreach (var (node, at) in ends)
        {
            if (at.Count < 2) continue;   // a road's end, not a junction
            var p = at[0].AtTo ? at[0].E.Points[^1] : at[0].E.Points[0];
            if (!heads.Any(h => double.Hypot(h.E - p.E, h.N - p.N) < 30)) continue;
            var mouth = at.Max(x => x.E.WidthM) / 2 + 4 + 1;
            foreach (var (e, atTo) in at)
            {
                var walk = new Walk(e.Points);
                var ctx = context(e);
                foreach (var side in new[] { "l", "r" })
                {
                    var from = atTo ? walk.Length - mouth : mouth;   // metres along the edge at the run's junction end
                    if (from < 0 || from > walk.Length || At(ctx, from, side) is not { Rc: "primary" or "trunk" }) continue;
                    var key = $"pgr:{e.Id}:{side}:{(atTo ? "to" : "from")}";
                    if (U(key, node) >= 0.6) continue;
                    var len = Math.Min(6 + 14 * U(key + ":len", node), atTo ? from : walk.Length - from);
                    var k = side == "r" ? 1 : -1;   // the side as seen along the edge's own points
                    var off = (e.WidthM > 0 ? e.WidthM : 7) / 2 + PgrSetbackM;
                    var pts = new List<double[]>();
                    for (int i = 0, count = (int)Math.Ceiling(len / 2); i <= count && count > 0; i++)
                    {
                        var s = atTo ? from - len * i / count : from + len * i / count;
                        var (pe, pn, te, tn) = walk.At(s);
                        pts.Add([pe + k * tn * off, pn - k * te * off, walk.H(s)]);
                    }
                    if (pts.Count >= 2) runs.Add(new("guard-rail", 0, [.. pts], "rule:pgr"));
                }
            }
        }
        return runs;
    }

    /// <summary>A polyline walked by arc length: the point and unit direction at s (clamped to its ends), its length, its height, and
    /// the nearest point's s and side (l or r) to a spot.</summary>
    sealed class Walk
    {
        readonly IReadOnlyList<TrackSample> _p;
        readonly double[] _cum;
        public double Length => _cum[^1];

        public Walk(IReadOnlyList<TrackSample> p)
        {
            _p = p; _cum = new double[p.Count];
            for (var i = 1; i < p.Count; i++) _cum[i] = _cum[i - 1] + double.Hypot(p[i].E - p[i - 1].E, p[i].N - p[i - 1].N);
        }

        int Seg(double s)
        {
            var k = Array.BinarySearch(_cum, s);
            return Math.Clamp(k < 0 ? ~k - 1 : k, 0, _p.Count - 2);
        }

        public (double E, double N, double Te, double Tn) At(double s)
        {
            var i = Seg(s);
            var (a, b) = (_p[i], _p[i + 1]);
            var len = Math.Max(_cum[i + 1] - _cum[i], 1e-9);
            var t = Math.Clamp((s - _cum[i]) / len, 0, 1);
            return (a.E + (b.E - a.E) * t, a.N + (b.N - a.N) * t, (b.E - a.E) / len, (b.N - a.N) / len);
        }

        public double H(double s)
        {
            var i = Seg(s);
            var t = Math.Clamp((s - _cum[i]) / Math.Max(_cum[i + 1] - _cum[i], 1e-9), 0, 1);
            return _p[i].H + (_p[i + 1].H - _p[i].H) * t;
        }

        public (double S, double D, string Side) Nearest(double e, double n)
        {
            var best = (S: 0.0, D: double.MaxValue, Side: "r");
            for (var i = 0; i + 1 < _p.Count; i++)
            {
                double ae = _p[i].E, an = _p[i].N, de = _p[i + 1].E - ae, dn = _p[i + 1].N - an, len2 = de * de + dn * dn;
                var t = len2 < 1e-12 ? 0 : Math.Clamp(((e - ae) * de + (n - an) * dn) / len2, 0, 1);
                var d = double.Hypot(e - ae - de * t, n - an - dn * t);
                if (d < best.D) best = (_cum[i] + t * Math.Sqrt(len2), d, (e - ae) * dn - (n - an) * de >= 0 ? "r" : "l");
            }
            return best;
        }
    }
}
