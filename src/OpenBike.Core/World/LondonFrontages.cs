namespace OpenBike.Core.World;

public enum LondonBay
{
    BrickShop,
    StoneArch,
    DepartmentStore,
    BrickRetail,
    CurtainWall,
    Townhouse,
    OrielTerrace,
    BalconyRetail,
    NashTerrace,
    ParkMansion,
    CarltonTerrace,
    CarltonPavilion,
    AdmiraltyOffice,
    Mews,
    TudorCourt,
    StockGrocer,
    EdwardianBay,
    TerracottaRetail,
    NarrowTownhouse,
    IonicStore,
    MansionHotel,
    MansionBlock,
    LowShop,
    WestHouse,
    Parade,

    // W5 albert-bridge
    PutneyParade,
    RiversideBlock,
    RedMansion,

    // W5 barnes
    CastelnauVilla,
    BarnesVillage,
    BushTerrace,

    // W5 richmond
    RichmondParade,
    RichmondGeorgian,
    KewRoadVilla,

    // W5 albert-hall
    ChiswickParade,
    KensingtonTerrace,

    // W5 ealing-broadway-trafalgar-square

    // W5 task-10 (R1, R2)
    // W5 palace-limehouse (R1)
    CableTerrace,
    StepneyWalkup,
    StepneyDeck,

    // W5 palace-tottenham-court-road
    CharingCrossRoad,
    CoventGardenShop,

    // W5 task-11 (R3)
    PimlicoParade,
    GrosvenorGardens,

    // W5 task-12 (R4, R5)

}

/// <summary>A fitted wall; Roof: its building's roofline when facades.json knows the building (F2), else null. Backdrop: a wall on
/// one of F2's streets beyond the ridden district, which keeps to its roofline's first elevation (fewer batches off the route).
/// Elevation: a wall sourced one by one keeps this elevation (frontages.json index) whatever Appearance would roll. Height: the height
/// above the building's base its elevation fits to, where not the building's (ShellHeight).</summary>
public readonly record struct LondonWall(int Index, LondonBay Bay, double East, double North,
    double OutEast, double OutNorth, double Width, int Count, LondonRoof? Roof = null, bool Backdrop = false, int? Elevation = null,
    double? Height = null, string? Street = null);

/// <summary>F1's lead-dome corner turret: its drum's centre (BNG) on the building's roofline and the way it faces (out along the
/// corner's bisector).</summary>
public readonly record struct LondonTurret(double East, double North, double OutEast, double OutNorth);

/// <summary>One bay as FrontageDressing draws it (LondonFrontages.Looks): its family, elevation (frontages.json index), paint, its
/// unit's sign-atlas row (0-63) and display; Lettered: its fascia reads the name, else it is a plain board.</summary>
public readonly record struct LondonBayLook(LondonBay Bay, int Variant, uint Paint, int SignRow, uint Display, bool Lettered);

/// <summary>Fits sourced architectural bays to the road-facing walls of existing BNG building footprints.</summary>
public sealed class LondonFrontages
{
    // A chunk knows every road in the network. Reject distant runs before testing individual points
    // against each wall, preserving the original ordering for equally close streets.
    readonly record struct RoadRun(string Id, double Width, double[][] Points, string Name)
    {
        readonly double _minE = Points.Min(p => p[0]), _maxE = Points.Max(p => p[0]);
        readonly double _minN = Points.Min(p => p[1]), _maxN = Points.Max(p => p[1]);

        public bool Near(double e, double n, double reach) =>
            e >= _minE - reach && e <= _maxE + reach && n >= _minN - reach && n <= _maxN + reach;
    }

    readonly RoadRun[] _roads;
    readonly LineIndex _routeViews = new();
    readonly LineIndex _access = new();
    readonly LineIndex _streets = new();   // every carriageway the chunk knows: does a corner block's side wall face a street?
    readonly LondonFacadeData? _facades;
    readonly Dictionary<LondonBay, FrontageFamily>? _kit;

    /// <summary>facades: the area's facades.json (F2). With it, the streets LondonFacades styles get frontages along their whole
    /// length and their buildings' bays follow the building's own tags. kit: frontages.json's families; with it (M12) a family must
    /// fit its building's height and storeys (Fits), else a taller or lower one of its character stands in, else the nearest in height.</summary>
    public LondonFrontages(IEnumerable<GraphEdge> edges, IEnumerable<Road>? sideStreets = null, LondonFacadeData? facades = null,
        IEnumerable<FrontageFamily>? kit = null)
    {
        _facades = facades;
        _kit = kit?.ToDictionary(f => f.Bay);
        var all = edges.ToArray();
        foreach (var e in all)
            _routeViews.Add(e.Points.Select(p => new[] { p.E, p.N, p.H }).ToArray(), Math.Max(4, e.WidthM) / 2);
        // The rides' roads (worldbuild rides.py) on a street with a profile (LondonFacades) are fronted as the main roads are.
        var main = all.Where(e => IsRoad(e.Id) || !IsParkFrontage(e.Id) && e.BaseId != "the-mall" && LondonFacades.IsStyledStreet(e.RoadName))
            .Select(e => (Id: e.BaseId, e.WidthM, e.Points.Select(p => new[] { p.E, p.N, p.H }).ToArray(), e.RoadName)).ToArray();
        var district = new LineIndex();
        foreach (var road in main) district.Add(road.Item3, 0);
        var side = (sideStreets ?? []).Where(r => r.WidthM >= 5 && !string.IsNullOrEmpty(r.Name));
        foreach (var e in all) _streets.Add(e.Points.Select(p => new[] { p.E, p.N }).ToArray(), e.WidthM / 2);
        foreach (var r in sideStreets ?? [])
            (r.WidthM >= 5 && !string.IsNullOrEmpty(r.Name) ? _streets : _access).Add(r.Points, r.WidthM / 2);
        var park = all.Where(e => IsParkFrontage(e.Id) || e.BaseId == "the-mall")
            .Select(e => (Id: e.BaseId, e.WidthM, e.Points.Where((_, i) => i % 4 == 0)
                .Select(p => new[] { p.E, p.N, p.H }).ToArray(), e.RoadName));
        // With facades.json, F2's streets beyond the district are a backdrop: only their own buildings get frontages there.
        var backdrop = facades is null ? [] : side.Where(r => LondonFacades.IsFittedStreet(r.Name))
            .Select(r => (Backdrop, r.WidthM, r.Points.Where(p => !district.Near(p[0], p[1], 58)).ToArray(), r.Name));
        (string Id, double Width, double[][] Points, string Name)[] roads = [.. main, .. park, .. side.Select(r => ("side-street", r.WidthM, r.Points
            .Where(p => district.Near(p[0], p[1], 58)).ToArray(), r.Name)), .. backdrop];
        _roads = [.. roads.SelectMany(r => r.Points.Chunk(64).Select(p => new RoadRun(r.Id, r.Width, p, r.Name)))];
    }

