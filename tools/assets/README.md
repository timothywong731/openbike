# Asset scripts

Each script builds original geometry in a headless Blender 5.3 and exports GLBs to `game/assets/models/`. Sources and credits are in `content/*/SOURCES.md`. Rebuild from the repository root, with the London world data present:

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
