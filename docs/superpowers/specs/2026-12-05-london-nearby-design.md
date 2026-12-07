# London nearby areas: materials, shadows and landmark detail

**Status: approved by Timothy and implemented for inspection.** Timothy requested Admiralty Arch, Constitution Hill, Marble Arch, Apsley Gate and a reusable British urban elements pack after inspecting the Palace pilot. The work uses the concepts in `C:/Users/Timothy Wong/Downloads/examples` as the target for texture and shadow quality.

The final reference photo prompted equal sizes for the three Admiralty carriage arches and a wider Mall. The game places the four-lane art along the main avenue, ending in a three-lane transition and separately paved approaches to the arch. The [implementation report](2026-12-06-london-nearby-verification.md) records the source evidence, fit decisions and results.

## The visual target

![Proposed environment direction](assets/london-nearby/proposed-direction.png)

**Generated concept art, not a game capture or a measured reconstruction.** This board translates the supplied concepts and photographs into one material/lighting direction. Object positions, inscriptions, dimensions, road arrangements and adjacent buildings must come from the site and game data. For example, the illustrated telephone box is not evidence that a kiosk stands on that pavement. Do not copy the apparent car route through Marble Arch. The Apsley House in the board is context, not a promise to rebuild its whole facade.

The original folder is the primary style reference. In particular use **Constitution Hill.png**, **Apsley Gate.png**, **Buckingham Palace.png**, **Wellington Arch.png**, **Trafalgar Square.png** and **Whitehall Cenotaph.png**. Use **Oxford Street.png** and **Regent Street.png** for street edge detail and restrained surface variation. [Existing folder contact sheet](assets/buckingham-palace/reference-sheet.jpg); Constitution Hill and Apsley Gate were also inspected full size in this research pass.

The quality target is richer than the current Palace implementation alone: bright, richly shaded, faceted London, with convincing material separation and layered foliage. Added props without improved surface and lighting treatment do not satisfy the request.

At cycling speed the intended hierarchy is:

```text
near 0–30 m     aggregate, paving joints, kerb faces, contact shade, readable prop scale
mid 30–150 m    canopy shade, column depth, rails/flags/lamps, repeated architectural bays
far 150 m+     strong landmark silhouettes, quieter texture, gentle atmospheric separation
```

Keep the existing chase camera and HUD. The first-person arms in the concepts do not request a new camera or avatar. Remain sunny and inviting; do not reproduce the photo's wet road, overcast exposure or photographic leaf noise.

## Current-world audit

The implementation baseline is `8cb25c6` on `feat/buckingham-palace`, workspace `D:/Repositories/openbike-palace`. Main remains isolated. [Palace verification and measured limitations](2026-12-05-buckingham-palace-verification.md).

| Observed in the project | Required response |
|---|---|
| `SceneryBuilder.Multi` sets `CastShadow=Off` for its tree, railing, lamp, bench and bin batches. | Restore selective nearby scenery shadows; a sun light alone cannot create canopy shade from disabled casters. Avoid enabling every tiny prop's shadow indiscriminately. |
| Road and terrain shaders mostly output flat albedo. `AssetLibrary.Load` disables imported normal maps and sets roughness to 1. | Add authored surface detail and material response where it will be seen; preserve compatibility for existing assets. |
| `GameStyle.tres` uses ambient energy 0.75, saturation 1.15; the sun is warm, energy 1.2, 250 m shadow range. | Tune sun/ambient balance and shadow filtering against the supplied concepts, rather than only darkening every material or raising contrast. |
| The shader `flag_wave.gdshader` draws navy/orange OpenBike banners. | Reuse its deformation for a separate Union Flag material; preserve branded banners on unrelated routes. |
| Admiralty and Apsley are procedural `ArchGeometry` cutouts, with a single route passage and coarse stepped heads. | Replace exact arch IDs with three-dimensional landmark models, including all visible entrances and facade detail. Retain the procedural fallback if the corresponding model is absent. |
| Marble Arch way `41772567` exists in the cached features but no matching monument appears in the generated chunk buildings/arches. | Add an independently placed authored landmark. Guard its exact ID as a replacement too, so regeneration cannot create a duplicate if the pipeline later emits it. |
| Area-level `.tscn` files are already loaded by `ChunkStreamer`; static props already batch by tile/material. | Reuse those boundaries, rather than introducing a scene registry, asset service or new world streaming system. |

