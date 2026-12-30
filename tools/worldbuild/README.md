# worldbuild

Build-time pipeline: OpenStreetMap + Environment Agency 1 m LiDAR -> `game/world_data/<area>/` (`world.json`, `terrain.r32`, `landcover.u8`), the contract read by `OpenBike.Core.World`. Outputs and downloaded data are gitignored.

## Run

```
py -3.13 -m venv tools/worldbuild/.venv
tools/worldbuild/.venv/Scripts/pip install -r tools/worldbuild/requirements.txt
cd tools/worldbuild
.venv/Scripts/python -m worldbuild.build_area regents_park --out ../../game/world_data/regents_park
cd ../.. && tools/worldbuild/.venv/Scripts/python -m pytest tools/worldbuild/tests -q
```

Inputs are downloaded on first run and cached under `tools/worldbuild/data/raw/` (delete a file to refetch). `test_output_regents_park.py` skips if the output has not been built; `test_legacy_build.py` rebuilds regents_park into a temp dir and pins its output hashes.

Network area (M5b): `.venv/Scripts/python -m worldbuild.build_area london_p1 --out ../../game/world_data/london_p1` (`test_output_london_p1.py` checks it once built).

## Inputs (fetched 2026-12-03)

- **OSM** via Overpass `https://overpass-api.de/api/interpreter` (`out geom`; highways, water/wood/scrub, parks/gardens/grass; ways and relations in the area bbox), cached as `data/raw/osm_<area>.json`. Licence: ODbL, (c) OpenStreetMap contributors.
- **LiDAR** via EA WCS 2.0.1 `GetCoverage`, EPSG:27700, float32 GeoTIFF, 500 m tiles (`worldbuild/lidar.py`, cached in `data/raw/lidar/{dtm,dsm}/`). Nodata is -3.4028e38 and is treated as missing. The EA server answers 429 under load, so the fetcher paces and retries. Licence: Open Government Licence v3, contains Environment Agency information (c) Environment Agency and database right.
- **Borough boundaries** (`boroughs.py`, release 1.4): ONS Open Geography Portal, Local Authority Districts (December 2024) Boundaries UK BFE, the 33 London districts queried in EPSG:27700 from its ArcGIS feature service, cached as `data/raw/ons_lad_2024_london_bfe.geojson` (fetched 2026-12-14). Licence: Open Government Licence v3; source: Office for National Statistics, contains OS data (c) Crown copyright and database right 2024.
  - DTM: `https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wcs`, CoverageId `13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m`
  - DSM (first return): `https://environment.data.gov.uk/spatialdata/lidar-composite-digital-surface-model-first-return-dsm-1m/wcs`, CoverageId `df4e3ec3-315e-48aa-aaaf-b5ae74d7b2bb__Lidar_Composite_Elevation_FZ_DSM_1m`
  - Example: `...&service=WCS&version=2.0.1&request=GetCoverage&CoverageId=<id>&subset=E(528000,528100)&subset=N(183000,183100)&format=image/tiff`
- **OS OpenMap Local** building outlines (`worldbuild/os_buildings.py`, network areas only), the fallback where OSM maps no building: the OS Data Hub's OpenData download, no key, area TQ, ESRI Shapefile (`https://api.os.uk/downloads/v1/products/OpenMapLocal/downloads?area=TQ&format=ESRI%C2%AE+Shapefile&redirect`, release 2026-10), unpacked to `data/raw/os_openmap_local/TQ_Building.{shp,shx,dbf}`; read with the standard library. Licence: Open Government Licence v3, contains OS data © Crown copyright and database right 2026.
- **Street trees** (`worldbuild/street_trees.py`, network areas only), the fallback where OSM maps few: the London Datastore's [Local Authority Maintained Trees](https://data.london.gov.uk/dataset/local-authority-maintained-trees) (Greater London Authority, from the boroughs and TfL), `Borough_tree_list_2025Nov.csv`, cached in `data/raw/london_trees/`. Licence: Open Government Licence v3.

## Notes