    public bool NearRoute(double e, double n, double distance) => _routeViews.Near(e, n, distance);
    public bool GardenClear(double e, double n, double distance) => !_streets.Near(e, n, distance) && !_access.Near(e,n,distance);

    const string Backdrop = "backdrop";

    public static bool IsRoad(string id) => RoadGraph.BaseId(id) is "baker-street" or "orchard-street" or "oxford-street"
        or "oxford-selfridges" or "oxford-circus" or "oxford-street-b" or "coventry-street" or "piccadilly-east" or "bayswater-marble-arch"
        or "ealing-broadway" or "uxbridge-road-west" or "acton-high-street" or "the-vale" or "uxbridge-road-east"
        or "holland-park-roundabout" or "holland-park-avenue" or "notting-hill-gate" or "bayswater-road"
        or "bayswater-east" or "regent-street" or "pall-mall" or "portland-place";

    /// <summary>Seat a single bay or continuous shopfront at its doors. Long walls can climb several
    /// metres, so sample along the threshold and preserve the surveyed roof when lifting the front.</summary>
    public static double Threshold(Building building, Func<double, double, double> ground, double e, double n,
        double outE, double outN, double width)
    {
        var half = Math.Max(0, width * .5 - .45);
        var steps = Math.Max(1, (int)Math.Ceiling(half / 1.5));
        e += .35 * outE;
        n += .35 * outN;
        double centre = ground(e, n), pavement = centre;
        for (int i = 1; i <= steps; i++)
        {
            double along = half * i / steps;
            pavement = Math.Max(pavement, ground(e - along * outN, n + along * outE));
            pavement = Math.Max(pavement, ground(e + along * outN, n - along * outE));
        }
        // Clear the flags and mapped paths without suspending a doorway over a steep cross street.
        return Math.Clamp(Math.Min(centre + .45, pavement + .07), building.BaseH - .5, HighestThreshold(building));
    }

    static double HighestThreshold(Building b) => b.BaseH + Math.Min(b.HeightM * .5, Math.Max(0, b.HeightM - 3));

    // A retaining wall or a building below a bridge can have its roof below the street.
    // Keep the solid shell there instead of cutting in a buried doorway.
    public static bool CanFitDoors(Building b, LondonWall wall, Func<double, double, double> ground, double threshold, out bool stepped)
    {
        stepped = false;
        double width = wall.Width / wall.Count;
        for (int i = 0; i < wall.Count; i++)
        {
            double shift = (i + .5 - wall.Count * .5) * width;
            double e = wall.East + .35 * wall.OutEast + shift * wall.OutNorth;
            double n = wall.North + .35 * wall.OutNorth - shift * wall.OutEast;
            // Test the full entrance, including the uphill jamb on a cross street. A bay may only rise
            // 45 cm above its centre before its downhill end would float.
            var centre = ground(e, n);
            var limit = Math.Min(HighestThreshold(b), centre + .45);
            for (int j = -4; j <= 4; j++)
            {
                var along = j * width * .1;
                var level = j == 0 ? centre : ground(e + along * wall.OutNorth, n - along * wall.OutEast);
                if (level > limit + .15) return false;
                if (level > threshold + .2) stepped = true;
            }
        }
        return true;
    }

    static bool IsParkFrontage(string id) =>
        RoadGraph.BaseId(id) is "outer-circle-1" or "outer-circle-2" or "outer-circle-3" or "park-lane" or "marble-arch" or "charing-cross";