New baseline HUD captures, High detail, 1280×720, simulated 300 W, time acceleration only to reach the location: [Constitution Hill at 600 m](assets/london-nearby/current-constitution.png), [Apsley passage at 35 m](assets/london-nearby/current-apsley.png), [Admiralty passage at 1,900 m](assets/london-nearby/current-admiralty.png), [Marble Arch vicinity at 6,115 m](assets/london-nearby/current-marble.png). These passage frames document clearance and surface quality; they do not substitute for facade review cameras. Scratch settings/FITs are under Windows Temp. No new performance benchmark is claimed by this design pass.

These baseline captures completed, but the forced exits inside Apsley/Admiralty reported existing resource-use warnings (20 objects/8 resources and 8 objects/4 resources respectively). Constitution/Marble exited without those warnings. Preserve these logs as baseline evidence; check model/mesh/material ownership during the next implementation and distinguish pre-existing shutdown warnings from regressions.

## Scope and build approach

| Approach | Benefit | Cost / limitation | Proposed decision |
|---|---|---|---|
| Add more instances of the existing generic props | Smallest asset change | Leaves flat surfaces, missing canopy shade and generic arch silhouettes | Insufficient |
| Shared materials/shadows pass + a compact reusable pack + authored landmark scenes | Improves the whole visual foundation while retaining local identity; follows the Palace integration | Requires material calibration and clearance/streaming review | **Recommended; engineering choice proposed here** |
| Switch to Forward+ and build a photoreal city/PBR asset library | More lighting effects | Different style and renderer/hardware scope; unnecessary for the supplied concepts | Exclude from this pass |

Shared surface/lighting improvements apply to the existing world, including the Palace and regression views in Regent's Park and Hyde Park. New prop placements and landmark replacements are limited to the four requested places and the connecting Mall avenue. This does not rebuild every London road or add locations from the rest of the concept folder.

The order is **visual foundation → reusable pack → Admiralty/Mall → Constitution Hill/Apsley → Marble Arch → combined verification**. Settle the texture and shadow finish on the existing Palace and Constitution Hill before spending time on decorative architecture.

## Materials, textures and lighting

### Surface treatment

Use small original tiling textures and compact shared materials, with geometry still carrying large forms. All scale values below are authoring targets, not surveyed measurements.

| Surface | Required treatment | Avoid |
|---|---|---|
| Grey asphalt and red Mall surface | Fine aggregate visible nearby, restrained roughness variation and broad low-contrast patches. Keep original metre UVs and road marking phase. Fade fine detail with distance/mipmaps. | Glitter, large repeated stains, wet mirror highlights, noisy high-frequency texture at riding distance |
| Stone/marble | Shallow course joints, subtly different block values, pale warm vs cooler white material families, beveled edges and restrained baked crevice shading. Model columns, arch soffits, window recesses and cornices. | Photograph pasted onto a flat wall, giant dark mortar, a uniform cream extrusion |
| Pavement and kerbs | Slab modules about 0.6–1.2 m, subtle joints/value changes, vertical kerb faces and fitted dropped returns where observed. Grounded drain/utility details. | A second flat ground sheet over the terrain or tiled joints stretched across crossings |
| Iron, gold, wood, glass | Dark readable iron, restrained gilt accents, wood slats with mild grain, darker glass with varied roughness and modest specular response. | Every surface equally matte, luminous black metal, noisy or transparent-sort-heavy glass |
| Grass, soil and foliage | Broad muted-green variation beneath faceted crowns, darker inner canopy/branch junctions, warm lighter sunlit planes, patches of exposed soil at bases. | Neon flat lawn, identical lime-green blobs, random clutter or dense photoreal leaf cards |

Start with 512–1024 px repeat tiles; 1024 px maximum for a shared prop/detail atlas. Use mipmaps and anisotropic filtering for ground surfaces; keep generated/chunk texture phase in stable world/metre coordinates so seams do not jump at chunk boundaries. Pack AO/roughness channels where useful, with at most four texture samples per simple ground material as the initial ceiling. Do not add a per-prop texture set when palette/vertex colour suffices. New textures must be original reproducible procedural/baked assets or have verified licences.

Existing landmark surfaces, including the Palace, must participate in this material pass. Baking contact occlusion and changing material resources must not require replacing the already approved geometry. If `AssetLibrary` needs normal/roughness preservation, add a narrowly scoped opt-in; its current callers retain their established behaviour until reviewed.

### Shadow and atmospheric treatment

