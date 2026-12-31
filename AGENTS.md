# AGENTS.md

Guidance for coding agents (Claude Code, Codex) working in this repository. OpenBike is an offline Windows indoor-cycling game: a Godot 4.7.2 C# client riding real London roads built from open data, with BLE smart-trainer and heart-rate support.

## Workflow

For proposed landmarks, use [landmark research](.agents/skills/openbike-landmark-research/SKILL.md) to shortlist candidates for the user to select. For selected sites and existing model reviews, use [landmark modelling](.agents/skills/openbike-landmark-modelling/SKILL.md). Verify the real structure against photographs and measured sources before changing the model. Record modelling evidence and unresolved details in `content/landmarks/`.

Use a separate Git worktree for every new OpenBike task that changes repository files. Put it under `.git/wt/` in the primary checkout, never in a sibling folder beside the repo. From the primary checkout, create a task branch from the intended base, for example `git worktree add -b feat/<task> .git/wt/<task> main`. Don't use `.git/worktrees/`, which is Git's own bookkeeping folder. Once your branch is merged, remove your worktree with `git worktree remove .git/wt/<task>`.

Use the primary checkout (`D:/Repositories/openbike`) to integrate reviewed changes. Gitignored local data and tools are not in a new worktree, so reach them through the primary checkout:

- Godot: set `$env:GODOT` to the primary's `tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe` (`build.ps1` reads it).
- Python: use the primary's venv, `D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe`.
- World data: copy `game/world_data/` from the primary checkout when the task needs it. The music and sound effects are tracked in the repo, so every worktree already has them.

Releases: feature branches merge into `release-X.Y`, review fixes land on `fix/release-X.Y`, then `chore: bump Windows installer to X.Y.Z` (the `$Version` default in `build.ps1` and the MSI name in `README.md`), then `merge: X.Y.Z - <summary>` into `main`, tagged `vX.Y.Z`, with the MSI attached to a GitHub Release. Commit subjects are `type(scope): summary` (scopes such as `core`, `game`, `world`, `worldbuild`, `assets`, `build`).

## Commands

```powershell
dotnet build OpenBike.sln                       # TreatWarningsAsErrors is on (Directory.Build.props)
dotnet test                                     # xUnit: tests/OpenBike.Core.Tests, tests/OpenBike.Ble.Windows.Tests
dotnet test tests/OpenBike.Core.Tests --filter "FullyQualifiedName~BatchLodTests"   # one class or test

$py = 'D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe'   # py -3.13 venv, tools/worldbuild/requirements.txt
& $py -m pytest tools/worldbuild/tests -q       # output tests skip when game/world_data is not built
& $py -m pytest tools/assets/tests -q -k mall   # GLB checks; -k for one test
& $py -m pytest tools/sfx/tests                 # HTTP mocked

& $env:GODOT --headless --path game --import    # after adding or changing GLBs
./build.ps1 [-World] [-NoLaneCheck]             # dotnet test, lane check, Godot export, WiX MSI in build/
```

- `./build.ps1 -World` rebuilds `game/world_data/{regents_park,london_p1}` with the `worldbuild` modules (OSM and LiDAR downloads cache in `tools/worldbuild/data/raw/`). See `tools/worldbuild/README.md`.
- The lane check opens a window, so it needs a desktop session. `-NoLaneCheck` is for local builds only, never a release.
- Assets: `& $py tools/assets/build_assets.py [<script> ...]` runs headless Blender 5.3 scripts, the QA gate, review sheets in `build/asset-review/`, and the asset tests. See `tools/assets/README.md`.
- Game dev flags (`--sim`, `--e2e`, `--menu-shot`, `--hud-shot`, `--ride`, `--race`, `--perf`, ...) are documented in the header comments of `game/scripts/Main.cs` and `game/scripts/RideScene.cs`. Pass them after `--`, e.g. `& $env:GODOT --path game -- --sim --rides-dir $env:TEMP/ob-rides`. Any flag that saves rides refuses to run without a `--rides-dir` under the temp folder. Use `--settings-path` so the owner's `%APPDATA%\OpenBike\settings.json` is untouched.