    public IEnumerable<LondonWall> Walls(Building building)
    {
        var ring = building.Footprint;
        if (ring.Length < 3 || building.HeightM is < 2.6 or > 42) yield break;
        var local = LocalDistricts.At(ring[0][0], ring[0][1]);
        if (local is null && building.HeightM < 4.7) yield break;
        var centreE = ring.Average(p => p[0]);
        var centreN = ring.Average(p => p[1]);
        var primaryWall = Enumerable.Range(0, ring.Length).MaxBy(i =>
            double.Hypot(ring[i][0] - ring[(i + 1) % ring.Length][0], ring[i][1] - ring[(i + 1) % ring.Length][1]));
        var tags = _facades?.Tags(building.Id);
        var masonry = LondonArchitecture.For(building, centreE, centreN, tags).Masonry;
        var styled = LondonFacades.IsStyledStreet(tags?.Street);
        var seed = AppearanceSeed(building.Id);
        var shop = LondonFacades.Shopfront(tags, seed);
        // A building sourced one by one (NamedBay, Sourced) keeps the elevations it was sourced with: no roofline from the data.
        LondonRoof? roof = tags is null || NamedBay(building, 0, double.MaxValue) is not null || Sourced(building.Id) is not null
            ? null : LondonFacades.Roof(tags, masonry, seed);
        var area = Area(ring);
        if (Math.Abs(area) < 1) yield break;
        var winding = Math.Sign(area);
        var sourced = Sourced(building.Id);
        // Wave G review: the Nash terrace steps down to the coach-house mews (Fits) only for a mews building: not a house, villa or
        // terrace OSM maps, not a named building, not on the Outer Circle (Ionic Villa, Chester Terrace's block on Chester Gate). By the
        // building's tags, not the road a wall faces: a mews behind the terraces has walls facing the Outer Circle 40-78 m off.
        var mews = tags?.Use is not ("house" or "detached" or "terrace") && string.IsNullOrEmpty(building.Name)
            && tags?.Street != "Outer Circle";
        for (var i = 0; i < ring.Length; i++)
        {
            var a = ring[i];
            var b = ring[(i + 1) % ring.Length];
            var de = b[0] - a[0];
            var dn = b[1] - a[1];
            var width = double.Hypot(de, dn);
            if (width < 2.85) continue;
            var east = (a[0] + b[0]) / 2;
            var north = (a[1] + b[1]) / 2;
            var outEast = winding * dn / width;
            var outNorth = -winding * de / width;
            // M12: Selfridges (NHLE 1357436) wears its own elevation on its Oxford Street, Orchard Street and Duke Street fronts (not
            // the north side), at the list entry's rhythm (21 bays on Oxford Street), fitted to its LiDAR eaves and balustrade.
            if (sourced == LondonBay.IonicStore)
            {
                if (width >= 20 && outNorth < .5)
                    yield return new(i, LondonBay.IonicStore, east, north, outEast, outNorth, width, Math.Max(1, (int)Math.Round(width / IonicPitch)),
                        Elevation: 0, Height: ShellHeight(building, tags));
                continue;
            }
            var road = Facing(east, north, outEast, outNorth, building.BaseH, building.HeightM, width, building.Style == "nash_stucco", out var street);
            // Off a fitted street a backdrop street is not this wall's: fall back to the road it faced before F2.
            if (road == Backdrop && !LondonFacades.IsFittedStreet(tags?.Street))
                road = Facing(east, north, outEast, outNorth, building.BaseH, building.HeightM, width, building.Style == "nash_stucco", out street,
                    backdrops: false);
            if (local is not null && road is not null &&
                local.Style(building, tags, road, east, north, width, seed) is { } fit &&
                (_kit is null || _kit.ContainsKey(fit.Bay)))
            {
                yield return new(i, fit.Bay, east, north, outEast, outNorth, width,
                    Math.Clamp((int)Math.Round(width / fit.Pitch), 1, 25), Elevation: fit.Elevation, Street: street);
                continue;
            }
            // W5: outside west, a low building its district's Style leaves keeps the pre-district rule (no wall), not a squashed mews.
            if (local is { LowByStyleOnly: true } && building.HeightM < 4.7) continue;
            var bay = NamedBay(building, outNorth, width);
            if (bay is null && road is not null && width >= 3.6 && building.HeightM is >= 4.7 and < 8 &&
                WestElevation.District(street, east, north) is not null &&
                tags?.Use is not ("garage" or "garages" or "shed" or "industrial" or "church"))
                bay = shop ? LondonBay.LowShop : LondonBay.Townhouse;
            if (bay is null && road is not null && RoadGraph.BaseId(road) == "the-mall" && masonry != LondonMasonry.Service &&
                building.HeightM >= 8 && (width >= 8 || i == primaryWall))
                bay = ResidentialBay(masonry, building);
            if (bay is null && building.HeightM >= 8 && (road is null || RoadGraph.BaseId(road) != "the-mall"))
                bay = road is null ? DistrictWall(building, east, north, width) is { } district
                        ? styled ? LondonFacades.Bay(tags, masonry, shop, building.HeightM, seed) : district : null
                    : Sourced(building.Id) ?? (styled ? LondonFacades.Bay(tags, masonry, shop, building.HeightM, seed) : Pick(building, road, north));
            if (bay is null && masonry == LondonMasonry.Mews && width >= 3.8 && road == "side-street")
                bay = LondonBay.Mews;
            if (bay is null && i == primaryWall && !_routeViews.Near(east, north, 1.65) &&
                _routeViews.Near(east + outEast * 13, north + outNorth * 13, 27) &&
                (building.HeightM >= 8 || masonry == LondonMasonry.Mews && width >= 3.8))
                bay = ResidentialBay(masonry, building);
            if (bay is not { } picked) continue;
            // Carlton House Terrace's Mall front (Grade I, NHLE 1209780/1209794) is Nash's own elevation: the cast-iron Doric colonnade,
            // the giant order and the balustrade of carlton-terrace (variant 0). Clubland's parapets (M12) keep to the balconied
            // palazzo (variant 1), not Nash's Mall front.
            var named = NamedBay(building, outNorth, width);
            var clubland = LondonFacades.IsClubland(tags?.Street);
            int? pinned = picked != LondonBay.CarltonTerrace ? null : named == LondonBay.CarltonTerrace ? 0
                : roof == LondonRoof.Parapet && clubland ? 1 : null;
            // M12: a front sourced one by one keeps its family; any other fits its building as best its character can (Fits).
            var (style, elevation) = sourced is not null || named is not null ? (picked, pinned)
                : Fits(picked, pinned, roof, road == Backdrop, building.HeightM, tags, clubland, masonry, mews);
            // Wave G: the hotel's two elevations of a roofline differ by their ground floor, not their height: the shop podium where the
            // wall has shopfronts, else the hotel or mansion entrance. By the street the wall faces (its address's where it faces none):
            // the Oxford Street front of osm-200228189, its address North Row, had lost its three shops to the entrance floor.
            if (style == LondonBay.MansionHotel)
                elevation = (elevation ?? (roof == LondonRoof.Mansard ? 2 : 0)) & ~1 | (LondonFacades.Shopfront(tags, seed, street) ? 0 : 1);
            var expectedWidth = style switch
            {
                LondonBay.DepartmentStore => 6.6,
                LondonBay.NashTerrace => 4.65,
                LondonBay.ParkMansion => 5.3,
                LondonBay.BalconyRetail => 6.1,
                LondonBay.OrielTerrace => 4.9,
                LondonBay.StoneArch or LondonBay.BrickRetail => 5.2,
                LondonBay.CurtainWall => 5,
                LondonBay.CarltonTerrace => 4.2,
                LondonBay.AdmiraltyOffice => 6,
                LondonBay.Mews => 4.35,
                LondonBay.TudorCourt => 4.6,
                LondonBay.StockGrocer => 5.15,
                LondonBay.EdwardianBay => 5.32,
                LondonBay.TerracottaRetail => 6.48,
                LondonBay.Townhouse => 7.2,   // E8: one terrace house a module, three windows wide (Gloucester Place's 7.3 m plots)
                LondonBay.NarrowTownhouse => NarrowWidth,
                LondonBay.IonicStore => IonicPitch,
                LondonBay.MansionHotel => 6,
                LondonBay.MansionBlock => 6.4,
                LondonBay.LowShop => 5,
                _ => 4.5,
            };
            var count = Math.Clamp((int)Math.Round(width / expectedWidth), 1, 25);
            // M12: a house narrower than 0.65 of the townhouse (4.7 m) is the two-window house, not the three-window one squeezed.
            if (style == LondonBay.Townhouse && width / count < .65 * expectedWidth && (_kit is null || _kit.ContainsKey(LondonBay.NarrowTownhouse)))
                (style, count) = (LondonBay.NarrowTownhouse, Math.Max(1, (int)Math.Round(width / NarrowWidth)));
            yield return new(i, style, east, north, outEast, outNorth, width, count, LondonFacades.HasRoofline(style) ? roof : null,
                road == Backdrop, elevation, Street: named is null && sourced is null ? street : null);
        }
    }

