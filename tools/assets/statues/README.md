# Statue pilot

Seven ring-fenced, low-poly bronze and gilt statues, one GLB each. The fixed list is the Wellington Arch quadriga, Victory, Queen Victoria seated, one Victoria Memorial lion with figure, Nelson, one Landseer lion and Achilles. Budgets are 12,000 / 4,000 triangles (LOD0 / LOD1) for the quadriga and 4,000 / 1,500 for the others. Each statue gets at most three generation attempts; after that, build a procedural or kitbash version. Placement in the world belongs to the landmark tracks.

Done so far: `quadriga/`.

## Pipeline (local ComfyUI, then headless Blender)

1. **Concept image** (text only; never photos of the real statues): `comfy/concept_flux2_klein4b.json`. The route's first choice, `comfy/concept_qwen_image.json` (Qwen-Image), works too, but its 20 GB fp8 model stalled when other apps held VRAM on the shared 4090.
2. **Image to shape**: `comfy/image_to_3d_trellis2.json`. Steps: BiRefNet cut-out, crop to the mask, DINOv3 conditioning, TRELLIS.2 structure pass, then a 512-voxel shape pass with no upsample stage and no texture stage. RemeshMesh (solid) closes the open thin shells that TRELLIS leaves on wings and drapery; Blender's voxel remesh destroys those. The graph then decimates to 150k faces and saves a GLB.
3. **Facet**: `facet.py`. It reads `<statue>/recipe.json`, then stands up, scales, mirrors and places each part. It collapse-decimates every part to its share of each LOD budget, gives each face one colour (bronze: dark green-brown patina, lighter on worn ridges, verdigris on tops; gilt: warm gold) and exports `<name>.glb` with nodes `<name>_LOD0` and `<name>_LOD1`. The export is glTF +Y up, with the pivot at the base centre and the front facing +Z. `--review` also renders `<name>-review.png`.

```powershell
cd tools/assets/statues
python comfy_run.py comfy/concept_flux2_klein4b.json --set "4.text=<prompt>" --set 9.noise_seed=101 --out quadriga/a1 --name horse-concept
python comfy_run.py comfy/image_to_3d_trellis2.json --image quadriga/a1/horse-concept.png --set 13.seed=1 --set 19.seed=1 --out quadriga/a1 --name horse-solid
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python facet.py -- quadriga/recipe.json --review
```

`comfy_run.py` writes the resolved graph beside every output as `<name>.workflow.json`, including the prompt and the seeds. The recipe's `generation` and `attempts` fields point at those files.

The review sheet has two rows. Top row: front, right side and three-quarter views of LOD0. Bottom row: top view of LOD0, three-quarter view of LOD1, then the concept images. Each view has a low warm sun and a 1.8 m figure for scale. For QA, run `qa_import.py` and `qa_check.py` once per LOD (see `../README.md`), passing `--objects <name>_LOD0` or `<name>_LOD1`, because the two LODs overlap. `tests/test_statues.py` checks the budgets, the vertex colours, that there are no textures, and the pivot.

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
