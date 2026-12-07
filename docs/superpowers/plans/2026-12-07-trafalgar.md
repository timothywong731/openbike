# Trafalgar Square (M11, delivery plan E4 + E8 for its assets) implementation plan

Track `trafalgar`, branch `feat/trafalgar`, worktree `openbike-trafalgar`, base `release-0.14` c67d813 (0.13.0 + the M10 landmark tracks).
Draw-call budget: at most +40 on `hyde-park-corner-charing-cross` (measured at c67d813: 906 draw calls, 60.0 / 56.2 fps).

## References (open only; recorded in content/landmarks/SOURCES.md)

- **OSM (ODbL)**: the cached extract (`tools/worldbuild/data/raw`, the world data footprints) and, for what the extract filters out, the
  OSM API map call of the square (`api.openstreetmap.org/api/0.6/map?bbox=-0.1300,51.5068,-0.1258,51.5092`, kept as evidence, its ids
  and coordinates written into the scripts as constants): Nelson's Column 150920358 with its building:parts (podium 1.7 m, tiers 2.7,
  3.7, 4.7 m, pedestal 14 m, column 46 m), the four Landseer lion nodes 346364635/721/767/819 (r 13.3 m on the diagonals, base 1.7 m,
  top 5 m), the fountain basins 95782138/150915494 and bowls 153342445/969826222, the plinths 153342464 (Napier), 153342457 (Havelock),
  153342477 (Fourth Plinth) and node 12877095810 (George IV), the terrace walls and steps, 25 `highway=street_lamp` nodes, and the
  footprints of the National Gallery 1387097848 (with its building:parts: portico, dome, cupolas), Canada House 20346396, South Africa
  House 30734455, Grand Buildings 179717015 and St Martin-in-the-Fields 30734422.
- **EA LiDAR 1 m DSM/DTM (OGL v3)**: the square at 9.3 m OD, the podium top 11.0, the pedestal top 22.5-23.5, the terrace 12.0-13.7,
  every building's roof, cornice, dome and spire heights.
- **Historic England list entries**: 1276052 (column), 1066236 (National Gallery), 1217661 (St Martin), 1217724 (Canada House),
  1066238 (South Africa House), the square's fountains, plinths and statues, 1239084 (the Mall lamps, 44 standards).
- **Look-only**: Wikimedia Commons / Geograph photographs (never traced), the `Trafalgar Square` concept. No Google content.

## Tasks

1. **Kit and Nelson's Column (`tools/assets/_square_kit.py`, `tools/assets/trafalgar.py`).** A small bpy kit (closed boxes, prisms,
   lathes, ellipsoids; one mesh per material, per-face `Finish` tones from the art bible; terrain from the chunks). The column: podium
   with steps and four diagonal lion plinths (top 1.7 m, OSM outline), three tiers, the pedestal (top 14.0 m) with four scripted
   bronze low reliefs, fluted granite shaft, bronze Corinthian capital, abacus and drum (top 46.1 m). Statues per the convention:
   `nelson` (46.1 m, bearing 163.3) and four `landseer-lion` (r 13.35 m on the diagonals, base 1.7 m, facing outward) in
   `game/assets/manifest/statues-trafalgar.json`, placed by `StatueDressing` (`trafalgar_statues.tscn`).
   Core: `StatueSite.Parse` reads an entry's `sites` list (one model, several places), TDD in `StatueSiteTests`.
   Checks: `test_nelson.py` extended (lion spacing 13.35 m against OSM within 0.6 m, facing outward on the diagonals, base on the
   plinth top, Nelson on the drum facing 163.3, pedestal/drum heights against OSM/LiDAR, no AI geometry in the landmark GLB);
   `build_assets.py trafalgar` QA 0 errors on `nelson-column.glb`; `dotnet test`.
2. **The square (`trafalgar-square.glb`).** The two Lutyens fountains on the OSM basins (lobed outer basin, inner bowl, pedestal,
   bronze groups, water), the four corner plinths (NW the Fourth Plinth, empty; NE George IV with a scripted bronze equestrian
   group; SW Napier and SE Havelock, scripted bronze figures), the north terrace wall with its balustrade, the central staircase and
   the corner stairs, the square's lamps on the OSM lamp nodes inside the precinct (Bude-light standards at the four corners).
   The old National Gallery front leaves this GLB (task 3). Checks: `test_trafalgar.py` (fountains on the OSM centres and radii,
   plinth positions, terrace wall line and height against the DTM, lamps on OSM nodes and off every road); QA errors down to 0 (the
   allow-list entry removed, never raised); lane check 0.
3. **The buildings (`tools/assets/trafalgar_buildings.py`).** Each replaces the generic frontage on its OSM footprint
   (`NearbySite.Replaces`, `HeritageDressing` sites): the National Gallery (Wilkins: long Portland front with the octastyle Corinthian
   portico, the dome and the two corner cupolas, LiDAR heights), St Martin-in-the-Fields (Gibbs: hexastyle Corinthian portico on its
   steps, giant pilasters, round-headed windows, the tower and spire to the LiDAR top; rebuilt from open references, then its Street
   View citation replaced: E8), Canada House (Smirke, Bath stone, Ionic portico on the square), South Africa House (Baker, the
   curved corner, Portland, the gilded springbok), the Grand Buildings (the curved Strand corner, five storeys and a mansard).
   Checks: `test_trafalgar.py` (each building inside its OSM footprint, roof/cornice/dome/spire heights within 1 m of the DSM, the
   portico facing the square); QA 0 errors on new GLBs, St Martin's allow-list entry down to 0; turntable sheets.
4. **Mall lamp pitch (owner delegated, realism).** Count `highway=street_lamp` nodes along The Mall in the cached OSM and in an OSM
   API read; compare with Historic England 1239084 (44 standards) and `MallFlags.LampPitchM` 55 m. Change the pitch only if the
   mapped lamps clearly disagree; record the check in `content/urban/SOURCES.md` and the art bible either way.
5. **Evidence, iterate at least twice.** Turntable sheets per landmark beside the concept; ride captures (chase and first person)
   approaching the square on `hyde-park-corner-charing-cross`; fixed views circling the square; a top-down. Evidence in
   `openbike-research/evidence/wave-d/trafalgar/`.
6. **Quality bar.** `dotnet build` 0 warnings; `dotnet test`; asset pytest (`test_untouched_assets.py` REBUILT widened on purpose for
   nelson-column, trafalgar-square, st-martin-in-the-fields); worldbuild pytest; `--e2e` network and `--legacy-world`; lane check 0;
   perf gate (Forward+, High, 1080p, fresh rides dir) and draw calls on `hyde-park-corner-charing-cross` before/after.