    /// <summary>Selfridges' bay (oxford-ionic-store): its Oxford Street front's 21 listed bays over OSM's 155 m.</summary>
    public const double IonicPitch = 155.0 / 21;
    /// <summary>The Ionic store's balustrade above its eaves (frontages.json: height less eaves).</summary>
    public const double IonicParapet = 1.04;
    const double NarrowWidth = 4.42;   // the two-window house (NarrowTownhouse)

    /// <summary>The height above its base a building's shell stands to: OSM's (levels x 3.2 m, Buildings), but Selfridges stands to
    /// its LiDAR eaves and balustrade (OSM's six levels understate its tall storeys) with the fronts fitted to it.</summary>
    public static double ShellHeight(Building b, FacadeTags? tags) =>
        Sourced(b.Id) == LondonBay.IonicStore && tags?.Eaves is { } eaves ? Math.Max(b.HeightM, eaves + IonicParapet) : b.HeightM;

    // M12: the family of the same character a step taller or lower, tried in turn when a family does not fit its building. Wave G:
    // the two-storey shop below the brick shops, the Portland-stone hotel above the stone shops and mansions (before the palazzo, which
    // is Clubland's character, not Park Lane's or Piccadilly's), the red-brick mansion block above the houses and offices, the mews below
    // the Nash terrace (only on a mews: Fits).
    static LondonBay[] Alternatives(LondonBay bay) => bay switch
    {
        LondonBay.BrickShop or LondonBay.StockGrocer or LondonBay.OrielTerrace => [LondonBay.BrickRetail, LondonBay.LowShop],
        LondonBay.BrickRetail or LondonBay.TerracottaRetail => [LondonBay.BrickShop, LondonBay.LowShop],
        LondonBay.LowShop => [LondonBay.BrickShop],
        LondonBay.StoneArch => [LondonBay.BalconyRetail, LondonBay.MansionHotel],
        LondonBay.BalconyRetail or LondonBay.DepartmentStore => [LondonBay.StoneArch, LondonBay.MansionHotel],
        LondonBay.Townhouse => [LondonBay.MansionBlock, LondonBay.AdmiraltyOffice],
        LondonBay.EdwardianBay => [LondonBay.MansionBlock, LondonBay.AdmiraltyOffice],
        LondonBay.AdmiraltyOffice => [LondonBay.EdwardianBay, LondonBay.MansionBlock],
        LondonBay.MansionBlock => [LondonBay.EdwardianBay, LondonBay.AdmiraltyOffice],
        LondonBay.NashTerrace => [LondonBay.ParkMansion, LondonBay.MansionHotel, LondonBay.Mews],
        LondonBay.ParkMansion => [LondonBay.MansionHotel, LondonBay.CarltonTerrace, LondonBay.NashTerrace],
        LondonBay.CarltonTerrace => [LondonBay.ParkMansion, LondonBay.MansionHotel],
        LondonBay.MansionHotel => [LondonBay.ParkMansion, LondonBay.CarltonTerrace],
        _ => [],
    };

    // 0.17: the stone family of a brick family's use (house or office: the mansion; shop: the stone arcade), for a stone building
    // whose brick family fits no height (Fits).
    static LondonBay? InStone(LondonBay bay) => bay switch
    {
        LondonBay.Townhouse or LondonBay.NarrowTownhouse or LondonBay.EdwardianBay or LondonBay.AdmiraltyOffice
            or LondonBay.MansionBlock => LondonBay.ParkMansion,
        LondonBay.BrickShop or LondonBay.BrickRetail or LondonBay.StockGrocer or LondonBay.OrielTerrace or LondonBay.TerracottaRetail
            or LondonBay.LowShop => LondonBay.StoneArch,
        _ => null,
    };

    /// <summary>M12: the family a front takes so its modules are not stretched or squashed past a storey, and (wave G) the elevation it
    /// is pinned to, if any. A family fits when the elevations its wall may draw (the pinned one, else its roofline's pair, a backdrop's
    /// first, else all four: Appearance) fit the building's height within 0.55-1.33 and their storeys are within one of OSM's
    /// building:levels, else of the LiDAR eaves measured in their own storeys; where only some of them fit, the wall is pinned to the
    /// first that does. Tried in turn: for a Portland-stone building given a brick family the stone family of its use and its
    /// alternatives (InStone: the mansion, or the stone arcade), then the picked family and (not in Clubland) its alternatives (the mews
    /// only for a mews building, Walls' mews), first on height and storeys, then on height alone; else the elevation nearest its height,
    /// stretched or squashed (0.17: The Cumberland at Marble Arch, 33 m, lost every front to the bare shell, far worse than its front a
    /// storey off, as 0.16 had it), for a stone building among the stone families only (the mansion, the Portland-stone hotel, the
    /// palazzo and the Nash stucco terrace, or the stone arcade, the balconied retail and the hotel), in Clubland among its own family and
    /// the hotel, pinned to that elevation where the others stand further off. Without the kit, or for the families with fixed heights
    /// (the Tudor court, the pavilions), the picked family.</summary>
    (LondonBay Bay, int? Elevation) Fits(LondonBay picked, int? pinned, LondonRoof? roof, bool backdrop, double height, FacadeTags? tags,
        bool clubland, LondonMasonry masonry, bool mews)
    {
        if (_kit is null || picked is LondonBay.TudorCourt or LondonBay.CarltonPavilion) return (picked, pinned);
        var stone = masonry == LondonMasonry.Stone && !clubland ? InStone(picked) : null;
        LondonBay[] own = clubland ? [picked] : [picked, .. Alternatives(picked).Where(b => mews || b != LondonBay.Mews)];
        LondonBay[] candidates = [.. (stone is { } s ? [s, .. Alternatives(s)] : Array.Empty<LondonBay>()).Concat(own).Distinct()
            .Where(_kit.ContainsKey)];
        int? Pin(LondonBay bay) => bay == picked ? pinned : null;
        int[] Drawn(LondonBay bay) => Pin(bay) is { } p ? [p]
            : roof is { } r && LondonFacades.HasRoofline(bay)
                ? (r == LondonRoof.Mansard ? 2 : 0) is var first && backdrop ? [first] : [first, first + 1]
            : [.. Enumerable.Range(0, _kit[bay].Files.Count)];
        double Ratio(LondonBay bay, int i) => height / _kit[bay].Files[i].Height;
        bool Height(LondonBay bay, int i) => Ratio(bay, i) is >= .55 and <= 1.33;
        bool Storeys(LondonBay bay, int i)
        {
            var f = _kit[bay].Files[i];
            if (f.Storeys <= 0) return true;
            if (tags?.Levels is { } levels) return Math.Abs(levels - f.Storeys) <= 1;
            var rows = f.Storeys - (f.Roof == "mansard" ? 1 : 0);
            return tags?.Eaves is not { } eaves || f.Eaves <= 0 || Math.Abs(eaves * rows / f.Eaves - rows) <= 1;
        }
        foreach (var storeys in new[] { true, false })
            foreach (var bay in candidates)
            {
                var drawn = Drawn(bay);
                var fit = drawn.Where(i => Height(bay, i) && (!storeys || Storeys(bay, i))).ToArray();
                if (fit.Length == drawn.Length) return (bay, Pin(bay));
                if (fit.Length > 0) return (bay, fit[0]);
            }
        if (stone is { } st) candidates = [.. new[] { st }.Concat(Alternatives(st)).Where(_kit.ContainsKey)];
        // Clubland keeps its palazzi and arcades, but a block none fits is (wave G) the Portland-stone hotel where that is nearer.
        else if (clubland) candidates = [.. candidates.Append(LondonBay.MansionHotel).Distinct().Where(_kit.ContainsKey)];
        if (candidates.Length == 0) return (picked, pinned);
        var (best, at) = candidates.SelectMany(b => Drawn(b).Select(i => (b, i))).MinBy(x => Math.Abs(Math.Log(Ratio(x.b, x.i))));
        var spread = Drawn(best).Any(i => Math.Abs(Math.Log(Ratio(best, i) / Ratio(best, at))) > .01);
        return (best, spread ? at : Pin(best));
    }

