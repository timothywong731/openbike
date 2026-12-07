# Track "vegetation": species, placement, foliage shader, understorey (delivery plan C1 rest, C2, C3)

Base: `main` e0c54f4 (release 0.11.0), branch `feat/vegetation`, worktree `openbike-vegetation`. Spec: delivery plan §2 row 3, §4 C1-C3.
Art target: the concept images (faceted two-tone crowns with a sunlit yellow-green highlight, Lombardy poplars behind the Palace gates,
mown-lawn tone in Hyde Park) and `docs/art/light-and-palette.md` (foliage sunlit #a0b622, shade #364a18).

Rules: pure logic in `src/OpenBike.Core` with xUnit first; assets only from scripts in `tools/assets/` (headless Blender 5.3); 0 warnings;
full `dotnet test`, full asset pytest and worldbuild pytest green; `--e2e` green in network mode and with `--legacy-world`; lane check 0;
perf gate on High (median 60, 1% low >= 45). Shared files (SceneryBuilder, WorldLoader, terrain.tres, build.ps1) get minimal, additive edits.

## Task 1: five more species in the tree generator (C1)

- `tools/assets/trees.py`: horse chestnut, oak, Lombardy poplar, ornamental cherry (variant 2 in pink blossom) and copper beech, 3 variants
  each, same skeleton/cluster method, LOD0 <= 3,500 and far LOD <= 1,200 and under half of LOD0. Crown habit is a species parameter
  (`fork`: a few big limbs from one height; `spire`: limbs spiralling up the leader), so plane and lime keep their exact code path.
- Every tree also gets a UV map: u = 1 on leaf faces (0 on bark), v = a per-cluster phase. The foliage shader keys translucency and leaf
  flutter on it, and the tests tell leaves from bark by it (a copper beech or a blossoming cherry is not green).
- Proof: `tools/assets/tests/test_trees.py` parametrised over all 7 species (connected tapering skeleton, every cluster on a branch tip,
  sway weight, budgets, unit height); a new test that the leaf mask covers every leaf cluster and no bark; plane and lime vertices unchanged
  from e0c54f4 (positions and colours compared). `blender-asset-qa` on one LOD0 per new species. Kit gallery sheet of all species.

## Task 2: species choice (Core)

- `TreeSizing`: the seven species, their size ranges and models (`Models` lists all 21). Small canopies (< 7 m) are cherries.
- `TreeSpecies.FromOsm(genus)`: Platanus = plane, Tilia = lime, Aesculus/Castanea = horse chestnut, Quercus = oak, Populus = poplar,
  Prunus/Pyrus/Malus/Sorbus/Crataegus/Magnolia/Amelanchier = cherry, Fagus = copper beech, needle-leaved = poplar (the nearest silhouette);
  others give no species. `TreeSpecies.Pick(osmGenus, site, canopyM, seed)`: the OSM tag first, then avenue (Park Lane, The Mall,
  Constitution Hill) = plane, small = cherry, garden = cherry/plane/lime/beech, water's edge in a park = mostly poplar, park =
  lime/oak/chestnut/beech/plane, street = plane. The weighted pick uses its own hash of the position seed.
- Proof: `TreeSpeciesTests`: tag beats context; each context gives only its species and, over many positions, every one of them; same
  position = same species; a genus mapping table; unknown genus falls back to context. `TreeSizingTests` updated (ranges per species).

## Task 3: OSM vegetation layer (worldbuild + Core)

- `tools/worldbuild/worldbuild/vegetation.py` writes `game/world_data/<area>/vegetation.json`: `genera` {genus: [[e, n]]} for tagged OSM
  trees (coordinates exactly as world.json's), `hedges` (barrier=hedge lines), `flowerbeds` (landuse=flowerbed polygons) and `gardens`
  (leisure=garden polygons, residential/private back gardens left out). Hedges and flowerbeds come from one extra cached Overpass query
  (`osm_<area>_vegetation.json`); the rest from the existing caches. build.ps1 -World runs it. The file is optional for the game.
- `VegetationData` (Core): parse, `Genus(e, n)`, `InGarden(e, n)`, the hedges/beds/gardens meeting a box.
- Proof: `tools/worldbuild/tests/test_vegetation.py` on synthetic OSM (genus from species/genus/taxon, private gardens dropped, hedges and
  beds clipped to the bbox, tree coordinates match `scatter._node_bng`); `VegetationDataTests` (parse, lookups, empty file).

## Task 4: species placement in the world

- `SceneryBuilder.Common` picks each tree's species with `TreeSpecies.Pick` (site from the avenue edges, gardens, chunk water and
  landcover); `WorldKit` loads all 21 models and the area's vegetation.json. Palace avenue markers stay planes.
- Proof: e2e in network and legacy mode; captures show species by context; tree draw calls in the perf log.

## Task 5: understorey (C3)

- `tools/assets/understorey.py`: clipped hedge section (2 m), flower bed tiles (red geranium, pink, white/yellow, purple), grass tufts,
  vertex colour + sway alpha + leaf UV like the trees. Budgets: hedge <= 200, bed <= 400, tuft <= 48 triangles.
- `Understorey` (Core): hedge sections along a line or inset inside a garden ring (gaps at footpaths, none near a carriageway), bed tiles
  filling a polygon, tufts along footpaths on grass. Game `Understorey.cs`: MultiMesh per cell with visibility ranges (hedges and beds
  350 m, tufts 70 m with fade), garden shrubs from the urban kit, density by preset (tufts are a subset on lower presets).
- Proof: `UnderstoreyTests` (sections follow the line and skip carriageways and paths, inset is inside the ring, bed tiles inside the
  polygon, tufts never within the margin of a road, deterministic); asset tests for budgets; lane check 0.

## Task 6: foliage shader and grass tone (C2)

- `foliage_sway.gdshader`: sun translucency (BACKLIGHT) and leaf flutter on leaf faces (UV.x), phase per cluster (UV.y); trunk sway as before.
- `terrain.tres`: grass tonal variation (warm/cool patches) on grass only.
- Proof: captures under the golden-hour sun (backlit crowns glow), perf gate.

## Task 7: verify and look

- dotnet build (0 warnings), dotnet test, asset pytest, worldbuild pytest, `--e2e` (network, `--legacy-world`), `--lane-check` (0),
  perf gate (`--sim --sim-watts 300 --perf --perf-lap --route regents-hyde-park --time-scale 6`).
- Evidence: kit gallery of all species and understorey; in-game Hyde Park, Regent's Park, The Mall/Green Park and Constitution Hill next
  to the concepts; two look-and-iterate rounds.
