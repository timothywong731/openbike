# Rich-materials pilot

A pilot of richer surfaces on the Trafalgar Square, Whitehall, Westminster, Birdcage Walk, The Mall and Buckingham Palace corridor, for the
owner to judge from screenshots before anything goes city-wide. Branch `feat/rich-materials-pilot`, off `release-1.4`; behind the dev flag
`--rich-materials`, so without it every frame is as 1.4 draws it. Shapes, flat facets, vertex colours and the golden-hour light are
unchanged: the pilot only adds what a surface is made of.

## What changed

- **A tiling texture set**, six CC0 scans (below) packed by `tools/assets/rich_textures.py` into two 6-layer Texture2DArrays: the
  colour divided by its own mean (so the vertex colour stays the tint and the scan adds only its pattern), and the normal, roughness
  and occlusion in one RGBA layer. A fragment's class is a layer index, so every shader takes two samplers and no texture branches.
- **One shader include**, `game/style/shaders/rich.gdshaderinc`:
  - `rich_layer` lays a layer on each flat face in world space, in the face's own frame: courses level on walls, up the slope on
    roofs, and from above on anything flatter than 25 degrees, so ground triangles meet without seams. The frame comes from the face as
    drawn (`cross(dFdx, dFdy)`), not the mesh normals, so kerbs and footway edges with up-pointing normals still get their own courses.
    No GLB needed UVs or a re-export.
  - `rich_class` reads a vertex colour as a surface class from the art bible's palette: Portland and Anston stone, stock and red brick,
    slate and the Palace of Westminster's iron roof tiles, lead, copper, gilt and glass. It also uses whether the face is a roof.
  - `rich_weather` adds London grime: soot in the scan's cavities, a dark splash-back over the first 1.6 m, grime under overhangs,
    broad blotches, rain runs down the walls (and from each sill on the generic buildings), and a little wash on surfaces the rain
    reaches. Glass is left clean.
  - Per-layer contrast and relief push the pattern so it still reads where a sunlit Portland face sits near white.
- **Where it draws**: inside one BNG box round the corridor (E 528 900-530 450, N 179 300-180 650), held in a global shader uniform
  `rich_box` that `RichMaterials` sets only with the flag. It covers:
  - landmarks: the ashlar shader's stone, brick and paving surfaces (`landmark_stone.gdshader`), plus a new `rich_finish.gdshader` for
    their vertex-coloured surfaces (`London Finish`, `London Glazing`, `Heritage Window`), which `HeritageDressing.StoneFinish` swaps
    in for landmarks sited in the box and for the whole Palace group;
  - the generic OSM buildings (`building_london.gdshader`: brick, ashlar, slate roofs, sill streaks, glossier glass);
  - the frontage families (`frontages.gdshader`: brick and stone bays, glossier shop glass);
  - the ground: road ribbons (asphalt, York flags), the terrain's paving and asphalt, and the high-street paving.
- **Not touched**: statues and bronze, the street, park and levels kits (lamps, bollards, kerb modules), setts and gravel, water,
  trees, people. No Blender script changed, so no GLB changed and the QA gate is untouched.

## Texture set

| layer | source (Poly Haven, CC0) | real width |
|---|---|---|
| 0 brick (London stock) | Yellow Brick (Rob Tuytel) | 2.0 m |
| 1 stone (ashlar) | Sandstone Blocks 08 (Rob Tuytel), shown 1.35x | 3.0 m |
| 2 slate | Roof Slates 03 (Rob Tuytel) | 3.0 m |
| 3 metal (lead, copper) | Metal Plate 02 (Rob Tuytel) | 2.0 m |
| 4 paving (York flags) | Rectangular Paving (Dimitrios Savva) | 2.0 m |
| 5 asphalt | Asphalt 01 (Dario Barresi, Charlotte Baglioni) | 2.08 m |

The set is 1024 px per layer: `rich-albedo.webp` (2.3 MB) and `rich-nrm.webp` (4.1 MB), **6.3 MB in the repo**, imported as BC7.
That is about 16 MB of VRAM with mipmaps. It is recorded in `content/urban/SOURCES.md`. No Google imagery was used.
`tools/assets/tests/test_rich_textures.py` checks the layer count and the 15 MB budget.

## Screenshots