    // The Edwardian store and office families whose corner blocks carry lead domes (stone, red brick and terracotta).
    static readonly HashSet<LondonBay> Domed = [LondonBay.DepartmentStore, LondonBay.StoneArch, LondonBay.BrickRetail, LondonBay.BalconyRetail,
        LondonBay.TerracottaRetail, LondonBay.AdmiraltyOffice, LondonBay.ParkMansion, LondonBay.EdwardianBay];

    /// <summary>F1's lead-dome corner turrets of a building and its fitted walls: where a front (6 m or wider) of a domed building
    /// (LondonFacades.Domed, 16 m or taller, not sourced one by one) in a domed family turns, past a canted corner up to 5 m, by 55-125
    /// degrees round an outside corner into a side wall that faces a street, the drum of the given radius stands on the corner's
    /// bisector just behind every wall. At most two a building, at its widest fronts.</summary>
    public IEnumerable<LondonTurret> Turrets(Building building, IReadOnlyList<LondonWall> walls, double radius)
    {
        var tags = _facades?.Tags(building.Id);
        if (building.HeightM < 16 || !LondonFacades.Domed(tags, AppearanceSeed(building.Id)) ||
            NamedBay(building, 0, double.MaxValue) is not null || Sourced(building.Id) is not null) return [];
        var ring = building.Footprint;
        var n = ring.Length;
        var winding = Math.Sign(Area(ring));
        double[] Normal(int i)
        {
            var d = Along(i);
            var length = Math.Max(double.Hypot(d[0], d[1]), 1e-9);
            return [winding * d[1] / length, -winding * d[0] / length];
        }
        double[] Along(int i) => [ring[(i + 1) % n][0] - ring[i][0], ring[(i + 1) % n][1] - ring[i][1]];
        double Length(int i) => double.Hypot(Along(i)[0], Along(i)[1]);
        var corners = new Dictionary<(int, int), (double Span, LondonTurret Turret)>();
        foreach (var front in walls.Where(w => Domed.Contains(w.Bay) && w.Width >= 6))
            foreach (var step in new[] { 1, n - 1 })
            {
                // Past the short edges of a canted corner to the side wall.
                var (k, cant) = ((front.Index + step) % n, 0.0);
                while (Length(k) < 3 && cant + Length(k) <= 5 && k != front.Index) (cant, k) = (cant + Length(k), (k + step) % n);
                if (k == front.Index || Length(k) < 5) continue;
                var na = new[] { front.OutEast, front.OutNorth };
                var nb = Normal(k);
                var dot = na[0] * nb[0] + na[1] * nb[1];
                // An outside corner: walking the ring, the side wall's normal turns the way the ring winds.
                var turn = (na[0] * nb[1] - na[1] * nb[0]) * (step == 1 ? 1 : -1) * winding;
                if (dot is < -.57 or > .57 || turn <= 0) continue;
                var mid = new[] { (ring[k][0] + ring[(k + 1) % n][0]) / 2, (ring[k][1] + ring[(k + 1) % n][1]) / 2 };
                if (!_streets.Near(mid[0] + nb[0] * 6, mid[1] + nb[1] * 6, 4)) continue;   // a party wall, not a street corner
                // The corner: where the front's line meets the side wall's line (a canted corner's lost apex).
                var (pa, pb) = (ring[front.Index], ring[k]);
                var (da, db) = (Along(front.Index), Along(k));
                var s = ((pb[0] - pa[0]) * db[1] - (pb[1] - pa[1]) * db[0]) / (da[0] * db[1] - da[1] * db[0]);
                var corner = new[] { pa[0] + da[0] * s, pa[1] + da[1] * s };
                var (outE, outN) = (na[0] + nb[0], na[1] + nb[1]);
                var norm = double.Hypot(outE, outN);
                (outE, outN) = (outE / norm, outN / norm);
                // Back along the bisector from touching both fronts until the drum clears every wall (a canted corner's too).
                for (var back = radius / Math.Sqrt((1 + dot) / 2); back < radius * 4; back += .25)
                {
                    var (e, nn) = (corner[0] - outE * back, corner[1] - outN * back);
                    if (Clear(ring, e, nn) < radius - .01) continue;
                    var key = (Math.Min(front.Index, k), Math.Max(front.Index, k));
                    if (!corners.TryGetValue(key, out var seen) || seen.Span < front.Width)
                        corners[key] = (front.Width, new(e, nn, outE, outN));
                    break;
                }
            }
        return corners.Values.OrderByDescending(c => c.Span).Take(2).Select(c => c.Turret);
    }