- The loop is the largest face enclosed by the OSM ways named `osm_name` (+ `also_osm_names`), so junction slip roads are ignored. The Regent's Park south-east stretch is tagged `Ulster Terrace` in OSM, hence `also_osm_names`.
- Heights: DTM bilinear, median + 15 m moving average. The terrain grid is sampled at nodes `e0 + i*cell_m` and the road is burned in (half width + 2 m).
- Non-rideable roads are every other OSM highway except footways/paths/steps, resampled every 4 m, at OSM's `width`, else the area's measured `widths` (london_p1: Northumberland Street 4 m, from the LiDAR DTM's kerbs; M12), else the class default (`roads.py`). Where a side street (drawn flat across) reaches into a ridden road's carriageway, at its centreline or either edge, it never stands above that road (it takes the road's height there), so the ridden ribbon, 5 cm higher, stays on top: Spring Gardens' mouth at Admiralty Arch, which the DTM put 10 cm over The Mall's smoothed height, lay 5 cm proud of its ribbon as a raised slab (23 side streets in london_p1 did so at the centreline, 17 more at an edge, up to 18 cm on Trafalgar Square's south side). Where the ground rises across such a ribbon it can now show through by a few cm (33 samples, up to 9 cm except 30 cm on Trafalgar Square's south side, outside the ridden lane). A side street's piece in a chunk is drawn down to 0.5 m (`MIN_PIECE_M`; it was 4 m, which cut 242 street ends short at chunk seams: Spring Gardens' last 1.75 m into The Mall was one). A side street eases to the network's height near where any street meets a carriageway (smoothstep over 20 m from that contact, `chunks._meet`: West Carriage Drive's fill carries it 1.5 m over the dip by Serpentine Road), and the chunk terrain within its reach (half width + 2 m) takes its ribbon's height, the lowest where two reach (`chunks.bed`): not in a ridden road's burn reach, not under a bridge, tunnel or other layer, and only ever lowered on a terrain pad or within 2 m of a building (`elevation.OTHERS_M`: a base is the lowest ground under it, so ground raised against a wall stood as a bank up it, up to 4.6 m by Parkway). A highway area (`area=yes`) is ground (landcover), not a street: Marble Arch's island was drawn as a 4 m ribbon round its outline, a raised slab on the carriageway.
- Trees (`scatter.trees`): OSM `natural=tree` plus a jittered 12 m grid in parks within 60 m of the road, at least 5 m off its centreline. No trunk stands (`scatter.no_trunk`) on a drawn side street between its kerbs (never an `area=yes` outline nor a tunnel: neither is drawn as a ribbon), within `RIDE_M` = 5 m of a ridden road's centreline (or its kerb if wider: the lane rule plus a crown), or within 0.6 m of a building or arch as the game extrudes it (exterior only; `building=no` and buildings off the chunk list are none). An OSM tree with LiDAR canopy over 3 m within a metre of its mapped point is a real tree: it steps straight out to 0.3 m past the nearest edge at any depth (`STEP_REACH_M` 15 m at most), unless it lies in a building's walls (a courtyard or a roof garden the game roofs over: dropped); any other OSM tree steps out only from 1 m in, else it is dropped. A chunk steps the OSM trees 25 m round it and keeps those that step into it (half-open, as the game owns chunks), so none is lost at a seam. london_p1 (wave G): of 5500 in-extent OSM trees 5332 stand at their mapped point, 111 stepped up to 4 m, 57 have no world tree within 4 m (stepped further, low-canopy saplings dropped, or roofed over; main had 5244, 93, 163); regents_park 1947, 80, 45 of 2072 (main 1914, 77, 81). Nor does the grid plant in a paved highway area (`landcover._paved_areas`, painted asphalt or paving), where only its OSM trees stand: london_p1 41 fewer grid trees (Canada Gate apron 19, way 441542419 10, Speakers' Corner 6, 6 elsewhere); regents_park none.
- OSM wins, then open fallbacks (network areas): OSM's coverage of the outer high streets is thin (Chiswick High Road from Acton Lane to King Street about 10 % building cover, Gunnersbury Avenue 5 %, King Street 49 %, in the 2026-12-11 extract, so a fresher one does not help). `os_buildings.infill` adds an OS OpenMap Local outline only where OSM's buildings (every drawn one, extruded or not) and the roof runs cover under 20 % of it, trimmed 0.3 m clear of OSM's walls and cut 0.3 m clear of every ridden road's corridor, drawn side street, bridge way and water (OS draws a covered footbridge as a building; a service alley clips a parade's back, it doesn't drop it), within 300 m of the network as OSM's are, and only where the LiDAR stands it 3 m or more (p75 inside it: no garages, nothing demolished). OS draws a parade with its back ranges as one block, so one over 40 m long or 1 400 m² is cut across its long axis into plots of at most 24 m, each at its own LiDAR height, which the local frontage families (3-40 m walls, 1 400 m² at most) then take. Ids are `os-<OS feature id>-<plot>`. `street_trees.nodes` adds the borough street and grounds trees (`location` Highways or Other) within 200 m of the network (60 m before 1.4) that lie 4 m or more from every OSM tree, as natural=tree nodes with their genus, so `scatter.trees` treats them exactly as OSM's (stepped off roads and walls; out of the lane). No open dataset maps private gardens' trees, so `street_trees.canopy_nodes` adds the EA LiDAR's crowns there: a local maximum of DSM - DTM over 5 m, the highest within 9 m, with 13 or more 1 m cells over 3 m round it (no lamp post or bus), within 60 m of the network (or out to 200 m when 10 m or taller: it shows over a terrace's roofs), 6 m or more off a ridden road, off every building (1.5 m), side street and water, and 4 m or more from every mapped tree; in a green it is the trees' fill (below). `facades.os_use` types an OS plot as OSM would tag it: one of a long block's plots is a terrace, a house-sized one (300 m² or less) on its own a semi, none over 12 m or within 40 m of an OSM shop or cafe (a high street's parade keeps the shop rules), so each district's house families take them.
- Greens and tree rows (1.4, network areas, `woodland.py`): the `_greenery` layer (`osm.GREENERY_QUERY`, from the extract: heath, grassland, meadow, forest, commons, village greens, nature reserves, pitches, `natural=tree_row`) joins the chunks' index. A tree row's trees stand every 8 m along it (`woodland.row_nodes`, with its genus), 4 m or more from every OSM and borough tree, as natural=tree nodes. In every green (`woodland.kind`: wood, scrub, heath, pitch, park, common or reserve) the LiDAR crowns above are trees out to 200 m of the network, except where the park grid plants (parks, gardens and lawns within its 60 m band, plus 4 m). The grid plants a park's heath, grassland, meadow or pitch only where the LiDAR canopy there is over 3 m (Barnes Common's clearings and cricket ground). Landcover paints forest as wood and commons, village greens, heath, grassland and meadow as grass. `vegetation.json` carries `woods`, `scrubs` and `heaths` (each kind's union cut to the chunks, with `*_holes`) for the game's understorey and woodland species.
- Buildings (`buildings.extract`): height is OSM `height`, else `building:levels` x 3.2, else the DSM - DTM p75 when it is 2 m or more (a Bakerloo air shaft in Park Crescent Gardens stands 2.1-2.7 m; 75 london_p1 kiosks, shafts and sheds were 10 m blocks below 3 m), clamped to 60 m, else 10 m. `building=no` (an outline that is none: the Royal Academy of Music's campus, osm-80888189, was a 16.4 m block) is neither a building nor an arch.
- Railings (`scatter.railings`): OSM fences, railings and walls within 30 m of the road, and a park's or garden's (a run within 15 m of its edge) out to 160 m where the run's middle sees the road past every extruded building (Park Crescent Gardens' railings across Park Square from the Outer Circle); a barrier ring that is itself a building (the air shafts' walls) never. london_p1 (wave G) 11.8 -> 20.6 km, regents_park 7.6 -> 10.5 km.
- Landcover (`landcover.py`): grass (parks, gardens, `landuse=grass`), wood (wood, scrub), water, then road under every non-footway highway at its width. A paved highway area (`area=yes` footway, pedestrian, path, cycleway or service whose `surface` is not an unpaved one) is never grass or wood: asphalt ones are road, the rest paving (Canada Gate's asphalt apron in Green Park, OSM 288609760, was lawn up to the gate screen); its outline is not road. Grass or wood of 4 cells or fewer ringed by road is road (`islands_to_road`: Alexandra Gate's junction wedge), unless it touches the grid's edge. The game shades a water cell as its dry neighbours' commonest class (`LandcoverShade`), so a basin in paving has no grass rim.
- World life (`life.py`): `footpaths.json`, `lanes.json`, `poi.json` beside `world.json` (BNG e,n,z; lateral offsets positive to the left of travel, so the oncoming lane is -2.5 m; parked bays are left kerb only, +2.6 m, since a right-hand bay would overlap the oncoming lane). Read as optional files by `OpenBike.Core.World.LifeData`.

## Network areas (`[network]` in the area TOML, e.g. `areas/london_p1.toml`)

- `[[links]]` adds OSM centrelines after the road network has been surveyed. Use `join_from` or `join_to` to split a named host at an interior surface junction. A link with `game_walk = true` can use a pedestrian way closed to traffic. Oxford Street and the Coventry Street to Cranbourn Street crossing of Leicester Square are car-free in the game.
- `worldbuild/london_junctions.py` adapts the London survey for gameplay before sampling the rideable graph. It adds four T-junctions and fits a clockwise circle to the approaches at Trafalgar Square. Holborn Viaduct carries one continuous road over Farringdon Street. Route Designer joins the two former viaduct segments in 1.8.1 saves.
- Under `[network]`, `unrideable` removes survey detours from the rideable graph. Each `roundabouts` list is a clockwise circuit of signed edge IDs. A leading minus reverses the stored geometry. In graph.json the optional `roundaboutDir` is 1 for forward travel or -1 for reverse. Other edges ride both ways, including the passage through Wellington Arch.
- Separate one-way main carriageways beyond the ridden road's kerbs remain visible as side streets without barriers. Use `authored_carriageways` for OSM way IDs where a model already occupies that space. The Victoria Memorial and Palace gates need this clearance.


- **Roads** (`[[roads]]`): `osm_names` ("" = unnamed ways), optional `highways`, `from`/`to` (BNG). The centreline is the shortest chain of those ways between the two points, ridden either way (oneway ignored; way ends within 8 m are joined), then eased horizontally (moving average of +-10 m, twice, mirrored through its pinned ends) so no 2 m step kinks the camera. `side_carriageways = true` keeps same-name ways of other highway classes as side streets (a ridden cycle track beside its car road: Constitution Hill), which are otherwise dropped as the road's own other carriageway. `closed = true` roads are M1's loop (largest face, smoothed, clockwise; not eased further) and `start_near_osm_name` adds a pass-through node at M1's start (two road ends: no junction prompt). An open road's end within 25 m of another road joins it there (at that road's end if near); roads that cross are joined too. Nothing else splits a road, and a node takes at most 4 road ends (the build fails otherwise).
  - `cars` (default: false for cycleway-only roads, else true): car-free edges get no oncoming lane or parked bays. Exported per edge in `graph.json` (Core ignores the extra key).
  - `fill_m` (opt-in per road): the height profile first closes DTM pits narrower than this (max then min): bridges, whose deck the DTM removes, and ramp cuts beside a road. Humps are kept, but a valley floor rises (about 0.4 m for -2 % to +2 % over 200 m at 120 m) and a real underpass would be filled, so only roads that need it opt in. london_p1: West Carriage Drive (Serpentine Bridge) and Park Lane's track (car park ramp).
  - `parking = false`: no parked cars on the road's edges (a car road without OSM parking tags otherwise gets M5a's fallback bays). london_p1: The Mall and Charing Cross.
  - Ways tagged `access=no` are never ridden unless `bicycle` is yes/designated/permissive (Admiralty Arch's closed centre and south arches).
- **U-turn nodes** (`[network] uturn = [[e, n], ...]`): the node at each point (within 25 m, else the build fails) gets `"uTurn": true` in `graph.json`, so riders may turn back there (Core's `GraphNode.UTurn`; a dead end forces it anyway). An out-and-back route needs one at both ends to close as a loop of legal turns.
- **Routes** (`[[routes]]`): the five London presets use a signed `path` of graph edge IDs, with `loop = true` for a circuit. Each step must join legally to the next. Only loops must also join back to the first step. The `[[rides]]` surveys continue to supply the wider network for free riding and the route designer.
- **Heights:** DTM along each whole road (optional `fill_m`, median + 15 m average), then each node takes the mean of the road ends meeting there, ramped into each edge over 30 m.
- **LiDAR:** only tiles meeting a 200 m buffer around the roads (`corridor_m`) are fetched; an area only ever mosaics tiles overlapping its own bbox.
- **Outputs** in `game/world_data/<area>/`:
  - `graph.json` `{nodes: [{id, e, n, h, lat, lon}], edges: [{id, roadName, from, to, points: [{e, n, h, lat, lon}], lengthM, widthM}]}`. Points run from -> to at 2 m and the end points sit exactly on their nodes. Edge id = road id, or `<road>-<k>` when a road has several edges.
  - `graph.json` edges also carry `cars` (bool); nodes carry `uTurn: true` only where set.
  - `routes.json` `[{id, name, segments: [{edge, dir}], lengthM, loop: bool}]` (dir 1 = from -> to). Routes start at a node.
  - `poi.json` (M5a schema, area level, beside `graph.json` as for M1 areas): `start` is the first route's start (london_p1: regents-park-outer-circle at York Gate, M1's start line), `lakes` are water polygons centred in a chunk, `tree_clusters` come from every chunk's trees.
  - `chunks/index.json` `{area, crs, origin, chunk_m, attribution, chunks: [{id, e0, n0, e1, n1, bytes}]}`. Chunks are the 500 m LiDAR tiles meeting the corridor; id `<cx>_<cz>` = BNG `e // 500`, `n // 500`.
  - `chunks/far.r32` + `far.u8` (`index.json` `far: {file, landcover, e0, n0, cell_m, cols, rows}`): the far ground (`chunks.far`), a 50 m square grid over the chunks plus 2 km each way, drawn whole by the game so the view past the loaded chunks and the corridor's edge reads as ground. Inside the chunks each vertex is 1.5 m under the lowest chunk ground within one step plus 8 m, so it never rises above a chunk; beyond, heights carry on outward from the known ones, 0.5 m lower (once, not per step, so a landmark out there stands on it). Landcover is OSM's at 50 m, roads folded into urban. It reads only the chunk terrains, so the build doesn't depend on which extra LiDAR tiles are cached.
  - `chunks/` is deleted and rewritten on every build, so no orphan chunk is left for the MSI.
  - `chunks/<id>/`: M1's per-area layers for that square: `world.json` (same schema; `roads` = the visible side streets, clipped; `routes` empty; water clipped; buildings by footprint centre, within 300 m of a road or >= 50 m tall), `terrain.r32` / `landcover.u8` (251 x 251 nodes at 2 m, so neighbours share their edge row), plus:
    - `world.json` `buildings` never include one meeting an edge's corridor: its half width, at least 3.5 m from the centreline (`chunks.corridor`). A building an edge runs through (an arch) goes in `world.json` `arches` instead, assigned to a chunk by footprint centre like buildings, so the game can build an opening over the road: `{id, name, footprint, base_h, height_m, e, n, heading_rad, clear_opening_width_m}`. `footprint`, `base_h` and `height_m` are as for buildings (height: OSM `height`, else `building:levels` x 3.2, else DSM); `(e, n)` is the middle of the edge's passage through the footprint and `heading_rad` its bearing there (edge from -> to, the TrackSample convention); `clear_opening_width_m` is 8 m (OSM tags no opening width), never less than the edge width.
    - `barriers.json` `{barriers: [{e, n, z, heading_rad, width_m, road, gate}]}`: where a side street meets the network, 12 m in along it, or further in (2 m at a time, up to 40 m) until the whole barrier (its width across the side street) stands 1 m clear of every carriageway (edge half width); a side street that never clears (one running alongside) gets none, nor does the car road a `side_carriageways` track is named after (an open road: Constitution Hill, Queen's Gardens round the Victoria Memorial). Side streets tagged `tunnel`, `bridge` or a `layer` other than 0, or a highway area (`area=yes`: its outline is ground, not a street), never meet the network. Nor does one lying wholly within 10 m of the network (a split that leaves the track and rejoins it beside it: Constitution Hill's segregated east end, OSM 451984382, had two facing rows). A short dead end (its far end, more than 10 m off the network, on no other carriageway; the way 50 m long at most) is closed by its own gate or fence, so it gets no row: Canada Gate's service way (570086237), the barracks' two and the zoo's service drives, two Hyde Park service spurs (403692205, 850402876) and a Regent's Park driveway stub (831725595). Heading = bearing along the side street away from the junction, so the barrier lies across it.
    - `footpaths.json` (M5a schema): OSM paths clipped to the chunk, and per-edge pavements (each edge's half width + 2 m either side, relative to its from -> to: M1's 5.5 m on a 7 m road, clear of a wide road's walker margin). Ids are `<chunk>/<k>/<osm-way | pavement-side-edge>`, unique across chunks.
    - `lanes.json` (M5a schema plus one key): `oncoming` is null (one route lane does not fit a network); `edge_oncoming: [{edge, offset_m: -2.5, points}]` is each car edge's oncoming lane for a rider going from -> to (points run to -> from, the cars' way; mirror it for dir -1; every offset piece kept, a self-loop edge is offset as a ring); `bays` (left kerb of from -> to, with `edge`) and `ambient_roads` as M5a. Car-free edges have neither lanes nor bays.
    - Polylines cut at chunk edges keep one point past the edge, so neighbouring pieces meet.

### Ealing Broadway ⇄ Trafalgar Square

Select `ealing-broadway-trafalgar-square` for a 27.2 km lap with about 119 m of climbing.
The Broadway and Ealing’s The Mall lead onto Uxbridge Road, Acton High Street, The Vale and the north side of Shepherd’s Bush Green.
The ride takes the north arc of Holland Park Roundabout, then Holland Park Avenue, Notting Hill Gate and Bayswater Road.
The Broad Walk in Kensington Gardens (OSM 562629006 and 71797002, pedestrian with bicycle=yes) and Mount Walk
(1087295895, 1087295989 and 3995469, cycleway) are car-free. Mount Walk joins West Carriage Drive south of Serpentine Bridge.
At Alexandra Gate the route turns onto South Carriage Drive and continues through Wellington Arch to the existing turn at Charing Cross.
The return circles the Charing Cross island clockwise before retracing The Mall towards Ealing.

The London `osm_regions` entries keep the original caches and add `osm_london_p1_west*.json` for the western corridor.
Every pass uses the same regions. At the overlap the first region wins by OSM type and ID. Use a new suffix if changing a
region’s bounds. The overview still uses its own network-wide bbox key. A build with the original caches downloads the west
layers and missing EA tiles automatically. Rebuild all the London layers together because Mount Walk splits West Carriage Drive.
The drive uses `smooth_through = true` so it is sampled and eased as a whole before splitting at the nearest 2 m sample.
The branch ramps to that sample’s height. This preserves the original Hyde Park bend, grades and lap distance.

### Trafalgar Square & Three Parks

Select `trafalgar-three-parks` for a 19.1 km loop. The ride takes Cockspur Street and Pall Mall to Regent Street,
passes All Souls on Langham Place and joins the Outer Circle at Park Square East. Baker Street leads back to
Marble Arch. The ride passes the Serpentine, takes the cycle path along Rotten Row west, then follows Mount Walk
and the Broad Walk north. It returns east via Bayswater Road to Cumberland Gate, the last requested waypoint.
Park Lane, Hyde Park Corner, Constitution Hill and The Mall close the lap at Trafalgar Square.

Rebuild every London layer when adding these junctions. Roads marked `branch` inherit the heights of existing
junctions. The Outer Circle splits at the nearest existing sample to preserve the original lap geometry.
`ease_points` controls the moving average radius in 2 m samples and `ramp_m` sets the distance over which a
road blends into a junction. The lakeside approach uses a longer ramp to meet the bridge deck.

During the London build, `west_london.infill` supplies roof groups identified in the EA elevation data for gaps
in the western streets. A mapped building or road takes priority. The resulting buildings use the normal chunk
and elevation pipeline. See [urban sources](../../content/urban/SOURCES.md) for the architecture.

### The nine routes (`[[rides]]`, `rides.py`)

Nine more London rides share london_p1's network. Each `[[rides]]` entry gives an `id`, a `name` and its `pins`: the owner's
points, plus hints. A pin is `[lat, lon]` or `[lat, lon, "Street"]`, where the street name makes the pin take that street (a
dual carriageway's own side, a bridge rather than the road under it). `allow` lets named ways that OSM closes to cycles in
(Albert Bridge, closed to through traffic but ridden by cycles every day).

- **Routing** (`rides.Router`): A* over every OSM highway a cycle may legally use (no `bicycle=no`, no `access=no` without
  `bicycle=yes`, no motorways, no footways or paths unless `bicycle=yes/designated`, no tunnels). Weights per metre are in
  `COST`: main roads and cycle tracks (CS3) are cheapest, so the rides keep to the main roads, as the owner's lines do. A leg
  against `oneway` (unless `oneway:bicycle=no` or a contraflow cycle lane) costs `CONTRA` times as much: every ride comes back on
  one centreline, so a one-way street is used where no legal alternative is near. A pin snaps to the nearest street in the
  largest strongly connected part of the network, and to every other way within `ALT_M` of that (the cheaper one wins).
  Configured roads cost `NETWORK` x their weight, so the rides share the existing roads.
- **Laps**: a ride that ends away from its start comes back the way it went (`AWAY` makes any other leg dear), with U-turn nodes
  at both ends; one that closes (Canary Wharf, Richmond Park, the Strand, Constitution Hill) is ridden once per lap.
- **Roads**: each ride's new path is cut where it meets another ride or the network and where its street name changes (runs
  under `MIN_RUN_M` stay with the street before), and named by its longest street. Ids are `<street>` and `<street>-2`...
  Routed roads are flagged `routed`; `network.graph` joins them to the configured roads without moving those: a routed end
  takes a configured node within `NODE_M`, else it cuts the configured road at its nearest 2 m sample into `<edge>`,
  `<edge>~2`... (the game's `GraphEdge.BaseId` is the id before `~`, so its dressing rules still match). The configured
  roads' nodes, points and lengths are unchanged.
- **Heights** (`rides.profile`): each lap is profiled as a whole, at 2 m, from the DTM. The DTM drops a bridge's deck to the
  water (about 3 m on the Thames), so every OSM `bridge=*` leg is interpolated straight between the ground at its ends, and a
  deck run grows over lower ground to the highest point within `LOOK_M` (an untagged approach viaduct: Tower Bridge Approach).
  Westminster Bridge stands about 7 m, Waterloo 7.6, Blackfriars 9.2, Tower Bridge 10.1, Kew 8.2, Hammersmith 7.0, Albert 6.2.
  `landcover` paints a bridge's road only where it is not water, so the Thames runs under every deck.
- **OSM**: Overpass has banned this build machine, so the nine routes' OSM comes from a Geofabrik extract
  (`osm_pbf` in the area TOML: `data/raw/greater-london-261211.osm.pbf`, from https://download.geofabrik.de/europe/united-kingdom/england/greater-london.html,
  ODbL) read with pyosmium (`pbf.py`, BSD-2-Clause), in the shape of an Overpass `out geom` reply. The routing net is every
  highway in the pins' box + 2 km (`osm_london_p1_routing.json`). The `_nine` region (`tiles = true`) covers the routes'
  corridors only: the 500 m tiles within `corridor_m` of the new roads (`osm_london_p1_nine_tiles.json`, written by
  `build_area`), so the area's bbox (516000-538500 E, 170000-184500 N) does not pull in all of London. Every pass reads the same
  regions. The LiDAR is fetched for the same corridor tiles only.
- **Water**: the Thames polygon is over 1.5 km (`RIVER_M`), so each chunk takes its own piece at its own height.

| id | name | lap |
| --- | --- | --- |
| `canary-wharf` | Trafalgar Square ⇄ Canary Wharf | 18.7 km |
| `royal-exchange` | Piccadilly, the City & Westminster | 14.2 km |
| `blackfriars` | Trafalgar Square ⇄ Blackfriars | 9.9 km |
| `tower-bridge` | Buckingham Palace ⇄ Tower Bridge | 12.7 km |
| `albert-hall` | Acton ⇄ Hyde Park Corner | 21.7 km |
| `richmond` | Richmond Park & Kew Bridge | 26.9 km |
| `barnes` | Richmond Park ⇄ Shepherd's Bush | 14.7 km |
| `albert-bridge` | Putney, Albert Bridge & Knightsbridge | 29.0 km |
| `inner-circle` | Whitehall & Regent's Park Inner Circle | 12.7 km |

Buildings in the routes' districts take a district mix (`LondonArchitecture.District`) unless OSM's tags or a street profile
place them: the City's Portland stone and glass, Southwark's brick warehouses and concrete, Docklands' glass towers (by OSM
height or levels), Kensington's red-brick mansion blocks and stucco, Richmond's Georgian brick, and the Victorian and
Edwardian terraces of Chiswick, Hammersmith, Barnes and Putney.

### london_p1: Baker Street, not Gloucester Place (OSM, fetched 2026-12-03)

Both are two-way for all traffic along their main length since the two-way scheme. Baker Street is the connector because it meets the Outer Circle directly at Clarence Gate (shared OSM node) and crosses Marylebone Road straight into the park; its 90 m north of Marylebone Road is one-way for motors but `oneway:bicycle=no` with an exclusive contraflow cycle lane. Gloucester Place has more painted lane (444 m both sides against Baker Street's 54 m) but stops at Park Road (A41 trunk, one-way pairs), so reaching the park would add ~200 m of trunk road and a dog-leg. Neither carries a numbered Cycleway (an unnamed local cycle route relation includes both). Baker Street is the Outer Circle's only connector, so `regents-hyde-park` rides the whole Outer Circle (Clarence Gate round to Clarence Gate) before heading south; a partial lap would need a second junction on the loop (York Gate is one-way without contraflow, so it is not one). South of Baker Street the route is Portman Square's two-way east side, Orchard Street and Oxford Street to Marble Arch, then the unnamed cycle crossings and the two-way Cumberland Gate track (C55) into Hyde Park. Park Lane and Cumberland Gate use their two-way cycle tracks because their carriageways are one-way.

### london_p1: royal parks extension, Hyde Park Corner to Charing Cross (owner request; OSM fetched 2026-12-03)

Out and back on `hyde-park-corner-charing-cross`, on the ways a cyclist uses. Every edge is a real OSM way: OSM maps the passage through Wellington Arch, so the owner-sanctioned straight connector (R8) was not needed.

- **Wellington Arch** (`wellington-arch`, car-free): leaves South Carriage Drive where Rotten Row meets it (a new 3-way node, so South Carriage Drive is now two edges), crosses the carriageway on the unnamed cycle crossing (ways 1556474246, 431457803), through the west end of Apsley Gate (way 845712786, `tunnel=building_passage`), over the island crossings to `Apsley Way` (way 416164326: `highway=cycleway`, bicycle/foot/horse designated, `oneway=no`, `width=15`), through Wellington Arch on way 198950992 (`Apsley Way`, `tunnel=building_passage`; the arch is way 24923117, `building=monument`, `height=16`, `layer=1`), and over the crossing (way 328698853) to the Constitution Hill track.
- **Constitution Hill** (`constitution-hill`, car-free): the two-way segregated track along Green Park (way 451984384: `highway=cycleway`, `oneway=no`, `segregated=yes`, `width=5`; ways 547545592, 328698851 at its west end, 1457610251 `foot=no` at its east end), then the two-way Queens Gardens track round the north of the Queen Victoria Memorial (ways 552858323, 529293340: `highway=cycleway`, `foot=no`, `oneway=no`) to The Mall. The Constitution Hill carriageway (way 48049630, `residential`, no access tags, `cycleway:left=separate`) is open to cars, so the track is the cyclist's way.
- **The Mall** (`the-mall`, cars, `parking = false`): the two-way carriageway (way 155313766, `tertiary`, 4 lanes, no `oneway`), then Admiralty Arch's north arch (way 817967121, `oneway=yes` eastbound, `tunnel=building_passage`; the arch is relation 17074208, `building=arch`, `building:levels=6`, `layer=1`). The centre arch (way 537932905) and the westbound south arch (way 537932911) are `access=no`, so the chain is kept off them (unfiltered, the shortest chain took the centre arch, 2.6 m shorter). As everywhere, the edge is ridden both ways.
- **Charing Cross** (`charing-cross`, cars, `parking = false`): the north side of the Charing Cross gyratory (ways 43118738, 43118739: `primary`, `junction=circular`, `oneway=yes` clockwise) along the south side of Trafalgar Square, ending at the Strand exit (way 23715312). That end is a dead end with `uTurn`; the rest of the gyratory, the Strand, Whitehall, Northumberland Avenue and the Trafalgar Square road are side streets with barriers.
- **Junctions:** no node has more than 3 road ends, so none was split. Hyde Park Corner is the new node on South Carriage Drive (South Carriage Drive both ways plus the arch path); the Constitution Hill track's west end, The Mall's west end at the Queen Victoria Memorial and the Charing Cross approach are 2-ended pass-throughs. Hyde Park Corner and the Charing Cross dead end are `uturn` nodes, since an out-and-back lap turns back at both.
- **Arches** ridden through (exported as `arches`, never extruded): Apsley Gate (way 185548919, the Decimus Burton screen), Wellington Arch and Admiralty Arch.

## Road markings and kerbs (`markings.py`)

- `.venv/Scripts/python -m worldbuild.markings london_p1 --out ../../game/world_data/london_p1 [--raw <OSM cache folder>]` writes `markings.json`
  beside `graph.json` (`./build.ps1 -World` runs it). It needs the cached `data/raw/osm_<area>.json`, `graph.json` and `chunks/index.json`
  (only ways and crossings meeting the chunks are kept). An optional node query (traffic signals at junctions, yellow boxes) is fetched once
  from Overpass into `data/raw/osm_<area>_nodes.json`; when Overpass is at capacity the file is written without them (the markings stand).
- Schema (BNG metres, sides left/right of the way's node order): `{attribution, ways: {"osm-<id>": {hw, oneway, round, lanes, fwd, bwd,
  nolines, bus, cycle, track, kerb_l, kerb_r, turn_f, turn_b, surf, red, giveway: [[e, n]]}}, edges: {<edge>: [{from, to, way, rev}]},
  crossings: [{kind: zebra|signals|cycle|plain, points, island, tactile, clear}], signals: [[e, n]], boxes: [[e, n]]}`. Keys at their default
  (0, absent) are left out. Read by `OpenBike.Core.World.MarkingsData`; placement by `RoadMarkings` (TSRGD 2016, Crown copyright, OGL v3).
- Rebuild markings for 1.7 to include independent cycleways and the sides of protected tracks. Older files still load.
  The optional `track` field comes from `cycleway=track` and its side tags. The game adds dividers where width and
  crossings permit. A `separate` tag leaves the path to its own geometry.
- Kerbside: `parking:<side>:restriction` no_parking = double yellow (single with a `:conditional`), no_stopping = red route; `parking:<side>`
  lane/street_side = bays, `no` = double yellow; the older `parking:lane:<side>` likewise. Bus and cycle lanes from `busway:*` and
  `cycleway:*` = lane; bus lanes also from the lanes scheme (`psv:lanes`/`bus:lanes` designated in a direction's first lane, `lanes:psv`/
  `lanes:bus` above 0, each with `:forward`/`:backward`: the nearside lane of that direction; a single `lanes:psv=1` on a two-way way is
  ambiguous and left out). Red surfacing by `surface:colour=red` or by name (The Mall, Constitution Hill, Queen's Gardens or OSM's
  "Queens Gardens", Spur Road: OSM tags almost none of it). Surface: sett/cobblestone = setts, paving_stones = flags, gravel/fine_gravel/compacted = gravel.
- Give-way ends: a carriageway's end node shared with a busier road (or the middle of an equal one, a T junction's stem, or a roundabout).
- Edge runs: the nearest carriageway way (same name first, within half the edge width + 2 m) under each 2 m point of a graph edge, merged.
- Clearance (`clear`, a zebra's or signal crossing's): `[left, right]` metres along the street it crosses (its road ways, carried on by any
  way straight on at an end node, within 40 degrees) before another road's carriageway (`highway_width`) meets its centre or a kerb line,
  left and right of the crossing drawn first point to last, to 25 m (absent: clear both ways). Roads: motor carriageways, not one named
  like the street (a dual carriageway's other half), not a driveway or parking aisle; never a cycle track or footway. The game's
  RoadMarkings takes a signal crossing within 15 m of a road as a junction's (no zig-zags) and ends zig-zag runs short of the next road,
  from this, the same in every chunk (a chunk's road index holds only its own side roads).
- london_p1 (2026-12-08, wave G): 941 KB (1066 of 1188 controlled crossings with a clearance: a crossing piece within 5 cm of a road crosses
  it, as OSM splits crossings at the road's node), 8856 ways (280 with bus lanes, 71 red; no tunnel), 3662 give-way ends, 3464 crossings
  (2238 plain, 228 zebra, 960 signals, 38 cycle), 1232 junction signals, no yellow boxes mapped. Widths: the area's measured ones
  (`areas/<area>.toml` `widths`), as build_area draws the roads.

## Street furniture (`street_furniture.py`)

- `.venv/Scripts/python -m worldbuild.street_furniture london_p1 --out ../../game/world_data/london_p1 [--raw <OSM cache folder>]` writes
  `street_furniture.json` beside `graph.json` (`./build.ps1 -World` runs it; `build.ps1` refuses to package a release without it). It needs
  `chunks/index.json` (the extent), the cached `data/raw/osm_<area>.json` (the highway ways, for the derived signs) and one Overpass query
  for the street items, cached as `data/raw/osm_<area>_street.json` (post boxes, bus stops, cycle parking and docking stations, traffic
  signs; fetched 2026-12-07).
- Items: OSM's own post boxes, bus stops (`shelter=yes`), cycle parking (stands and racks, `capacity`) and docking stations (`capacity`),
  never invented; mapped `traffic_sign` nodes of the kit's six (GB:670 20/30, 616, 652/810, 955, 801); and signs the ways imply: a
  one-way street's entry (one way, nearside) and exit (a no-entry pair facing wrong-way traffic), at the street's real ends (on through
  its short same-name pieces) and only where another carriageway can bring traffic in (a two-way way, one passing through, a one-way
  ending there), a maxspeed change (the new limit for the
  traffic entering), a cycle track's end on a carriageway (cycle route), a parking lane's start (parking). A point mapped on a
  carriageway's centreline moves to the nearside of its traffic when `direction` says which, else it is left out. No brand, operator or
  cypher tag is carried.
- Schema (BNG metres, 2 dp): `{attribution, items: [{k: post_box|bus_stop|bicycle_parking|bicycle_rental|sign, e, n, cap?, shelter?,
  sign?: 20|30|no_entry|one_way|cycle_route|parking, face?}], counts, dropped_on_centreline}`; `face`: the bearing (radians clockwise from
  north) a sign's face looks along. Read by `OpenBike.Core.World.StreetFurnitureData`; placed by `StreetFurniture` (snapped to the kerb).
- london_p1 (2026-12-07): 283 KB, 4439 items: 270 post boxes, 396 bus stops, 1370 cycle parking, 156 docking stations; signs: 1314 no
  entry, 720 one way, 123 parking, 88 cycle route, one each 20 and 30 mph (OSM tags the limits on the ways: few changes inside the area).

- **v2 (release 1.4, `docs/superpowers/specs/2026-12-14-street-furniture-layers.md`)**: one more cached OSM layer per region,
  `data/raw/osm_<area><region>_furniture.json` (`FURNITURE_SELECTORS`: signals, crossings, give-way, calming, barriers, bins, cabinets,
  CCTV, hydrants, chargers, lockers, adverts, supermarkets, car parks, schools, markets, works sites, turn restrictions, station
  entrances; read from the Geofabrik extract), the borough polygons (`boroughs.py`) and `graph.json`. The module docstring lists the
  kinds and their fields. Every item gets `b` (borough code; `rpk` inside a Royal Park) and `rc`; standing items within the lane rule's
  1.9 m + 0.3 m of a ridden centreline are left out (`dropped_in_lane`). `street_context` (`street_context.py`): each edge's sides in
  stretches of frontage (shop, residential, civic, park, industrial, blank), road class, borough, TfL road and a conservation proxy (2+
  Historic England listed entries within 50 m, `data/raw/nhle/listed_buildings_<area>.geojson` when present), from the built chunks'
  buildings, the `_features` and `_shops` caches and the parks.

## Boundaries (`boundaries.py`, release 1.4)

- `.venv/Scripts/python -m worldbuild.boundaries london_p1 --out ../../game/world_data/london_p1` writes `boundaries.json` beside
  `graph.json` (`./build.ps1 -World` runs it after `street_furniture`; `build.ps1` requires it). It needs the built chunks (their
  buildings), the `_furniture` and `_features` caches and the DTM. The module docstring gives the schema.
- Runs: OSM barrier ways (fence, railing, wall, hedge, guard_rail, retaining_wall) as `scatter.railings` selects them, typed
  (`osm_type`); R-FRONT front-garden boundaries (`front_runs`, a pure function of the buildings layer: rebuild the layer after any
  building infill); works-site hoarding (`heras-panel`). Gaps at gates and wherever a run meets a carriageway (or a ridden edge's lane).
  OSM hedges are also in `vegetation.json`: the game draws one of the two.

## Vegetation layer (`vegetation.py`)

- `.venv/Scripts/python -m worldbuild.vegetation <area> --out ../../game/world_data/<area>` writes `vegetation.json` beside `world.json` (regents_park) or `graph.json` (london_p1); `./build.ps1 -World` runs it for both. Optional for the game: without it, tree species come from the place alone and no OSM hedges or flowerbeds are planted; `build.ps1` refuses to package a release without it.
- Schema: `{genera: {genus: [[e, n], ...]}, hedges: [[[e, n], ...]], flowerbeds: [[[e, n], ...]], gardens: [[[e, n], ...]], flowerbed_holes: [[[e, n], ...]], garden_holes: [[[e, n], ...]], paved_parks: [[[e, n], ...]]}` (the holes: the inner rings of the beds and gardens, kept unplanted; `paved_parks`: the paved highway areas' parts inside a park or garden, which landcover paints paving, where the game still lets a park lantern stand: Canada Gate's apron, the Serpentine's paved shore; wave G). `genera` holds the OSM trees tagged `genus`, `species` or `taxon` (first word, lower case) or `leaf_type=needleleaved`, at exactly the (e, n) `scatter.trees` writes into world.json (2 dp; where it stepped a tree off a road or a wall, there: `vegetation.snap`, so run it after `build_area`), so the game matches them by value; Core's `TreeSpecies.FromOsm` maps the genus to a species. `gardens` are the garden squares: `leisure=garden` outer rings over 150 m2 without `garden:type` residential/private (back gardens), `tourism=park` or a whole shape over 10 ha (landscaped grounds such as Buckingham Palace Garden, which the game would otherwise plant as a square). Lines and rings are rounded to 0.1 m and clipped to the area bbox.
- Hedges (`barrier=hedge`) and flowerbeds (`landuse=flowerbed`) need one extra Overpass query, cached as `data/raw/osm_<area>_vegetation.json` (fetched 2026-12-07); the trees and gardens come from `build_area`'s caches. london_p1: 292 tagged trees in 20 genera, 167 hedges (9.2 km), 161 flowerbeds, 245 gardens.

## Park and street kit (`parkkit.py`)

- `.venv/Scripts/python -m worldbuild.parkkit london_p1 --out ../../game/world_data/london_p1` writes `park_kit.json` beside `graph.json`
  (`./build.ps1 -World` runs it): where OSM puts delivery plan D P2's kit, read by Core's `ParkKitData` and placed by the game's
  `ParkKitDressing`. It needs `chunks/index.json`, `build_area`'s caches (parks, paths, buildings) and one extra Overpass query, cached as
  `data/raw/osm_<area>_parkkit.json` (fetched 2026-12-07).
- Schema: `{attribution, items: [{kind, e, n, fe, fn, w, d, replaces?, osm}]}`. Kinds: `kiosk` and `pavilion` (amenity=cafe/kiosk/
  ice_cream or shop=kiosk/ice_cream inside a leisure=park over 0.5 ha: a point or a building up to 40 m2 a kiosk, 40-220 m2 a pavilion,
  bigger cafes keep their building), `hut` (building=hut/shed/kiosk in a park, up to 60 m2), `cabmen` (name ~ Cabmen), `k2`/`k6`
  (amenity=telephone, booth K2/K6; the modern booths are not drawn), `bandstand` (leisure=bandstand), `drinking` (amenity=drinking_water
  outside buildings), `fountain` (amenity=fountain outside buildings, up to 160 m2, free-standing: never Trafalgar Square's, nor one in
  a natural=water polygon or mapped as water itself, nor a named, wikidata, historic or memorial one (a statue fountain), nor an area
  filling under 60 % of its minimum rectangle (a water wall or channel)). `fe, fn`: the front's
  direction, toward the nearest path or road within 40 m, else the long side's normal. `w, d`: the footprint's minimum rectangle.
  `replaces`: the world.json building the model stands in for. Items inside the chunks only, but every cabmen's shelter.
- london_p1 (2026-12-07): 197 items (5 bandstands, 14 kiosks, 13 pavilions, 4 huts, 14 fountains, 21 drinking fountains, 111 K6 and
  9 K2 booths, 6 cabmen's shelters), 36 standing in for a building. No cabmen's shelter lies inside the chunks: the nearest, Grosvenor
  Gardens, is 0.5 km from Constitution Hill.

## Overview map context (`overview.py`)

- `.venv/Scripts/python -m worldbuild.overview london_p1 --out ../../game/world_data/london_p1` writes `overview.json` beside `graph.json` for the route picker's background map. It needs only `graph.json` (for the network bbox) and OSM: one Overpass bbox query, cached as `data/raw/osm_<area>_overview_<e0>_<n0>_<e1>_<n1>.json` (named by its box, so a changed margin fetches afresh). No LiDAR; `build_area` does not run it, `./build.ps1 -World` does.
- Schema: `{bbox: [e0, n0, e1, n1], water: [[[e, n], ...]], parks: [[[e, n], ...]], roads: [{cls: primary|secondary|tertiary, pts}], labels: [{text, e, n, kind: park|place|landmark}]}`, BNG metres rounded to 1 m, Douglas-Peucker 8 m, clipped to the bbox.
- bbox = network bbox + 1.5 km each side (reaches the Thames), then widened east and west evenly to width/height >= 1.8 (`MIN_ASPECT`), so it fills the route picker's wide map pane (~830x492 px) at 1x with no bare land at the sides. Parks: leisure=park/garden and landuse=grass over 1 ha; water: natural=water and waterway=riverbank over 0.1 ha. Holes over 0.1 ha (islands in water, lakes and the zoo in a park) are kept: a polygon with holes is written as hole-free pieces that tile it (`holeless`: a north-south cut through each hole; past 64 cuts a piece keeps its exterior only, so a degenerate split cannot recurse for ever), so the game's ear-clipping triangulator and the plain-ring schema stay as they were; the map draws parks first and water over them. Labels: named parks over 20 ha, plus a curated list (hard-coded BNG points in `overview.py`: Buckingham Palace, Trafalgar Square, Marble Arch, Hyde Park Corner, Baker Street, The Mall, River Thames).
- london_p1: 552 KB, 53 water, 129 parks, 8741 road polylines, 15 labels (bbox 12.4 x 6.9 km). `build.ps1` stops if the file is missing: it is the release's route map (the game itself still runs without it, roads only).

## Facade styles (`facades.py`)

- `.venv/Scripts/python -m worldbuild.facades london_p1 --out ../../game/world_data/london_p1` writes `facades.json` beside `graph.json`
  (`./build.ps1 -World` runs it; `build.ps1` refuses to package a release without it): what OSM and the EA LiDAR say about each chunk
  building's street front, read by Core's `LondonFacadeData` and used by `LondonFacades` to pick its facade style (delivery plan F2). It
  needs the chunks (their buildings), `build_area`'s caches (building ways, highways, the LiDAR) and one extra Overpass query for the shop
  and food nodes, cached as `data/raw/osm_<area>_shops.json` (fetched 2026-12-07).
- Per building: `street` (the named street it fronts: its `addr:street` when that runs within 30 m, else the nearest named street within
  30 m), `levels`, `use` (`building=*`), `material` (brick, stucco, stone, glass, modern, tudor) and `colour` (stock, red, dark, white,
  grey) from `building:material`/`building:colour`, `grade` and `nhle` (the listing and its Historic England entry), `roof` (OSM's
  `roof:shape` as mansard, pitched, flat or dome; else the LiDAR: `mansard` where the roof's top, more than 3.5 m back, stands 1.8 m or
  more above the street front's eaves, `flat` within 0.8 m of them), `eaves` (DSM - DTM in a band 0.5-2 m inside the front wall) and
  `ridge` (the 95th percentile), and `shop`/`units` (the ground floor's trade, food, pub, fashion, books, florist, grocer or shop, from
  the building's tags and the shop nodes inside it: the most common, a tie against the pub; only `amenity=pub` is a pub, a bar is food
  and an off-licence a shop). Unknown keys are left out. `streets`: buildings per street.
- london_p1 (2026-12-08): 562 KB, 5495 buildings (wave G: 5496 before building=no stopped extruding) (51 pubs); Gloucester Place 150 (54 with a set-back roof by the LiDAR), Baker Street 67, Pall Mall
  37, Park Lane 34, Knightsbridge 32, Oxford Street 28, Marylebone Road 27, Whitehall 26, Piccadilly 16, Portman Square 13.

## Levels (`levels.py`)

- `.venv/Scripts/python -m worldbuild.levels london_p1 --out ../../game/world_data/london_p1` writes `levels.json` beside `graph.json`
  (`./build.ps1 -World` runs it; `build.ps1` refuses to package a release without it): London's raised walkway `decks`, `stairs` and
  `sunken` squares, read by Core's `LevelsData` and drawn by the game's `LevelsDressing`. Scenery only: `graph.json` and `routes.json`
  never change. The sunken squares also lower the terrain under them (`pads.area_pads`), which takes effect when the chunks are rebuilt.
  The module docstring has the selection rules and knobs.

## London finishing pass (1.8.5)

After railways, run `python -m worldbuild.london_finish ../../game/world_data/london_p1`
from `tools/worldbuild`.
It can also upgrade a complete 1.8.4 bake offline. It changes the graph,
street layers and terrain in place. Keep the original bake if you need to
repeat the survey with different parameters.

Run `python -m worldbuild.cromwell ../../game/world_data/london_p1` last, or
use `build.ps1 -World` to run both steps. This also upgrades a 1.8.5 or 1.8.6
London bake. It uses the same Geofabrik file and downloads missing EA terrain
and surface tiles for the A4. It adds the route through West Kensington, fits the
road above the West London line, and fills gaps in the 500 m scenery grid.

## Railways (`railways.py`, 1.4)

- `.venv/Scripts/python -m worldbuild.railways london_p1 --out ../../game/world_data/london_p1 [--survey ../../build/railways-1.4/survey.md]` writes `railways.json` beside `graph.json` (after `road_structures`: a ridden road's span over a railway carries its tracks at the span's top, one source of truth) and beds the at-grade track into each chunk's `terrain.r32` (the unbedded terrain is kept as `terrain.r32.prerail` and read back on a rerun; the export leaves `*.prerail` out). The module docstring is the schema.
- Input: one extra layer from the Geofabrik extract within the chunks' tiles, cached as `data/raw/osm_london_p1_rail.json` (railway lines, platforms, stations, `landuse=railway`, signals, level crossings, buffer stops, footbridges). Tunnels, `covered=yes` and ways at layer -2 or deeper are left out.
- Heights: the DTM along at-grade track (it sees the ballast), the DSM's deck (a rolling low quantile: trains cut back) on structures; tracks side by side averaged; shared ends joined; then the anchors (spans, level crossings) faded through the joined ways, never steeper than 3.5 %.
- The game draws the ballast, rails, conductor rails, sleepers, platform bodies, decks, piers and retaining walls itself and places the rail kit (`game/assets/manifest/rail-kit.json`) from `items`. Every item, fence and wall keeps the lane rule (`Net.lane_ok`).

## Audit (`audit_route.py`)

Finds what a route's real surroundings have and the game does not draw, from EA LiDAR and OSM. Run it from `tools/worldbuild` with the worldbuild environment and a built `game/world_data/london_p1`:

```powershell
python -m worldbuild.audit_route canary-wharf        # one route (--area, --world, --raw override the defaults)
foreach ($r in (Get-Content ../../game/world_data/london_p1/routes.json | ConvertFrom-Json).id) { python -m worldbuild.audit_route $r }
```

A route takes 10-45 s. An unknown id lists the valid ones and writes nothing. LiDAR tiles for the route are fetched into `data/raw/` on first use.

Output is `build/audit/<route-id>.csv` and `.md` (gitignored). CSV columns: `route, along_m, e, n, kind, severity, detail, live_url`, sorted by `along_m`. Severity is 1-3, 3 worst. The `.md` lists counts and the top 20 by severity; within a severity the kinds interleave (each finding ranked by magnitude within its kind: area for frontage, metres for deck and sunken). The top 20 lists one finding of a kind per spot: a finding within 25 m (`SPOT_M`) of a listed one of the same kind is skipped there, so parallel ways and neighbouring steps take one line. The CSV keeps every finding. Each `live_url` opens the spot in the live viewer below, on its default port 8769.

- `empty_frontage`: 6-40 m from the centreline, a 1 m cell standing 3 m or more over the DTM, on flat roof-like ground (at least 70% of the cluster within 0.5 m of its 3x3 median), with no game footprint, site or tree over it. Clustered at 60 m² or more. Severity by area: 150 m² is 2, 400 m² is 3.
- `deck`: an OSM walkway that is a bridge, layer 1 or more, or level 1 or more, where the LiDAR surface is 2.5 m or more over the game's ground (3.5 is 2, 5 is 3). Samples on a road the game raises or inside a game footprint (where the DSM is the roof) are dropped, and a way with fewer than half its samples left is skipped. The height in the detail is the DSM's first return, which can be a roof over the walkway rather than the deck itself (tower-bridge way 184122153 at London Bridge station reads 26.1 m).
- `sunken`: a closed `area=yes` walkway, steps, or a negative level or layer, not already drawn, whose DTM is 2.5 m or more below the street (same severity steps). The street height is the route's at the way's nearest point. The middle rule: the drop must also beat, by 1 m, the median of (route height minus game ground) over route points within 60 m of the way. That is 0 where the game burns the road in, so it only drops ways where the route rides a deck over lower game ground. Relief rule: where the way's DTM is less than 1 m (`SUNKEN_RELIEF_M`) below the median DTM of a 10-30 m ring round it (round the area for a closed one), and the route is not riding a deck there (that median lift under 2.5 m), the drop is only the hillside's gradient. The finding is kept as s1 with " (slope)" on its detail (Richmond's Terrace Gardens steps). Adams Plaza sits 1.2 m below its ring, so it stays.

Knobs are constants at the top of the module. `TALL_M` (3.0) and `FRONTAGE_FAR_M` (40) are the spec's and fixed. The rest were tuned against the acceptance tests in `tests/test_audit_route.py` (One/Five Canada Square and Adams Plaza Bridge decks, Adams Plaza sunken, Cable Street frontage, Hyde Park canopy not flagged): `MIN_FLAT` went from 0.6 to 0.7, because Kensington Gardens woodland reached 0.62 on flat fraction. `BRIDGE_SIDE_M` (8.0, `levels.BRIDGE_SIDE_M`, shared with levels.py's side rule) widens raised roads past the carriageway. That reach is drawn only at the five heritage bridges (Serpentine, Tower, Westminster, Hammersmith and Albert), whose models carry their sidewalks. Elsewhere the game draws only the road's ribbon at its graph width, so a level sidewalk within the reach is counted as covered though nothing draws it (a known gap: Waterloo, Kew). `PLACED_PAD_M`, `SITE_RADIUS_M`, `GENUS_CROWN_M` and `tree_radius` set what counts as drawn or tree.

Limits:
- Hand-placed `game/world/london_p1/*.tscn` content is not read, so something placed only there still shows as missing.
- London Bridge is not a road in the graph, so its decks are real gaps, not false positives.
- Neighbouring gaps merge into one cluster, which can be large (17,000 m² near Cabot Square).
- Road bridges outside the 8 m margin can still show footway decks (Blackfriars approaches).
- The 1.5 m footprint pad also drops deck samples beside buildings, so a highwalk hugging facades (the Barbican's) can be skipped.

Google is look-only (index contract 6): open a `live_url` through `london_live.py` to see a spot, and never save, trace or measure what Google shows. The audit itself never calls Google.

## Live London views

Run `python -m worldbuild.london_live` from `tools/worldbuild` with the worldbuild environment and a built `game/world_data/london_p1`. Open [the local viewer](http://127.0.0.1:8769/) in a WebGL 2 browser. Press Ctrl+C in the terminal to stop it. Choose another port with `--port`.

Set `GOOGLE_API_KEY` in the shell or an untracked OpenBike `.env`. A task worktree can read the primary checkout's file. Restrict the key to the enabled services. The loopback viewer uses a server-side key and does not include it in HTML or log upstream URLs. Only run the viewer on a trusted computer. Other local processes can reach its port.

- Choose a route, a distance and a viewing direction. Moving the slider reads local route samples spaced about 25 m apart.
- **Street View** requests one outdoor panorama view near the selected position. Coverage varies.
- **3D skyline** opens Google's Photorealistic 3D Tiles with [CesiumJS](https://cesium.com/platform/cesiumjs/) loaded from jsDelivr. Moving the camera streams more tiles. Changing stop or view closes the scene.
- **Nearby places** requests up to five results within 200 m through Places API (New).
- **Cycling directions** requests a route to a point about one kilometre further along the ride or its endpoint. Google's route can differ from the in-game path.

These controls make billable requests. The viewer sends selected coordinates to Google on demand. It keeps the service responses out of the asset builder and the game. See [Google Maps terms](https://cloud.google.com/maps-platform/terms), [Street View](https://developers.google.com/maps/documentation/streetview/policies), [Map Tiles](https://developers.google.com/maps/documentation/tile/policies), [Places](https://developers.google.com/maps/documentation/places/web-service/policies) and [Routes](https://developers.google.com/maps/documentation/routes/policies) policies.