`build/materials-pilot/` (not committed) holds the shots: 13 fixed cameras along the corridor, each shot before (no flag) and after
(`--rich-materials`) from the same build with the same camera, and `contact-sheet.jpg` with the two side by side. The cameras are
`--palace-view at:e,n,h,te,tn,th` or a named view, at 1280x720 on the default preset. The clouds differ between the two shots of a
pair because the sky drifts in real time; nothing else changes.

| camera | view |
|---|---|
| 01-whitehall-close | rider height on Whitehall at the Banqueting House, looking south (the close street view) |
| 02-whitehall-cenotaph | rider height by the Cenotaph, looking north up Whitehall |
| 03-parliament-square-mid | 24 m over Great George Street: Parliament Square, Big Ben, the Palace and the Abbey (the mid view) |
| 04-big-ben | Bridge Street, up at the Elizabeth Tower |
| 05-abbey | Broad Sanctuary: the Supreme Court and the Abbey's north transept |
| 06-mall-wide | 30 m over the east end of The Mall, down to the Palace (the wide view) |
| 07-palace-memorial | `memorial-mall`: the Victoria Memorial and the Palace from The Mall's red road |
| 08-palace-facade | `facade`: the Palace front over the forecourt |
| 09-trafalgar-gallery | Trafalgar Square, the National Gallery and Nelson's Column |
| 10-st-martin | `st-martin`: St Martin-in-the-Fields |
| 11-admiralty-arch | `admiralty`: Admiralty Arch from The Mall |
| 12-horse-guards | `horse-guards`: Horse Guards from the Parade |
| 13-birdcage-walk | rider height on Birdcage Walk, looking east |

**What it shows.** The biggest gain is near the rider:
- York flags and asphalt grain on every pavement and road;
- the generic buildings' brick and slate;
- the frontages' and the Supreme Court's ashlar and soot runs.

At mid distance the landmarks barely change: Big Ben, the Palace front, the National Gallery, Admiralty Arch and The Mall wide view.
A sunlit Portland face sits near white under the golden-hour sun, and a 2-3 m scan averages out beyond about 40 m. What would make
those read is relief at the scale of their mouldings, which is the hand work below.

## Frame rate

The command in `docs/perf/1.4.0-check.md` (default preset, `--perf --perf-lap --time-scale 10`, fresh settings and rides). The
corridor is ridden best by **palace-tottenham-court-road**: 4.5 of its 6.6 km lie in the box (Birdcage Walk, Parliament Square,
Whitehall, the Strand and back). trafalgar-three-parks is The Mall's route. The bar is a 1% low of at least 30 FPS and no frame over
100 ms.

| route | run | mean | 1% low (FPS) | max frame (ms) | frames over 33 ms | GPU mean / longest (ms) | draw calls |
|---|---|---|---|---|---|---|---|
| palace-tottenham-court-road | without | 58.9 | 32.5 | 49.1 | 73 | 8.1 / 11.3 | 1996 |
| palace-tottenham-court-road | `--rich-materials` | 59.8 | 41.9 | 63.3 | 5 | 6.8 / 20.8 | 1997 |
| trafalgar-three-parks | without | 58.7 | 29.8 | 161.1 | 245 | 4.7 / 15.9 | 2077 |
| trafalgar-three-parks | `--rich-materials` | 58.7 | 30.2 | 110.5 | 221 | 8.0 / 17.3 | 2075 |
| trafalgar-three-parks | `--rich-materials`, again | 59.4 | 39.6 | 525.7 | 68 | 5.3 / 14.4 | 2081 |

The pilot adds no draw calls and no measurable cost. The difference between runs is the known stretches of missed vsync
(`docs/perf/1.4.0-check.md`), which fall at random. palace-tottenham-court-road passes the bar with and without the flag.
trafalgar-three-parks fails the 100 ms cap without the pilot too: its 118-161 ms frames have no ride or chunk work and 3 ms of GPU.
The pilot's run had one 110.5 ms frame at 15.7 s, as about a hundred chunk steps landed near the start, which may be the new shaders'
first compile. The repeat run had no stall near the start. Its 525.7 ms frame (at
106 s) and its bursts of 100-160 ms (at 257-262 s and 317-318 s) had no ride or chunk work, 2-8 ms of GPU, and `_Process` and physics
spikes. That is the 1.4 stall under bisection on `fix/release-1.4-perf`, on a machine shared with other agents, not the pilot. So:
**the pilot costs nothing measurable, and The Mall's route misses the 100 ms cap with or without it.**