    // Twice the footprint's signed area (anticlockwise: positive); the large British National Grid offsets cancel out first.
    static double Area(double[][] ring)
    {
        double area = 0;
        for (var i = 0; i < ring.Length; i++)
        {
            var (a, b) = (ring[i], ring[(i + 1) % ring.Length]);
            area += (a[0] - ring[0][0]) * (b[1] - ring[0][1]) - (b[0] - ring[0][0]) * (a[1] - ring[0][1]);
        }
        return area;
    }

    // How far a point inside the footprint stands from its nearest wall; 0 outside.
    static double Clear(double[][] ring, double e, double n)
    {
        var inside = false;
        var nearest = double.PositiveInfinity;
        for (int i = 0, j = ring.Length - 1; i < ring.Length; j = i++)
        {
            var (a, b) = (ring[i], ring[j]);
            if ((a[1] > n) != (b[1] > n) && e < (b[0] - a[0]) * (n - a[1]) / (b[1] - a[1]) + a[0]) inside = !inside;
            var (de, dn) = (b[0] - a[0], b[1] - a[1]);
            var t = Math.Clamp(((e - a[0]) * de + (n - a[1]) * dn) / Math.Max(de * de + dn * dn, 1e-9), 0, 1);
            nearest = Math.Min(nearest, double.Hypot(e - a[0] - t * de, n - a[1] - t * dn));
        }
        return inside ? nearest : 0;
    }

    // The road id the wall faces (street: its name), or null.
    string? Facing(double east, double north, double outEast, double outNorth, double baseH, double heightM, double width, bool nash,
        out string? street, bool backdrops = true)
    {
        string? nearest = null;
        street = null;
        var best = double.PositiveInfinity;
        foreach (var road in _roads)
        {
            if (!backdrops && road.Id == Backdrop) continue;
            var outerCircle = road.Id is "outer-circle-1" or "outer-circle-2" or "outer-circle-3";
            if (outerCircle && !nash) continue;
            var mall = RoadGraph.BaseId(road.Id) == "the-mall";
            var maxDistance = mall ? 129 : outerCircle ? 78 : IsParkFrontage(road.Id) ? 48
                : road.Id is "uxbridge-road-west" or "holland-park-avenue" or "the-vale" ? 68 : 32;
            var tolerance = mall ? 13 : outerCircle ? 7 : WestLondon.InDistrict(east, north) ? 5 : 3.5;
            // A backdrop street may climb above its block's base (Pall Mall over the Mall): FrontageDressing lifts the front onto
            // its pavement by up to a quarter of the building's height, 5 m at most.
            var above = road.Id == Backdrop ? Math.Max(tolerance, Math.Min(5, heightM * .24)) : tolerance;
            if (!road.Near(east, north, maxDistance)) continue;
            foreach (var p in road.Points)
            {
                if (p[2] - baseH > above || baseH - p[2] > tolerance) continue;
                var de = p[0] - east;
                var dn = p[1] - north;
                var outward = de * outEast + dn * outNorth;
                // Keep the entire front out of the carriageway, and reject walls facing along a street.
                if (outward < Math.Max(road.Width, 4) / 2 + 1.65 || outward > maxDistance) continue;
                var along = Math.Abs(de * outNorth - dn * outEast);
                if (along > width * .44 + 2.5) continue;
                var score = outward * outward + along * along;
                if (score >= Math.Min(best, maxDistance * maxDistance)) continue;
                nearest = road.Id;
                street = road.Name;
                best = score;
            }
        }
        return nearest;
    }

    static LondonBay? NamedBay(Building b, double outwardNorth, double width) => b.Id switch
    {
        "osm-4266528" or "osm-369241364" when outwardNorth < -.28 && width >= 7 => LondonBay.CarltonTerrace,
        "osm-4266528" or "osm-369241364" or "osm-4266524" or "osm-177208772" or "osm-183993054"
            or "osm-54478457" or "osm-228853238" or "osm-107945685" when width >= 5 => LondonBay.ParkMansion,
        "osm-20350084" or "osm-161800467" or "osm-161800469" when width >= 5 => LondonBay.AdmiraltyOffice,
        "osm-545040" when width >= 5 => LondonBay.TudorCourt,
        _ => null,
    };

    static LondonBay? ResidentialBay(LondonMasonry masonry, Building building) => masonry switch
    {
        LondonMasonry.Stucco => LondonBay.NashTerrace,
        LondonMasonry.Stone => LondonBay.ParkMansion,
        LondonMasonry.Glass => LondonBay.CurtainWall,
        LondonMasonry.Service => null,
        LondonMasonry.Mews => LondonBay.Mews,
        LondonMasonry.Tudor => LondonBay.TudorCourt,
        LondonMasonry.RedBrick or LondonMasonry.Georgian when building.HeightM is >= 12 and <= 21 &&
            AppearanceSeed(building.Id) % 3 != 0 => LondonBay.EdwardianBay,
        LondonMasonry.RedBrick => LondonBay.AdmiraltyOffice,
        LondonMasonry.ModernStone => null,
        _ => LondonBay.Townhouse,
    };

    static LondonBay? DistrictWall(Building building, double e, double n, double width)
    {
        if (building.Style == "nash_stucco" && width < 9 && e is > 527800 and < 529420 && n is > 182040 and < 183580)
            return LondonBay.NashTerrace;
        var aroundApsley = double.Hypot(e - 528399, n - 179907) < 118;
        var aroundMarble = double.Hypot(e - 527856, n - 180971) < 119;
        var aroundTrafalgar = double.Hypot(e - 530018, n - 180461) < 123;
        if (!aroundApsley && !aroundMarble && !aroundTrafalgar) return null;
        return building.Style == "modern" ? LondonBay.CurtainWall : LondonBay.ParkMansion;
    }

    // Buildings whose frontage was sourced one by one: they keep it whatever their street's profile says.
    static LondonBay? Sourced(string id) => id switch
    {
        "osm-1322140" => LondonBay.BrickRetail, // Ealing Broadway Centre
        "osm-1065790883" => LondonBay.BalconyRetail, // The Oaks, Acton
        "osm-112660656" => LondonBay.CurtainWall, // United House, Notting Hill Gate
        "osm-268111722" => LondonBay.StoneArch, // The Coronet Theatre
        "osm-39814415" => LondonBay.IonicStore, // Selfridges (M12: its own elevation, NHLE 1357436)
        "osm-350425951" => LondonBay.DepartmentStore, // Orchard House
        "osm-148011237" => LondonBay.BrickShop, // the brick shop terrace opposite 55 Baker Street
        "osm-350425938" => LondonBay.TerracottaRetail, // banded masonry block west of Orchard Street
        "osm-350425942" => LondonBay.BrickRetail,
        "osm-26996750" => LondonBay.CurtainWall, // Park House
        "osm-3115658" or "osm-157618056" => LondonBay.StoneArch, // northern Baker Street stone block
        _ => null,
    };

