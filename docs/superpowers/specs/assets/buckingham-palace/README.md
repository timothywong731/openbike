# Palace design-pass evidence, 2026-12-05

- `user-reference.png`: copy of Timothy's supplied `C:\Users\Timothy Wong\Downloads\examples\Buckingham Palace.png`, used as a style reference only.
- `reference-sheet.jpg`: inspection contact sheet of all 12 supplied PNG concepts, labeled with their original filenames.
- `proposed-direction.png`: generated art-direction preview from the supplied Palace and Regent Street style references. Illustrative design material; not a measured site reconstruction, gameplay capture or runtime asset. Original generated file: `C:\Users\Timothy Wong\.codex\generated_images\01a246c9-b6c4-7681-9061-97dc4e44bbf9\exec-410a8c03-a3b5-4df2-85b1-cde7b7bdc5ff.png`.
- `current-constitution-approach.png`, `current-mall.png`, `current-constitution-return.png`: unmodified game viewport captures at route distances 850 m, 2880 m and 3200 m respectively. The three capture processes exited successfully. These show the original scene, not the proposal.

Capture command from the repo root, substituting the desired distance and output filename:

```powershell
$reviewDir = Join-Path $env:TEMP 'openbike-palace-review-20261205'
& 'tools/godot/Godot_v4.7.2-stable_mono_win64/Godot_v4.7.2-stable_mono_win64_console.exe' --path game res://scenes/Ride.tscn -- --sim --sim-watts 300 --time-scale 20 --route hyde-park-corner-charing-cross --settings-path "$reviewDir/settings.json" --rides-dir "$reviewDir/rides-mall" --hud-shot "$reviewDir/baseline-mall.png" --hud-at-m 2880
```

The scratch directory must exist. Simulated FITs are saved only in its `rides*` subdirectories. Captures used the existing compiled game, Godot 4.7.2 .NET and Vulkan Mobile at 1280×720 on an RTX 4090. Time acceleration makes this a visual inspection run, not a representative performance measurement.

*Superseded in M10 (0.14): not a source for the rebuilt Palace group, Hyde Park Corner group, Mall or Admiralty Arch; those rest on open references only, see `content/landmarks/SOURCES.md`.* Street View was inspected through the connected tool for historical site details; those images are not included in the repository or proposed as game textures. Architectural sources, model candidates and their limitations are recorded in the [design plan](../../2026-12-05-buckingham-palace-design.md); the panoramas' identities are withdrawn (E8).
