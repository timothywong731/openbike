# Street furniture 1.4: data-layer schemas (WP-D writes, Core reads)

Frozen at step 0 of the furniture plan (`build/furniture-1.4/furniture-plan.md` §4.1) so WP-D (worldbuild) and WP-E (Core rules,
game) can work in parallel. Coordinates are BNG metres (EPSG:27700). Bearings are radians clockwise from north. Every new field is
optional: the Core readers ignore unknown fields and treat a missing or damaged file as empty.

Core readers: `StreetFurnitureData.Parse` (items and `street_context`), `BoundariesData.Parse` (`Boundaries.cs`),
`StreetPalette.Parse` (`game/assets/manifest/street-palettes.json`). Records: `StreetItem`, `StreetStretch`, `BoundaryRun`.

## 1. `street_furniture.json` v2

The v1 file is unchanged: `{"attribution": [...], "items": [{k, e, n, cap?, shelter?, sign?, face?}...]}`. v2 adds item fields,
item kinds and a top-level `street_context`.

### 1.1 Item fields (all optional)

| field | type | meaning |
|---|---|---|
| `b` | string | borough code (section 4) |
| `rc` | string | road class of the nearest network edge: `trunk`, `primary`, `secondary`, `tertiary`, `residential`, `service` |
| `v` | string | variant hint, e.g. `wall` / `posts` (name plate), `pole` / `wall` (CCTV), `booth` (phone), `digital` (advert) |
| `st` | string | state hint, e.g. `rising` / `fixed` / `removable` for bollards, `open` for a gate |
| `osm` | string | source id, `node/123` or `way/456` |
| `face` | number | bearing the item faces (v1 field) |
| `role` | string | signals: `primary`, `secondary`, `ped`, `cycle` |
| `brg` | number | signals: bearing of the approach the head faces (traffic travels along it) |
| `ln` | int | primary signals: lanes on the approach (`lanes:forward`/`backward`, a one-way's `lanes`, else half `lanes`); 3+ is a mast arm, 4+ a twin |
| `txt` | string | name plates: the street name; ADS: rows joined with `;`, each OSM `destination` or `arrow\|words\|road number` (arrow `^` `<` `>`). Real names from OSM only, no brands; without a `destination` the words are generic (`Central London`, `The City`, `The North`...) |
| `bollard` | string | OSM `bollard=*` (`fixed`, `removable`, `rising`, `foldable`) |
| `parking` | [e, n] | supermarket: centroid of the `amenity=parking` polygon within 80 m, absent when none |

### 1.2 New kinds

| `k` | source | notes |
|---|---|---|
| `signal` | `highway=traffic_signals` + crossings `crossing=traffic_signals` | `role`, `brg`; one item per approach head position |
| `signal_cabinet` | `man_made=street_cabinet` with `street_cabinet=traffic_signals`, else one per signalised junction | |
| `give_way`, `stop` | `highway=give_way` / `stop` | `face` toward the approach |
| `restriction` | `restriction=*` relations at network junctions | `sign`: `no_right_turn`, `no_left_turn`, `no_u_turn`, `only_left`, `only_right`, `only_straight`; `face` |
| `bus_lane`, `cycle_lane` | `bus:lanes`, `lanes:psv`, `busway`; `cycleway*=lane/track`, `segregated` | at each lane start; `sign`: `ahead` / `start` (bus), `lane` / `track` / `shared` (cycle) |
| `red_route` | `highway=trunk` | every 100-150 m each side and at entries |
| `school` | `amenity=school` within 150 m | one per approach |
| `hump` | `traffic_calming=table/hump/cushion/bump` | `v`: the calming type |
| `zone20` | `maxspeed` change 30 -> 20 | `face` |
| `waste_basket`, `recycling` | `amenity=waste_basket`; `amenity=recycling` + `recycling_type=container` | `v` for recycling: `glass` / `paper` |
| `telephone_hub`, `phone_kiosk` | `amenity=telephone` not k6/k2 (park_kit keeps those) | hub when not `covered=booth` |
| `parcel_locker`, `charging` | `amenity=parcel_locker`, `amenity=charging_station` | |
| `cctv` | `man_made=surveillance` | `v`: `pole` or `wall` (`surveillance:mount`, or > 1 m from a building: pole) |
| `advert`, `billboard` | `advertising=column/poster_box`; `advertising=billboard/screen` | `v`: `digital` for screens |
| `hydrant` | `emergency=fire_hydrant` | |
| `bollard` | `barrier=bollard` nodes, and points every 1.4 m along bollard ways | `bollard` subtype |
| `block`, `planter_block`, `jersey`, `lift_gate`, `rising_bollard`, `cycle_barrier` | matching `barrier=*` | `rising_bollard` from `bollard=rising` |
| `island` | `traffic_calming=island`, crossing islands | only between two separately mapped carriageways |
| `grit_bin`, `market`, `newsstand` | `amenity=grit_bin`; `amenity=marketplace` within 30 m; station entrances within 30 m | |
| `supermarket` | `shop=supermarket` (node or way centroid) | `parking` |
| `construction` | `landuse=construction` within 30 m | centroid here; its road-facing edges go to `boundaries.json` as `heras-panel` runs |
| `name_plate` | each network junction corner | `txt` the side road's name, `v` `wall` / `posts`, `face` |
| `ads` | primary/trunk signalised approaches with OSM `destination`; else a junction with ahead, left and right arms whose turn is onto a numbered or classified road and one arm carries a `ref` | `txt`, `face`, 60 m before the stop line |

The game adds, from these and its other layers: a lamp the rules mark `wallable` (a built-up heritage street in the City or under
8 m wide) and every hydrant go on the building face within 3 m / 2.5 m behind them (`wall_lamp`, the palette's `wall-lamp`
models; `hydrant-plate-wall`); `dolphin` standards every 24 m along a stone parapet within 35 m of the Victoria, Albert or Chelsea
Embankment; three or more OSM `highway=street_lamp` within 50 m of a rule lamp replace it. Name plates and ADS rows are lettered
in the game (FiraSans, MSDF); their models blank their own stand-in strokes and legend by state.

All items also carry `b` and `rc` where known. New kinds without a model are skipped by the game.

### 1.3 `street_context`

```json
"street_context": {
  "<graph.json edge id>": [
    {"s0": 0.0, "s1": 85.5, "side": "l", "frontage": "shop", "rc": "primary", "b": "wcc", "tlrn": false, "cons": true}
  ]
}
```

- Keyed by the edge id exactly as in `graph.json` (before any `~` split). `s0` < `s1`: metres along that edge's polyline from its
  `from` node. `side`: `l` or `r`, looking along the edge from `from` to `to`. Stretches of one side don't overlap and cover the edge.
- `frontage`: `shop`, `residential`, `civic`, `park`, `industrial`, `blank`.
- `rc`: road class as in 1.1. `b`: borough code (section 4), absent outside every borough polygon.
- `tlrn`: true on `highway=trunk` (TfL road). `cons`: true in a conservation area (OSM `heritage=*` / `historic=*` density or
  LocalDistricts).
- Objects, not the plan's positional arrays, so the stock JSON reader takes them (`StreetStretch`).

## 2. `boundaries.json` (new, area level, beside `graph.json`)

```json
{"attribution": ["..."],
 "runs": [{"t": "dwarf-wall", "h": 0.9, "pts": [[e, n, h], ...], "src": "rule:front", "gaps": [[s0, s1], ...]}]}
```

- `t`: `iron-rail`, `railing-on-wall`, `dwarf-wall`, `brick-wall-tall`, `stone-parapet`, `fence-closeboard`, `fence-palisade`,
  `fence-chainlink`, `fence-weldmesh`, `fence-bowtop`, `front-hedge`, `guard-rail-osm`, `hedge`, `heras-panel` (construction edges;
  added to the plan's list).
- `h`: height in metres from OSM `height`, else 0 (the type's own).
- `pts`: at least two points, `h` the ground height (LiDAR DTM). Runs follow the OSM way or the R-FRONT line; the game cuts them into
  2 m sections.
- `src`: `osm/way/<id>` or `rule:front`.
- `gaps`: optional `[s0, s1]` metres from the first point where the run is open (gates 1.0 m, open plots). The game puts `rail-end`
  or `wall-pier` posts at gap edges.
- Present: it replaces the chunks' untyped `railings` for london_p1. Absent: the game falls back to them. `build.ps1`'s required
  layers gain it.

## 3. Palette (`street-palettes.json`)

See the file's `_schema`. Lookup order: `road_class[rc]`, `boroughs[b]`, `default`; first block with the key wins. Per-instance
values come from `PropVariation.For(kind, e, n, new PropContext(palette, b, rc, cons))`, deterministic on
`(round(e*4), round(n*4), kind)`. Beyond the furniture families: `paint.kerb` / `kerb.2` the kerb stone (by borough; `.2` in a
conservation area), `models.wall-lamp` the wall lanterns, `models.shelter` a bus stop's shelter by road class (the cantilever
where the footway takes no other).

## 4. Borough codes

| code | borough | code | borough |
|---|---|---|---|
| `wcc` | Westminster | `wand` | Wandsworth |
| `col` | City of London | `lamb` | Lambeth |
| `rbkc` | Kensington and Chelsea | `sou` | Southwark |
| `lbhf` | Hammersmith and Fulham | `tham` | Tower Hamlets |
| `hou` | Hounslow | `cam` | Camden |
| `eal` | Ealing | `isl` | Islington |
| `rich` | Richmond upon Thames | `bre` | Brent |
| `rpk` | Royal Parks (park polygons, not admin; overrides the borough inside them) | | |

Any other admin_level=8 borough: its OSM name lower-cased, spaces to `-`.
