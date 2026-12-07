# London street kit

`london-urban.blend` contains 27 original OpenBike meshes, including lanterns, flagpoles, ironwork, kerb modules, paving, drains, bollards, signals, the K6 kiosk, hydrant markers, benches and bins. It is editable in Blender. The corresponding game exports are in `game/assets/models/urban/`.

The art follows the owner's Constitution Hill and Apsley Gate concepts. Scale, fixtures and details use the architectural and streetscape observations linked in the [London design](../../docs/superpowers/specs/2026-12-05-london-nearby-design.md). The K6 lettering is mesh geometry. The authoring process incorporates original vertex colour and contact shading. Independent texture, scenery and documentary references remain in the design material.

Run Blender in a separate background process from the repository root.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/urban.py
python tools/assets/surface_detail.py
```

## Trees

Every tree in the game is one of 21 original meshes in [london-trees.blend](london-trees.blend), three variants of seven species: London plane, common lime, horse chestnut, English oak, Lombardy poplar, ornamental cherry (its third variant in pink blossom) and copper beech. `TreeSpecies` in Core picks the species from the OSM `species`/`genus`/`taxon`/`leaf_type` tags where mapped, otherwise by place (planes on streets and the Park Lane, Mall and Constitution Hill avenues; limes, oaks, horse chestnuts and copper beeches in the parks; poplars along water; cherries in garden squares and for small canopies). Run `& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/trees.py`. It writes `tree-<species>-<n>.glb` (at most 3,500 triangles) and a far LOD per look, `tree-<species>-0-lod1.glb` plus the blossoming cherry's `tree-cherry-2-lod1.glb` (at most 1,200 and under half the near mesh; the two cross-fade at 320 m; a species' variants share it, `game/assets/manifest/trees.json`, so a tile's far trees draw one batch per species) to `game/assets/models/urban/`, unit height with the origin at the trunk base. Each has a smooth tapering trunk and limbs unioned into one mesh, and a twig ending inside each faceted leaf cluster spread over a crown envelope; the crown's habit (a fork of a few big limbs, or limbs spiralling up a leader) and envelope are per species. The colours follow the owner's Constitution Hill and Wellington Arch concepts and the measured foliage palette in `docs/art/light-and-palette.md`: yellow-green where the canopy faces the sky, deep green beneath and inside, mottled bark. Vertex alpha holds the sway weight (0 below 2 m), which `foliage_sway.gdshader` uses to bend each tree from the root; UV holds the leaf mask (u = 1 on leaves, v a phase per cluster) for its sun translucency and leaf flutter. The Palace avenue places the same planes from markers in `palace-furniture.glb`. `tools/assets/tests/test_trees.py` checks the joined, tapering skeleton, a branch tip in every cluster, the sway weight, the leaf mask, each species' silhouette, the budgets, and that the 0.11.0 plane and lime kept their leaves and far meshes exactly.

`tools/assets/urban.py` checks the exported metre frame, budgets and colour attributes. The 512 px repeat tile uses a fixed seed and script-generated RGB channels for grain and broad variation. Godot imports it with mipmaps. The flag artwork and cloth deformation are in `game/style/shaders/union_flag.gdshader`. The assets and scripts are distributed under the project MIT license.

## Understorey

The hedges, flower beds and grass tufts are original meshes in [london-understorey.blend](london-understorey.blend), built by `tools/assets/understorey.py` (`& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/understorey.py`) in the trees' faceted two-tone style: `hedge-0` (privet) and `hedge-1` (yew), clipped 2 m sections whose end rings match so they butt together along a line; `flowerbed-red`, `-pink`, `-yellow` and `-purple`, 2 m tiles of soil and low blooming clumps (red for the Memorial Gardens' geraniums); `grass-tuft-0..2`. Vertex alpha is the sway weight and UV the leaf mask, as for the trees. The game places them from OpenStreetMap (ODbL): hedges where `barrier=hedge` is mapped and just inside every garden square (`leisure=garden`), a border of beds and the urban kit's shrubs inside that, `landuse=flowerbed` areas filled with bed tiles, and tufts beside the park footpaths. `tools/assets/tests/test_understorey.py` checks the budgets, the ground contact, the butting hedge ends, the 2 m bed tiles and the leaf mask.

## Baker Street and Oxford Street frontages

[London frontages](london-frontages.blend) contains eight hand-built reusable facade bays. They adapt to mapped building widths and local pavement levels. The original footprints, upper roof lines and the existing ride network set the envelope. London clay brick, pale ashlar, bronze trim, cool upper glazing, warm display panes and striped awnings follow the supplied Oxford Street, Regent Street and Acton High Street concepts. Some bays are repeated with different brick bonds, fascia paints and lettering. Shop names are fictional.

The Google Street View photos were used to check the building shapes, materials and street-level details. The GLBs and sign atlas contain original artwork.

- North Baker Street has broad arched openings, light stone piers and iron balcony rails. [Google Street View, September 2026](https://www.google.com/maps/@?api=1&map_action=pano&pano=BxiqLBvDvVtaWpF5nB4Q6w&heading=77&pitch=11)
- Mid Baker Street mixes brick terraces and individual painted shops with newer office glazing. [Brick shops, October 2025](https://www.google.com/maps/@?api=1&map_action=pano&pano=HsTR0mQQ95nesN_eDm3bCg&heading=77&pitch=13)
- Orchard Street and Portman Square have plate-glass retail, tall masonry bays and banded stone trim. [Orchard Street, October 2025](https://www.google.com/maps/@?api=1&map_action=pano&pano=MkF7_undkWI6ungDalKfNg&heading=75&pitch=13) · [Portman Square, October 2025](https://www.google.com/maps/@?api=1&map_action=pano&pano=Vh4sOdZw80V1QXu2YZl4Vw&heading=65&pitch=13)
- Oxford Street includes full-height department-store pilasters, terracotta retail blocks and the continuous glazing of Park House. [Oxford Street north frontage, July 2024](https://www.google.com/maps/@?api=1&map_action=pano&pano=jezelcYOt7v4gn2tUmuSqA&heading=355&pitch=14) · [Oxford Street along the blocks, July 2024](https://www.google.com/maps/@?api=1&map_action=pano&pano=jezelcYOt7v4gn2tUmuSqA&heading=264&pitch=11)

Rebuild from the repository root with Blender 5.3 and Python with Pillow installed.

~~~powershell
blender -b --factory-startup --python-exit-code 1 --python tools/assets/frontages.py
python tools/assets/frontage_signs.py
~~~

The GLBs each use one material and one mesh. The second UV layer stores the finish selector. The game batches matching bays by chunk and supplies per-instance paint, lettering and masonry variation without loading separate meshes for each shop. Authored wall surfaces replace the stock front where a compatible mesh is available. The distant sides and roofs retain the mapped building shell. Use the existing **Regent's Park to Hyde Park** route to see the sample area.

| Bay | Source width × height above pavement | Triangles |
|---|---:|---:|
| Baker Street brick shop | 4.50 × 15.20 m | 3,184 |
| Baker Street stone arch | 5.20 × 17.40 m | 2,493 |
| Orchard Street department store | 6.60 × 22.00 m | 2,262 |
| Oxford Street brick retail | 5.25 × 22.20 m | 2,666 |
| Oxford Street curtain wall | 5.00 × 25.90 m | 1,666 |
| Marylebone townhouse | 4.42 × 13.30 m | 1,706 |
| Baker Street projecting bay | 4.90 × 15.65 m | 2,746 |
| Oxford Street balcony retail | 6.10 × 21.80 m | 3,926 |

Blender's game asset check passed for all eight bays. The modules use deliberately stacked UVs for procedural finish and retain some contacting faces beneath trim. The geometry below pavement closes the gap to sloped ground.

## Shopfront and pavement details

The second pass adds projecting bay windows and visible iron balcony rails, plus recessed windows with shelves, goods, display lights and distinct fashion silhouettes. Brick joints, upper light catches, cloth stripes and cornice depth are modelled or shaded at cycling distance. The Oxford Street ceremonial flag spans are inspired by the supplied concept. The double yellow kerb markings and bike stands use the actual street photos for reference. [Baker Street kerb view](https://www.google.com/maps/@?api=1&map_action=pano&pano=HsTR0mQQ95nesN_eDm3bCg&heading=140&pitch=-6) · [Oxford Street kerb view](https://www.google.com/maps/@?api=1&map_action=pano&pano=jezelcYOt7v4gn2tUmuSqA&heading=264&pitch=-7)

[High-street kit](high-street.blend) contains a bicycle rack with two parked bikes, a planted box, a café table and chairs, and the Oxford Street flag cable. The same rack, planter and café modules are placed at staggered intervals around building edges, trees and crossing paths. Run `blender -b --factory-startup --python-exit-code 1 --python tools/assets/high_street.py` from the repository root to regenerate them. The café is an arrangement of separate ground-supported furniture, checked with a contact tolerance appropriate to the chair clearance. The pavement strips sample the existing terrain and the road markings use the existing carriageway dimensions.

## The Mall's crowned lamp standard

`mall-crown-lamp.glb` and `mall-crown-lamp-lod1.glb` are original OpenBike geometry from `tools/assets/mall_lamp.py` (no source
file; run `python tools/assets/build_assets.py mall_lamp`), the art bible's reference asset (`docs/art/art-bible.md`). The form follows
the concept image "Buckingham Palace.png" (an octagonal pedestal, a tall faceted column, twin bracketed lanterns, a cup and a gilded
crown). Look-only reference: Historic England list entry 1239084 (44 lamp standards lining the road and circus in front of the Palace,
1911, Sir Aston Webb: twin bracketed lamps, fluted stem; theirs carry a ship over a cypher, the concept a crown), which also gives the
count behind their 55 m pitch along the whole of The Mall, both sides, the Palace's stretch included; four more stand on the Palace
forecourt, where palace.py's older lamps stood. 1,904 triangles (LOD0) and 508 (LOD1); qa_check passed with no errors.

The pitch was checked again in M11 (2026-12-07), against OpenStreetMap as well as the listing. An Overpass query (ODbL) for every
`highway=street_lamp` node between 51.4995 and 51.5075 N, 0.1440 and 0.1270 W returned 61 lamps, none of them within 18 m of any
way named The Mall (66 ways): OSM maps none of the Webb standards, and the project's raw OSM cache holds no street lamps at all.
Historic England 1239084 gives the count (44, lining the road and the circus in front of the Palace) but no spacing; 44 over the
Mall's ~1 km on both sides and the circus works out at 50-56 m. Nothing mapped shows another pitch, so `MallFlags.LampPitchM`
stays 55 m. The query's answer is kept with the M11 evidence (`evidence/wave-d/trafalgar/osm/mall-street-lamps-overpass.json`).

## Park and high-street kit (delivery plan D P2)

`park-kiosk`, `park-pavilion`, `park-hut`, `cabmen-shelter`, `k2-kiosk`, `bandstand`, `park-fountain`, `drinking-fountain`,
`shopfront-planter`, `hanging-baskets` and `pay-and-display` (each with its `-lod1`) are original OpenBike geometry from
`tools/assets/park_kit.py` (no source file; run `python tools/assets/build_assets.py park_kit`). The kiosk, pavilion and hut are
generic park buildings with no names or operator marks; the K2 is drawn without a crown or lettering and the meter without any
council or operator mark. Forms follow the concept art (the park and high-street scenes) and these look-only references: Historic
England list entry 1231392 (the Hyde Park bandstand on Serpentine Road: octagonal, on a stone-dressed platform, iron columns and
railing under an ogee roof); the surviving green cabmen's shelters (timber, panelled, a louvred roof vent) and K2 kiosks as seen on
Wikimedia Commons and Geograph photographs. Placement comes from OpenStreetMap (ODbL) through `tools/worldbuild/worldbuild/parkkit.py`.
Triangles (LOD0/LOD1): bandstand 1,528/400, K2 860/204, pavilion 712/264, cabmen's shelter 664/128, park fountain 632/172, kiosk
416/120, basket pair 384/128, hut 324/72, drinking fountain 256/76, planter 124/44, pay-and-display 116/36; qa_check passed with no
errors on all 22.

## The Mall's garden wall

`mall-garden-wall.glb` is original OpenBike geometry from `tools/assets/mall_walls.py` (moved from `high_street.py` in M10). It is a 4 m
module that UrbanDressing repeats along OSM ways 868706040 (wall=brick, height 2.5 m) and 868706035 (2.12 m), © OpenStreetMap
contributors, ODbL. These are the Lancaster House and Clarence House grounds' boundary to The Mall. Reference: Historic England list
entry 1236547, the Lancaster House boundary wall (c. 1833): stock brick with Portland stone coping. Finishes follow the art bible
palette: London stock brick #eabe5e in three uneven weathered patches over a darker footing, under a Portland saddleback coping with a
drip. 96 triangles; qa_check passed with no errors. `tools/assets/tests/test_mall_walls.py` checks size, finish and budget.

## Union flags along The Mall

Core `MallFlags` places the kit's flagpole and Union flag cloth (`flagpole.glb`, `union_flag.gdshader`) along The Mall. No open dataset
maps the poles: OSM has none, and the plane trees hide them from the LiDAR. The rule comes from look-only photographs, none traced:
white poles with a blue foot in the kerb line, in pairs across the road, two in every gap between the crowned lamps (which stand
further back), with the gaff arm over the road, from past the Memorial to Admiralty Arch. Where the road narrows for the arch
the poles step back onto the pavement so the arm stays clear of the lane. The photographs:
[Peter Trimming, *Flags Along the Mall, London*, 16 September 2010](https://www.geograph.org.uk/photo/2068712), CC BY-SA 2.0;
[Richard Humphrey, *Flags lining the Mall, London*, 31 May 2009](https://www.geograph.org.uk/photo/2161406), CC BY-SA 2.0;
[LondonHistoryatHome, *Union flags on the mall*, 20 February 2021](https://commons.wikimedia.org/wiki/File:Union_flags_on_the_mall.jpg),
CC BY-SA 4.0. The positions are an estimate from these photographs, not a survey.