The lane check (`--lane-check`, with the flag) found **0 violations and 0 tilted props** (142.7 s, every route). The pilot changes no geometry, only how surfaces shade.

## Rolling it out to all of London

**Automatic, through the shaders** (about a day, mostly tuning and checking captures):
- Widen `rich_box` to the whole map, or drop it and keep only the flag or a graphics setting. Every generic building, frontage
  family, landmark stone surface, vertex-coloured landmark, road, pavement and paved terrain then takes the look with no asset work.
  Those are the bulk of what a rider sees.
- Add the classes London needs beyond the corridor, one layer each (about 1 MB a layer): Nash stucco for the Regent's Park terraces
  (their `regents_stucco.gdshader` needs the same branch); red brick and terracotta (red brick now takes the stock-brick scan, tinted);
  granite setts; and maybe a cleaner Portland.
- Bring the kits in: the street, park and levels kits (kerbs, walls, steps, bollard bases) load through `AssetLibrary` with plain
  vertex-colour materials. Swapping in `rich_finish` there is a few lines, but each kit is a MultiMesh, so check draw calls.
- Check the classifier on each district's palette. A colour it misreads (a painted or glazed-brick front read as stone, a buff
  terracotta read as stock brick) gets a material-name rule or a script colour fix.

**Hand work, per landmark** (half a day to a day each, through the Blender scripts and the QA gate):
- Relief bigger than a 2-3 m tile can carry has to be geometry or a per-landmark trim sheet (art bible section 4). Examples are the
  rusticated base of Buckingham Palace, the Palace of Westminster's Gothic panelling and tracery, the Abbey's buttress and window
  mouldings, the National Gallery's and Admiralty Arch's cornices, and the clock faces.
- Big Ben's and the Palace's gilt and iron roofs read right through the classifier. Statues and bronzes stay as they are.
- About 15 to 25 heroes would gain from it. Do the corridor's eight first: the Palace of Westminster, the Abbey, Buckingham Palace,
  the National Gallery, Admiralty Arch, Horse Guards, the Banqueting House and St Martin-in-the-Fields.

## Open questions for the owner

1. **Does it read better?** Compare the contact sheet.
2. **How sooty?** London's Portland is mostly cleaned now, but the pilot shows old soot runs, as on the Supreme Court. Should it be
   cleaner, as today, or dirtier?
3. **Scans or bakes?** The six scans are CC0 photographs. Would you rather the set were baked procedurally in Blender (fully original,
   more stylised, a day or two of work)?
4. **Where does it switch?** Always on, Ultra and Cinematic only, or its own graphics setting?
5. **The hand work**: should the landmarks above get relief geometry (rustication, panelling) in the same pass, or later?

## 1.4: network-wide on Ultra

The owner's rulings on the five questions (2026-12-15): ship it; cleaner, as London is today (light grime only, no heavy soot runs,
subtle rain staining under sills and copings); keep the six CC0 scans, credited; on for Ultra (the default on a discrete GPU), off for
Low, Medium and High; no relief geometry on the landmarks in this release. There is no Cinematic preset yet: `GraphicsPreset.RichMaterials`
is set on Ultra, and a preset above it should set it too.

- **Switch.** `rich_box` became the global `rich_on`, which `RichMaterials.Begin` sets for each world kit from the Graphics preset.
  `--rich-materials` and `--no-rich-materials` override the preset, for comparison shots and perf runs.