## Architecture

- **`src/OpenBike.Core`** (plain `net10.0`, no Godot reference): physics, FTMS and heart-rate protocol, `Session/RideSession` (the per-frame ride orchestrator), rides and FIT export, ghosts and bots, workouts, sync, and `World/` (world-data readers, road graph, chunk index, route plans, site layouts, the `LaneCorridor` rule). Testable logic goes here. `tests/OpenBike.Core.Tests` mirrors its folders.
- **`src/OpenBike.Ble.Windows`**: WinRT BLE and DPAPI secrets. Only `game/scripts/Platform.cs` references it.
- **`game/`** (Godot C# project referencing both): `App.cs` is the autoload that owns settings, device connectors with their reconnect loops, and sync for the app's lifetime. `Main.cs` is the start screen and ride flow. `RideScene.cs` is the ride loop. `scripts/world/` builds the 3D world. `WorldLoader` loads `WorldKit` (materials, kit models) once on the main thread and builds world pieces as `Steps` off the main thread. `ChunkStreamer` streams a network area's 500 m chunks, built on worker threads and added within a per-frame budget. `SceneryBuilder` and the `*Dressing` classes place area content. `game/world/london_p1/*.tscn` holds hand-placed scenes.
- **World data pipeline**: `tools/worldbuild` (Python, OSM plus Environment Agency 1 m LiDAR, area config in `tools/worldbuild/areas/*.toml`) writes `game/world_data/<area>/` (gitignored). `OpenBike.Core.World` reads it. `regents_park` is the single-loop world. `london_p1` is the road network (`graph.json`, `routes.json`, `chunks/`, and the markings, vegetation, street-furniture, park-kit and facades layers). The game tolerates missing optional layers, but `build.ps1` requires all of them.
- **Coordinates**: data is British National Grid (EPSG:27700; e, n, height). The game frame is `x = e - E0`, `y = h`, `z = -(n - N0)` (`World/WorldFrame.cs`).
- **Assets**: `tools/assets/*.py` builds original geometry in headless Blender 5.3 and exports GLBs to `game/assets/models/`. The game loads only what `game/assets/manifest/<family>.json` lists. Every asset follows `docs/art/art-bible.md` (flat-shaded facets, vertex colour, single full-detail model for landmarks, far LODs for other families as appropriate). The QA gate allows no new defects beyond `tools/assets/qa_allowlist.json`. Lower an entry when an asset is fixed. Statues follow `tools/assets/statues/README.md`, and sound effects follow `tools/sfx/README.md`.
- **Lane rule** (owner's release gate, `game/scripts/LaneCheck.cs`): nothing static from 0.15 to 2.3 m above the road within 1.9 m of the centreline of any rideable road. Anything placed near a road has to pass it.
- **Plans and specs**: `docs/superpowers/plans/` and `docs/superpowers/specs/`. Milestone codes in comments and commits (M11, F2, E8, D P2) refer to the delivery plan outside this repo, `D:/Repositories/openbike-research/reports/OpenBike delivery plan.md`.

## Rules

- Never write the name or trademarks of the commercial cycling app whose UX OpenBike studies anywhere in this repo: code, comments, docs, commit messages or branch names.
- Google Maps Platform APIs, including Street View and Photorealistic 3D Tiles, are authorised for live visualisation of London. Use the local credentials and preserve Google and third-party attribution. Follow the [service terms](https://cloud.google.com/maps-platform/terms) and [tile policies](https://developers.google.com/maps/documentation/tile/policies). Keep live data separate from the offline game. Only derive or redistribute assets from a source whose licence permits that use. Use OpenStreetMap, EA LiDAR, Historic England list entries and appropriately licensed photography for the offline models. Record sources in `content/*/SOURCES.md`.
- Code is MIT. Never copy AGPL code. Credit third-party CC0/CC-BY models in `content/*/SOURCES.md`.
- The repo is public and has no LFS, so keep committed binaries small (each statue commits at most 4 MB).
- Keep API keys in local environment files. Never print, log, commit or package secrets or URLs containing them.