Keep Godot's **Mobile renderer**. The official [renderer feature matrix](https://docs.godotengine.org/en/stable/tutorials/rendering/renderers.html) excludes SSAO, SSIL and directional-light PCSS from Mobile. Do not build the plan around toggles that cannot produce those effects here.

- Enable real directional shadow casting selectively for mature trees and the larger nearby lamp/rail/landmark forms. Keep clouds, birds and negligible tiny props out of the shadow passes. Preserve current population caps.
- Use filtered directional shadows and tune cascade distribution, bias and resolution in the actual game. Initial calibration range is 180–250 m; do not simply extend it to the whole map and lose foreground quality. Use existing detail settings for cheaper Low shadows and richer Medium/High shadows; no new graphics menu is required.
- Bake subtle local AO into new static architecture/props or vertex colours. It must complement direct shadows rather than paint permanent directional shadows onto moving foliage or riders. Keep arch interiors shaded but readable while riding through them.
- Reduce excessive flat ambient fill only far enough for visible depth; retain cool sky fill, warm sun and detail in the shade. Check the rider, HUD, cream architecture and red asphalt for crushed blacks or clipped highlights.
- Use modest depth fog and a coherent sky palette for distance separation. Retain recognizable skyline landmarks; no depth-of-field or motion-blur requirement for gameplay.
- Inspect stationary and moving frames for shadow shimmer, detached contact shadows, alpha shimmer and cascade transitions. A pretty still is insufficient.

## Landmark and corridor briefs

### Admiralty Arch and the connecting Mall

The user's [front](assets/london-nearby/user-admiralty-front.png), [passage](assets/london-nearby/user-admiralty-passage.png) and [oblique](assets/london-nearby/user-admiralty-oblique.png) photos establish the desired depth. [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1238982) confirms the concave elevations, three carriage arches, separate pedestrian passages, columns, cornices and crowning attic.

Build the curved wings, deep arch tunnels/soffits, engaged columns, rusticated piers, window bays, cornices, balustrades, end pediments and simplified relief panels. Include the rear/side mass visible after riding through; no interiors beyond the open passages. Use shallow relief for inscription/heraldry rather than unreadable dense sculpture. Keep the **north carriage opening** clear for the existing route; the central gate may be modeled closed without crossing the rideable passage.

Extend the red Mall treatment along the **whole existing `the-mall` edge**, replacing the pilot's 250–300 m fade. Continue kerbs, rails, mature plane-tree rhythm, ornate lamps and separate white flagpoles with blue shoes where the site/reference supports them. The [Royal Parks landscape description](https://www.royalparks.org.uk/media/2421/download?attachment=#page=139) identifies this as a red, tree-lined ceremonial avenue with flagpoles. Adopt a **ceremonial Union Flag presentation**, requested through the supplied flags image, without adding an event/calendar mode or assuming it represents the street on every date. Model correct asymmetric diagonal flag detail and reuse existing wind deformation. Keep branded event banners elsewhere.

Do not rebuild Trafalgar Square or copy construction barriers from the 2022 panorama. Urban clutter belongs on the side pavements, not on the ceremonial sightline.

### Constitution Hill

Match the original concept's mature faceted canopy, rich sun/shade pattern, ironwork, kerb definition and readable foreground. Respect the game's **683.4 m, 4 m-wide, car-free track**; the concept's broad red traffic road is not authority for changing the route. Keep its asphalt grey and dress the adjacent real road/park edge as context. The [Royal Parks management plan, landscape page 106](https://www.royalparks.org.uk/sites/default/files/2023-06/st-james-and-green-park-management-plan.pdf#page=106) describes the shady cycle/pedestrian corridor and plane-tree avenues.

Use several forked-trunk and layered-crown variants rather than adding density everywhere. Maintain existing tree locations outside narrowly defined replacement runs. Sample ground per trunk/kerb; preserve path junctions and openings in rails. Place benches/bins in park-side pockets with walking space and clear views toward Wellington Arch/Palace. Blend into the Palace's existing masks and assets at `n14`; each stretch must have one owner.

### Marble Arch

[Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1239534) identifies three openings, Corinthian columns, sculpted spandrels/panels, attic and ornate iron gates. Preserve the larger middle passage and two smaller sides, column plinths, strong attic silhouette and cool white stone. Include passage depth and both visible faces; simplify relief into readable forms. Do not put Wellington Arch's quadriga on its roof.

