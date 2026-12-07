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

## London frontages (delivery plan M11: F1-F3, E8)

[London frontages](london-frontages.blend) holds the 72 frontage elevations, eighteen bay families of four, built by `tools/assets/frontages.py` as scripted Blender geometry (no generated imagery or meshes). They fit mapped building widths and local pavement levels; the OSM footprints and the ride network set the envelope, and a hero landmark that replaces its building (the palace group, Hyde Park Corner, the Mall) still replaces it. Since M11 (F1) every elevation carries relief that reads at riding distance: cornices, string courses and rusticated ground floors, moulded window architraves under cornice hoods on stone and stucco fronts with pediments over the first-floor windows, keystones over brick windows, and a roofline above the cornice: a slate mansard set back at about 70 degrees with lead dormers and a party-wall chimney stack, a stone balustrade, or a coped brick parapet with its stack. Each family with a roofline has two parapet and two mansard elevations, listed in `game/assets/manifest/frontages.json` with the height the game fits to the building (the top of the roofline, chimneys aside), so all the bays of a building keep one roofline. Every module keeps to the art bible's 4,500-triangle LOD0 and passes the game QA profile within its `tools/assets/qa_allowlist.json` entry; `tools/assets/tests/test_frontages.py` checks widths, budgets and rooflines.

The kit is now drawn from open references only. The Google Street View panoramas the earlier kit cited (North and Mid Baker Street, Orchard Street and Portman Square, Oxford Street) are withdrawn with this rebuild; no Google imagery was used for it.

- OpenStreetMap (ODbL): building footprints, `building:levels`, `building:material`, `building:colour`, `roof:shape`, `addr:street`, and the shops and food places mapped inside each building, read by `tools/worldbuild/worldbuild/facades.py` into `game/world_data/london_p1/facades.json` (all 5,496 buildings of the network area). Gloucester Place's 150 buildings, most mapped at four storeys, take the stock-brick townhouse family; Oxford Street way 39814415, six storeys with ten mapped units, takes a store front.
- Environment Agency LiDAR Composite DSM and DTM, 1 m (OGL v3): each building's eaves (the median height just inside its street front) and ridge. A roof that rises 1.8 m or more behind the front reads as a mansard, one within 0.8 m as flat.
- Historic England list entries, numbered by the buildings' OSM `ref:GB:nhle` tags and kept with their grade in facades.json: [1357436](https://historicengland.org.uk/listing/the-list/list-entry/1357436) (Oxford Street, II*), [1227092](https://historicengland.org.uk/listing/the-list/list-entry/1227092) and [1227105](https://historicengland.org.uk/listing/the-list/list-entry/1227105) (Portman Square, I), [1239817](https://historicengland.org.uk/listing/the-list/list-entry/1239817) (Marylebone Road, I), [1226023](https://historicengland.org.uk/listing/the-list/list-entry/1226023) (Park Lane, I), [1225843](https://historicengland.org.uk/listing/the-list/list-entry/1225843) and [1357491](https://historicengland.org.uk/listing/the-list/list-entry/1357491) (Pall Mall, I and II*), [1209780](https://historicengland.org.uk/listing/the-list/list-entry/1209780) (Carlton House Terrace, I), [1065860](https://historicengland.org.uk/listing/the-list/list-entry/1065860) (St James's Square, II*), [1225731](https://historicengland.org.uk/listing/the-list/list-entry/1225731) (Whitehall, II).
- Look-only photograph references on Wikimedia Commons, for review and never traced, sampled or used as texture: [Baker Street, Westminster](https://commons.wikimedia.org/wiki/Category:Baker_Street,_Westminster), [Gloucester Place, London](https://commons.wikimedia.org/wiki/Category:Gloucester_Place,_London), [Marylebone Road](https://commons.wikimedia.org/wiki/Category:Marylebone_Road), [Portman Square](https://commons.wikimedia.org/wiki/Category:Portman_Square), [Oxford Street](https://commons.wikimedia.org/wiki/Category:Oxford_Street), [Pall Mall, London](https://commons.wikimedia.org/wiki/Category:Pall_Mall,_London), [Carlton House Terrace](https://commons.wikimedia.org/wiki/Category:Carlton_House_Terrace).
- The supplied OpenBike concepts (Oxford Street, Regent Street, Acton High Street) set the palette: London clay brick, pale ashlar, bronze trim, cool upper glazing, warm display panes and striped awnings.

Per-street styles (F2, `src/OpenBike.Core/World/LondonFacades.cs`). A building's own OSM material and colour, its LiDAR roof and its mapped shops decide first. Where they are silent its street's profile does, a design call made by realism and the data above: Baker Street a mix of Georgian stock-brick terraces with shops on nine in ten ground floors, post-war offices and a few stone and red-brick blocks; Gloucester Place unbroken four-storey stock-brick terraces with few shops, so it reads as one terrace run; Oxford Street, Knightsbridge, Piccadilly and the Strand Edwardian stone and faience stores, red brick and terracotta and post-war glass with a shop in nearly every unit; Marylebone Road and Park Lane Portland stone mansions and hotels, the stucco houses of Park Lane's south end; Whitehall Portland-stone government offices; Pall Mall, Waterloo Place and St James's Square stone and stucco palazzi; Carlton House Terrace stucco. White buildings are Portland stone on the stone streets and painted stucco in Marylebone. Terraces of one family share an elevation through each 125 m cell, as speculative terraces were built in runs, and the styling is the same for a building in every chunk that holds it.

Shopfronts (F3). The fascias read invented names only: eight a trade in `game/assets/textures/urban/frontage-signs.png` (pubs, cafés, dining rooms, tea rooms, tailors and outfitters, books and records, florists, grocers), set in Nunito ExtraBold (OFL) as large as each row allows so they read from the saddle. A unit's sign takes the trade OSM maps in its building (`LondonFacades.SignBlock`), each unit its own name. Every painted shopfront has its awning and the shader winds about a third of them in, unit by unit; department-store plate glass and pub fronts have none. No real shop, chain, hotel or bank name, logo, roundel or cypher appears.

Rebuild from the repository root with Blender 5.3 and Python with Pillow installed.

~~~powershell
blender -b --factory-startup --python-exit-code 1 --python tools/assets/frontages.py
python tools/assets/frontage_signs.py
~~~

The GLBs each use one material and one mesh. The second UV layer stores the finish selector. The game batches matching bays by chunk and supplies per-instance paint, lettering, awning and masonry variation without loading separate meshes for each shop. Authored wall surfaces replace the stock front where a compatible mesh is available. The distant sides and roofs retain the mapped building shell. Ride **Regent's Park to Hyde Park** for Baker Street, Orchard Street and Oxford Street, and **Hyde Park Corner to Charing Cross** for Carlton House Terrace and the Whitehall and Strand ends at Charing Cross; the dev view (`--palace-view at:...`) frames Gloucester Place, Marylebone Road, Park Lane and Pall Mall.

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
