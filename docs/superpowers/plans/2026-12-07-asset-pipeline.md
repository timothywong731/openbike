# Track "asset-pipeline": art bible, asset manifest, build entry point, reference lamp

Base: `main` e0c54f4 (release 0.11.0), branch `feat/asset-pipeline`, worktree `openbike-asset-pipeline`. Spec: delivery plan §3 "Art
bible" and "Asset pipeline v2", §4 D3 / E3 (The Mall's crowned lamps). Parallel tracks: ground, vegetation, audio (shared files get
minimal, additive edits only).

Rules: pure logic in `src/OpenBike.Core` with xUnit first; 0 warnings; full `dotnet test`; full asset pytest; `--e2e` in network mode
and with `--legacy-world`; lane check 0; perf gate on High (median 60, 1% low >= 45). GLBs only from scripts in `tools/assets/`.

## Task 1: the art bible (`docs/art/art-bible.md`)

- `tools/art/sample_materials.py <concept dir> [--sheet out.png]`: named crops of the concepts, filtered per material by HSV, give each
  material's median, sunlit and shade sRGB; the sheet shows every crop beside its swatch, so the crops can be checked by eye.
- The bible: facet rules, the material palette (the sampler's table), vertex-colour conventions, texture and trim-sheet layout with
  texel density, LOD and impostor rules with triangle budgets per class, naming and pivots, density per street type (concepts + street
  survey).
- Proof: the sampler runs on the 18 images, its numbers are the doc's; the swatch sheet is looked at.

## Task 2: data-driven asset manifest

- `game/assets/manifest/<family>.json`: `{ "dir": "res://...", "assets": [{ "name", "group"?, "kitOnly"?, "kitRow"?, "lod1"? }] }`.
- Core `AssetManifest.Parse(files)` (files in name order): every entry gets its family's dir; names unique across files; `Group(g)` keeps
  file then entry order (the shrub hash indexes it); `Load(all)` skips `kitOnly` unless all; `lod1` adds `<name>-lod1`.
- `AssetLibrary.Manifest` reads every `res://assets/manifest/*.json`; `UrbanDressing` takes its names, shrubs, groundcover, kit-only set
  and kit-view rows from it. `export_presets.cfg` packs `assets/manifest/*`.
- Tests (`AssetManifestTests`): parse, defaults, order across files, duplicate and missing fields rejected, the shipped urban manifest
  equals the old C# lists (names, shrub and groundcover order, kit-only set).
- Proof of no behaviour change: the lane check's per-area item / triangle counts and a per-mesh instance fingerprint (temporary, never
  committed patch) identical before and after; lane check 0; e2e both worlds.

## Task 3: `tools/assets/build_assets.py`

- `python tools/assets/build_assets.py [script ...] [--no-build] [--no-sheets] [--no-tests] [--glb path ...]`: runs each asset script
  in headless Blender 5.3, finds the GLBs it wrote (mtime), QA's them in one Blender process (`qa_batch.py`: weld, then the vendored
  `qa_check`), compares with `tools/assets/qa_allowlist.json` (known floating / inside-out counts; a new asset must be 0), renders a
  review sheet per GLB (`review_sheet.py`: front, side, top, three-quarter; golden-hour sun; neutral ground; 1.8 m figure) to
  `build/asset-review/`, then runs the asset pytest. Exit 1 on any failure.
- `tools/assets/README.md` documents it.
- Proof: a full QA pass over every shipped GLB writes the allow-list; `build_assets.py urban` rebuilds the kit byte-for-byte equal in
  geometry (test_untouched_assets) and passes QA; a pytest for the allow-list comparison logic.

## Task 4: reference asset, The Mall's crowned lamp standard

- `tools/assets/mall_lamp.py`: `mall-crown-lamp.glb` (LOD0) and `-lod1.glb` to the bible's spec (facets, palette swatches, vertex
  colour RGB = finish x AO, alpha 1, origin at the base centre, budgets); manifest entry with `lod1`.
- Placed along The Mall in place of the ceremonial lantern at the real pitch, both sides, near/far LOD cross-fade.
- Tests: `test_mall_lamp.py` (height, footprint, triangle budgets, LOD1 < 40 % of LOD0, colours are bible swatches, base at y 0).
- Proof: QA pass (0 floating / inside-out), review sheet compared with `Buckingham Palace.png` and iterated at least twice, in-game
  capture on The Mall, lane check 0, e2e, perf gate.
