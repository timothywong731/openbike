# London street kit

`london-urban.blend` contains 30 original OpenBike meshes, including three London planes, lanterns, flagpoles, ironwork, kerb modules, paving, drains, bollards, signals, the K6 kiosk, hydrant markers, benches and bins. It is editable in Blender. The corresponding game exports are in `game/assets/models/urban/`.

The art follows the owner's Constitution Hill and Apsley Gate concepts. Scale, fixtures and details use the architectural and streetscape observations linked in the [London design](../../docs/superpowers/specs/2026-12-05-london-nearby-design.md). The K6 lettering is mesh geometry. The authoring process incorporates original vertex colour and contact shading. Independent texture, scenery and documentary references remain in the design material.

Run Blender in a separate background process from the repository root.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/urban.py
python tools/assets/surface_detail.py
```

`tools/assets/urban.py` checks the exported metre frame, budgets and colour attributes. The 512 px repeat tile uses a fixed seed and script-generated RGB channels for grain and broad variation. Godot imports it with mipmaps. The flag artwork and cloth deformation are in `game/style/shaders/union_flag.gdshader`. The assets and scripts are distributed under the project MIT license.
