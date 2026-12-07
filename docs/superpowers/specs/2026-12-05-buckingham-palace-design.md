# Buckingham Palace: world detail pilot

**Status: direction approved by Timothy on 2026-12-05 ("go ahead"); Palace pilot implemented and awaiting visual inspection.** Approval applies to this Palace pilot. Other areas require a later decision.

## Review the direction

![Proposed art direction](assets/buckingham-palace/proposed-direction.png)

**This is generated concept art, not a Blender render or a game capture.** It establishes the intended finish: architecture with depth, readable landmark silhouettes, carefully dressed street edges, faceted foliage and warm daylight. Its building proportions, road layout, furniture placements, taxi and sculptural arrangements are illustrative; the real site and existing route determine those in the game. The rider illustrates scale, not a proposed avatar redesign. The first-person arms in the supplied references do not require changing OpenBike's chase camera.

[Supplied Palace reference](assets/buckingham-palace/user-reference.png) · [All 12 supplied concepts](assets/buckingham-palace/reference-sheet.jpg) · [Current Mall approach](assets/buckingham-palace/current-mall.png) · [Current Constitution Hill approach](assets/buckingham-palace/current-constitution-approach.png) · [Current Constitution Hill return](assets/buckingham-palace/current-constitution-return.png)

## What this pass should achieve

Make the Buckingham Palace area feel like the supplied concepts at cycling speed and from the normal gameplay camera. The improvement must be visible while riding, with the HUD present, rather than only in a staged beauty shot.

The pilot covers the Palace's visible east front and coarse rear mass, forecourt boundary, Victoria Memorial, adjacent formal gardens, the final approach from Constitution Hill and the first 250 m of The Mall measured from node `n14`. Preserve the existing road graph, widths, gradients, turn choices and ride behaviour. Use the real route around the **north** of the memorial; do not move it to recreate the concept's composition.

The principal dressing envelope is approximately BNG **E 528940–529430, N 179610–179940**. This is a working art boundary, not a surveyed footprint or a blanket exclusion mask. Include the Palace's complete existing building footprint for its replacement mass; place the actual garden and furniture masks during the blockout. Blend detail into the generated world over about 50 m at the approaches.

## Evidence from the current project

| Observed now | Consequence for this pass |
|---|---|
| Palace feature `osm-5208404` in `game/world_data/london_p1/chunks/1058_359/world.json`: `style=brick`, `base_h=4.02`, `height_m=23.4`. | Replace this exact generated building with a fitted landmark. A cream recolour alone cannot provide cornices, balcony, columns or window depth. These heights are pipeline inputs, not verified architectural measurements. |
| `SceneryBuilder.Common` extrudes footprints and uses `building.gdshader` for a repeated flat window grid. | Reserve that inexpensive system for the surrounding city; use modeled depth on the Palace. |
| `Landmarks.London` contains BT Tower, London Central Mosque and Snowdon Aviary. | There is no dedicated Buckingham Palace or Victoria Memorial model in that registry. Keep the existing landmarks working. |
| `game/world/london_p1/the_mall.tscn` is an empty `Node3D`. `ChunkStreamer` already loads the area's top-level dressing scenes. | Populate the existing scene; avoid a new world loader or duplicate scene registration. Hand edits already survive pipeline rebuilds. |
| Current ride captures show grey road, broad pale ground without modeled kerbs, repeated modern lamps, very bright rounded trees, generic brick Palace mass and no recognizable memorial. | Address material separation, edge geometry, the missing landmark and foliage shape as well as object count. |
| Props already use `MultiMesh`; trees sway; `NetworkLife` supplies walkers and traffic; detail settings already exist. | Reuse these systems. Do not introduce a second population or traffic simulation. |
| Godot uses the Mobile renderer, a warm directional sun, shadows out to 250 m, and fog starting at 600 m. | Build the look from geometry, material values and baked contact shading. Do not depend on Forward+ effects. |
| The connected Blender file is unsaved and dirty and contains vehicle-related objects. | Author this pilot in a separate saved `.blend` file/background process. Do not clear, save over or repurpose that live scene. |