Author the monument at the cached footprint; the existing cycling route passes beside it. Add a restrained local plaza/kerb/park boundary treatment, bollards and appropriate lamps/signals. Preserve all riding edges and actual access gaps; do not redirect the route through the monument to imitate the concept board. No Oxford Street-wide building replacement is included.

### Apsley Gate

[Historic England's Decimus Burton Screen entry](https://historicengland.org.uk/listing/the-list/list-entry/1278089) describes Portland stone, Ionic columns, three entrances, an enlarged central opening/frieze and flanking railings. Model that long low screen, not another freestanding triumphal arch. Include column spacing/capitals, entablature, central relief silhouette, piers and ironwork. Keep the **western passage** clear where the 4 m cycling route currently crosses it.

Dress the entrance/crossing with fitted paving, lowered kerbs, rails, modest bollards and signals at verified crossing locations. Apsley House and the lodge remain contextual generated buildings; only a local material correction needed to harmonize the gate is in scope. No full interior/facade rebuild of either.

## Reusable London urban pack

Build a compact coherent kit, rather than scattering every object in every location. Feet/pivots at ground level, metres, consistent forward axis, shared palette, applied scale; repeating rails/kerbs have matching endpoints. Below are initial visual dimensions/budgets, to be fitted from references during authoring.

| Family | Included variants / scale target | LOD0 authoring ceiling per asset |
|---|---|---|
| Ground modules | Straight/return/dropped kerbs, paving slab, tactile patch, drain grate, utility cover, hydrant cover + yellow H marker | 100–600 triangles |
| Boundaries | 2 m iron railing, end/corner post, simple gate panel; black bollard ~0.9 m; keep-left island bollard | 300–1,200 |
| Lights and flags | Park lantern, ceremonial multi-lantern, modern twin-arm head; independent ceremonial pole + blue base; Union Flag cloth | 800–2,500; cloth under 200 |
| Seats and waste | Timber/iron bench ~1.8 m; park bin and street bin around 1 m high | 600–1,800 |
| Signals | Three-aspect road head/post, pedestrian head/push button, small controller cabinet | 400–1,600 |
| British identity | Red K6 telephone kiosk, ~2.4 m high, shallow domed crown, glazed grid and TELEPHONE panel | 3,500 |
| Vegetation companion | Three mature plane-tree variants, forked trunks, clustered faceted crowns | 1,500–3,500 |

The K6 proportions/features follow [Historic England's kiosk entry](https://historicengland.org.uk/listing/the-list/list-entry/1420379). Add a reusable kiosk even if no exact kiosk site falls inside this pass; do not invent street positions to demonstrate it. It can be inspected on the kit review stage. London hydrants are represented by underground covers and the yellow H locator described by [London Fire Brigade](https://www.london-fire.gov.uk/about-us/services-and-facilities/techniques-and-procedures/hydrant-inspection/) and [Bedfordshire Fire and Rescue](https://www.bedsfire.gov.uk/business/water-hydrants), not a US red standpipe.

Use the already included CC0 bench/bin/fence assets as candidates for refinement before authoring replacements. [Kenney City Kit (Roads)](https://kenney.nl/assets/city-kit-roads) is a verified CC0 alternative containing signs and signals, but not approved wholesale for import: inspect the downloaded individual geometry and whether its forms fit British references. Prefer original small distinctive pieces over importing a whole pack. No purchase or dependency installation is needed for this proposal.

Signal geometry is visual dressing only in this pass. It must not introduce a new stopping rule or imply that traffic simulation has been upgraded. Keep static indications consistent with the currently moving lane, with no autonomous signal cycle controlling cars. Do not put stop lines/signals on unverified junctions. Existing walker/car/bot simulation is reused without increasing total caps.

## Integration, persistence and clearance

- Coordinate frame remains BNG origin `(528000,183200)`, `WorldFrame.ToLocal`: `x=e-528000`, `y=h`, `z=183200-n`. Author/export metres from separate saved Blender sources/background sessions; never reset the user's live Blender scene.
- Exact replacements in `london_p1`: Admiralty `osm-17074208` and Apsley `osm-185548919` in chunk `1059_360` / `1056_359`; check their **arches**, not only buildings. Marble `osm-41772567` currently absent from generated monument batches but present in cached OSM features. Footprint envelope approximately E527844.81–527863.20, N180962.32–180974.85. These are current cached registration inputs, not surveyed architectural dimensions.
- Admiralty's existing passage anchor is `(529967.8,180310.29)`; Apsley's western passage anchor is `(528321.14,179867.14)`. Preserve full current graph width, plus at least 0.1 m side clearance and existing 6 m vertical clearance in those traversed openings. Inspect the complete swept road ribbon, not just its centre point. If physical facade spacing conflicts, resolve the blockout before detail; never narrow the track silently.
- Road graph, gradients, collision/trainer/session behaviour remain unchanged. Preserve ribbon joins, widths, original UVs and closing seams. Change materials in place; do not replace intact road curves with disconnected segments or overlay a second road.
- Existing `the_mall.tscn` owns Palace/Mall/Admiralty dressing. Existing `hyde_park.tscn` owns the Apsley/Constitution/Marble compositions. Keep child scenes in subdirectories to prevent `ChunkStreamer` auto-loading them twice. Repeated props use the existing per-tile MultiMesh approach; landmarks remain area-level with distance visibility.
- New replacement masks are feature/category-specific and enabled only when the corresponding replacement assets exist. Do not reuse the Palace rectangle as a blanket suppression area. At shared boundaries retain exactly one kerb/rail/tree/flag owner; preserve public paths/crossings and distant scenery.
- Sample heights at bases, kerb endpoints and slopes. Check full prop footprints outside all public riding ribbons/crossings and existing footpaths. Small props should be at least 0.5 m clear of the rideable edge; kerb faces sit beyond the existing width. No floating bases, z-fighting slabs or ironwork through trees.
- Generated world data stays untouched; new sources/placements remain tracked outside `game/world_data`. Test regeneration using a separate output/test project, as in the Palace pass. Document provenance in existing source/asset credit files; user/Street View/stock photos are reference only and are not shipped as model textures.

## Delivery stages and gates

A fresh environment-art/Godot builder checked this design read-only and reported **nothing important left** to answer before planning. That is a design completeness check, not validation of future runtime performance or visual fidelity.

1. **Materials/shadow calibration.** Capture fixed before/after Palace, Constitution Hill, Hyde Park and Regent's Park views. Author a small material study using existing geometry, tune tree shadows/ambient balance/ground microtexture under Mobile. Inspect at rest and in motion. Reject flat shadowless foliage, grainy roads, crushed shade or broad palette regressions before extending the look.
2. **Reusable kit.** Export sources/GLBs, material palette/textures and an in-game review stage showing scale and 0–30 m detail. Refine/reuse existing CC0 assets where they fit. Check geometry, seams, metre scale, pivot, material/AO import and licence records. A phone box on the review stage does not require inventing a site placement.
3. **Admiralty/Mall.** Fit a plain three-dimensional blockout against the complete north-passage road before refining curvature/columns/tunnels. Extend the red avenue and ceremonial flag/pole treatment with no duplicate pilot dressing. Review approach, passage, far side and 3/4 facade views.
4. **Constitution/Apsley.** Build the shaded avenue and screen, preserving western passage, 4 m track and all crossing gaps. Review both directions, nearest canopy/kerb detail and the Palace transition.
5. **Marble Arch.** Fit the monument and local edges from cached footprint/heights; review both faces and the route running beside it. Keep the road beside the landmark intact.
6. **Combined verification and handoff.** Build/test, import/export, regenerate in a separate test project, traverse both directions twice with streaming diagnostics, compare material/lighting across all affected areas, then deliver actual captures and a playable preview. One independent complete-change review precedes the final handoff.

Initial landmark ceilings: Admiralty **45k**, Marble **25k**, Apsley **20k** LOD0 triangles; generated LODs must retain openings and silhouettes. These are separate from corridor instanced contributions and the existing 91,197-triangle Palace source. Report **visible rendered triangles, shadow draws and draw calls**, not just source totals. Prop detail fades around 200–400 m; landmarks around 1,500 m, with textures fading much earlier as appropriate. Tune by measurements rather than treating these budgets as proof of performance.

Use the existing Low/Medium/High settings at 1280×720, same machine and fixed camera/path. Record baseline and after median/p99 frame times, 1% lows, GPU time, draw calls, rendered primitives, maximum chunk step and holes. Repeat alternating A/B runs if presentation tails vary, verifying actual model/material state in logs. Target ~60 fps median here and investigate any >15% median or p99 frame-time regression. The Palace pass already has variable tails; do not call ~60 median a 60 fps floor. No Android/low-power guarantee follows from an RTX 4090 result.

Runtime math changes get small focused regression tests: asset/area/ID fallback, masks/boundaries, shared road joins/UVs, full-width arch clearance, cross-path exclusions and setting mapping. Asset generators get finite/bounds/budget/pivot/contact/clearance assertions. Visual-only edits are checked by actual renders rather than tests mirroring the code. Run `dotnet build OpenBike.sln` and `dotnet test OpenBike.sln` after runtime changes; baseline is 578 passing tests.

The review package must include matched HUD views for all four areas, arch approach/inside/rear views, a near-ground material crop, moving canopy-shadow footage, a kit sheet, wider Palace/Hyde/Regent regression views, registration overview, measured performance and refreshed Windows preview. Use unaccelerated 30 fps footage; dev time acceleration is only for reaching screenshot positions. Label concept art and inspection cameras clearly.

## Expected file reach

| File(s) | Responsibility |
|---|---|
| `game/style/GameStyle.tres`, `game/scripts/RideScene.cs`, `game/project.godot` only if filtering/shadow settings require it | Shared lighting, grading, fixed review views and renderer quality settings |
| `game/style/materials/road.tres`, `terrain.tres`, `game/style/shaders/foliage_sway.gdshader`, new reusable surface/Union Flag resources | Scaled texture, foliage/contact shading, correct flag art; preserve markings and existing branded flags |
| `game/scripts/world/SceneryBuilder.cs`, `WorldLoader.cs`, `AssetLibrary.cs` and `ChunkStreamer.cs` only if detail propagation is required | Selective shadows, existing batching, material opt-in, exact arch/furniture replacement and road material scope |
| New small site-rule file beside `PalaceSite.cs` and focused tests | Multi-site masks/IDs/clearance rules; retain the Palace's proven registration and fallback |
| `tools/assets/urban.py`, `content/urban/london-urban.blend`, `game/assets/models/urban/`, `game/assets/textures/urban/` (new) | Reproducible shared kit, tiles/atlas, review stage; no generic asset framework |
| New `tools/assets/london_landmarks.py`, three `.blend` sources in `content/landmarks/`, three landmark GLBs | Authored Admiralty/Marble/Apsley geometry with clear passages and generated LOD imports |
| Existing `game/world/london_p1/the_mall.tscn`, `hyde_park.tscn`; child scenes/scripts as needed | Persistent placements and clear site ownership |
| Existing `SOURCES.md` files, this design's assets and a later verification report | Provenance, concept/baseline separation, evidence and measured results |

The builder may choose mesh subdivision, exact tile/atlas layout, repeating-bay counts, shadow filter quality and local material values within these constraints, settling them through early Godot inspection. Do not turn the initial ceilings into targets to fill. No new traffic simulator, crowds/events system, weather/day-night system, interiors, avatar redesign, citywide scene editor, renderer migration or work on other concept-folder locations is included.

## Research record

Research date: 2026-12-05. User photographs are the four attached images, copied above for this design only; two bear stock watermarks and are never to be embedded into runtime assets. Google Street View is observation only, not a texture/mesh source. Useful panoramas inspected: *Superseded in M10 (0.14): not a source for the rebuilt Palace group, Hyde Park Corner group, Mall or Admiralty Arch; those rest on open references only, see `content/landmarks/SOURCES.md`. Marble Arch's panorama was superseded in M11 (0.15; Marble Arch rebuilt from open references); see `content/landmarks/SOURCES.md`.*

- Admiralty: `HBjPndKv9BH9nlEr8aYwAQ`, 2022-06, 51.5068051,-0.1284558. Reverse heading 225° shows tunnel depth/soffits; forward heading shows the Trafalgar-side context and temporary construction, not a full facade survey.
- Constitution Hill: `Yz3rSARv1XWRlGzHNhtbwA`, 2022-06, 51.5022943,-0.1451170, heading 120°. Mature planes, rail boundary and the relationship between road and park-side path.
- Apsley: `egLjx75XZyPMyEhwqMox0A`, 2022-08, 51.5028611,-0.1519929, heading 10°. Screen/House/crossing context. `XQ-1wTnMg3GA8VVizSHQ0g`, 2012-05 was obscured by a bus and is not sufficient for geometric decisions.
- Marble: no longer cited. Marble Arch was rebuilt in M11 from open references only (OpenStreetMap, the EA LiDAR DSM, Historic England list entry 1239534 and look-only Commons photographs); see `content/landmarks/SOURCES.md`, Hyde Park west and Park Lane.

Panoramas are dated references, not verification of present-day construction, flags or exact furniture positions. Sources are linked beside each design claim. No new third-party model or texture has been downloaded/imported in this pass.
