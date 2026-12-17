# Art bible

OpenBike 1.7 aims for polished stylised 3D. Match the rider’s proportions and material definition, the warm sunlight,
colours and street detail of the 18 London concepts, and the light settings in [light-and-palette.md](light-and-palette.md).
Judge silhouettes at riding speed and inspect contact shadows, material transitions and joints in a still at rider height.
The pipeline that checks exports is `tools/assets/build_assets.py` (see `tools/assets/README.md`).
The Mall’s lamp standard (`tools/assets/mall_lamp.py`, section 8) is the reference for architectural metalwork.

## 1. Shape and shading

- **Keep crisp edges at construction joints.** Use split normals for stonework, frames, metal edges and changes of material.
  Bevel exposed edges that catch sunlight. Smooth continuous organic forms such as limbs, faces, tree crowns and shrub masses.
  Keep a hard boundary between individual leaf clusters and the bark. Use the rider as the reference for people.
- **Scale detail by graphics setting.** Keep silhouettes readable on Low. Medium adds scattered grass and leaf grain.
  High adds folded leaf sprays, foliage shadows and reflections of on-screen scenery on water.
  Ultra uses denser planting, more sprays, longer pedestrian animation range and finer reflection sampling.
  Sky reflections, moving ripples and wind-responsive cloth work on all presets where those objects are present.
- **Preserve authored data.** Tree UVs carry the leaf mask and phase. Colour alpha weights sway.
  Keep both on export. Street furniture uses UV2 for paint and state. Water and cloth share the weather wind.
- **No painted gradients across a face.** Colour changes happen at edges. The only gradients in vertex colour are the low-frequency
  occlusion terms of section 3 (contact and cavity), which are bakes of the light, not of the material.
- **Facet size by how close the asset is seen**, so the faceting reads at the same screen size everywhere:

| class | seen from | facet edge | round sections (sides) |
|---|---|---|---|
| hero landmark, statue | 5-60 m | 0.3-0.8 m on the body; 0.05-0.2 m on faces, hands, crowns | 12-16 on columns > 0.6 m across |
| street furniture (lamps, bollards, signals, benches) | 2-40 m | 0.05-0.3 m: one facet per change of profile | 8 below 0.25 m across, 10-12 to 0.6 m |
| frontage modules, walls | 8-120 m | 0.3-1.5 m; mouldings as stepped boxes | 8-12 on columns |
| trees (M7) | 5-320 m (LOD0) | leaf clusters of 0.6-1.6 m facets; trunk 6-8 sides | 6-8 |
| background (beyond 150 m, LOD1 and impostors) | 150 m + | 1.5-4 m; drop every detail under 0.3 m | 6 |

  The side counts are for sections meant to read round. A section the reference draws as an octagon (the Mall lamp's pedestal, collar
  and cup, an octagonal pier) is form, not a coarse circle: it keeps its eight sides at any size.

- **A silhouette first.** Spend triangles where they change the outline against the sky (crowns, finials, lantern roofs, cornices) and
  save them on faces that only change colour.
- **Bevels are facets.** A chamfer is one extra face at 45 degrees, used where the sun should catch an edge (cornices, plinths, kerbs);
  never a rounded multi-segment bevel.

## 2. Material palette

Measured with `python tools/art/sample_materials.py <concept dir> --sheet <png>`: hand-picked crops of the concepts where one material
fills the box, filtered by hue, saturation and value (glass, sky and markings drop out), giving the median, the sunlit (brightest
quarter) and shade (darkest quarter) colours as they appear in the frame. The sheet shows every crop beside its swatches.