Three original-game capture runs used the existing `Ride.tscn` harness, Godot 4.7.2 .NET, Vulkan Mobile and the local RTX 4090, with simulated riding and scratch settings/rides under Windows Temp. Captured distances are 850 m approaching from Constitution Hill, 2,880 m on the return down The Mall and 3,200 m after the turn onto Constitution Hill. They are location references, not pixel-aligned before/after pairs with the concept. No performance benchmark has been run.

A separate environment-art/Godot builder review checked the proposed scene loading, generated replacements, road generation and population integration and found no material unanswered planning questions. That review did not validate future assets or runtime performance.

## Research that determines the design

- **Palace:** the Royal Household's [reservicing report, page 7 / PDF page 11](https://www.royal.uk/sites/default/files/media/buckingham_palace_reservicing_programme_summary_report.pdf#page=11) identifies the Mall-facing central balcony and the Portland stone refacing. Use pale stone, a strong central balcony/pavilion, modeled window surrounds, cornices and roof balustrades. Do not retain the current brick treatment. This historical report is being used for architecture, not current occupancy or construction status.
- **Memorial:** [Historic England's entry](https://historicengland.org.uk/listing/the-list/list-entry/1273864) describes a marble pylon, seated Queen, gilt winged Victory, bronze groups, retaining walls and fountain basins. Preserve those contrasting masses and silhouettes; simplify tiny sculpture and inscriptions. The supplied concept is not authority for the sculpture layout.
- **Gardens:** [The Royal Parks](https://www.royalparks.org.uk/visit/parks/st-jamess-park/monuments) documents the formal semicircular flowerbeds and their scarlet summer planting. Use curved planted beds, clipped lawns and dark soil as designed shapes rather than scatter random bushes.
- **Street View:** inspected Google panoramas `l-B-Fq4rEREMkhT_lqKCcQ` (2018-09; 51.5011148831, -0.1407894977) and `-5hy0xZNUzyzicT3-YXHFA` (2017-05; 51.5019510388, -0.1390036187). The first provides useful gate/pier, lantern, paving and forecourt references. The second shows garden-side context. A third-party 2018 panorama was unsuitable and discarded. These are historical references; temporary barriers, flags, kiosks and current traffic arrangements are not established by them. [Open gate-side panorama](https://www.google.com/maps/@?api=1&map_action=pano&pano=l-B-Fq4rEREMkhT_lqKCcQ&heading=300&pitch=5&fov=90). *Superseded in M10 (0.14): not a source for the rebuilt Palace group, Hyde Park Corner group, Mall or Admiralty Arch; those rest on open references only, see `content/landmarks/SOURCES.md`.*
- **Asset search:** [Fab's 12k-triangle Palace](https://www.fab.com/listings/fcc68ab0-ed87-41fd-b8d3-854eaf8b09c1) is a potentially useful performance comparison, but the inspected listing did not establish a CC0/CC BY licence. [TurboSquid's cartoon Palace](https://www.turbosquid.com/3d-models/3d-cartoon-buckingham-palace-1505098) has editorial restrictions. A [Sketchfab Palace candidate](https://sketchfab.com/3d-models/buckingham-palace-01688ca7321647fd9041b7db5c0e73d9) could not be inspected sufficiently to verify its licence. A [CC BY Victoria Memorial scan](https://sketchfab.com/3d-models/victoria-memorial-ed1b757fbe3d4057a86511fda7438e61) lists 826k triangles, but its identity and suitability for London's monument were not established. None is approved for import. This search does not establish that no suitable reusable model exists.

*Superseded in M10 (0.14): not a source for the rebuilt Palace group, Hyde Park Corner group, Mall or Admiralty Arch; those rest on open references only, see `content/landmarks/SOURCES.md`.* Street View supplies visual observation only. Do not turn its imagery into shipped textures or geometry. Reuse an independently sourced model if its identity, licence and style are confirmed; otherwise model the needed forms in Blender. Existing CC0 trees, people and furniture remain available. Record any new model's source, licence and changes in `content/landmarks/SOURCES.md` and the existing `game/assets/SOURCES.md`; add Credits entries if CC BY is used.

## Approaches considered

| Approach | Gain | Limitation | Decision |
|---|---|---|---|
| Recolour the generated Palace and add procedural props | Smallest code/asset effort | Still flat facade and generic sculpture; unlikely to match the supplied quality | Insufficient as the final result |
| Bespoke landmark models and one hand-dressed Palace scene, reusing current systems | Control over recognizable shapes and rich foreground detail; fits the current regeneration boundary | Requires asset work, careful placement and runtime review | **Approved direction** |
| Rebuild the wider London pipeline and replace all vegetation/lighting | Broad consistency eventually | Large scope, delays inspection of one successful area | Defer until the pilot is accepted |

## Art direction and asset brief

**Rich, faceted, sunny London.** Keep clean materials and strong shapes. Put geometry where it changes the silhouette, casts a useful shadow or creates parallax. Use shallow relief or a small shared atlas for details too small to read at riding distance. Avoid rounded featureless tree blobs, neon grass, uniformly flat windows, decorative clutter in the road and photographic stone noise.

| Layer | Required treatment | Priority |
|---|---|---|
| Palace | Broad correct frontage, central balcony and pavilion, corner pavilions, roofline/balustrade; recessed blue-grey windows with frames/sills; projecting cornices, pilasters and restrained bevels. Coarse sides/rear complete the volume. | 1 |
| Victoria Memorial | Stepped circular platform, shaped basins, pale pylon/seated figure, golden winged Victory silhouette, simplified dark bronze groups including lions. Validate real arrangement before modeling. | 1 |
| Forecourt | Black-and-gold gates and rail panels, capped pale stone piers and appropriate ornate lanterns. Repeated ironwork is instanced, not a separate node per bar. | 2 |
| Ground | Distinct road, pavement, forecourt and lawn shapes; raised kerbs with returns at crossings, restrained paving joints, a few drains and tactile details where observed. Ground follows surveyed site and route heights. | 2 |
| Gardens and trees | Semicircular scarlet beds, visible soil border, clipped lawn, layered mature faceted crowns in three green values. Keep the Palace and memorial sightlines open without removing real avenue structure. | 2 |
| Life | Reposition/reuse existing walker/idle figures for small gate-side groups and walkers. Keep current detail caps. Existing traffic/bots remain governed by their current road rules. | 3 |
| Motion and finish | Existing foliage/flag motion; restrained fountain water using the existing water treatment with an appropriate basin scale. No new particle or choreography system. | 3 |

Initial authoring palette (base colours, subject to Godot checks): stone `#DFD2BA`, trim `#F2E6D0`, recess `#A49F93`, glass `#526674`, iron `#20272A`, bronze `#4B4A3E`, gold `#D8A537`, Mall red `#A75E60`, pavement `#D2C7B4`, foliage `#456B2E / #729633 / #A5BA43`. Use a few material families, with small face-value variations. These are proposed values, not sampled measurements from the supplied images.

Retain the existing sun direction for initial integration. Bake subtle contact shading into suitable static surfaces and preserve normal lighting on moving figures. Judge materials in Godot early: Blender's display transform is not the game's. Any later change to shared environment/saturation needs Regent's Park and Hyde Park comparison captures before inclusion. Prefer local material improvements so the pilot does not unexpectedly regrade the whole world.

## Integration constraints

- **Coordinate frame:** network origin is BNG `(528000, 183200)`. Use existing `WorldFrame.ToLocal`: `x=e-528000`, `y=h`, `z=183200-n`. Author in metres. Apply object scales and check export axis conversion against known road points before detailed modeling. The memorial's listed NGR `(529154,179739)` is an approximate registration reference, not a final surveyed anchor.
- **Fit, then detail:** use the actual Palace footprint, graph and local heightmap. Its footprint base is lower than nearby road points; do not place one flat forecourt slab at `base_h=4.02` and assume it meets the road. Use fitted/stepped paving and inspect all kerb contacts.
- **Scene ownership:** `the_mall.tscn` owns the pilot composition and references imported GLBs. If component `.tscn` files are needed, put them in a subdirectory so `ChunkStreamer` does not also auto-load them as separate top-level scenes.
- **Generated replacements:** suppress `osm-5208404` from generic building batches only in `london_p1` once its replacement is available. Replace generated trees, rails and road furniture only inside explicit authored replacement masks/runs. The working art envelope is not permission to delete every generated object in it. Keep unrelated buildings, paths and distant scenery.
- **Road colour:** make the first 250 m of the existing `the-mall` ribbon Palace-side red, with a restrained 50 m transition back to the existing surface outside the pilot. Preserve the existing dash/edge shader, road width, elevation and UV phase. Reuse ribbon generation and duplicate its material for the affected section; do not lay a competing near-coplanar road over it or recolour every road via the shared resource.
- **People:** account for existing walkers when adding gate groups; total figures must stay within the current setting's population cap, rather than adding a second crowd on top. Do not place figures on the cycling track or through gate ironwork.
- **Persistence:** keep authored sources and scenes outside gitignored `game/world_data/`. Regenerating the data must not erase the pilot. No new dependency or content service is required at runtime; the world remains offline.

## Proposed work sequence and inspection gates

These are the implementation stages to carry out **after approval of this direction**. Stop at each visual review if it exposes a wrong silhouette, scale or composition; resolve that before spending time on ornament.

### 1. Register the site and make a plain blockout

Create a separate `content/landmarks/buckingham-palace.blend`. Lay out Palace mass, memorial mass, existing cycling track, kerbs, paving and garden footprints against the current BNG/height data. Export coarse placeholders and compose them in `game/world/london_p1/the_mall.tscn`. Hide the matching generated Palace and only the scenery explicitly replaced by the blockout.

**Inspect in Godot:** the approach from Constitution Hill, returning toward the Palace down The Mall, and the north-side turn. Supply normal chase-camera frames with HUD plus a higher overview for registration. Preserve the complete 4 m Constitution Hill track and 9 m Mall ribbon; furniture and piers remain outside their footprints. Match the real site rather than moving landmarks to make the preview image line up.

### 2. Establish the landmark quality

Confirm reusable candidates if any can meet the licence and quality requirements; otherwise model the Palace and memorial in the separate Blender source. Build repeated window/pilaster bays from linked components, then merge appropriate static surfaces on export. Finish silhouettes and deep architectural features before tiny decoration. Export `game/assets/models/landmarks/buckingham-palace.glb` and `victoria-memorial.glb` with LODs and a compact palette/atlas.

**Inspect in Godot:** Palace and memorial read correctly from 250–500 m; balcony, window depth, gates and sculpture remain convincing at 20–100 m. Show a facade crop and a memorial crop under game lighting, beside the supplied reference. A plain extruded box with a cream material does not pass this gate.

### 3. Dress the foreground and add controlled life

Complete gates/piers, lanterns, rail runs, raised kerbs, paving, beds and curated foliage. Export repeatable new pieces as `game/assets/models/landmarks/palace-furniture.glb`; instance repeated parts through the project's existing batching pattern. Apply the localized road treatment. Reuse existing walking/idle figures and existing traffic behaviour; concentrate a few people at the gates and keep routes clear.

**Inspect in Godot:** the nearest 30 m has convincing scale and edge detail, the next 100 m has deliberate layering, and distant scenery is quieter. There are no duplicate rails/lamps/trees, floating bases, z-fighting paving, trees inside ironwork or unreadable road edges. Compare with the existing scene at the same camera and resolution.

### 4. Optimize, verify persistence and submit the pilot

Use the existing LOD, visibility and detail mechanisms. Starting authoring ceilings: Palace LOD0 **30k** triangles, memorial **25k**, combined repeated-prop contribution visible at once **45k**. Aim for LOD1 around one-third and LOD2 around one-tenth of the respective landmark budgets while preserving their silhouettes. Treat these as provisional ceilings, not evidence that the scene will run at a particular speed. Small trim meshes should batch or disappear with their parent LOD rather than proliferate nodes.

Record same-location before/after frame-time medians, 1% lows, draw calls, triangle counts and loading behaviour at 1280×720 on this machine, for all three existing detail settings. Target 60 fps on the current machine and investigate more than 15% median or 1% low frame-time regression. A 4090 result cannot establish future Android performance. Establish a Palace-local benchmark using the existing harness and a fixed distance/camera; the unmodified `--perf` start-of-route interval measures Wellington Arch, not this site.

Rebuild the world data using the existing worldbuild workflow, reload the scene, ride both directions twice and check the transitions and chunk reloads. Run `dotnet build OpenBike.sln` and `dotnet test OpenBike.sln` after runtime changes. Add a small focused test for any new replacement-mask/road-section math (boundary points, unaffected buildings/roads, shared section endpoints and markings); use rendered checks for visual-only authoring changes. Import/export the Godot project and check for missing GLBs/materials and renderer errors.

Submit three matched before/after gameplay views, facade and memorial detail crops, a 30–45 s unaccelerated ride-through with HUD, overview registration frame, and the measured performance table. Timothy inspects the actual rendered pilot before any work expands to other areas.

## Expected file reach after approval

| File or area | Responsibility |
|---|---|
| `content/landmarks/buckingham-palace.blend` (new) | Saved editable source for the Palace, memorial and new repeatable furniture; separate from the live unsaved scene |
| `content/landmarks/SOURCES.md` (new) and `game/assets/SOURCES.md` | Model provenance, licence and edits; Credits only if needed |
| `game/assets/models/landmarks/*.glb` (new) | The three exports named above and their LODs/materials |
| `game/world/london_p1/the_mall.tscn` | Existing authored scene: placement, authored ground, repeated props and visibility ranges |
| `game/scripts/world/SceneryBuilder.cs` | Suppress the replaced Palace and overlapping generated scenery in narrowly defined site masks; retain current batching elsewhere |
| `game/scripts/world/WorldLoader.cs` | Reuse `NetworkRoads` and road materials for the localized Mall surface section |
| `game/scripts/world/NetworkLife.cs` / existing walkers code, only if required | Budget gate-side figures within the current population rather than duplicating it |
| `src/OpenBike.Core/World/Dressing.cs` and `tests/OpenBike.Core.Tests/World/DressingTests.cs`, only if placement/exclusion math is needed | Small site-specific pure calculations and boundary tests, following existing dressing conventions |
| `game/scripts/RideScene.cs`, only if required | Minimal extension of the existing screenshot/performance harness for a repeatable Palace-local capture |

`ChunkStreamer`, `AssetLibrary`'s Poly Pizza loader, `Landmarks.London`, sensor/session/ride recording code, the route graph and the generic building shader need no redesign for this approach. Any shared code change still needs checks of its existing callers, fixtures and the legacy Regent's Park world.

## Acceptance checklist for Timothy

- [ ] Overall richness, faceting and sunny colour treatment match the supplied concepts in a **real Godot gameplay frame**.
- [ ] Palace, memorial, ornate boundary and formal gardens are immediately recognizable and correctly arranged.
- [ ] Near-road surfaces and edges feel intentionally built rather than empty flat ground.
- [ ] Both approaches and the north-side cycling turn work visually, without obstructing the existing rideable roads.
- [ ] Foliage and people add depth and scale without masking the landmarks or crowding the track.
- [ ] No duplicate generated scenery, obvious floating/clipping, LOD flash or regeneration loss.
- [ ] The delivered ride-through and performance measurements are acceptable.
- [ ] Palace pilot explicitly accepted before another area begins.

## Deliberately deferred

Other London districts and landmarks; a citywide facade/vegetation generator; a new camera or rider; Palace interiors; tiny accurate inscriptions; a day/night or weather system; guard ceremonies; new vehicles or traffic AI; paid asset purchases. The generated preview shows a taxi for context, but adding a taxi model is not needed to complete this world-detail pilot.

The builder can choose bay-module counts, bevel widths, mesh partitions, texture packing, exact LOD switch distances and local prop positions once the measured blockout is established. They must preserve the art direction, real route, source/licence rules and the inspection gates above. Shared lighting changes and any expansion beyond this site return to Timothy for review.
