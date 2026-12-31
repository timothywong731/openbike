# Blender and OpenBike

## Trace the asset first

Read `AGENTS.md`, `docs/art/art-bible.md`, `tools/assets/README.md` and the relevant section of `content/landmarks/SOURCES.md`. Search for the ID with `rg -n -F <id> tools/assets game/assets/manifest game/scripts content/landmarks`. Inspect nearby generators and tests. Preserve unrelated work. A hand-authored landmark, street site and bridge can have different frames and height conventions.

Use the current task worktree. When needed copy the relevant ignored world data from the primary checkout to the same relative path. The survey reader expects chunks below `game/world_data/london_p1` and cached 500 m GeoTIFFs under `tools/worldbuild/data/raw/lidar/{dtm,dsm}`. Check for missing tiles before running it. The reader can request them from EA. Keep Blender builds reproducible offline by committing the measured parameters, never a dependency on an API key.

### Read-only survey example

Run PowerShell at the worktree root. Substitute the target OSM way IDs, including each confirmed building part. Set the Python path for this command or session.

```powershell
$primary = Split-Path -Parent (git rev-parse --path-format=absolute --git-common-dir)
$py = "$primary/tools/worldbuild/.venv/Scripts/python.exe"
$env:PYTHONPATH = "$PWD/tools/worldbuild"
& $py -c "import sys; sys.path.insert(0,'tools/assets'); from _landmark_survey import AREA,Lidar,survey_site; print(survey_site('blewcoat',[165847989],AREA,Lidar()))"
```

For a generator that actually consumes a wave survey, `& $py tools/assets/_landmark_survey.py $wave "$id=$way" --route $route` merges into that wave's JSON. Verify the route in routes.json. Do not run this over other schemas.

- The survey helper returns absolute elevations. Its eaves field is DSM P60, top is the maximum, levels is a heuristic and wall defaults to brick. Confirm them. The helper can return only the largest exterior when parts are disjoint and drops interior rings. Preserve other wings and courts from the source geometry. The default bearing is zero. Nearest route is a viewing hint.
- In `tools/assets/street_landmarks.json`, site is grid east/north, outline is local east/north offset, ground is OD and eaves is relative. Inspect special cases. The CCW edge from A to B has outward direction `(dy, -dx) / length`. Pick the street edge from real evidence. Check the dot product with the vector towards the viewer. Curving frontages may span several edges.
- `street_landmarks.model` adds ground once. Check entranceRise, seat_entrance and RAISED_FRONTS to avoid applying steps twice. Inspect the export transform and runtime placement. The game axes are `(e − E0, h, −(n − N0))`. Avoid double rotation, translation or elevation.

## Build the model

1. Make the surveyed mass in metres with local Blender Z up. Split changes of level, recesses, curved corners, voids and projecting wings before detailing. Keep courtyards open. Build sections for stepped or sloping sites so ground contacts stay supported without burying the entrance.
2. Reconstruct roof sections from evidence. Use ridge and eaves lines, stepped parapets, roof falls, dormers, setbacks and plant only where observed. Compare a flat shaded silhouette and top view to the sources before detailing.
3. Lay out an elevation on its own baseline. Mark bay centres, floor lines, entrance and corner offsets from the measured width and rectified photographs. Preserve irregular spacing, blind bays and asymmetry. Build real depth with reveals, jambs, recessed glazing, window bars, sills, cornices and entrance recesses. Carry observed details around the corner. Vary repeated elements only as supported by the evidence.
4. Use existing primitives. In the street family, `city_landmarks.prism(m, outline, z0, z1, colour)` extrudes a simple polygon. Split around voids. `KitMesh.box(x, y, z, w, d, h, colour)` uses base z and centred x,y. For local face work save `start = len(m.verts)`, build across X with negative Y outward, then call `street_face(m, outline, i, start)` once. Use lathe profiles only for rotational forms. Read the helper signatures before calling.
5. Check dispatch. `photo_elevations.FRONTS` is checked before bespoke branches in `street_landmarks.py`. Use a site-specific body for a distinct footprint or roof. Confirm that a shared builder has not reintroduced a generic roof, emblems, lettering or an extra entrance. For statues inspect `tools/assets/statues/README.md`, pose, pedestal and silhouette. For bridges measure spans, piers, deck profile, railings and undercroft clearance. Coordinate with road geometry. Check runtime flags or lighting separately.
6. Match observed material boundaries, bond, trim, patina, glazing and roughness using the game's palette, flat facets, vertex colours and existing shaders. Avoid baking sunlight or shadows into base colour. Keep a single full-detail hero mesh and follow the builder's triangle budget. Use the smallest detail that remains legible on approach. Keep mesh contacts clean.

## Export and prove it works

Example for a single **street** asset after editing. Verify that the ID exists before running. An unknown ID can silently export nothing. Check logs, output timestamp and geometry. Use the owning build script for other families.

```powershell
$id = 'blewcoat'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$env:GODOT = "$primary/tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe"
& $blender -b --factory-startup --python-exit-code 1 --python tools/assets/street_landmarks.py -- $id
if ($LASTEXITCODE) { throw 'Blender export failed' }
& $py tools/assets/build_assets.py --no-build --glb "game/assets/models/landmarks/$id.glb"
if ($LASTEXITCODE) { throw 'Asset checks failed' }
dotnet build OpenBike.sln
if ($LASTEXITCODE) { throw 'Build failed' }
& $env:GODOT --headless --path game --import
if ($LASTEXITCODE) { throw 'Godot import failed' }
```

- Inspect `build/asset-review/landmarks--<id>.png`. Review QA for floating parts, normals, topology and z-fighting. Fix defects. Never raise the allowlist. Add regression tests for the corrected dimensions, street-facing edge, sources or missing feature. Test affected neighbours if editing shared code.
- Verify `game/assets/manifest/heritage.json`, `destinations.json`, relevant placement code, exclusion of generic buildings, `game/assets/cameos/views.json` and preview imagery as applicable. Ensure the hero GLB import has `meshes/generate_lods=false` and retains shadows. Check actual placement in Godot. For simulated rides follow the flags in Main.cs and RideScene.cs with isolated settings and temp rides. Keep owner settings untouched.
- Match field of view, eye level and angle before comparing reference and capture. Check roof line, proportions, number and shape of openings, ground contact, distinguishing details and view from the opposite approach. Check the silhouette at distance and door scale close up. If a tree blocks comparison, obtain another angle before judging.
- Run the graphical lane check as in `build.ps1` for placement changes. Nothing static 0.15–2.3 m above the road within 1.9 m of a rideable centreline. Resolve conflicts through evidence and placement checks. Do not distort landmarks to make a test pass. No release or publication unless requested.
