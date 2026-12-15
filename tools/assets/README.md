# Asset scripts

Each script builds original geometry in a headless Blender 5.3 and exports GLBs to `game/assets/models/`. Sources and credits are in `content/*/SOURCES.md`. The rules every asset is built to are the art bible, `docs/art/art-bible.md`; `mall_lamp.py` (The Mall's ship-topped lamp standard) is its worked example.

## Build: `build_assets.py`

One headless entry point: it rebuilds asset scripts, QA's what they wrote, renders a review sheet per GLB and runs the asset tests. Run it from the repository root with the worldbuild venv's Python (pytest and numpy), with the London world data present:

```powershell
$py = 'D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe'
& $py tools/assets/build_assets.py                      # every script, then QA, review sheets and tests
& $py tools/assets/build_assets.py urban mall_lamp      # a named subset (script names without .py)
& $py tools/assets/build_assets.py --no-build --glb game/assets/models/urban/park-bench.glb   # QA and a sheet for given GLBs
& $py tools/assets/build_assets.py --no-build --all-glbs --no-sheets                         # QA every shipped GLB
```

- **Build.** Every `tools/assets/*.py` that is not a helper (`build_assets`, `glb_inspect`, `qa_*`, `review_sheet`, `_*`) runs in its own `blender -b --factory-startup --python-exit-code 1` when it uses bpy (itself or through a `tools/assets` module it imports). The plain-Python texture generators, `frontage_signs.py` and `poster_atlas.py` (both need Pillow, which Blender's Python lacks) and `surface_detail.py`, run in `--python` instead (default: the `python` on PATH, which must have Pillow; the worldbuild venv has none). Each script's log is `build/asset-logs/<script>.log`. The GLBs it wrote are the ones under `game/assets/models` modified since it started. `people.py` needs Kenney's pack outside the repository and is run by hand (see its docstring).
- **QA gate.** `qa_batch.py` runs the vendored `qa_check` on every GLB in one Blender, each loaded welded, game profile, no UV checks. Floating parts, inside-out parts, z-fighting triangle pairs and qa_check's error count are compared with `qa_allowlist.json`: a GLB the list does not name is allowed none, so a new asset must pass qa_check outright. The list holds the counts the assets made before this pipeline had (recorded with `--update-allowlist`); lower an entry when an asset is fixed, never raise one to let a regression through.
- **Review sheets.** `review_sheet.py` renders `build/asset-review/<folder>--<name>.png` (`--review-dir` to change): front | side over top | three-quarter, the first three orthographic at one scale, under the golden-hour sun (28 degrees, #ffe6d0) and a blue sky fill, on a neutral ground, beside a 1.8 m figure. The GLB's vertex colour drives the base colour as in game. Compare it with the concept image before the asset goes in-game, and check the asset in a game capture too: the game's light is the judge (art bible section 2).
- **Tests.** `pytest tools/assets/tests -q` last. Exit code 1 when a script, the QA gate, the sheets or the tests fail.
- **A new asset**: write `tools/assets/<family>.py` to the bible, run `build_assets.py <family>`, look at its sheet, add its test, add it to a manifest (`game/assets/manifest/<family>.json`: the game loads what the manifests list), run `--import` once, then place it and run the lane check (`build.ps1`).

To run one script alone:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/palace.py
```

## Checks

The asset tests read the exported GLBs with `glb_inspect.py`, which needs numpy only. Checks that need the git-ignored world data skip with a warning when it is missing.

```powershell
D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe -m pytest tools/assets/tests -v
```

Mesh QA on an exported GLB uses `qa_check.py`, which checks for floating parts, inverted normals, z-fighting and topology. It is vendored from blender-agent-skills (MIT; see `content/landmarks/SOURCES.md`). `qa_import.py` loads and welds the GLB first, and takes its path in `QA_GLB`:

```powershell
$env:QA_GLB = 'game/assets/models/landmarks/victoria-memorial.glb'
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python tools/assets/qa_import.py --python tools/assets/qa_check.py -- --no-uv
```

It prints one `@@JSON@@{...}` line, with `pass`, `errors`, `warnings`, `floating` and each object's `inside_out_islands`. `--no-uv` skips the UV checks, because these meshes are shaded procedurally and have no UVs.