    static LondonBay Pick(Building b, string road, double north) => b.Id switch
    {
        _ when road is "outer-circle-1" or "outer-circle-2" or "outer-circle-3" => LondonBay.NashTerrace,
        _ when road is "park-lane" or "marble-arch" or "charing-cross" && b.Style != "modern" =>
            b.Style == "brick" && AppearanceSeed(b.Id) % 3 == 0 ? LondonBay.Townhouse : LondonBay.ParkMansion,
        _ when b.Style == "modern" && b.HeightM >= 14 => LondonBay.CurtainWall,
        _ when road is "orchard-street" or "side-street" && b.Style == "civic" && b.HeightM >= 17 => LondonBay.DepartmentStore,
        _ when road == "oxford-street" && b.Style == "civic" => LondonBay.DepartmentStore,
        _ when road == "oxford-street" && b.HeightM >= 16 && AppearanceSeed(b.Id) % 7 < 2 => LondonBay.TerracottaRetail,
        _ when road == "oxford-street" && b.HeightM >= 16 && AppearanceSeed(b.Id) % 4 < 2 => LondonBay.BalconyRetail,
        _ when road == "oxford-street" => b.HeightM < 15 ? LondonBay.BrickShop : LondonBay.BrickRetail,
        _ when road == "baker-street" && north > 182085 && b.HeightM < 17 =>
            AppearanceSeed(b.Id) % 4 < 2 ? LondonBay.EdwardianBay : LondonBay.Townhouse,
        _ when b.Style is "civic" or "nash_stucco" && b.HeightM >= 15 => LondonBay.StoneArch,
        _ when road == "side-street" && b.HeightM is >= 13 and <= 20 && AppearanceSeed(b.Id) % 5 < 2 => LondonBay.EdwardianBay,
        _ when road == "side-street" || b.HeightM < 12.5 => LondonBay.Townhouse,
        _ when road is "baker-street" or "orchard-street" && b.HeightM <= 21 &&
            AppearanceSeed(b.Id) % 5 < 2 => LondonBay.StockGrocer,
        _ when road == "baker-street" && b.HeightM >= 14 && AppearanceSeed(b.Id) % 3 == 0 => LondonBay.OrielTerrace,
        _ => LondonBay.BrickShop,
    };

    /// <summary>A bay's elevation (variant 0-3), paint, sign and display. roof (F2): the building's roofline, which keeps its bays to
    /// that roof's two elevations (0-1 parapet, 2-3 mansard; frontages.json); null: any of the four.</summary>
    public static (int Variant, uint Paint, uint Sign, uint Display) Appearance(uint seed, LondonWall wall, int bay, LondonRoof? roof = null)
    {
        // Use the same frontage and signage for contiguous windows in a large shop.
        var unit = bay / UnitSize(wall.Bay);
        // Formal terraces get a coherent elevation. Small retail units can change on one footprint.
        var individual = wall.Bay is LondonBay.Parade or LondonBay.BrickShop or LondonBay.StockGrocer or LondonBay.OrielTerrace
            or LondonBay.DepartmentStore or LondonBay.CurtainWall or LondonBay.BrickRetail
            or LondonBay.BalconyRetail or LondonBay.TerracottaRetail;
        var rowSeed = unchecked(seed + (uint)wall.Index * 5963);
        var unitSeed = unchecked(rowSeed + (uint)unit * 9283);
        // Facade-styled terraces come in runs, as London's speculative terraces were built: every terrace of a family in a 125 m
        // cell shares its elevation (and its batch).
        var styleSeed = individual ? rowSeed : roof is null ? seed : CellSeed(wall);
        var style = styleSeed ^ (styleSeed >> 13);
        // Cycle through all four distinct elevations in a row of shops, starting at a seeded offset.
        if (individual) style = unchecked(style + (uint)unit * ((styleSeed & 4) == 0 ? 1u : 3u));
        var variant = wall.Elevation ?? (roof is { } r ? (r == LondonRoof.Mansard ? 2 : 0) + (wall.Backdrop ? 0 : (int)(style & 1)) : (int)(style & 3));
        if (wall.Bay is LondonBay.WestHouse or LondonBay.CastelnauVilla && variant < 2) variant ^= bay & 1; // mirror each pair of front doors
        // M12: the wall's units step five names on (sign % 8 steps 5 in 8), so neighbouring units never share a name: a block's eight
        // names in turn, or for food (LondonFacades.SignBlock: the cafe, dining-room or tea-room block by the unit's sign) names of
        // different blocks. A unit's bays keep its sign (Looks letters one of them).
        var sign = (((rowSeed >> 15) ^ (rowSeed >> 2)) + (uint)unit * 5) % 32;
        return (variant, ((unitSeed >> 6) ^ unitSeed) % 12, sign, ((unitSeed >> 13) + (uint)(bay * 73)) & 255);
    }