- **Coverage.** Everything the pilot drew in the corridor, now everywhere:
  - the generic buildings by facade masonry: London stock, red, Georgian, mews and Tudor brick take the brick scan, tinted by the
    palette; Portland stone and modern stone take ashlar; stucco takes the ashlar faintly under its smooth render (35 %, low relief);
    service blocks take concrete (the asphalt scan's fine aggregate at 45 %); glass curtain walls take no tile, only the glossier glass;
  - the frontages, every landmark's stone, brick and vertex-coloured surfaces, the Palace, the mosque;
  - the Nash terraces (`regents_stucco.gdshader`): stucco faint, slate and lead roofs their scans;
  - roads, pavements and paved ground;
  - the road-structure, railway and levels kits: their London Finish swaps in place for `rich_finish` in `structure` mode, so brick
    parapets and viaducts take brick, pale walls, piers and decks concrete, flat pale tops (bridge footways) York flags, and dark paint
    and steel keep their finish. The swap keeps the material index, so the merged chunk meshes draw as many surfaces as before.
  - Not covered: the street, park and boundary kits (MultiMeshes with `street_prop.gdshader`), kerb modules, setts, gravel, water,
    statues, trees, people.
- **Weathering.** `rich_weather` now adds a little grime in the scan's cavities, a faint splash-back and underside shade, faint broad
  blotches and no general soot runs. Rain staining is passed in as `streak`: the generic buildings stain below their sills and within
  1.8 m under the coping, broken into runs by the noise. At most 40 % toward the grime colour (was 80 %).
- **Far from the origin.** Brick courses broke into per-pixel noise kilometres from the origin (Hammersmith, Richmond): the face frame
  came from `cross(dFdx(world_p), dFdy(world_p))`, whose float precision there wobbles from pixel to pixel. Each rich shader now keeps
  `rich_rel` (the fragment from the camera) for the derivatives and tile coordinates, and a wall whose shading normal agrees with the
  drawn face takes its frame from the normal. Kerbs and footway edges, whose normals point up, still take the drawn face's.
- **Textures.** The same six layers at 1024 px, repacked at WebP quality 80 (occlusion alpha 70): 6.3 MB down to **3.3 MB** in the repo,
  under a 4 MB budget test. The import is unchanged (BC7 arrays, about 16 MB of VRAM with mipmaps, loaded only when rich materials are on).
- **Draw calls.** Only materials change, so the draw calls are the same with and without (perf table below).

Before-and-after shots at 13 spots across the network (Ultra, `--no-rich-materials` against `--rich-materials`, 1280x720,
`--palace-view route:<m>`): `build/rich-materials-1.4/` (not committed), with `contact-sheet.jpg`.

### Frame rate, Ultra, with and without (2026-12-15)

The `docs/perf/1.4.0-check.md` command (`--perf --perf-lap --time-scale 10`, fresh settings, so Ultra on this discrete GPU), with
`DOTNET_gcServer=1` and `DOTNET_GCDynamicAdaptationMode=0`, one route at a time, each with `--rich-materials` then `--no-rich-materials`.
The bar: no frame over 100 ms, a 1% low of at least 30 FPS.

| route | run | mean | 1% low (FPS) | max frame (ms) | frames over 33 ms | GPU mean / longest (ms) | draw calls |
|---|---|---|---|---|---|---|---|
| trafalgar-three-parks | rich | 60.0 | 53.1 | 51.9 | 1 | 5.6 / 16.4 | 1862 |
| trafalgar-three-parks | off | 60.0 | 53.5 | 52.7 | 1 | 5.5 / 15.1 | 1860 |
| albert-hall | rich | 60.0 | 52.8 | 29.4 | 0 | 5.5 / 16.4 | 1552 |
| albert-hall | off | 60.0 | 52.8 | 28.5 | 0 | 5.4 / 15.1 | 1554 |
| richmond | rich | 60.0 | 53.1 | 57.7 | 1 | 4.9 / 15.4 | 1174 |
| richmond | off | 60.0 | 52.3 | 100.9 | 1 | 4.8 / 15.0 | 1177 |
| canary-wharf | rich | 60.0 | 53.9 | 54.6 | 1 | 5.2 / 18.1 | 1795 |
| canary-wharf | off | 60.0 | 53.7 | 55.8 | 1 | 5.1 / 16.6 | 1796 |
| ealing-broadway-trafalgar-square | rich | 60.0 | 52.9 | 40.2 | 2 | 5.5 / 19.9 | 1652 |
| ealing-broadway-trafalgar-square | off | 60.0 | 51.9 | 36.8 | 2 | 5.4 / 24.3 | 1649 |

Every route passes with rich materials on. They cost about 0.1 ms of GPU a frame on average and add no draw calls (the counts differ by a
few either way with the traffic). The one frame over 100 ms, 100.9 ms on richmond, was in the run without them: a single frame, as in
`docs/perf/1.4.0-check.md`. The logs are in `build/rich-materials-1.4/perf-*.log` (not committed).
