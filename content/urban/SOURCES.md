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

`tools/assets/urban.py` checks the exported metre frame, budgets and colour attributes. The 512 px repeat tile uses a fixed seed and script-generated RGB channels for grain and broad variation. Godot imports it with mipmaps. The flag artwork and cloth deformation are in `game/style/shaders/union_flag.gdshader`. The assets are licensed under CC BY-SA 4.0 (`LICENSE-ASSETS`) and the scripts under MIT (`LICENSE`).

## Placement references (M12 world polish)

These placement rules were checked against OpenStreetMap (ODbL) and the Environment Agency's LiDAR DTM/DSM (OGL v3) only. No new asset was added.
- Canada Gate: service way 570086237 (the gate's road), apron area 288609760 (`area=yes`), the forecourt sidewalks 1128444125/1128444128 and crossing 1128444127, and Green Park's paved area 374952726 behind the gate. The gates are closed to vehicles and walkers use the side gates. A dead-end stub of 50 m or less has no through traffic to close, so it gets no closure row, and the paving runs through the gate mouth.
- Constitution Hill: the footway split beside the track (the two 3 m rows at 529052/529056, 179790), with Chester Gate, York Bridge and Marylebone Road kept as closures.
- Spring Gardens (way 31119233, `surface=paving_stones`) meets The Mall at Admiralty Arch. Its last 1.75 m crosses a chunk seam.
- Trees on drawn roads or within 0.6 m of a building wall: OSM tree nodes (`natural=tree`), with their canopy checked against DSM minus DTM.

## Understorey

The hedges, flower beds and grass tufts are original meshes in [london-understorey.blend](london-understorey.blend), built by `tools/assets/understorey.py` (`& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 --python tools/assets/understorey.py`) in the trees' faceted two-tone style: `hedge-0` (privet) and `hedge-1` (yew), clipped 2 m sections whose end rings match so they butt together along a line; `flowerbed-red`, `-pink`, `-yellow` and `-purple`, 2 m tiles of soil and low blooming clumps (red for the Memorial Gardens' geraniums); `grass-tuft-0..2`. Vertex alpha is the sway weight and UV the leaf mask, as for the trees. The game places them from OpenStreetMap (ODbL): hedges where `barrier=hedge` is mapped and just inside every garden square (`leisure=garden`), a border of beds and the urban kit's shrubs inside that, `landuse=flowerbed` areas filled with bed tiles, and tufts beside the park footpaths. `tools/assets/tests/test_understorey.py` checks the budgets, the ground contact, the butting hedge ends, the 2 m bed tiles and the leaf mask.

## London frontages (delivery plan M11: F1-F3, E8)