    /// <summary>The bays FrontageDressing draws along a fitted wall, in order: each one's family (Carlton's pavilions stand in the
    /// terrace's second and last-but-one bays, not in Clubland), elevation (Appearance; LondonFacades.Elevation's pub front), paint, sign-atlas row and
    /// display. kit: the families (their sign rows); walls: the building's fitted walls.</summary>
    public static IEnumerable<LondonBayLook> Looks(LondonWall wall, uint seed, FacadeTags? tags, IReadOnlyDictionary<LondonBay, FrontageFamily> kit,
        IReadOnlyList<LondonWall> walls)
    {
        var trade = tags?.Shop;   // F3: the fascias read the trade OSM maps in the building
        var pubs = trade == "pub" ? PubUnits(seed, tags!, walls) : null;
        // Wave G: Clubland's fronts are each one club's palazzo, without Nash's pavilions (twelve stood on Pall Mall's clubhouses).
        var pavilions = wall.Bay == LondonBay.CarltonTerrace && wall.Count > 6 && kit.ContainsKey(LondonBay.CarltonPavilion)
            && !LondonFacades.IsClubland(tags?.Street);
        var (head, before) = Run(wall, walls);
        var first = Appearance(seed, head, 0, head.Roof).Sign;
        var size = UnitSize(wall.Bay);
        bool Pub(int start) => pubs?.Contains((wall.Index, start)) == true;
        for (var i = 0; i < wall.Count; ++i)
        {
            var type = pavilions && (i == 1 || i == wall.Count - 2) ? LondonBay.CarltonPavilion : wall.Bay;
            var (variant, paint, _, display) = Appearance(seed, wall, i, wall.Roof);
            var start = i / size * size;
            // Wave G: the run's units step five names on from its first wall's (Appearance), so no seam repeats a name; a pub is one
            // house, whose fronts all read its one name (its seed's, of the pub block).
            var sign = Pub(start) ? (seed >> 11) % 32 : (first + 5 * (uint)(before + i / size)) % 32;
            // M12: the pub fronts only where OSM maps a pub; wave G: on the pub's own units, the building's others untraded.
            var unitTrade = pubs is null ? trade : Pub(start) ? "pub" : null;
            variant = LondonFacades.Elevation(type, variant, unitTrade);
            var files = kit[type].Files;
            if (variant >= files.Count) variant = 0;
            var row = LondonFacades.SignBlock(unitTrade, files[variant].SignBase, sign, type) + (int)(sign % 8);
            // Wave G: a unit reads its name once, over its middle bay (a short unit at the wall's end, its first), and a pub once over
            // the middle of its units' run on the wall; the other bays carry a plain fascia, one board of its paint (frontages.gdshader).
            var (from, to) = (start, Math.Min(start + size, wall.Count));
            if (Pub(start))
            {
                while (Pub(from - size)) from -= size;
                while (to < wall.Count && Pub(to)) to = Math.Min(to + size, wall.Count);
            }
            yield return new(type, variant, paint, row, display, i == from + (to - from - 1) / 2);
        }
    }

    /// <summary>Wave G: the street frontage a mapped pub fronts (metres): a corner pub's two shopfronts on each of its streets.</summary>
    public const double PubFrontM = 30;

    // The units (wall index, first bay) a pub building's pub fronts: PubFrontM a mapped unit (facades.json's units, at least one), its
    // widest wall first, of the units that can show the pub front (LondonFacades.PubFront on the elevation Appearance gives them), else
    // (wave G review: a roofline with no pub front, Paxton's Head's parapet terracotta block) of any, which keep their elevation and read
    // the pub's name. A unit joins while it overshoots what is left by less than a bay (the Globe's 30.02 m is all pub).
    static HashSet<(int Wall, int Start)> PubUnits(uint seed, FacadeTags tags, IReadOnlyList<LondonWall> walls)
    {
        foreach (var fronted in new[] { true, false })
        {
            var (left, pubs) = (PubFrontM * Math.Max(1, tags.Units), new HashSet<(int, int)>());
            foreach (var w in walls.OrderByDescending(w => w.Width).ThenBy(w => w.Index))
            {
                var front = LondonFacades.PubFront(w.Bay);
                if (fronted && front is null) continue;
                var (size, bay) = (UnitSize(w.Bay), w.Width / w.Count);
                for (var start = 0; start < w.Count; start += size)
                {
                    var span = Math.Min(size, w.Count - start) * bay;
                    if (span - left > bay - 1e-6 ||
                        fronted && LondonFacades.Elevation(w.Bay, Appearance(seed, w, start, w.Roof).Variant, "pub") != front) continue;
                    pubs.Add((w.Index, start));
                    left -= span;
                }
            }
            if (pubs.Count > 0) return pubs;
        }
        return [];
    }

    // Wave G: the run of the building's walls a wall's names continue (0.18 capture: "HOUNDSTOOTH" twice running where a Pall Mall
    // front breaks into two walls): back from the wall, each wall whose last bay meets the next one's first (within a short edge Walls
    // skips), to the run's first wall, or round a closed run to the wall after its sharpest corner; and the run's units before the wall.
    static (LondonWall Head, int Before) Run(LondonWall wall, IReadOnlyList<LondonWall> walls)
    {
        // Bays run along the outward normal turned right (FrontageDressing), from the wall's start to its end.
        static (double E, double N) End(LondonWall w, double side) =>
            (w.East + side * w.OutNorth * w.Width / 2, w.North - side * w.OutEast * w.Width / 2);
        List<LondonWall> chain = [wall];
        while (chain.Count <= walls.Count)
        {
            var (start, at) = (End(chain[^1], -1), chain[^1].Index);
            // LondonWall is a struct: no match must not read as the default wall (index 0).
            if (walls.Where(p => p.Index != at && double.Hypot(End(p, 1).E - start.E, End(p, 1).N - start.N) < 2.85)
                    .Cast<LondonWall?>().FirstOrDefault() is not { } previous) break;
            if (previous.Index == wall.Index)
            {
                // A closed run starts after its sharpest corner (then its lowest wall index), where a name repeated across the seam
                // reads least.
                var n = chain.Count;
                var k = Enumerable.Range(0, n).MinBy(k => (chain[k].OutEast * chain[(k + 1) % n].OutEast
                    + chain[k].OutNorth * chain[(k + 1) % n].OutNorth, chain[k].Index));
                chain = chain[..(k + 1)];
                break;
            }
            chain.Add(previous);
        }
        return (chain[^1], chain.Skip(1).Sum(w => (w.Count + UnitSize(w.Bay) - 1) / UnitSize(w.Bay)));
    }

    // A large shop's unit: three bays of the store, glass or retail families, else one.
    static int UnitSize(LondonBay bay) => bay is LondonBay.DepartmentStore or LondonBay.CurtainWall or LondonBay.BrickRetail
        or LondonBay.BalconyRetail or LondonBay.TerracottaRetail ? 3 : 1;

    // A narrow house takes its terrace's elevation (the townhouse's in its cell).
    static uint CellSeed(LondonWall wall) =>
        unchecked((uint)(int)Math.Floor(wall.East / 125) * 73856093u ^ (uint)(int)Math.Floor(wall.North / 125) * 19349663u ^
            (uint)(wall.Bay == LondonBay.NarrowTownhouse ? LondonBay.Townhouse : wall.Bay) * 83492791u);

    public static uint AppearanceSeed(string id)
    {
        uint hash = 2166136261;
        foreach (var c in id) hash = unchecked((hash ^ c) * 16777619);
        return hash;
    }
}
