# Statue pilot

Seven ring-fenced, low-poly statues in bronze, gilt, marble or sandstone, two GLBs each (`<name>.glb` for LOD0, `<name>-lod1.glb` for LOD1, as the trees do). The fixed list is the Wellington Arch quadriga, Victory, Queen Victoria seated, one Victoria Memorial lion with figure, Nelson, one Landseer lion and Achilles. Budgets are 12,000 / 4,000 triangles (LOD0 / LOD1) for the quadriga and 4,000 / 1,500 for the others. Each statue gets at most three generation attempts; after that, build a procedural or kitbash version. Placement in the world belongs to the landmark tracks.

Done so far: `quadriga/`.

## Pipeline (local ComfyUI, then headless Blender)

1. **Concept image** (text only; never photos of the real statues): `comfy/concept_flux2_klein4b.json`. The route's first choice, `comfy/concept_qwen_image.json` (Qwen-Image), works too, but its 20 GB fp8 model stalled when other apps held VRAM on the shared 4090.
2. **Image to shape**: `comfy/image_to_3d_trellis2.json`. Steps: BiRefNet cut-out, crop to the mask, DINOv3 conditioning, TRELLIS.2 structure pass, then a 512-voxel shape pass with no upsample stage and no texture stage. RemeshMesh (solid) closes the open thin shells that TRELLIS leaves on wings and drapery; Blender's voxel remesh destroys those. The graph then decimates to 150k faces and saves a GLB.
3. **Shrink**: `facet.py -- --shrink` collapse-decimates the raw GLB to at most 25,000 triangles (positions and indices only, about 300 KB) as `<statue>/sources/<element>.glb`. That file goes into git, so `facet.py` rebuilds the statue without a GPU or the archive.
4. **Facet**: `facet.py`. It reads `<statue>/recipe.json`, then stands up, scales, mirrors, places and trims each part. It collapse-decimates every part to its share of each LOD budget and gives each face one colour. Bronze is a dark green-brown patina, lighter on worn ridges, with verdigris on tops. Gilt is warm gold. Marble is warm off-white with pale grey creases. Sandstone is pale weathered buff-grey. The body colours come from the art bible palette. It exports `<name>.glb` (LOD0) and `<name>-lod1.glb` (LOD1), one node each, named after the file. The export is glTF +Y up, with the pivot at the base centre and the front facing +Z. Every cut is capped, so each island stays closed and the materials cull back faces (`doubleSided` false). `--review` also renders `<name>-review.jpg`.

```powershell
cd tools/assets/statues
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
python comfy_run.py comfy/concept_flux2_klein4b.json --set "4.text=<prompt>" --set 9.noise_seed=101 --out quadriga/raw/a1 --name horse-concept
python comfy_run.py comfy/image_to_3d_trellis2.json --image quadriga/raw/a1/horse-concept.png --set 13.seed=1 --set 19.seed=1 --out quadriga/raw/a1 --name horse-solid
& $blender -b --factory-startup --python-exit-code 1 --python facet.py -- --shrink quadriga/raw/a1/horse-solid.SaveGLB.glb quadriga/sources/horse.glb
& $blender -b --factory-startup --python-exit-code 1 --python facet.py -- quadriga/recipe.json --review
```

`comfy_run.py` writes the resolved graph beside every output as `<name>.workflow.json`, including the prompt and the seeds. The recipe's `generation` and `attempts` fields point at those files.

### Recipe keys