[London frontages](london-frontages.blend) holds the 77 frontage elevations (eighteen bay families of four, M12's narrow house in four and Selfridges' one) and the roofscape's lead-dome corner turret, built by `tools/assets/frontages.py` as scripted Blender geometry (no generated imagery or meshes). They fit mapped building widths and local pavement levels; the OSM footprints and the ride network set the envelope, and a hero landmark that replaces its building (the palace group, Hyde Park Corner, the Mall) still replaces it. Since M11 (F1) every elevation carries relief that reads at riding distance: cornices, string courses and rusticated ground floors, moulded window architraves under cornice hoods on stone and stucco fronts with pediments over the first-floor windows, keystones over brick windows, and a roofline above the cornice: a slate mansard set back at about 70 degrees with lead dormers and a party-wall chimney stack, a stone balustrade, or a coped brick parapet with its stack. Each family with a roofline has two parapet and two mansard elevations, listed in `game/assets/manifest/frontages.json` with the height the game fits to the building (the top of the roofline, chimneys aside), so all the bays of a building keep one roofline. Every module keeps to the art bible's 4,500-triangle LOD0 and passes the game QA profile within its `tools/assets/qa_allowlist.json` entry (M12's five pass it with no errors and have none); `tools/assets/tests/test_frontages.py` checks widths, budgets and rooflines.

The turret (`lead-dome-turret.glb`, 1,944 triangles, F1's roofscape) is an octagonal Portland-stone drum with paired columns and hooded windows on its street half, a cornice and blocking course, a ribbed lead ogee dome, a lantern and a gilt finial, 7.3 m above the roofline; its foot is buried 2.5 m in the corner. It passes the QA gate with no errors and has no allowlist entry. `LondonFrontages.Turrets` stands it on the roofline behind the corner where two fronts of a domed corner block meet: a block of 16 m or more on a street with a dome share (`LondonFacades.Domed`: OSM `roof:shape=dome`, else Oxford Street, Knightsbridge, Whitehall and the Strand 35 per cent and Piccadilly 25), never on a listed building unless OSM maps the dome, nor on a named or sourced front, its side wall facing a street, at most two a block. In the network area's data that is four corners (Knightsbridge `osm-204968392` and two on `osm-146130119`, Whitehall `osm-140469340`); the game draws them as one batch per 500 m tile. The domes and turrets on the corner blocks of these streets are in the photographs below: the cupola beyond 200-212 Oxford Street, the domed turret between brick and stone fronts on Whitehall, the corner spire of 133-137 Strand.

Provenance. The bay compositions the kit carried into M11 (each family's window rhythm, storey heights and shopfront proportions) were drawn before M11 and checked then against Google Street View panoramas of North and Mid Baker Street, Orchard Street and Portman Square, and Oxford Street. Those citations are withdrawn and no Google imagery was used in M11. In M11 (E8) the compositions were re-measured from the open sources below; where they disagreed the kit was changed (see "Re-measured in M11 (E8)"), where they agreed it is kept as drawn.

- OpenStreetMap (ODbL): building footprints, `building:levels`, `building:material`, `building:colour`, `roof:shape`, `addr:street`, and the shops and food places mapped inside each building, read by `tools/worldbuild/worldbuild/facades.py` into `game/world_data/london_p1/facades.json` (all 5,496 buildings of the network area). Gloucester Place's 150 buildings, most mapped at four storeys, take the stock-brick townhouse family; Oxford Street way 39814415, six storeys with ten mapped units, takes a store front.
- Environment Agency LiDAR Composite DSM and DTM, 1 m (OGL v3): each building's eaves (the median height just inside its street front) and ridge. A roof that rises 1.8 m or more behind the front reads as a mansard, one within 0.8 m as flat.
- Historic England list entries, numbered by the buildings' OSM `ref:GB:nhle` tags and kept with their grade in facades.json: [1357436](https://historicengland.org.uk/listing/the-list/list-entry/1357436) (Oxford Street, II*), [1227092](https://historicengland.org.uk/listing/the-list/list-entry/1227092) and [1227105](https://historicengland.org.uk/listing/the-list/list-entry/1227105) (Portman Square, I), [1239817](https://historicengland.org.uk/listing/the-list/list-entry/1239817) (Marylebone Road, I), [1226023](https://historicengland.org.uk/listing/the-list/list-entry/1226023) (Park Lane, I), [1225843](https://historicengland.org.uk/listing/the-list/list-entry/1225843) and [1357491](https://historicengland.org.uk/listing/the-list/list-entry/1357491) (Pall Mall, I and II*), [1209780](https://historicengland.org.uk/listing/the-list/list-entry/1209780) (Carlton House Terrace, I), [1065860](https://historicengland.org.uk/listing/the-list/list-entry/1065860) (St James's Square, II*), [1225731](https://historicengland.org.uk/listing/the-list/list-entry/1225731) (Whitehall, II).
- Look-only photographs, viewed in M11 (E8) and never traced, sampled or used as texture: one Geograph photograph on Wikimedia Commons per F2 street, all CC BY-SA 2.0. Baker Street: [27-35 Baker Street](https://commons.wikimedia.org/wiki/File:27-35_Baker_Street_-_geograph.org.uk_-_2680599.jpg) (Stephen Richards; a post-war banded office block); Gloucester Place: [A41, Gloucester Place](https://commons.wikimedia.org/wiki/File:A41,_Gloucester_Place_-_geograph.org.uk_-_547020.jpg) (Oxyman; stock-brick terraces over stucco ground floors, a 1930s brick mansion block); Marylebone Road: [119-127 Marylebone Road](https://commons.wikimedia.org/wiki/File:119-127_Marylebone_Road_-_geograph.org.uk_-_2681832.jpg) (Stephen Richards; a post-war curtain-wall office); Portman Square: [Northwest corner of Portman Square](https://commons.wikimedia.org/wiki/File:Northwest_corner_of_Portman_Square_-_geograph.org.uk_-_542533.jpg) (RichTea; post-war offices over the garden); Oxford Street: [200-212 Oxford Street](https://commons.wikimedia.org/wiki/File:200-212_Oxford_Street_-_geograph.org.uk_-_7039508.jpg) (Stephen Richards; an Edwardian stone block with a giant order, a domed corner beyond); Park Lane: [93-99 Park Lane](https://commons.wikimedia.org/wiki/File:93-99_Park_Lane_-_geograph.org.uk_-_7819398.jpg) (Stephen Richards; stucco bow fronts and a stock-brick house); Knightsbridge: [62-64 Knightsbridge](https://commons.wikimedia.org/wiki/File:62-64_Knightsbridge_(geograph_4769139).jpg) (Stephen Richards; a balustraded stone palazzo between red brick and post-war blocks); Piccadilly: [128-134 Piccadilly](https://commons.wikimedia.org/wiki/File:128-134_Piccadilly_-_geograph.org.uk_-_7822357.jpg) (Stephen Richards; Edwardian stone mansion blocks under gables and mansards); Whitehall: [Buildings, Whitehall, London SW1](https://commons.wikimedia.org/wiki/File:Buildings,_Whitehall,_London_SW1_-_geograph.org.uk_-_1419082.jpg) (Christine Matthews; a Georgian stock-brick house, a Baroque stone-and-brick front with a domed turret, red brick and terracotta); Strand: [133-137 Strand](https://commons.wikimedia.org/wiki/File:133-137_Strand_-_geograph.org.uk_-_5389585.jpg) (Stephen Richards; a stone corner block with pavilion roofs, dormers and a corner spire); Pall Mall: [116 Pall Mall](https://commons.wikimedia.org/wiki/File:116_Pall_Mall_-_geograph.org.uk_-_8197388.jpg) (Stephen Richards; a balustraded stucco palazzo); St James's Square: [11 & 12, St James's Square](https://commons.wikimedia.org/wiki/File:11_%5E_12,_St_James%27s_Square_-_geograph.org.uk_-_4315517.jpg) (N Chadwick; stock brick, white stucco and red brick houses); Waterloo Place: [London, Westminster - Waterloo Place](https://commons.wikimedia.org/wiki/File:London_,_Westminster_-_Waterloo_Place_-_geograph.org.uk_-_1739401.jpg) (Lewis Clarke; stucco and stone palazzi). The list entries were read through the [British Listed Buildings](https://britishlistedbuildings.co.uk/) mirror.
- The supplied OpenBike concepts (Oxford Street, Regent Street, Acton High Street) set the palette: London clay brick, pale ashlar, bronze trim, cool upper glazing, warm display panes and striped awnings.

Per-street styles (F2, `src/OpenBike.Core/World/LondonFacades.cs`). A building's own OSM material and colour, its LiDAR roof and its mapped shops decide first. Where they are silent its street's profile does, a design call made by realism and the data above: Baker Street a mix of Georgian stock-brick terraces with shops on nine in ten ground floors, post-war offices and a few stone and red-brick blocks; Gloucester Place unbroken four-storey stock-brick terraces with few shops, so it reads as one terrace run, one house a three-window townhouse module; Oxford Street, Knightsbridge, Piccadilly and the Strand Edwardian stone and faience stores, red brick and terracotta and post-war glass with a shop in nearly every unit; Marylebone Road and Park Lane Portland stone mansions and hotels, the stucco houses of Park Lane's south end; Whitehall Portland-stone government offices with the brick houses and red-brick and terracotta fronts of its north end; Pall Mall, Waterloo Place and St James's Square stone and stucco palazzi; Carlton House Terrace stucco. White buildings are Portland stone on the stone streets and painted stucco in Marylebone. Terraces of one family share an elevation through each 125 m cell, as speculative terraces were built in runs, and the styling is the same for a building in every chunk that holds it.

Shopfronts (F3). The fascias read invented names only: eight a trade in `game/assets/textures/urban/frontage-signs.png` (pubs, cafés, dining rooms, tea rooms, tailors and outfitters, books and records, florists, grocers), set in Nunito ExtraBold (OFL) as large as each row allows so they read from the saddle. A unit's sign takes the trade OSM maps in its building (`LondonFacades.SignBlock`), each unit its own name. Every painted shopfront has its awning and the shader winds about a third of them in, unit by unit; department-store plate glass and pub fronts have none. No real shop, chain, hotel or bank name, logo, roundel or cypher appears.

Re-measured in M11 (E8). From the fitted street fronts of every F2 street (`LondonFrontages.Walls` over the OSM footprints), OSM `building:levels` and the LiDAR eaves in facades.json; quartiles q1/median/q3:

| Street | Buildings | Plot frontage, m | Storey (eaves / levels), m | Samples (OSM way: front, levels, eaves) |
| --- | --- | --- | --- | --- |
| Gloucester Place | 136 | 5.9 / 7.3 / 8.0 | 2.7 / 3.6 / 4.1 | 300868209: 8.1 m, 4, 15.8 m; 678086790: 6.2 m, 5, 17.8 m; 145645182: 63.1 m terrace, 4, 17.6 m |
| Baker Street | 63 | 12.7 / 16.5 / 20.2 | 2.4 / 3.3 / 3.9 | 148146009: 11.5 m, 4, 15.9 m; 148155207: 10.4 m, 5, 15.8 m |
| Oxford Street | 14 | 12.0 / 22.1 / 33.7 | 4.2 / 5.3 / 5.3 | 39814415 (Selfridges): 104.0 m, 6, 25.2 m; 350425951: 108.4 m, 6, 24.2 m |
| Knightsbridge | 30 | 12.5 / 18.4 / 24.5 | 3.6 / 3.8 / 3.9 | 130376190: 12.9 m, 6, 23.1 m; 1989872: 12.2 m, 8, 28.8 m |
| Marylebone Road | 17 | 12.5 / 24.6 / 27.9 | 2.2 / 3.4 / 3.5 | 204647017: 68.7 m, 6, 20.3 m; 147984992: 26.1 m, 8, 28.3 m |
| Park Lane | 18 | 9.9 / 12.3 / 26.2 | 2.9 / 3.1 / 4.5 | 26706894: 82.2 m, 10, 29.2 m; 40469229: 9.9 m, 4, 17.9 m |
| Piccadilly | 14 | 9.0 / 18.0 / 25.7 | 2.1 / 3.3 / 6.1 | 225276851: 18.0 m, 7, 23.3 m |
| Whitehall | 23 | 8.1 / 11.0 / 18.8 | 3.7 / 3.8 / 5.7 | 140515791: 9.1 m, 5, 19.2 m; 140515795: 8.1 m, 7, 25.8 m |
| Pall Mall | 35 | 9.8 / 13.5 / 22.9 | 2.4 / 5.4 / 5.6 | 38446590 (Grade I): 30.9 m, 4, 21.7 m |
| Portman Square | 12 | 34.2 / 43.8 / 47.8 | 2.2 / 2.5 / 3.6 | 1560347: 47.1 m, 8, 29.1 m |
| St James's Square | 5 | 8.0 / 8.0 / 11.1 | 2.8 / 3.1 / 4.1 | 415467445 (II*): 6.7 m, 5, 20.7 m |
| Waterloo Place | 7 | 4.6 / 7.5 / 9.0 | (one sample) | |
| Strand | 7 | 8.5 / 8.7 / 40.9 | (two samples) | 71562566: 8.6 m, 8, 26.9 m |

Where they disagreed with the kit, the kit changed:

- The townhouse family is now one house a module: three window bays, the door in the side one, 7.2 m wide (was two windows on 4.42 m, which put four windows on a Gloucester Place house). Gloucester Place's plots run 5.9-8.0 m and its list entries (e.g. [1066787](https://historicengland.org.uk/listing/the-list/list-entry/1066787), [1066788](https://historicengland.org.uk/listing/the-list/list-entry/1066788), [1357050](https://historicengland.org.uk/listing/the-list/list-entry/1357050)) give c.1790-1820 houses of four storeys and basement, three windows wide, stock brick over stucco banded rustication, with slate roofs and some dormered mansards. Its storey height, 3.6 m median, agrees with the module fitted to the LiDAR roofline, so the storeys stay.
- Whitehall's mix gains its north end's brick: Portland stone 70, red brick 15, stock brick 10, post-war 5 (was 85, 10, 0, 5). Four of the twelve Whitehall buildings OSM gives a material are brick, two of them stock, and the Whitehall photograph shows the same.
- A listed building keeps the fabric and roof its list entry describes: it is never glass or post-war (Dover House, [1066101](https://historicengland.org.uk/listing/the-list/list-entry/1066101): Portland stone, three storeys and a dormered hipped slate roof; 100 Pall Mall, [1242618](https://historicengland.org.uk/listing/the-list/list-entry/1242618): Portland-stone-clad, its attic storeys in a steep slate mansard) and never takes a rolled dome ([1357436](https://historicengland.org.uk/listing/the-list/list-entry/1357436): Selfridges' dome "never materialised"). Carlton House Terrace's Mall fronts ([1209780](https://historicengland.org.uk/listing/the-list/list-entry/1209780), [1209794](https://historicengland.org.uk/listing/the-list/list-entry/1209794): stucco, slate roofs, a balustraded terrace, no mansard) keep Nash's elevation, `carlton-terrace`, with its balustrade.
- A LiDAR eaves sample under 40 per cent of the building's height (a podium or forecourt in front of the block) is read as unknown, so it no longer makes a mansard (`facades.py`, `EAVES_SHARE`).

Where they agreed, the kit is kept: Knightsbridge's 3.8 m storeys and Oxford Street's stores (4.0-4.2 m storeys) match the Edwardian modules; the stone, red-brick and post-war shares of the other streets match their photographs. Two differences are recorded and not changed: Selfridges' 21 bays on its 104 m front (about 5 m each) against the store module's 6.6 m structural bay (16 on that front), as one list entry is not the street; and the OSM levels of some Pall Mall, Portman Square and Marylebone Road blocks, which give under 2.5 m a storey (e.g. `osm-415467456`: 7 levels under 15.0 m eaves), as those counts include basements and mezzanines or the eaves sample a lower range, so they do not move the modules.

M12 (wave F, the 0.15 review's facade backlog). Decisions made by realism and the data above:

- Storeys. `frontages.json` gives each elevation its storeys and eaves. A family must fit its building: its elevation (on the building's roofline) within 0.55-1.33 of the building's height, and its storeys within one of OSM's `building:levels`, else of the LiDAR eaves measured in the elevation's own storeys; else the family of the same character a step taller or lower (brick shop and brick retail, stone arcade and balconied retail, townhouse and Edwardian bay and red-brick office, Nash terrace and mansion and palazzo); else the building keeps its shell (`LondonFrontages.Fits`). Over the network area's 4,025 fitted bays the share stretched past 1.33 falls from 679 to 74 (the Mall's two named mansion blocks, Carlton's pavilions and a sourced block's side wall, all kept as sourced) and 154 walls keep their shells. The anomalous Pall Mall and Marylebone Road level counts recorded above only steer the choice between families that already fit the height.
- Roofs. OSM's gabled and hipped roofs sit behind parapets from the street (London's Georgian and Victorian valley and M roofs): `facades.py` reads them as flat unless the LiDAR ridge stands 1.8 m or more above the front's eaves (64 of 90 buildings).
- The narrow house. A townhouse wall under 4.7 m (0.65 of the 7.2 m house) takes the pre-E8 4.42 m house, two windows wide with the door beside the ground-floor window, in the townhouse's four elevations and its terrace's elevation (52 bays, Gloucester Place and Park Road among them), not three windows squeezed.
- Selfridges (`oxford-ionic-store`, 2,472 triangles) from its list entry, [1357436](https://historicengland.org.uk/listing/the-list/list-entry/1357436) (Grade II*), read through the British Listed Buildings mirror: the Oxford Street front's 21 bays over OSM's 155 m (7.38 m a bay), a ground-floor podium of plate-glass display windows between piers, engaged Ionic columns three storeys high at each bay's edge with three tiers of tripartite windows behind and bronze spandrel panels between, architrave, frieze and dentilled cornice, an attic of tripartite windows and a balustraded parapet. Its Orchard Street (14 bays) and Duke Street (17) fronts take the same treatment, as the entry's returns do, and its north side keeps the shell. Its fronts and shell stand to the LiDAR eaves and balustrade (26.2 m) rather than OSM's six levels at 3.2 m (19.2 m). The store's lettering, clock and sculpture are left out, and so is its fascia: it shows no name.
- Pubs. The tiled public house and the oxblood tavern front only a building OSM maps a pub or bar in; elsewhere the roofline's other elevation (a café or a tea room) stands in, and a mapped pub takes its roofline's pub front.
- Signs. Neighbouring shop units read consecutive names of their trade's eight, so no name runs past one unit (a department store's or retail block's three windows), and every fascia's lettering faces the street (eight premises elevations had turned theirs to the wall since F3).
- Pall Mall is Clubland: Barry's and Smirke's stone Italianate palazzi. Where OSM is silent it is Portland stone, and every traditional masonry fronts as a palazzo (`CarltonTerrace`, its parapets the balconied palazzo elevation rather than Nash's Mall front) or, with a shop, a stone arcade; OSM's stock-brick colour on three blocks keeps their shells' flanks in brick. No yellow-brick Georgian house or Park Lane mansion front stands on Pall Mall.
- A listed building that OSM calls glass or concrete keeps a Portland-stone shell under the stone front it already got (none in today's data).

Rebuild from the repository root with Blender 5.3 and Python with Pillow installed.

~~~powershell
blender -b --factory-startup --python-exit-code 1 --python tools/assets/frontages.py
python tools/assets/frontage_signs.py
~~~

The GLBs each use one material and one mesh. The second UV layer stores the finish selector. The game batches matching bays by chunk and supplies per-instance paint, lettering, awning and masonry variation without loading separate meshes for each shop. Authored wall surfaces replace the stock front where a compatible mesh is available. The distant sides and roofs retain the mapped building shell. Ride **Regent's Park to Hyde Park** for Baker Street, Orchard Street and Oxford Street, and **Hyde Park Corner to Charing Cross** for Carlton House Terrace and the Whitehall and Strand ends at Charing Cross; the dev view (`--palace-view at:...`) frames Gloucester Place, Marylebone Road, Park Lane and Pall Mall.

## Shopfront and pavement details

The second pass adds projecting bay windows and visible iron balcony rails, plus recessed windows with shelves, goods, display lights and distinct fashion silhouettes. Brick joints, upper light catches, cloth stripes and cornice depth are modelled or shaded at cycling distance. The Oxford Street ceremonial flag spans are inspired by the supplied concept. The double yellow kerb markings follow TSRGD 2016 Schedule 7 diagram 1018.1 at the Traffic Signs Manual chapter 5 sizes (Crown copyright, Open Government Licence v3.0), painted by `src/OpenBike.Core/World/RoadMarkings.cs`. The bike stands are Sheffield stands on OpenStreetMap's `amenity=bicycle_parking` nodes (`bicycle_parking=stands`, with their `capacity`), read into `world_data/london_p1/street_furniture.json` ((c) OpenStreetMap contributors, ODbL). The earlier Street View kerb views for Baker Street and Oxford Street are withdrawn (E8, 0.15).

[High-street kit](high-street.blend) contains a bicycle rack with two parked bikes, a planted box, a café table and chairs, and the Oxford Street flag cable. The same rack, planter and café modules are placed at staggered intervals around building edges, trees and crossing paths. Run `blender -b --factory-startup --python-exit-code 1 --python tools/assets/high_street.py` from the repository root to regenerate them. The café is an arrangement of separate ground-supported furniture, checked with a contact tolerance appropriate to the chair clearance. The pavement strips sample the existing terrain and the road markings use the existing carriageway dimensions.

## The Mall's lamp standard

`mall-crown-lamp.glb` and `mall-crown-lamp-lod1.glb` are original OpenBike geometry from `tools/assets/mall_lamp.py` (no source
file; run `python tools/assets/build_assets.py mall_lamp`), the art bible's reference asset (`docs/art/art-bible.md`). The standard
follows the concept image "Buckingham Palace.png" (an octagonal pedestal, a tall faceted column, twin bracketed lanterns). Look-only
reference: Historic England list entry 1239084 (44 lamp standards lining the road and circus in front of the Palace, 1911, Sir Aston
Webb: twin bracketed lamps, fluted stem, "a nef over a cypher"; read through the British Listed Buildings mirror), which also gives
the count behind their 55 m pitch along the whole of The Mall, both sides, the Palace's stretch included; four more stand on the
Palace forecourt, where palace.py's older lamps stood.

Since M12 (2026-12-07) the lamp carries the real finial in place of the concept's cup and gilded crown, by the owner's call: a
round medallion between the lanterns' tops, a knop and a small black-painted carrack (the nef), with fore and stern castles, a
mainmast with a fighting top and spire, bellied square courses on the fore and main, a lateen mizzen, a bowsprit and a stern
lantern, 0.55 m long and 0.63 m from keel to spire, 7.10 m to the top. The whole head (lanterns, medallion and nef) is turned 90
degrees from the real standards: on them the bracket arm runs along the kerb, with the medallion and the nef's broadside to the
carriageway (the north-side photograph 01 below, taken from the road, shows the lanterns side by side and the nef broadside;
Geograph 2823544 shows the keel in the arm's plane). The model draws it across the kerb, as the concept does, so a rider on the
road sees the lanterns side by side and the medallion and the ship side-on, where a real rider sees them edge-on and bow-on
(rotating the asset is in the backlog). The standards are cast bronze, painted black (Historic England 1239084). Its form and size
come from photographs viewed look-only, never traced, sampled or used as texture: No Swan So Fine, *Lamp post on south side of The Mall,
June 2023* [01](https://commons.wikimedia.org/wiki/File:Lamp_post_on_south_side_of_The_Mall,_June_2023_01.jpg),
[02](https://commons.wikimedia.org/wiki/File:Lamp_post_on_south_side_of_The_Mall,_June_2023_02.jpg) and
[03](https://commons.wikimedia.org/wiki/File:Lamp_post_on_south_side_of_The_Mall,_June_2023_03.jpg) and *Lamp post on north side
of The Mall, June 2023* [01](https://commons.wikimedia.org/wiki/File:Lamp_post_on_north_side_of_The_Mall,_June_2023_01.jpg) and
[02](https://commons.wikimedia.org/wiki/File:Lamp_post_on_north_side_of_The_Mall,_June_2023_02.jpg), CC BY-SA 4.0; and
[*Lamps near Admiralty Arch, London SW1*](https://commons.wikimedia.org/wiki/File:Lamps_near_Admiralty_Arch,_London_SW1_-_geograph.org.uk_-_2823544.jpg)
(Geograph 2823544), CC BY-SA 2.0. Design calls, by realism: the ship is black like the standard (the photographs show no gilt), so
the crown's gilt surface went and the lamp draws two materials, not three; the medallion is left blank (no royal cypher, the
project's marks rule); the asset keeps its id `mall-crown-lamp`. 1,872 triangles (LOD0) and 494 (LOD1); qa_check passed with no
errors.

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
416/120, basket pair 260/100, hut 324/72, drinking fountain 256/76, planter 124/44, pay-and-display 116/36; qa_check passed with no
errors on all 22.

The hanging baskets were redrawn in M12 (2026-12-07), a design call made by realism: London's council summer baskets are mounds of
trailing petunias with white bacopa, hanging below the bowl and hiding it. Each mound is lumped by a hashed radius per facet corner
and flowers in hashed clusters of one to four facets in petunia pink and purple, with bacopa white as single facets (one flower in
seven: in clusters it read as grey blocks); both LODs. 0.16 hung a skirt of eight long pointed stems below each bowl, which read as
tentacles from the saddle; since the fix round its underside is instead draped in lobes of trailing growth, the mound's round bottom
hanging 0.12 m below the bowl, leafy: flowers are seeded only above the drape (its stretched facets read as flat flower panels from
below), so the two LODs match. The asset's base is that lowest point, so `HangingBaskets.MountM` is 2.63 m: the bowls hang at 2.75 m,
where they always did, and the planting's lowest point 0.33 m above the lane corridor's 2.3 m. One material, as before.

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
white poles with a blue foot in the kerb line, in pairs across the road, two in every gap between the lamp standards (which stand
further back), with the gaff arm over the road, from past the Memorial to Admiralty Arch. Where the road narrows for the arch
the poles step back onto the pavement so the arm stays clear of the lane. The photographs:
[Peter Trimming, *Flags Along the Mall, London*, 16 September 2010](https://www.geograph.org.uk/photo/2068712), CC BY-SA 2.0;
[Richard Humphrey, *Flags lining the Mall, London*, 31 May 2009](https://www.geograph.org.uk/photo/2161406), CC BY-SA 2.0;
[LondonHistoryatHome, *Union flags on the mall*, 20 February 2021](https://commons.wikimedia.org/wiki/File:Union_flags_on_the_mall.jpg),
CC BY-SA 4.0. The positions are an estimate from these photographs, not a survey.