**Albedo** is the colour to author: the vertex colour that lands on the concept's sunlit colour in game under the golden-hour rig. It
is the sunlit colour scaled, in linear light, by the one calibration point we have: the frontages' stone vertex colour `#ded0b6`
renders as `#f0dac0` sunlit on High (light chapter, section 4). That point is a light material; AgX is not linear, so the scaled value
is only a first guess for dark and saturated ones. **Check every new material in a game capture** (sunlit and shaded sides) and
correct its albedo until both sides sit near the concept's columns. The Mall lamp did this (section 8): the scaled cast iron
(#383234) rendered a mid brown in sun (#926544 against the concept's #3d3537) and the scaled gilt clipped to pale yellow; the values
in bold italics below are the checked ones. Albedo is not the only knob: at #1c1b20 the lamp's sunlit column still read brown
(median #5f4936 against the concept's #29282c), and halving the albedo barely moved it. The brown was the golden sun's specular
reflection off a dark face at Godot's default specular 0.5; London Iron (roughness 1, metallic 0, specular 0.2) brings the sunlit
column's median to #201d19-#211b1b on The Mall at 1500 m (M10). glTF cannot carry the specular level, so the loader sets it by
material name (`AssetLibrary.Specular`).

| material | sunlit | median | shade | **albedo** | sampled from |
|---|---|---|---|---|---|
| Portland stone | #fee8cf | #f0c9aa | #c49e83 | **#ebddc4** | Westminster, Horse Guards Parade, Nelson's Column |
| stucco (Nash) | #fde7cc | #f1cdb1 | #d7b69d | **#eadcc1** | Park Crescent |
| London stock brick | #fdc763 | #f6a446 | #7b4e28 | **#eabe5e** | Baker Street |
| red brick | #de6c41 | #b0563d | #844438 | **#cd673d** | Hyde Park Barracks, Oxford Street |
| slate | #958587 | #7e7371 | #3b3b42 | **#897f80** | Hyde Park Barracks mansards, Westminster roofs |
| lead (domes) | #bfb6c1 | #9e98a3 | #716f77 | **#b0aeb7** | National Gallery, Old War Office, Westminster domes |
| gilt | #fcde4b | #ecaa1e | #c27f0c | ***#d9a52a*** (scaled #e9d447) | Victoria Memorial and Park Crescent |
| bronze (statuary) | #615453 | #3e393e | #241f23 | **#59504e** | Trafalgar lions, Memorial groups (the albedo of the Memorial groups and the other statues: `facet.py` bronze) |
| dark bronze (Landseer lions) | #886849 (golden hour) | #3d3c3b (midday) | #32373c (overcast) | **#2c2b29** (cavity #121311, worn ridge #44453f: `facet.py` dark-bronze; wave G, was #2c2925 / #4a4136) | the lions' near-black patina, as Napier's and George IV's read: at #59504e the golden-hour sun read their broad flanks gold, at #2c2925 orange-brown (saturation 0.53), and a neutral #2a2c2b read blue-steel under overcast; the columns here are the sunlit flank in each preset (C-trafalgar-eye). Higher specular, lower roughness and higher metallic variants (wave G, measured in `game/assets/SOURCES.md`) took the golden-hour flank under saturation 0.4 only by turning the lions pale tan, glinting or blue-black at midday, so the material stays at specular 0.5, roughness 0.7, metallic 0.1: the concept's lions (0.10-0.13) are under a high sun, where the midday flank reads 0.03 |
| cast iron (black paint) | #3d3537 | #29252a | #1d1a1d | ***#1c1b20*** (scaled #383234), as London Iron | Mall lamp column, Westminster bollards, Park Crescent gates |
| red tarmac (The Mall) | #a46b6c | #94565f | #674f5f | **#976666** | Buckingham Palace, Constitution Hill, Hyde Park Barracks |
| asphalt | #8b7b80 | #7b707b | #6f6674 | **#807579** | Westminster, Whitehall |
| York stone paving | #fad3b8 | #deb6a2 | #b89a92 | **#e7c9ae** | Buckingham Palace, Horse Guards, Trafalgar Square pavements |
| foliage, sky-facing | #b3c023 | #547218 | | **#a5b721** | Constitution Hill, Baker Street, Buckingham Palace canopies |
| foliage, underside | | | #355313 | **#304f11** | (same crops) |
| foliage highlight | #f3f435 | | | translucency, not a vertex colour | backlit leaves (Baker Street): the foliage shader's job |
| lantern glass (lit) | #fcecc2 | #e0c597 | | ***#d6c9a2*** + emission #ffd9a0 x 0.45 | the Mall lamps' glass (Buckingham Palace) |

What the table says:
- **Warm everywhere.** Even the greys lean mauve (asphalt #7b707b, slate #7e7371): the warm sun and the cool sky meet in the shade.
  A neutral grey asset reads cold next to the concept; author greys a touch warm or mauve.
- **The shade is cooler than the light.** Shade swatches drop red more than blue (red tarmac shade #674f5f). That is the light's
  work (sky fill), not the albedo's: never paint cool shadows into vertex colour.
- **Gilt is a saturated warm yellow** that goes orange in shade (#c27f0c), not a brownish or lemon gold: author it orange enough
  (#d9a52a) that the blue sky fill does not turn its shaded faces olive. Bronze is a dark warm grey, nearly black, not green.
- **Cast iron reads black in sun and shade alike** (#3d3537 / #1d1a1d): its albedo must be near black (#1c1b20) and its finish
  London Iron (fully rough, specular 0.2), or the golden sun turns it brown.
- **Portland on a landmark facing the sun** (the ashlar shader, `landmark_stone.gdshader`): a face square to the golden-hour sun
  clips at the table's #ebddc4 (Admiralty Arch's crescent rendered #fff9dc against the concept's sunlit #fee8cf). Scale the stone
  and its shades in linear light: 0.78 on Admiralty Arch (#d3c6af, crescent #fff0cc) and 0.70 on Horse Guards' Parade front
  (#c9bda7, #fff2cf from the Parade), whose per-face variation adds up to 3.5% (M10).
- **The lanterns glow**, even at golden hour: lit glass is a warm cream, kept there by a faint emission (section 3).
- **Two-tone foliage**: sky-facing clusters #a5b721, underside and interior #304f11 (M7 trees already follow this), and the bright
  translucent highlight belongs to the foliage shader.
- **Riders keep their colour in the sun and in the shade** (M12): the player, the bots and the ghosts draw clothes and skin through
  `RiderAlbedo` (`src/OpenBike.Core/Riders`): the rider's colours (the HUD's orange #ff7a1a, the bot kits, white helmets, skin
  #e0ac8a, a ghost's tint) capped at **0.85 in linear light** (no real dye or paint reflects more), then scaled by the light's
  `RiderScale` and lifted by its `RiderLift`, that share of the albedo as emission: the bounce the world's `shade_lift` stands for
  (`Core.World.LightRig`: golden hour 0.35 / 0.65, midday 0.5 / 0.55, Overcast 0.85 / 0.2); the bike keeps its own. The low
  golden-hour sun lights a rider's back square on: at the colours themselves the whole rider passed the glow threshold (1.4) and
  bloomed orange in the chase camera, and the jersey rendered a pale peach (median #ffd684, AgX desaturating a bright saturated
  orange); the cap alone barely moved it (#ffce7a, still blooming). 0.16 scaled every light by a flat 0.4, which kept the sunlit
  rider from glowing but left a rider lit by the sky alone (in shade, or riding into the sun) rust-brown (jersey median #5a1a09,
  luma 0.15; Overcast's 0.25, 0.15's 0.44). Sun, sky and lift together now stay under that unlifted golden-hour peak in every
  light (`LightRigTests`). Jersey median (luma), fix round 2026-12-07: golden hour sunlit #ff913c (0.64; the ground round the rider
  as bright as at 0.4: no glow of its own), in shade #b44406 (0.34, 0.15's 0.34); midday in shade #c55106 (0.39); Overcast in shade
  #dd640f (0.47, above The Mall's red road at 0.40). Re-measured under M12's #ffe6d0 sun (0.17 gates): golden hour sunlit #f4954a,
  in shade #a6400c (0.32); under the 0.17 fix's #ffd8b0: sunlit #fe9243 (0.64), in shade #a64007 (0.32), so neither sun lifts the
  rider past the 2026-12-07 values. Raising the global threshold to 3.5 instead dimmed every sunlit surface's glow (the road's by
  more than half) and left the rider glowing and peach, so `GameStyle.tres` keeps 1.4. The HUD's colours do not change.

The asset scripts keep their own palette dicts (`tools/assets/*.py`); a new script takes its swatches from this table and names them
after it.

## 3. Vertex colour

Every London asset is shaded by vertex colour with no image textures (section 4 says when textures are allowed). The conventions:

- **One attribute**, named `Finish`, byte colour, face-corner domain, exported as glTF `COLOR_0` with
  `export_vertex_color_name="Finish"` (that keeps its alpha). Values are **linear**: convert the sRGB swatch with the sRGB curve before
  writing it (`linear()` in every script). Godot reads it with `vertex_color_use_as_albedo` and `vertex_color_is_srgb = false`
  (`AssetLibrary.Load`, `urban: true`).
- **RGB = albedo x occlusion.** Occlusion is the product of:
  - *contact*: 0.82 at the ground rising linearly to 1.0 at 0.45 m (the urban kit's value), so props sit on the pavement;
  - *cavity*: 0.85-0.92 on faces inside a recess or under an overhang (the underside of a lantern roof, a cornice soffit, the
    inside of a crown). Constant per face, chosen by the script from the part it builds.
- **Sky exposure, the sun/shade bake.** Only where the renderer cannot do it (foliage clusters lit through each other): faces that
  look at the sky take the sky-facing swatch, faces looking down or inside the crown take the underside swatch (M7 trees). It depends
  on the face's up-component only, so it holds at any yaw and time of day. **Never bake the sun's direction**: the light rig, the asset's
  yaw and the time-of-day presets all move the sun.
- **Alpha = sway weight.** 0 = rigid, 1 = free. Trees: 0 below 2 m rising to 1 at the top with power 1.6 (`trees.py`), read by
  `foliage_sway.gdshader`. Rigid props write 1.0 and are never given a sway material.
- **One material, two at most**: `London Finish` (roughness 0.81, metallic 0.06) and, only where glass or gilding needs a sheen,
  `London Glazing` (roughness 0.33). Each extra material is an extra draw call per MultiMesh. **A third only for an emissive part**:
  a lamp's glass (`Lamp Glass`, roughness 0.33, emission #ffd9a0 x 0.45; the emission is a material constant, so it cannot share a
  material with the gilt).

### Paint and state slots (street furniture, 1.4)

Street props vary per instance (borough paint, wear, stickers, open lids) without extra GLBs or materials. Every new street mesh, and
every retrofitted one, exports a second UV map named `Mask` (glTF `TEXCOORD_1`, Godot `UV2`), written only through
`tools/assets/_variation.py` (`paint(mesh, slot)`, `state(mesh, slot, mask)`; both take an optional `faces=`):

- **Paint slot, `UV2.x`**: 0 fixed (galvanised, glass, stone, rubber, anything never tinted), 0.25 primary paint, 0.5 secondary or
  band paint, 0.75 lid or accent. The game multiplies the vertex colour by the slot's palette tint
  (`game/assets/manifest/street-palettes.json`) and by `1 - 0.25 * wear`.
- **Painted faces are authored white x occlusion**: RGB is the occlusion of the rules above (contact, cavity) on white, so the tint
  multiplies cleanly. Fixed faces keep their own albedo x occlusion.
- **State slot, `UV2.y`**: `(1 + 8 * slot + mask) / 256`, the frontages' `Bay.shown` code. State slots are 0-6, the mask has a bit per
  state 0-2, and a face shows only when the instance's state for its slot has its bit set. Optional faces each sit on a slot: a
  sticker or graffiti tag (shown in state 1), a closed lid (state 0) beside its open lid (state 1), a bag, a socket box, plant fill,
  trolley rows. A face with no code (`UV2.y` 0.25 or more) always shows. The slot meanings per family are frozen in
  `docs/art/street-furniture-names.md`.
- Stickers and graffiti are abstract coloured quads and scribble polylines: no text, letters or logos.
- `Finish.a` stays 1 on rigid props.

## 4. Textures and trim sheets

Vertex colour is the default. A texture is allowed only for a pattern finer than a facet that must read at riding distance: brick
courses and ashlar joints on near facades, paving joints, lettering and signs (TSRGD signs, OGL v3 credit), road markings (the ground
track's decals). Then:

- **Trim sheet**, one per family, 2048 x 2048 (1024 x 1024 for a prop family). Texture set: albedo (sRGB), ORM (R ambient occlusion,
  G roughness, B metallic, linear) and a normal map (OpenGL convention, +Y up, as Godot reads it). Strips run the full width and tile
  in U:

| rows (px) | strip | use |
|---|---|---|
| 0-511 | field A, tiles in U and V | the main wall: ashlar, brick bond, stucco courses |
| 512-767 | field B, tiles in U and V | the second wall or paving |
| 768-1023 | cornice / entablature profile | |
| 1024-1279 | two 128 px mouldings | architrave, string course |
| 1280-1535 | four 64 px beads | edges, glazing bars, kerb arrises |
| 1536-2047 | four 512 x 512 unique cells | keystones, rosettes, sign faces, lettering |

  Gutters: 8 px between strips, 16 px around the unique cells (mip level 4 still clean).
- **Texel density**: hero landmarks and props 512 px/m; near facades and street furniture 256 px/m; background buildings 128 px/m;
  tiling ground 256 px/m. At 1080p with the chase camera a 1 m surface 10 m away covers about 80 px, so 256 px/m is 3 texels a pixel
  there and still sharp at 3 m.
- **Vertex colour still applies**: the occlusion terms of section 3 multiply the albedo texture, so tinted variants share one sheet.
- **UVs**: one UV map, trims mapped to their strip by face; no overlaps except deliberate tiling; texture sizes powers of two; imports
  with mipmaps and VRAM compression.

## 5. LODs, impostors and budgets

Triangles per GLB (after triangulation). For families with multiple models per asset, LOD1 is a separate GLB, `<name>-lod1.glb`, built by the same script from the same parts with
fewer sides and no detail under 0.1 m; it keeps the LOD0 outline (grow parts slightly where sides are dropped, as `trees.py` does).
Trees are the exception: a species' variants share variant 0's LOD1 (the blossoming cherry, never placed in the summer scene, keeps its
own; `game/assets/manifest/trees.json` "far"), so a tile's far trees batch by species (`TileTreeSteps`).
Godot shows LOD0 to the near distance and LOD1 from there to the cull distance, cross-fading over the fade band (Forward+).

**A MultiMesh batch switches as one.** Godot measures a batch's visibility range from one point of it (inside the batch's cell), so
every prop in the cell changes LOD on that one distance, not its own. A switch only works when it stands beyond the cell's
half-diagonal, plus how far a rider can be from a prop she passes (20 m: The Mall's lamps stand 10.5 m from its centreline), plus the
fade: `Core.World.BatchLod.SwitchM(cell, fade)`, tested in `BatchLodTests`. Nearer than that, a prop beside the rider shows its LOD1, or
dithers, wherever its cell's corner is. So the switch below is the one for the cell the placing code batches the class in; a family that
wants its LOD1 nearer must batch in smaller cells (more draw calls), not lower the number. The same holds the other way: a 250 m tile
keeps only a prop within that 20 m reach sharp, so near a tile's corner a lamp 40-60 m ahead can dither. A family that must stay sharp
further ahead batches in the cell `BatchLod.CellM(switch, fade, ahead)` gives: The Mall's lamp standards batch in 125 m half tiles at
the tiles' 217 m switch, which keeps every lamp within 100 m of the rider at LOD0 (M10). Props placed one node each (vehicles,
people, landmarks) switch on their own distance.

| class | batch cell | LOD0 | LOD1 | LOD0 -> LOD1 | cull | shadow | today (0.11.0) |
|---|---|---|---|---|---|---|---|
| ground-flush detail (drain, cover, kerb) | - | 300 | - | - | 120-290 m | off | 20-908 |
| small prop (bollard, bin, button, sign) | 150 m (`UrbanDressing`) | 400 | 150 | 136 m +-10 | 290 m | High only | 120-592 |
| medium prop (lamp, signal, bench, kiosk, shelter) | 250 m tile (`SceneryBuilder`; the Mall lamps 125 m) | 2500 | 40 % of LOD0, <= 800 | 217 m +-20 (`LodPropSteps`) | 350 m | High only | 316-1964 |
| railing / fence, per 2 m section | 250 m tile | 900 | 250 | 217 m +-20 | 400 m | High only | 596-828 |
| shrub, groundcover | 250 m tile | 1500 | 500 | 217 m +-20 | 350 m | off | 518-1476 |
| tree (M7) | 250 m tile | 3500 | 1200 | 320 m +-40 (`TileTreeSteps`) | 800 m | Medium+ | 3350-3454 / 1104-1160 |
| frontage module | 500 m (a chunk, `FrontageDressing`; M12 measured 250 m cells: +4 to +12 draw calls a route for no fewer primitives, so 500 m stays) | 4500 | 1500 (not built: needs per-tile switching inside the 500 m batch) | 250 m | 1500 m + the batch's radius (`FrontageDressing`) | on | 810-4507 |
| hero landmark | one node | 50 000 | none | none | 1500–6000 m | on | 1610-45 433 |
| vehicle, person | one node | 2500 | 800 | 80 m | 400 m | High only | 1552-2476 |

- **Landmarks** use a single full-detail mesh throughout their visible range. Set `meshes/generate_lods=false` in each
  `landmarks/*.glb.import`. Retain shadow meshes. `HeritageDressing` culls at 20 times the building height, clamped to
  1500–6000 m. Palace and Regent’s Park scenes keep their own cull distances.
- **Impostors** (a camera-facing quad or an 8-view octahedral card) are for trees beyond their LOD1 cull, when the far
  ground needs them. Not built yet; budget 2 triangles, one shared atlas per family.
- **Draw calls**: an asset is one mesh with one material (two at most, section 3), placed as MultiMesh batches per 150-250 m tile. A
  new asset family adds draw calls per tile in view; check the perf gate's draw-call count (795 at 0.11.0;
  877-879 at 0.13 on regents-hyde-park, Forward+ High, with the street, park and life kits).
- The scripts assert their budgets when they build (`KitMesh.finish(name, budget)`), and `build_assets.py` reports each GLB's count.

**Historical measurements before landmark simplification was disabled (M12, 0.17.0; refreshed in wave G, 0.18.0).** No hero has an authored LOD1: each draws its one GLB to 1500 m
(`HeritageDressing`, `PalaceDressing`) or 2000 m (`RegentsDressing`) on Godot's import-generated LODs (`generate_lods`, the High
preset's 1 px threshold). Audited with a scratch harness: each GLB alone in golden-hour light from the WSW, 1920x1080, the camera 1.7 m
above its base at 150, 300, 600 and 1000 m, triangles drawn with the LOD threshold at 1 px and at 0, and the two frames compared. Wave
G re-ran it on main (e09ebd2, with this wave's South Africa House and National Gallery rebuilds) over all 51 heroes, the three
Regent's Park pieces added since (`doric-villa`, `york-terrace-east-21-22`, `park-square-garden-office`) among them; the 0.18 fix
wave re-ran it on the shipped GLBs (release-0.18, after the wave's Grand Buildings, barracks, lido and Regent's rebuilds), and the
table is that run. The import LOD never visibly breaks a hero (mean pixel difference from LOD0 at most 1.36/255, on the 3 px gate
pier at 1000 m; every other hero under 0.9), but on these flat-shaded, hard-edged meshes it seldom drops anything before 1000 m: 24
of the 51 are over 15 000 at 150 m and 37 over 4 000 at 600 m. `hyde-park-barracks` is one of them since wave G's massing (16 048,
from 13 384): recorded over budget, not cut, by the decision below.
In the 0.17 perf profile the heroes cost 1.5-5.5 % of the rendered primitives (regents-hyde-park 0.12 M of
7.90 M, regents-park-outer-circle 0.18 M of 6.87 M, hyde-park-corner-charing-cross 0.48 M of 8.72 M, with heroes hidden for the
difference) and 12-75 draw calls, with no GPU-time difference above the load noise and the gate met. Wave G's moving-camera pass
(the perf gate's laps past Wellington Arch and Trafalgar Square on hyde-park-corner-charing-cross and past Marble Arch on
regents-hyde-park) is below. **Decision: none authored.** A hero gets a `<name>-lod1.glb` (a planar-decimate script in
`tools/assets/`, wired near and far like `StatueDressing`) when a profile shows it costs: a GPU-bound High frame, or a 1 % low under
45 that hiding the heroes cures.

| hero | placed by | LOD0 | drawn at 150 m (budget 15 000) | at 600 m (budget 4 000) | at 1000 m |
|---|---|---|---|---|---|
| admiralty-arch | Heritage | 43,283 | 43,283 over | 42,887 over | 41,350 |
| apsley-gate | Heritage | 19,896 | 19,896 over | 17,400 over | 7,998 |
| marble-arch | Heritage | 20,452 | 18,784 over | 8,982 over | 8,982 |
| wellington-arch | Heritage | 13,580 | 13,580 pass | 13,580 over | 13,580 |
| apsley-house | Heritage | 9,212 | 9,212 pass | 7,724 over | 7,724 |
| serpentine-south | Heritage | 5,738 | 5,738 pass | 3,098 pass | 1,690 |
| serpentine-north | Heritage | 3,750 | 3,750 pass | 3,696 pass | 3,696 |
| memorial-gates | Heritage | 4,128 | 4,128 pass | 3,140 pass | 1,524 |
| achilles-pedestal | Heritage | 96 | 96 pass | 96 pass | 96 |
| nelson-column | Heritage | 18,728 | 10,404 pass | 6,242 over | 6,242 |
| trafalgar-square | Heritage | 30,839 | 28,991 over | 24,303 over | 6,447 |
| serpentine-bridge | Heritage | 26,788 | 26,788 over | 26,788 over | 26,788 |
| duke-of-york-column | Heritage | 1,880 | 1,298 pass | 750 pass | 458 |
| mall-artillery-memorial | Heritage | 1,610 | 1,610 pass | 962 pass | 882 |
| horse-guards | Heritage | 27,549 | 27,549 over | 27,549 over | 25,133 |
| st-martin-in-the-fields | Heritage | 18,386 | 18,386 over | 9,162 over | 8,522 |
| national-gallery | Heritage | 24,890 | 24,890 over | 24,890 over | 14,554 |
| canada-house | Heritage | 28,404 | 28,404 over | 28,404 over | 22,316 |
| south-africa-house | Heritage | 18,668 | 18,668 over | 18,668 over | 15,788 |
| grand-buildings | Heritage | 43,432 | 43,432 over | 43,432 over | 43,432 |
| london-central-mosque | Heritage | 5,560 | 5,560 pass | 5,560 over | 5,560 |
| hyde-park-barracks | Heritage | 16,048 | 16,048 over | 16,048 over | 16,048 |
| serpentine-lido | Heritage | 9,456 | 6,922 pass | 6,922 over | 6,922 |
| joy-of-life-fountain | Heritage | 2,244 | 1,384 pass | 414 pass | 414 |
| cumberland-gate-lodge | Heritage | 816 | 816 pass | 816 pass | 144 |
| buckingham-palace | Palace | 20,960 | 20,960 over | 20,960 over | 20,960 |
| victoria-memorial | Palace | 7,592 | 4,582 pass | 4,134 over | 3,366 |
| palace-furniture | Palace | 45,124 | 45,052 over | 37,748 over | 35,244 |
| cumberland-terrace | Regents | 31,637 | 31,637 over | 31,637 over | 31,637 |
| chester-terrace | Regents | 41,712 | 41,712 over | 41,712 over | 18,648 |
| cambridge-terrace | Regents | 9,553 | 9,553 pass | 9,553 over | 3,678 |
| gloucester-gate | Regents | 15,772 | 15,772 over | 15,772 over | 15,772 |
| park-crescent-west | Regents | 31,724 | 31,724 over | 31,724 over | 31,724 |
| park-crescent-east | Regents | 30,208 | 30,208 over | 30,208 over | 30,208 |
| park-square-west | Regents | 10,756 | 10,756 pass | 10,756 over | 10,756 |
| park-square-east | Regents | 12,471 | 12,471 pass | 12,471 over | 12,471 |
| st-andrews-place | Regents | 7,318 | 7,318 pass | 7,318 over | 7,318 |
| ulster-terrace | Regents | 7,584 | 7,584 pass | 7,584 over | 3,526 |
| york-terrace-east | Regents | 21,702 | 21,702 over | 21,702 over | 8,440 |
| york-terrace-west | Regents | 26,987 | 26,987 over | 26,987 over | 10,639 |
| cornwall-terrace | Regents | 23,935 | 23,935 over | 23,935 over | 23,935 |
| clarence-terrace | Regents | 13,762 | 13,762 pass | 13,762 over | 6,749 |
| sussex-place | Regents | 25,437 | 25,437 over | 25,437 over | 25,437 |
| hanover-terrace | Regents | 18,761 | 18,761 over | 18,761 over | 8,115 |
| clarence-gate-lodge | Regents | 716 | 716 pass | 716 pass | 716 |
| hanover-gate-lodge | Regents | 1,406 | 1,406 pass | 614 pass | 614 |
| gloucester-gate-lodge | Regents | 2,016 | 2,016 pass | 2,016 pass | 2,016 |
| regents-gate-pier | Regents | 144 | 144 pass | 144 pass | 12 |
| doric-villa | Regents | 1,506 | 1,506 pass | 1,506 pass | 654 |
| york-terrace-east-21-22 | Regents | 6,018 | 6,018 pass | 6,018 over | 2,716 |
| park-square-garden-office | Regents | 602 | 602 pass | 602 pass | 140 |

**Moving-camera pass (wave G).** The perf gate's laps (Forward+ High, 1920x1080, a fresh rides folder, 300 W at time scale 6) ride
past Wellington Arch (at 194 m) and Trafalgar Square (2016 m) on hyde-park-corner-charing-cross and past Marble Arch (6099 m) on
regents-hyde-park: median 60 fps on all three, 1 % lows 50.3 and 48.2, 935 and 879 draw calls (regents-park-outer-circle 824), the
rendered primitives within 0.4 % of 0.17's. No slow frame is a hero's: each over 33 ms spent at most 2.7 ms of render CPU and, but
for one GPU frame with two GCs near the end of the 13 km lap, at most 5.9 ms of GPU, the rest waiting on a shared, loaded machine
(the one near Trafalgar, 38 ms, drew in 2.0 ms of GPU). Ride-camera stills on the same lines at 590, 240 and 60 m from Wellington
Arch, 450, 200 and 70 m from Nelson's Column and 420, 240 and 50 m from Marble Arch show no LOD step: where the import LODs drop
triangles on these three (Nelson's Column and Marble Arch from 150 m, Wellington Arch never), the harness's frames differ from
LOD0's by at most 0.22/255. Nothing authored.

## 6. Names, pivots and files

- **Names**: kebab-case, what it is, then the variant: `mall-crown-lamp`, `banded-bollard`, `tree-london-plane-2`. The GLB file stem,
  the mesh and node inside it, and the manifest name are the same string. LODs: `-lod1`, `-lod2`; impostor `-imp`. Never a real brand,
  sponsor or the reference app's name.
- **Units and scale**: metres, real-world size, object scale (1, 1, 1) and rotation applied before export.
- **Axes**: Blender +Z up (glTF and Godot +Y). The asset's **front faces Blender +Y** (glTF and Godot -Z), the side meant to face the
  road: placement turns -Z toward the street (`Basis.LookingAt`).
- **Pivot**: the centre of the footprint at ground level, (0, 0, 0), the lowest vertex at exactly 0. Linear pieces (railings, kerbs,
  walls) run along X with their ends at +-half the length (`iron-rail` +-1 m, kerbs +-0.5 m) so a placement can stretch them.
- **Files**: scripts in `tools/assets/<family>.py`, rebuildable headless; GLBs in `game/assets/models/<family>/`; a manifest per family in
  `game/assets/manifest/<family>.json` (the game loads what the manifests list: add a file or an entry, not a C# list); third-party
  sources and credits in `content/<family>/SOURCES.md` and `game/assets/SOURCES.md`.
- **Never hand-edit a GLB.** Change the script, rebuild, and when an existing GLB changes on purpose, widen
  `tools/assets/tests/test_untouched_assets.py`'s allowed-change table in the same commit.

## 7. Density per street type

How much the concepts put along a street, per 100 m of street (both sides together), against what 0.11.0 places. Measured by counting
along the visible length in the concepts named (lengths judged from lane dashes, cars and lamp pitch), cross-checked with the street
survey (`research_notes/Visual overhaul/london_street_assets.md`: lamps every 25-35 m, bollard rows at 1.2-1.8 m, street trees every
8-12 m, benches every 80-120 m in parks, bins every 50-80 m in busy streets, Mall flags every 30-40 m).

| street type (routes) | concepts | trees | lamps | bollards | bins | benches | people | 0.11.0 places |
|---|---|---|---|---|---|---|---|---|
| ceremonial avenue (The Mall, Constitution Hill) | Buckingham Palace, Constitution Hill | 16-20 (an avenue each side, ~11 m) | 4-6 | railing posts, 0 free-standing | 1 | 0-1 | 5-10; 25+ at the Palace | lamps 5.7, flags 4.7, OSM trees |
| high street (Oxford St, Regent St, Baker St south) | Oxford Street, Regent Street, Acton High Street | 2-4 | 6-7 (each side, ~30 m) | 8-12 (kerb clusters at crossings) | 3-4 | 0-1 | 60-100 | lamps 6.7, bins 2.2, furniture 10 |
| Georgian residential (Baker St, Park Crescent sides) | Baker Street, Park Crescent | 14-18 (plane avenue, 11-14 m) | 3-4 (one side) | 2-4 | 1-2 | 0 | 10-20 | lamps 6.7, bins 2.2 |
| civic (Whitehall, Trafalgar Sq, Charing Cross) | Westminster, Horse Guards Parade, Trafalgar Square | 0-4 | 6-8 | 25-35 (security rows, ~3 m) | 2-3 | 0-2 | 50-120 | bollards 14 (14 m pitch, each side) |
| park drive (Outer Circle, Hyde Park drives) | Hyde Park Barracks, Apsley Gate | 8-14 (irregular) | 3 (park side, ~33 m) | 0-2 | 1 | 1 | 5-10 | lamps 5.7, benches 1, bushes 25 |

Reading: today's lamp pitch matches everywhere except The Mall, where the 0.12 crowned lamps stand paired every 55 m (~3.6 per
100 m, below the 4-6 above; an estimate from Historic England's count). M11 checked it against OpenStreetMap: no
`highway=street_lamp` node lies within 18 m of The Mall (61 in the area, all elsewhere), so nothing mapped contradicts Historic
England's 44 standards over the road and the circus, and the pitch stays 55 m (content/urban/SOURCES.md). The gaps are trees
on the Georgian and ceremonial streets (we place OSM's real trees only), civic bollard rows (a factor of 3-4 short) and people on
the high streets and at the landmarks. These are targets for the street dressing rules, not a licence to block a lane: the owner's
lane rule (nothing static in a rideable lane) wins, and `--lane-check` gates it.

## 8. The reference asset and the review gate

Every new asset passes the same gate before it goes in-game (`build_assets.py` runs it):
1. built headless from its script, triangle budget asserted;
2. `qa_check` (vendored blender-asset-qa) on the exported GLB, welded: 0 floating parts, 0 inside-out parts, no z-fighting;
3. a review sheet (front, side, top, three-quarter; golden-hour sun; neutral ground; a 1.8 m figure for scale) compared with its
   concept image, iterated until it reads the same;
4. its own pytest (height, footprint, budgets, colours from this palette, pivot);
5. placed by rule, the lane check at 0, and a capture in-game compared with the concept.

**The Mall's lamp standard** (`mall-crown-lamp`, `-lod1`) is built to every rule above as the worked example; the script,
its test (`tools/assets/tests/test_mall_lamp.py`) and its review sheets show each rule in code:
- after the concept "Buckingham Palace.png" and, since wave G (0.18, by realism), the real standards (Historic England 1239084,
  Commons and Geograph photographs, look-only): a 1.4 m square pedestal with hollowed corners on a plinth block, its cornice, a bulb
  of four corner dolphins, a broad dish, a fluted stem tapering to the capital, two bracketed lanterns hanging either side of the
  stem along the kerb, as on the real standards (the concept drew the head turned across the kerb, and 0.12-0.17 built it so); on
  top, the real 1911 finial (M12): a blank medallion, a knop and a black carrack, 7.1 m, its keel in the arm's plane, broadside
  to the carriageway and the pavement, so a rider riding along The Mall sees the head edge-on and the ship bow-on
  (content/urban/SOURCES.md);
- 2316 triangles (LOD0), 670 (LOD1 from 217 m, merged six-sided profiles at the same apothem, the pedestal's square with straight
  cuts): medium-prop budget;
- two materials (London Iron, emissive Lamp Glass), swatches checked in game (section 2), contact and cavity occlusion, alpha 1,
  flat shaded, pivot at the pedestal's centre, front +Y;
- QA clean (0 floating, 0 inside-out, 0 z-fighting, 0 errors), after three fixes the gate caught: an orb floating above the far
  LOD's crown, two bracket arms sharing their start caps, and a cross bar 1 mm from the upright's faces;
- placed along The Mall paired across the road every 55 m, its whole 1 km from the Memorial circus to Admiralty Arch at one pitch
  (Historic England's 44 standards, list entry 1239084, line its 1 km on both sides and the Memorial circus), replacing the generic
  ceremonial lantern and, on the Palace's stretch, palace.py's older three-lantern lamp; four more stand on the Palace forecourt
  (palace.py's `Lamp_` markers). 39 stand (35 on The Mall, 4 on the forecourt), lane check 0.
- The concept and the 0.12 lamp crowned it; the real 1911 standards (Aston Webb, list entry 1239084) carry a ship over a cypher,
  and since M12 the ship is what we build, black like the standard (no gilt, so no third material) over a blank medallion (no
  cypher: no marks). Its references are in `content/urban/SOURCES.md`.