Top level: `name`, `lod0`, `lod1` (triangle budgets), `parts`, and optionally `base` (`size` [w, d, h] m, `at`, `finish`: a slab under the parts), `plinth_m` (the real mounting height, for the review's road-level views; default 0), `concepts` (images for the review strip; a missing one is skipped), `voxel_m` and the free-form `statue`, `generation`, `attempts`.

Per part: `glb`, `finish` (`bronze`, `gilt`, `marble` or `sandstone`), `share` (of the LOD0 budget), optional `share_lod1` (default `share`), `height_m`, `rotate_deg` (XYZ Euler, applied first, to stand the shape up), `yaw_deg`, `mirror`, `at` (base centre, metres, Blender axes: -Y is the statue's front, Z up), `cut_below_m` (trims a plinth the image model added), `voxel_m` and:

- `cut_boxes`: `[[[x0, y0, z0], [x1, y1, z1]], ...]`, axis-aligned boxes in the part's placed space (the axes `at` uses, metres, before the final recentre on the base centre). An exact boolean deletes everything inside each box and closes the cut, and then the crumbs it leaves are dropped. Use it for generated artefacts such as an extra wheel or a stray plinth. Check the cut on the review sheet.
- `procedural: true`: the GLB is already in place, in metres, in the same axes. The placing keys and `cut_below_m` are ignored, all its islands are kept, and it is still trimmed, decimated to its share and coloured.

### Procedural parts

When an element fails its three attempts, or a small piece is easier to build than to generate (a spear, a wheel, a scroll), write a per-statue Blender helper, `<statue>/parts.py`. It builds the pieces as closed meshes in place, in metres, in the recipe's axes, and writes each piece as a plain GLB to `<statue>/sources/<piece>.glb`. Run it before `facet.py`, and list each piece as a part with `"procedural": true`. Commit both the helper and its GLBs.

```python
from pathlib import Path
import bmesh, bpy
from mathutils import Matrix

OUT = Path(__file__).resolve().parent / "sources"
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.05, radius2=.05, depth=3, matrix=Matrix.Translation((1.6, 0, 1.5)))
me = bpy.data.meshes.new("spear")
bm.to_mesh(me)
ob = bpy.data.objects.new("spear", me)
bpy.context.scene.collection.objects.link(ob)
ob.select_set(True)
OUT.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT / "spear.glb"), export_format="GLB", use_selection=True,
                          export_materials="NONE", export_normals=False)
```

Run it with `& $blender -b --factory-startup --python-exit-code 1 --python <statue>/parts.py`.

### Files and git

The repo is public and has no LFS. Each statue commits at most 4 MB: the two GLBs, the review JPEG, `recipe.json`, `sources/` (at most 25,000 triangles each), any `parts.py`, and the workflow records. Send every ComfyUI output to `<statue>/raw/a<N>/`. `.gitignore` keeps everything under `raw/` out of git except the `*.workflow.json` records. Archive the raw outputs, meaning the 150k-face TRELLIS GLBs and the concept PNGs, to `D:/Repositories/openbike-research/assets/statues/<name>/`. Point the parts at `sources/`.

### Review and QA

The review sheet is a 3 x 3 grid, saved as a JPEG of at most 800 KB:
- Top row: front, right side and rear views of LOD0.
- Middle row: three-quarter and top views of LOD0, then a three-quarter view of LOD1.
- Bottom row: two road-level views, then the concept strip.

The road-level views put the eye 1.5 m up, 30 m and 60 m out in front. The statue stands on a stand-in plinth `plinth_m` high. Each view is a 720 px crop of the game's 70 degree, 1080 px tall view, so the statue shows at its true on-screen size. Each view has a low warm sun and a 1.8 m figure for scale.

For QA, run `qa_import.py` and `qa_check.py` on each GLB (see `../README.md`). It must report `boundary_edges` 0 and no `inside_out_islands`. `tests/test_statues.py` checks the following for both GLBs: the budgets, `COLOR_0`, no textures, `doubleSided` false, closed islands, the pivot at the base centre, LOD1 under half of LOD0, and the 4 MB and 25,000-triangle repo limits.

## Models (all added from official Comfy-Org Hugging Face repos; SHA-256 checked)

| File (ComfyUI models folder) | Licence |
|---|---|
| `diffusion_models/flux-2-klein-4b.safetensors` (Comfy-Org/Flux-2-Klein-4B) | Apache-2.0 |
| `text_encoders/qwen_3_4b.safetensors` (already installed; same hash as Comfy-Org/Flux-2-Klein-4B) | Apache-2.0 |
| `vae/flux2-vae-klein4b.safetensors` (Comfy-Org/Flux-2-Klein-4B `flux2-vae.safetensors`, renamed so the owner's own copy is untouched) | Apache-2.0 |
| `diffusion_models/trellis_2_int8_convrot.safetensors`, `vae/trellis_2_shape_vae_bf16.safetensors` (Comfy-Org/TRELLIS.2) | MIT |
| `clip_vision/dino_v3_vit_l.safetensors` (Comfy-Org/TRELLIS.2) | DINOv3 License |
| `background_removal/birefnet.safetensors` (Comfy-Org/BiRefNet) | MIT |

The following are not used, because of their licences: Hunyuan3D 2.0, 2.0-mv and 2.1 (their licences exclude the UK, including outputs), FLUX.2 klein 9B (non-commercial) and RMBG-2.0 (CC BY-NC).

Credit line for CREDITS / `content/landmarks/SOURCES.md`: *Statue shapes made with Microsoft TRELLIS.2 (MIT) from concept images made with FLUX.2 [klein] 4B by Black Forest Labs (Apache-2.0); BiRefNet (MIT) cut-outs; Built with DINOv3.*
