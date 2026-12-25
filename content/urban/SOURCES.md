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

[London frontages](london-frontages.blend) holds the 89 frontage elevations (eighteen bay families of four, M12's narrow house in four, Selfridges' one and wave G's three families of four) and the roofscape's lead-dome corner turret, built by `tools/assets/frontages.py` as scripted Blender geometry (no generated imagery or meshes). They fit mapped building widths and local pavement levels; the OSM footprints and the ride network set the envelope, and a hero landmark that replaces its building (the palace group, Hyde Park Corner, the Mall) still replaces it. Since M11 (F1) every elevation carries relief that reads at riding distance: cornices, string courses and rusticated ground floors, moulded window architraves under cornice hoods on stone and stucco fronts with pediments over the first-floor windows, keystones over brick windows, and a roofline above the cornice: a slate mansard set back at about 70 degrees with lead dormers and a party-wall chimney stack, a stone balustrade, or a coped brick parapet with its stack. Each family with a roofline has two parapet and two mansard elevations, listed in `game/assets/manifest/frontages.json` with the height the game fits to the building (the top of the roofline, chimneys aside), so all the bays of a building keep one roofline. Every module keeps to the art bible's 4,500-triangle LOD0 and passes the game QA profile within its `tools/assets/qa_allowlist.json` entry (M12's five pass it with no errors and have none); `tools/assets/tests/test_frontages.py` checks widths, budgets and rooflines.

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

Where they agreed, the kit is kept: Knightsbridge's 3.8 m storeys and Oxford Street's stores (4.0-4.2 m storeys) match the Edwardian modules; the stone, red-brick and post-war shares of the other streets match their photographs. Two differences were recorded: Selfridges' 21 bays against the store module's 6.6 m structural bay, which M12 settled with the store's own elevation (below; the 104 m front given here was its Orchard Street return, not OSM's 155 m Oxford Street front); and, not changed, the OSM levels of some Pall Mall, Portman Square and Marylebone Road blocks, which give under 2.5 m a storey (e.g. `osm-415467456`: 7 levels under 15.0 m eaves), as those counts include basements and mezzanines or the eaves sample a lower range, so they do not move the modules.

M12 (wave F, the 0.15 review's facade backlog). Decisions made by realism and the data above:

- Storeys. `frontages.json` gives each elevation its storeys and eaves. A family must fit its building: its elevation (on the building's roofline) within 0.55-1.33 of the building's height, and its storeys within one of OSM's `building:levels`, else of the LiDAR eaves measured in the elevation's own storeys; else the family of the same character a step taller or lower (brick shop and brick retail, stone arcade and balconied retail, townhouse and Edwardian bay and red-brick office, Nash terrace and mansion and palazzo); else the one of them nearest its height, stretched or squashed, and for a Portland-stone building given a brick family the nearest of the stone family of its use and its own step up or down, the mansion, Portland-stone hotel, palazzo and Nash stucco terrace or the stone arcade, balconied retail and hotel (`LondonFrontages.Fits`; wave G added the hotel and widened the list to the Nash terrace, which the mansion's step down had always reached). M12 first left such a wall to its bare shell; the 0.17 fix gives it the nearest family, because a front a storey off reads far better than the procedural shell (The Cumberland at Marble Arch had become a flat brick slab). Over the network area's 4,025 fitted bays M12 cut the share stretched past 1.33 from 679 to 74 (the Mall's two named mansion blocks, Carlton's pavilions and a sourced block's side wall, all kept as sourced) and left 154 walls to their shells; with the 2026-12-08 data and the fix, 2,138 walls carry 4,960 bays, none bare, 380 bays stretched past 1.33 (CarltonTerrace 129, ParkMansion 98, CurtainWall 59) and 160 squashed below 0.55 (8-10 m blocks). The anomalous Pall Mall and Marylebone Road level counts recorded above only steer the choice between families that already fit the height.
- Roofs. OSM's gabled and hipped roofs sit behind parapets from the street (London's Georgian and Victorian valley and M roofs): `facades.py` reads them as flat unless the LiDAR ridge stands 1.8 m or more above the front's eaves (64 of 90 buildings).
- The narrow house. A townhouse wall under 4.7 m (0.65 of the 7.2 m house) takes the pre-E8 4.42 m house, two windows wide with the door beside the ground-floor window, in the townhouse's four elevations and its terrace's elevation (52 bays, Gloucester Place and Park Road among them), not three windows squeezed.
- Selfridges (`oxford-ionic-store`, 2,472 triangles) from its list entry, [1357436](https://historicengland.org.uk/listing/the-list/list-entry/1357436) (Grade II*), read through the British Listed Buildings mirror: the Oxford Street front's 21 bays over OSM's 155 m (7.38 m a bay), a ground-floor podium of plate-glass display windows between piers, engaged Ionic columns three storeys high at each bay's edge with three tiers of tripartite windows behind and bronze spandrel panels between, architrave, frieze and dentilled cornice, an attic of tripartite windows and a balustraded parapet. Its Orchard Street (14 bays) and Duke Street (17) fronts take the same treatment, as the entry's returns do, and its north side keeps the shell. Its fronts and shell stand to the LiDAR eaves and balustrade (26.2 m) rather than OSM's six levels at 3.2 m (19.2 m). The store's lettering, clock and sculpture are left out, and so is its fascia: it shows no name. Moving it from the generic department store (0.16) to its own elevation also took away that front's shopfront planters and lead-dome corner turrets: neither is in the list entry or the photographs (its corners turn on the Ionic order under the balustrade), so `ShopfrontPlanters` and the F1 turrets leave it out.
- Pubs. The tiled public house and the oxblood tavern front only a building OSM maps a pub in (`amenity=pub`; since 0.17 a bar is a café-bar and an off-licence a shop, and a block whose pub is tied or outnumbered by other trades takes theirs: Thistle Marble Arch's City of Quebec no longer makes its Oxford Street front a row of taverns); elsewhere the roofline's other elevation (a café or a tea room) stands in, and a mapped pub takes its roofline's pub front.
- Signs. Neighbouring shop units read consecutive names of their trade's eight, so no name runs past one unit (a department store's or retail block's three windows), and every fascia's lettering faces the street (eight premises elevations had turned theirs to the wall since F3).
- Pall Mall is Clubland: Barry's and Smirke's stone Italianate palazzi. Where OSM is silent it is Portland stone, and every traditional masonry fronts as a palazzo (`CarltonTerrace`, its parapets the balconied palazzo elevation rather than Nash's Mall front) or, with a shop, a stone arcade; OSM's stock-brick colour on three blocks keeps their shells' flanks in brick. No yellow-brick Georgian house or Park Lane mansion front stands on Pall Mall.
- A listed building that OSM calls glass or concrete keeps a Portland-stone shell under the stone front it already got (none in today's data).
- The Cumberland (OSM way 107065569, F. J. Wills, opened 1933; 33 m, its LiDAR eaves 30.7 m) is Portland stone, as Robin Sones's *The Cumberland Hotel, Oxford Street W1* (Geograph 3280442, CC BY-SA 2.0; looked at only) shows, though OSM gives no material and Great Cumberland Place's mix made its shell red brick: `LondonArchitecture.For` lists it as stone (0.17). No family of the kit reaches its eight storeys and attic within 1.33, so its fronts are the nearest stone ones stretched 1.43-1.45 times: the balconied retail on Oxford Street and the palazzo on Bryanston and Old Quebec Streets and Great Cumberland Place (0.17 had left all 14 walls bare; the 0.17 fix's first pass gave Great Cumberland Place the red-brick office, the street rule's townhouse a storey up, until `Fits` took a stone building's fallback from the stone families). Its own elevation (the giant order over the Oxford Street entrance, the shops below) is in the 1.0 backlog.

Wave G (0.18, the 0.17 review's facade backlog). Decisions made by realism and the data above:

- Three families for the heights the kit missed, composed in `frontages.py` from the kit's own vocabulary (cornices, string courses, architraves, sashes, balconettes, slate mansards) and sized by OSM's `building:levels` and the LiDAR eaves of the buildings they serve; the photographs already listed here were the look-only references and no new image was used. Each has two parapet (or gable) and two mansard elevations, passes the QA gate with no errors and no allowlist entry and keeps to the 4,500-triangle budget (1,638-4,482).
  - `MansionHotel` (6.0 m bay, 28.3-29.0 m): the Portland-stone hotel and mansion block of 1900-1935 (The Cumberland, The Knightsbridge, Bryanston Street's and Northumberland Avenue's blocks): a podium storey, six storeys of paired windows with architraves on the lower two and iron balconettes on the first and sixth, a main cornice, then an attic and balustrade or a slate mansard. Each roofline's first elevation has a shop podium of plate glass between stone piers (its fascias read the fashion names), the second a rusticated entrance floor under a giant order of pilasters; `LondonFrontages.Walls` pins the one the building's shopfronts call for.
  - `MansionBlock` (6.4 m bay, 24.9-26.2 m): Marylebone's red-brick mansion flats of 1880-1910: a stone-faced ground floor with the entrance, stone string courses at each floor, a column of oriels through four floors beside a column of single windows, and a coped parapet, a shaped Dutch gable over the oriels or a slate mansard; the fourth elevation is the plain block with arched first-floor windows. A red-brick block over 21 m that OSM maps as homes or a hotel (`building=residential`, `apartments`, `house`, `terrace`, `hotel`) takes it rather than the office (`LondonFacades.Bay`), and the house and office families step up to it (Glentworth Street, North Row, Spring Gardens, Knightsbridge's flats).
  - `LowShop` (5.0 m bay, 8.3-9.5 m): the two-storey shop of a Victorian or inter-war parade: shopfront, fascia and awning, one storey of two windows, a cornice and a coped parapet, a balustrade or a slate mansard, in stock brick, stucco and red brick. The brick shops step down to it below 8.9 m, where the four-storey shop squashed to 0.52.
- The steps (`Alternatives`): brick shop, grocer and oriel terrace to the brick retail block and the low shop; the stone arcade, balconied retail and department store to each other and the hotel; the house and the Edwardian bay to the mansion block and the office; the Nash terrace to the mansion, the hotel and, for a mews building only (below 9.7 m: the stucco mews of Park Square Mews, Chester Close, Gloucester Gate Mews and York Terrace West), the brick mews; a villa, house or terrace OSM maps, a named building or one on the Outer Circle keeps the stucco terrace a storey off (Ionic Villa on the Outer Circle, `osm-259749418`, Chester Terrace's block on Chester Gate, Chester Place and the Gloucester Gate villa had become brick coach houses; York Terrace East, `osm-684185105`, OSM's `building=terrace`, stays stucco); the mansion to the hotel before the palazzo, which is Clubland's character, not Park Lane's or Piccadilly's (Avenfield House on Park Lane, `osm-617936394`, 13 North Row, the Thistle on Bryanston Street, `osm-31142588` on Whitehall and Northumberland Avenue's blocks were palazzi; now the hotel). Clubland keeps its palazzi and arcades but takes the hotel where none fits and the hotel is nearer (a nine-level Pall Mall block, `osm-415467426`, 28.8 m). Over the network area's fitted walls outside the hero landmarks (1,708 walls), the bays stretched past 1.33 fell from 358 to 141 and those squashed below 0.55 from 134 to 65; what is left is sourced one by one (Carlton Gardens and Carlton House Terrace's named mansion fronts, kept), post-war glass over 34 m (no glass family is taller), the low Nash villa and terraces kept from the mews (16 bays at 0.45-0.54: Ionic Villa, Chester Gate, Chester Place), the Sainsbury Wing's 9.6 m Nash front (13 bays) and a few blocks between families. The Cumberland now wears the hotel on all 14 walls, 1.14 times its parapet elevation, so the 1.0 backlog's own elevation is down to its giant-order entrance.
- `Fits` measures every elevation a wall may draw (its roofline's pair, a backdrop's first, else all four) and pins the wall to the first that fits where only some do (the grocer's 15.3 m and 19.2 m mansards); a Portland-stone building tries the stone family of its use first, so 20 walls of 10 Portland-stone buildings that a house or shop rule gave a brick family wear stone (9 keep brick where no stone family comes near their height).
- Signs. A shop unit (three bays of a department store, retail block or glass front, else one bay) reads its name once, over its middle bay; its other bays carry a plain fascia in its paint. 499 fascias had repeated the name beside them. A building's walls that meet carry one run of names on along the street and round its corners, so no seam between two of its walls repeats a name (nine had, among them a Pall Mall front's "HOUNDSTOOTH" twice running).
- Pubs. A mapped pub fronts 30 m of its building a mapped unit (a corner pub's two shopfronts on each street), the widest street wall first, on the units that can show a pub front, a unit joining while it overshoots what is left by less than a bay (the Globe on Marylebone Road, 30.02 m, is all pub); the block's other units are untraded. A pub in one unit of a large block had made every unit of its roofline a tavern. A pub is one house with one name: all its fronts read it, once over each run of its units on a wall (a corner pub names itself on each street), the rest a plain fascia; the Globe had read five pub names. A pub whose roofline has no pub front (Paxton's Head, Knightsbridge: the terracotta block on a parapet) keeps its elevation on its 30 m and reads its name there, as in 0.17.
- Clubland's palazzi are each one club's front: Nash's pavilions (`CarltonPavilion`, his end and centre blocks of Carlton House Terrace) stand only off Pall Mall.
- StoneArch's arched and Venetian fronts (`marylebone-venetian`, `baker-arch`) read the fashion block of the sign atlas, not the pub block (sign base 32, no change on screen: neither has a lettered fascia today).
- Glass faces the street. Every pane, display and interior plane is a lone plane (`Bay.front`), and the normal recalculation had turned about a third of them to the wall on the pre-M12 elevations, where the game culls their back faces: fanlights, arch heads and sashes showed the wall or the room behind. `finish_object` now turns each one to the street, as it did the fascia lettering, and `test_frontages.py` checks every glazing triangle of the 89 elevations.
- Department-store windows. The fashion windows (`orchard-stone`, `oxford-brick`, `oxford-glass`, `oxford-arcade`, `oxford-smoked-glass` and Selfridges' `oxford-ionic-store`) held the same three boards, stretched to each window, in every bay. Each window now stages a few life-size props in three slots: a figure (1.74 m, whatever the window) or a plinth with a bag or gift box on the left; a figure on a low plinth or a tall plinth with a bag in the middle; a figure or two discs hung on a line from the window head on the right, any slot also empty. The game rolls one of three states a slot for each bay (`frontages.gdshader`, from the building's seed and the bay's display byte, folding the other props away as it does the wound-in awnings), so neighbouring windows seldom dress alike, with no new draw or mesh. Selfridges' list entry ([1357436](https://historicengland.org.uk/listing/the-list/list-entry/1357436)) gives its podium of plate-glass display windows between piers. Their scale and make-up (a few figures and props on a stage, things hung from above, the floor raised behind the glass) come from look-only photographs on Wikimedia Commons, never traced, sampled or used as texture: [Selfridges windows](https://commons.wikimedia.org/wiki/File:Selfridges_windows.jpg) (Andrew Meredith, CC BY-SA 3.0), [Selfridges shop window](https://commons.wikimedia.org/wiki/File:Selfridges_shop_window_-_geograph.org.uk_-_4269133.jpg) (Oast House Archive, Geograph, CC BY-SA 2.0), [Shopwindow at Selfridge's](https://commons.wikimedia.org/wiki/File:Shopwindow_at_Selfridge%27s_-_geograph.org.uk_-_8313966.jpg) (Anthony O'Neil, Geograph, CC BY-SA 2.0) and [Window display at Selfridges Oxford Street 2024-11-22](https://commons.wikimedia.org/wiki/File:Window_display_at_Selfridges_Oxford_Street_2024-11-22.jpg) (Matt Brown, CC BY 2.0). The displays they show are designed works and none is copied: the props are plain blocks and turned shapes in the kit's tones.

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
follows the concept image "Buckingham Palace.png" (a tall faceted column, twin bracketed lanterns) and, since wave G (0.18), the real
standards' base and stem, as the listing and the photographs below show them. Look-only
reference: Historic England list entry 1239084 (44 lamp standards lining the road and circus in front of the Palace, 1911, Sir Aston
Webb: twin bracketed lamps, fluted stem, "a nef over a cypher"; read through the British Listed Buildings mirror), which also gives
the count behind their 55 m pitch along the whole of The Mall, both sides, the Palace's stretch included; four more stand on the
Palace forecourt, where palace.py's older lamps stood.

Since M12 (2026-12-07) the lamp carries the real finial in place of the concept's cup and gilded crown, by the owner's call: a
round medallion between the lanterns' tops, a knop and a small black-painted carrack (the nef), with fore and stern castles, a
mainmast with a fighting top and spire, bellied square courses on the fore and main, a lateen mizzen, a bowsprit and a stern
lantern, 0.55 m long and 0.63 m from keel to spire, 7.10 m to the top. As on the real standards, the bracket arm runs along the
kerb, with the medallion and the nef's broadside to the carriageway (the north-side photograph 01 below, taken from the road, shows
the lanterns side by side and the nef broadside; Geograph 2823544 shows the keel in the arm's plane), so a rider riding along The
Mall sees the head edge-on and the ship bow-on. Until 0.17 the model turned the whole head 90 degrees across the kerb, as the
concept draws it; wave G (0.18) turned it back by realism. Wave G also gave it the real standards' base and stem (south-side
photograph 01 below; the listing's "fluted stems" and dolphins): a square cast pedestal with hollowed corners on a plinth block and
flaring to its foot, a cornice, a bulb of four dolphins at the corners, their heads nosing down at the corners' feet, a broad dish,
and a fluted stem (eight flutes, so it reads at riding distance), in place of the concept's octagonal pedestal and plain column.
The standards are cast bronze, painted black (Historic England 1239084). Its form and size
come from photographs viewed look-only, never traced, sampled or used as texture: No Swan So Fine, *Lamp post on south side of The Mall,
June 2023* [01](https://commons.wikimedia.org/wiki/File:Lamp_post_on_south_side_of_The_Mall,_June_2023_01.jpg),
[02](https://commons.wikimedia.org/wiki/File:Lamp_post_on_south_side_of_The_Mall,_June_2023_02.jpg) and
[03](https://commons.wikimedia.org/wiki/File:Lamp_post_on_south_side_of_The_Mall,_June_2023_03.jpg) and *Lamp post on north side
of The Mall, June 2023* [01](https://commons.wikimedia.org/wiki/File:Lamp_post_on_north_side_of_The_Mall,_June_2023_01.jpg) and
[02](https://commons.wikimedia.org/wiki/File:Lamp_post_on_north_side_of_The_Mall,_June_2023_02.jpg), CC BY-SA 4.0; and
[*Lamps near Admiralty Arch, London SW1*](https://commons.wikimedia.org/wiki/File:Lamps_near_Admiralty_Arch,_London_SW1_-_geograph.org.uk_-_2823544.jpg)
(Geograph 2823544), CC BY-SA 2.0. Design calls, by realism: the ship is black like the standard (the photographs show no gilt), so
the crown's gilt surface went and the lamp draws two materials, not three; the medallion is left blank (no royal cypher, the
project's marks rule); the asset keeps its id `mall-crown-lamp`. 2,316 triangles (LOD0) and 670 (LOD1); qa_check passed with no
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
416/120, basket pair 396/100, hut 324/72, drinking fountain 256/76, planter 124/44, pay-and-display 116/36; qa_check passed with no
errors on all 22.

The hanging baskets were redrawn in M12 (2026-12-07), a design call made by realism: London's council summer baskets are mounds of
trailing petunias with white bacopa, hanging below the bowl and hiding it. Each mound is lumped by a hashed radius per facet corner
and flowers in hashed clusters of one to four facets in petunia pink and purple, with bacopa white as single facets (one flower in
seven: in clusters it read as grey blocks); both LODs. 0.16 hung a skirt of eight long pointed stems below each bowl, which read as
tentacles from the saddle; since the fix round its underside is instead draped in lobes of trailing growth, the mound's round bottom
hanging 0.12 m below the bowl, leafy: flowers are seeded only above the drape (its stretched facets read as flat flower panels from
below), so the two LODs match. The asset's base is that lowest point, so `HangingBaskets.MountM` is 2.63 m: the bowls hang at 2.75 m,
where they always did, and the planting's lowest point 0.33 m above the lane corridor's 2.3 m. One material, as before.
Wave G (0.18) answered the 0.17 review's "dark faceted planter balls" at Trafalgar Square (C-trafalgar-eye), again by realism and
the concept "Trafalgar Square.png" (a fresh green mound dotted with many small pink blooms): a petunia is far smaller than one of
the mound's facets, so whole flowering facets read as painted panels on a ball. The near basket's flowers are now 17 small closed
tufts each (four triangles, 0.055-0.08 m in radius, set in the leaf at hashed corners on the mound's lumps above the drape, the tip
standing 0.03 m out), pink, purple and bacopa white in turn, and its leaf is all green; LOD1 keeps its flowering facets, in clusters
of one to three (were four). The leaf is a fresher green (#4f8030, under #2f4f1a, were #466f24 and #263f12) and each mound lumpier
(its corners' radii hashed over 26 %, were 16 %). 396 / 100 triangles (were 260 / 100), within the small-kit budget of 400 / 150.

## Levels kit (W4, raised walkways, stairs and sunken squares)

`parapet-glass`, `parapet-steel`, `balustrade-stone`, `wall-coping`, `deck-pier` and `stair-flight` (each with its `-lod1`) are
original OpenBike geometry from `tools/assets/levels_kit.py` (no source file; run `python tools/assets/build_assets.py levels_kit`).
They are generic forms: a steel-framed glass parapet with a stainless handrail, a painted steel bar parapet, Portland stone vase
balusters on a plinth, a saddleback granite coping, a round painted steel pier under a bearing plate, and a York stone stair flight
with dark contrasting nosings on a sloping waist between concrete strings (no handrails: the game scales a unit's height). No photograph, drawing or third-party model was
used, and Google was not consulted. Each is a 1 m unit that the game tiles along the decks, stairs and sunken-square rims of
`levels.json` (OpenStreetMap, ODbL; Environment Agency LiDAR, OGL v3); the frame each part uses is in the script's docstring and
`game/assets/manifest/levels-kit.json`. Triangles (LOD0/LOD1): balustrade 400/136, steel parapet 124/60 (four bars a metre, two at LOD1; were 172/84 with eight and four), stair flight 96/40, pier
116/44, glass parapet 76/36, coping 44/20; qa_check passed with no errors on all 12.

The audit sweep (W4 Task 9) placed no new model. Every raised or sunken finding the route audit rates 2 or 3 is drawn by
`levels.json`, or is listed with its reason in `tools/worldbuild/audit_accepted.json`. Each reason rests on OSM tags (ODbL)
and EA LiDAR DSM/DTM heights (OGL v3) alone. Google was not consulted; the owner's final test makes that look-only comparison.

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

## Ealing Broadway to Trafalgar Square, 12 December 2026

- Road centrelines, cycle access, building footprints, shop tags, trees and street furniture © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL). The western road query used Overpass, with scenery and overview from the [Geofabrik Greater London extract](https://download.geofabrik.de/europe/united-kingdom/england/greater-london.html). The central section reuses the existing London data.
- Terrain, canopy and building heights use the Environment Agency 1 m DTM and first-return DSM cited in the [worldbuild inputs](../../tools/worldbuild/README.md). Contains Environment Agency information © Environment Agency and database right, licensed under the Open Government Licence v3.0.
- The owner’s Acton High Street and Notting Hill Gate concept images guided the mix of warm brick bays, stucco terraces, glazed shops and canopies where building tags are silent. The game fits the existing original modular kit to mapped footprints. The mix is an artistic choice.
- With the owner’s permission for this extension, Google Street View was consulted for visual comparison only. No images, map geometry, textures or 3D models from that service are part of the game.
- The 42 sites listed in [WestLondon.cs](../../src/OpenBike.Core/World/WestLondon.cs) use OSM building identifiers and wall positions. They include Ealing Broadway Centre (1322140), Ealing Common station (686691593), Acton Morrisons (26295319), Acton Town Hall (502767565), Shepherd’s Bush Market station (932670052), United House (112660656) and the Coronet (268111722). The market railway bridge follows OSM rail ways 159826227 and 687116930 with the deck approximately 6 m above the street in the EA surface model.
- The roof runs in [west_london.py](../../tools/worldbuild/worldbuild/west_london.py) are estimates from the EA surface and terrain models. Rows may contain several homes. Bay spacing, garden walls, shop displays, pub signs and the placement of entrances are artistic interpretations. The original Blender kit uses paired gables around Ealing and Acton, taller stock brick bays further east, pale stucco around Holland Park and compact shops under varied awnings.

## Trafalgar Square & Three Parks, 12 December 2026

- Same OpenStreetMap and Environment Agency sources as the western extension. The owner supplied the route stops. The centreline follows OSM ways, with an additional return from Cumberland Gate to Trafalgar Square via the existing network.
- The original Blender models in [three-parks.blend](three-parks.blend) represent All Souls Church (OSM 27922125) and the Shaftesbury Memorial Fountain (583928480). [three_parks.py](../../tools/assets/three_parks.py) constructs the colonnades, spire, fountain and simplified figure. Proportions and ornament are approximate.
- The Piccadilly Circus display (153661809), Hamleys (272198123), The Langham (9261429) and Broadcasting House (10811256) use original geometry fitted to mapped walls. The graphic panels are fictional. Street-level views of Piccadilly Circus and Langham Place informed the visual comparison described above.

## The nine London routes, 12 December 2026

- Road centrelines, cycle access (`oneway`, `oneway:bicycle`, contraflow lanes, `access`, `bicycle`), bridges, building footprints, heights and levels, shop tags, trees and street furniture © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL), read from the [Geofabrik Greater London extract](https://download.geofabrik.de/europe/united-kingdom/england/greater-london.html) of 11 December 2026 with pyosmium (BSD-2-Clause). The owner supplied the route stops.
- Terrain and building heights use the Environment Agency 1 m DTM and first-return DSM cited in the [worldbuild inputs](../../tools/worldbuild/README.md). Contains Environment Agency information © Environment Agency and database right, licensed under the Open Government Licence v3.0.
- The district and street masonry mixes in [LondonArchitecture.cs](../../src/OpenBike.Core/World/LondonArchitecture.cs) and [LondonFacades.cs](../../src/OpenBike.Core/World/LondonFacades.cs) (Portland stone in the City, stock-brick warehouses in Southwark, glass at Canary Wharf, red-brick mansion blocks in Kensington, Georgian brick in Richmond, Victorian parades in Chiswick, Hammersmith and Putney) are an artistic choice made from general knowledge of those districts; OSM's own `building:material` and `building:colour` win where mapped. No photograph or other map was used, and no new asset was added: the existing original kit is fitted to the mapped footprints. The landmarks on these routes are left to their own models.

The nine-route additions to `LondonFacades.cs` use the same OSM street names and existing frontage library. The street palette and shop groupings are art direction. For the dedicated entrances along Bank Street, the Colonnades and Canada Square see [the Docklands models](../landmarks/SOURCES.md#western-rides-and-docklands-december-2026).

## District parades and the riding map

The additional named parades in [WestLondon.cs](../../src/OpenBike.Core/World/WestLondon.cs) use the same Greater London OSM extract and retain the source way number and wall midpoint. Signs use the mapped business or venue name, sometimes shortened for legibility. Flower boxes, projecting signs, merchandise, canvas stripes and facade colours are original designs. Street profiles in [LondonFacades.cs](../../src/OpenBike.Core/World/LondonFacades.cs) guide the remaining buildings where the mapped material or use is absent.

The riding map uses the route picker's OSM-derived overview, main road classes, park and water polygons, labels and the ride graph. Additional district labels use rounded centres in British National Grid coordinates. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.

## Street elevations

[DistrictElevation.cs](../../src/OpenBike.Core/World/DistrictElevation.cs) fits original geometry to OSM building edges and facing street names from the London extract cited above. Where available, mapped use and material guide the selection of a shop, home, warehouse or office. The bay spacing, stock brick, stucco and stone palettes, projecting shop signs, striped awnings, ironwork, glazing and window displays are artistic interpretations. The model uses no photographs as textures.

## Richmond and Kew streets (W5), December 2026

The frontage families RichmondParade, RichmondGeorgian and KewRoadVilla ([`_frontages_richmond.py`](../../tools/assets/_frontages_richmond.py)) are original geometry. [Richmond.cs](../../src/OpenBike.Core/World/Richmond.cs) and the `richmond` and `kew` boxes in [LocalDistricts.cs](../../src/OpenBike.Core/World/LocalDistricts.cs) choose them from the mapped building footprints, street names and `facades.json` tags, all © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Heights use the Environment Agency 1 m DTM and DSM cited above (Open Government Licence v3.0).

The builder compared the review sheets with look-only Geograph photographs (CC BY-SA 2.0) of George Street, Richmond Hill and Kew Road, such as [Fine houses on Richmond Hill](https://www.geograph.org.uk/photo/2411949), [Houses on Kew Road](https://www.geograph.org.uk/photo/5617642) and [George Street](https://www.geograph.org.uk/photo/2518769). Nothing was traced or textured from them. Bay spacing, stucco, brick, slate and ornament are artistic interpretations. Google imagery was not used for these frontages.

## Barnes local frontages (W5)

Three local families of four elevations, composed in `tools/assets/_frontages_barnes.py` from the kit's own builders, for the districts `LocalDistricts` boxes around the barnes route (`Barnes.Style` pins each wall's elevation by street, use and height): `CastelnauVilla` (Castelnau's paired villas of the 1840s in stock brick or white stucco, 6.6 m to a low hipped roof to fit OSM's two-storey houses, the stock pair mirrored about its party wall, and a three-storey house with a canted bay; also the village's Victorian houses), `BarnesVillage` (the two- and three-storey shops of Church Road and Barnes High Street, and the parade at Castelnau's bridge end) and `BushTerrace` (Shepherds Bush Road's shop terraces and its houses over a semi-basement, many now hotels). They keep their own roofs (no roofline split), pass the QA gate with no errors and no allowlist entry and keep to the 4,500-triangle budget (1,398-2,584). The fascias read the kit's invented names only. Look-only photographs, never traced, sampled or used as texture, all Geograph on Wikimedia Commons, CC BY-SA 2.0: [No.113 and No.115, Castelnau](https://www.geograph.org.uk/photo/3417208) (David Anstiss), [Church Road](https://commons.wikimedia.org/wiki/File:Church_Road_-_geograph.org.uk_-_4837228.jpg) (Martin Addison), [Church Road in Barnes](https://commons.wikimedia.org/wiki/File:Church_Road_in_Barnes_-_geograph.org.uk_-_2336468.jpg) (Steve Daniels) and, for Shepherds Bush Road's terraces, [Houses on Shepherd's Bush Road, Hammersmith](https://commons.wikimedia.org/wiki/File:Houses_on_Shepherd%27s_Bush_Road,_Hammersmith_-_geograph.org.uk_-_5115013.jpg) (David Howard; stock-brick houses over a semi-basement, two-storey cream canted bays, porches up their steps) and [Shepherd's Bush Road, W6](https://commons.wikimedia.org/wiki/File:Shepherd%27s_Bush_Road,_W6_-_geograph.org.uk_-_861728.jpg) (Philip Perry; three-storey terraces with shops on the ground floor). Street View and 3D Tiles were consulted along the route for comparison only; nothing from them is saved or used.

## Albert Bridge local frontages, 14 December 2026

The frontage families PutneyParade, RiversideBlock and RedMansion ([`_frontages_albert_bridge.py`](../../tools/assets/_frontages_albert_bridge.py)) are original geometry with original palettes. [AlbertBridgeLocal.cs](../../src/OpenBike.Core/World/AlbertBridgeLocal.cs) and the `putney`, `wandsworth-riverside` and `knightsbridge` boxes in [LocalDistricts.cs](../../src/OpenBike.Core/World/LocalDistricts.cs) choose them from the mapped building edges, street names and `facades.json` tags, all © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Heights use the Environment Agency 1 m DTM and DSM cited above (Open Government Licence v3.0).

The builder compared the review sheets with look-only Geograph photographs (CC BY-SA 2.0) of the three districts, such as [Businesses on Lower Richmond Road](https://www.geograph.org.uk/photo/7299840), [New flats on York Road, Battersea](https://www.geograph.org.uk/photo/5981171) and [63 Putney High Street](https://www.geograph.org.uk/photo/3647708). Nothing was traced or textured from them, and no photograph is used as a texture. The fascias read generic trade words, not shop or brand names. Bay spacing, brick, render, terracotta, glazing and balconies are artistic interpretations. Live Street View was consulted for comparison only, during the route walk. The game contains no imagery from it.

## Generic trade lettering, 14 December 2026

Owner direction: no real shop, pub, hotel, chain or operator name, logo, roundel or trade dress is lettered on a fascia. The surveyed fronts in [WestLondon.cs](../../src/OpenBike.Core/World/WestLondon.cs) now read a generic trade word: every pub PUB and the one inn INN; the shops BOOKS, BOOKSHOP, LAW BOOKS, STATIONERS, COFFEE, CAFE, BAKERY, BUTCHER, GALLERY, GIFTS, SOUVENIRS, FASHION and DEPARTMENT STORE; the four hotels HOTEL (among them the Langham, 9261429, and the hotel on Notting Hill Gate, 112660662); the Regent Street toy shop (272198123) TOYS; and Broadcasting House (10811256) BROADCASTING. The pub fronts take their paint from their position, no longer from their name. The station fronts lose the operator's roundel and its UNDERGROUND bar; their canopies read the place name only. The Kensington High Street store's canopy (`barkers` in `tools/assets/district_landmarks.py`) reads DEPARTMENT STORE. Names that stay are single-site building, theatre, hall and place names, not trading names: the Orange Tree, Bush, Trafalgar and Adelphi theatres, the Vaudeville, the Coronet, Bush Hall, the Marianne North Gallery, United House, Acton Town Hall, Acton Centre, Kensington Arcade, The Oaks, the station and market names, and the district theatres' canopies (Empire, Richmond, Victoria Palace, Coronet, Olympic, Apollo). Historic carved inscriptions and a plain POLICE stay as cited in [the landmark sources](../landmarks/SOURCES.md).

## Albert Hall local frontages (W5), December 2026

The frontage families ChiswickParade and KensingtonTerrace ([`_frontages_albert_hall.py`](../../tools/assets/_frontages_albert_hall.py)) are original geometry with original palettes. ChiswickParade has four elevations for Chiswick High Road and King Street (a two-storey shop cottage, a red-brick and a stock-brick three-storey parade, and a four-storey parade with a canted oriel under a Dutch gable). KensingtonTerrace has four stock-brick terraces for Hammersmith Road and Kensington High Street (shops, a stucco-based house and two mansard variants). The kensington district also reuses RedMansion from [`_frontages_albert_bridge.py`](../../tools/assets/_frontages_albert_bridge.py) for the red mansion blocks of Hammersmith Road and the late-Victorian red run near the Town Hall end of Kensington High Street. [AlbertHallLocal.cs](../../src/OpenBike.Core/World/AlbertHallLocal.cs) and the `chiswick-king-street` and `kensington` boxes in [LocalDistricts.cs](../../src/OpenBike.Core/World/LocalDistricts.cs) choose them from the mapped building edges, street names and `facades.json` tags, all © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Heights use the Environment Agency 1 m DTM and DSM cited above (Open Government Licence v3.0).

The builder compared the review sheets with look-only photographs on Wikimedia Commons, used for proportions, materials and window rhythm only. Nothing was traced, sampled or textured from them, and none is in the repo. All are Geograph photographs under CC BY-SA 2.0 unless noted:

- Chiswick High Road: [Geograph 5954539](https://commons.wikimedia.org/wiki/File:Shops_on_Chiswick_High_Road_-_geograph.org.uk_-_5954539.jpg), [5863341](https://commons.wikimedia.org/wiki/File:Shops_on_Chiswick_High_Road_-_geograph.org.uk_-_5863341.jpg), [4531899](https://commons.wikimedia.org/wiki/File:Shops_on_Chiswick_High_Road_-_geograph.org.uk_-_4531899.jpg) and [6511462](https://commons.wikimedia.org/wiki/File:Shops_on_Chiswick_High_Road_-_geograph.org.uk_-_6511462.jpg) (David Howard), [5153354](https://commons.wikimedia.org/wiki/File:Shops_on_the_Chiswick_High_Road_-_geograph.org.uk_-_5153354.jpg) and [5255035](https://commons.wikimedia.org/wiki/File:Chiswick_High_Road_-_geograph.org.uk_-_5255035.jpg) (Nigel Mykura), [8020339](https://commons.wikimedia.org/wiki/File:Shops_and_restaurants_on_Chiswick_High_Road_-_geograph.org.uk_-_8020339.jpg) (Philip Jeffrey) and [7278363](https://commons.wikimedia.org/wiki/File:Businesses_on_Chiswick_High_Road,_London_-_geograph.org.uk_-_7278363.jpg) (JThomas).
- King Street, Hammersmith: [Geograph 7981054](https://commons.wikimedia.org/wiki/File:Shops_in_King_Street,_Hammersmith_-_geograph.org.uk_-_7981054.jpg) (Alan Hughes), [3381699](https://commons.wikimedia.org/wiki/File:King_Street,_Hammersmith_-_geograph.org.uk_-_3381699.jpg) (Derek Harper), [849103](https://commons.wikimedia.org/wiki/File:Shops_on_King_Street,_W6_(1)_-_geograph.org.uk_-_849103.jpg) and [849104](https://commons.wikimedia.org/wiki/File:Shops_on_King_Street,_W6_(2)_-_geograph.org.uk_-_849104.jpg) (Danny Robinson) and [7278354](https://commons.wikimedia.org/wiki/File:Businesses_on_King_Street,_London_-_geograph.org.uk_-_7278354.jpg) (JThomas).
- Kensington High Street and Hammersmith Road: [Geograph 3164549](https://commons.wikimedia.org/wiki/File:Kensington,_High_Street_looking_west_-_geograph.org.uk_-_3164549.jpg) (Dr Neil Clifton), [1326006](https://commons.wikimedia.org/wiki/File:Kensington_High_Street_-_View_West_-_geograph.org.uk_-_1326006.jpg) (Whatlep), [1739925](https://commons.wikimedia.org/wiki/File:London_,_Kensington_-_Kensington_High_Street_-_geograph.org.uk_-_1739925.jpg) (Lewis Clarke), [1998790](https://commons.wikimedia.org/wiki/File:High_Street_Kensington_W14_-_geograph.org.uk_-_1998790.jpg) (Robin Sones), [3199358](https://commons.wikimedia.org/wiki/File:Shops_on_High_Street_Kensington_-_geograph.org.uk_-_3199358.jpg) (David Howard), [2066849](https://commons.wikimedia.org/wiki/File:Interesting_minaret_on_the_parade_of_shops_on_Kensington_High_Street_-_geograph.org.uk_-_2066849.jpg) (Robert Lamb), [1540751](https://commons.wikimedia.org/wiki/File:Kensington_High_Street_-_geograph.org.uk_-_1540751.jpg) (Sebastian Ballard), [2059057](https://commons.wikimedia.org/wiki/File:Kensington_High_St_-_geograph.org.uk_-_2059057.jpg) (John Lord), [809120](https://commons.wikimedia.org/wiki/File:Outdoor_equipment_shops_in_Kensington_High_Street_-_geograph.org.uk_-_809120.jpg) (David Hawgood) and, for Palace Mansions on Hammersmith Road, [Spudgun67's photograph](https://commons.wikimedia.org/wiki/File:Sir_Joseph_Lyons_-_11a_Palace_Mansions_Hammersmith_Road_West_Kensington_London_W14_8QN_(2).jpg) (CC BY-SA 4.0).

The fascias carry sign blocks only, with no shop, brand or operator names. Bay spacing, brick, stucco, slate, mansards and ornament are artistic interpretations. Live Street View was consulted for comparison only, during the route walk. The game contains no imagery from it.

## Chelsea Bridge to the Palace local frontages (W5), 14 December 2026

The frontage families PimlicoParade and GrosvenorGardens ([`_frontages_chelsea_bridge_palace.py`](../../tools/assets/_frontages_chelsea_bridge_palace.py)) are original geometry with original palettes. PimlicoParade has four elevations: the red-brick parade, the one with a canted bay under a Dutch gable, the stucco Georgian shop house and the taller stock-brick block under a mansard. GrosvenorGardens has four: the Regency stucco house of Victoria Square, the same over a shopfront, the Second Empire block under its mansard and the taller block under a pavilion roof. [ChelseaBridgePalaceLocal.cs](../../src/OpenBike.Core/World/ChelseaBridgePalaceLocal.cs) and the `chelsea-embankment`, `pimlico-road` and `victoria-grosvenor` boxes in [LocalDistricts.cs](../../src/OpenBike.Core/World/LocalDistricts.cs) choose them from the mapped building footprints, street names and `facades.json` tags, all © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Heights use the Environment Agency 1 m DTM and DSM cited above (Open Government Licence v3.0).

Chelsea's red-brick mansions and Georgian houses reuse RedMansion (from the Albert Bridge set) and RichmondGeorgian (from the Richmond set), with no new elevations. RedMansion also serves the red-brick streets by the Palace. The canted bay and Dutch gable are the Richmond builders. The landmarks and Buckingham Palace keep their own models.

The look comes from Street View consulted for comparison only along Pimlico Road, Grosvenor Gardens, Victoria Square, Buckingham Palace Road, Chelsea Embankment, Cheyne Court and Royal Hospital Road. Nothing was saved, traced, measured or textured, and the game contains no imagery from it. The docstring cites no photographs. The fascias read generic trade words, not shop, brand or operator names.

## Cable Street and Stepney local frontages (W5), 14 December 2026

The frontage families CableTerrace, StepneyWalkup and StepneyDeck ([`_frontages_palace_limehouse.py`](../../tools/assets/_frontages_palace_limehouse.py)) are original geometry with original palettes. [CableStreet.cs](../../src/OpenBike.Core/World/CableStreet.cs) and the `cable-street` box in [LocalDistricts.cs](../../src/OpenBike.Core/World/LocalDistricts.cs) choose them from the mapped building footprints, street names and `facades.json` tags, all © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Heights use the Environment Agency 1 m DTM and DSM cited above (Open Government Licence v3.0).

The builder compared the review sheets with six look-only photographs from Wikimedia Commons and Geograph of 230 Cable Street, Richard Neale House, Gosling House, a Cable Street view in Shadwell, the former pub on Cable Street at St Mary's, and Cable Street at Shadwell. Their links were not recorded. Nothing was traced or textured from them, and no photograph is used as a texture. Bay spacing, brick, render, tile and galleries are artistic interpretations. The fascias carry no lettering. Live Street View was consulted for comparison only, to identify the building types along Cable Street. The game contains no imagery from it.

## Palace to Tottenham Court Road local frontages (W5), 14 December 2026

The frontage families CharingCrossRoad and CoventGardenShop ([`_frontages_palace_tottenham_court_road.py`](../../tools/assets/_frontages_palace_tottenham_court_road.py)) are original geometry with original palettes. [PalaceTottenhamCourtRoadLocal.cs](../../src/OpenBike.Core/World/PalaceTottenhamCourtRoadLocal.cs) and the `charing-cross-road` and `covent-garden` boxes in [LocalDistricts.cs](../../src/OpenBike.Core/World/LocalDistricts.cs) choose them from the mapped building footprints, street names and `facades.json` tags, all © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Heights use the Environment Agency 1 m DTM and DSM cited above (Open Government Licence v3.0).

CharingCrossRoad (Charing Cross Road red brick and terracotta, with Denmark Street's stock brick) has four elevations: `ccr-red-arched`, `ccr-red-gable`, `ccr-red-mansard` and `ccr-stock-mansard`. CoventGardenShop (Bedford, Garrick and Cranbourn Streets stock brick and stucco, with the neighbouring Covent Garden lanes) has four: `covent-red-mansard`, `covent-stock-georgian`, `covent-stock-mansard` and `covent-stucco-italianate`. Bedford Street, Garrick Street and Cranbourn Street each gained a street profile in `LondonFacades.Streets` so that the walls facing them take these families.

The builder compared the review sheets with look-only Commons photographs of the streets, downloaded to the scratch folder only: Charing Cross Road in Soho, Denmark Street from Charing Cross Road and Garrick Street, August 2023 01. The report names the titles but not the authors or licences, so they are listed as title only (look-only reference); each file page carries its own. Nothing was traced, sampled or used as texture. No shop names, brands or trade dress appear, because the fascias read the invented sign atlas. Bay spacing, brick, stucco, terracotta, mansards and balconettes are artistic interpretations. Street View and 3D Tiles consulted for comparison only. The game contains no imagery from them.

## Flyovers and surface car parks (1.4), 14 December 2026

No new asset or model was added: the flyovers are drawn in code from `levels.json` (worldbuild `levels.py`, the road decks) and the car
parks from `car_parks.json` (worldbuild `car_parks.py`), reusing the existing street lamp, tree species and kit cars.
- Flyover plans: OpenStreetMap (ODbL) motorway, trunk, primary and secondary ways tagged `bridge` (for example the M4 and A4 Great West
  Road over Chiswick Roundabout, ways 165355922, 5061637 and 5061638; the A4 Hammersmith Flyover, ways 2970100 and 23556392), their
  `lanes` and `width` tags; over water they are left out. Deck heights: the Environment Agency LiDAR 1 m DSM/DTM composites (Open
  Government Licence v3). Piers, parapets, lane lines and lighting columns are generic, from the deck's width and lanes, not measured.
- Car parks: OpenStreetMap `amenity=parking` areas (surface or untagged `parking`), `service=parking_aisle` ways and the building
  footprints they are cut round; bay size (2.5 x 4.8 m), aisle (6 m) and island spacing are generic UK car park dimensions. No brand
  names or signs are drawn.
- The owner's two aerial screenshots (Chiswick Roundabout, Acton High Street) were used look-only, to confirm that the flyover and the
  car parks are there and what they look like. Nothing was traced, measured, cached or committed from them.

## Open fallback footprints and street trees, 14 December 2026

OpenStreetMap maps few of the buildings on Chiswick High Road (about 10 % building cover from Acton Lane to King Street in the
2026-12-11 Geofabrik extract), Gunnersbury Avenue (5 %) or King Street (49 %), so those streets stood open where they are lined with
shops, houses and trees. Where OSM maps no building, the world build now takes one from a second open source:

- Building outlines: [OS OpenMap Local](https://www.ordnancesurvey.co.uk/products/os-open-map-local), release 2026-10, area TQ,
  from the OS Data Hub's OpenData downloads. Contains OS data © Crown copyright and database right 2026. Licensed under the
  [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). OSM wins: an OS
  outline is used only where OSM's buildings cover under 20 % of it, trimmed clear of OSM's walls, off the roads, and only where
  the Environment Agency LiDAR above shows a structure of 3 m or more. Heights come from that LiDAR. A parade OS draws as one block
  is cut into plots of up to 24 m, so the local frontage families (ChiswickParade, the west London shop and house kits) take them.
- Street trees: the London Datastore's [Local Authority Maintained Trees](https://data.london.gov.uk/dataset/local-authority-maintained-trees)
  (Greater London Authority, from the London boroughs and Transport for London), November 2025 list, licensed under the Open
  Government Licence v3.0. Highway trees within 60 m of the network and 4 m or more from every OSM tree, with their genus.

Google Street View was consulted for comparison only on Chiswick High Road, Turnham Green, King Street, Hammersmith Broadway and
Gunnersbury Avenue: nothing was saved, traced, measured or fed to any tool. Shopfront signs read generic trade words only.

## Trees, woods and heaths, 14 December 2026

On the aerials trees line most of the routes, and the 1.4 world stood bare beside them. The world build now plants, from open data
only (the owner's aerial screenshots were a look-only reference: nothing in them was traced, measured or stored):

- Tree rows: OpenStreetMap `natural=tree_row` lines (ODbL), a tree every 8 m, 4 m or more from every mapped tree.
- Woods, scrub, heaths, commons, gardens and parks: the polygons from OpenStreetMap (`natural=wood|scrub|heath|grassland`,
  `landuse=forest|meadow|village_green|grass`, `leisure=park|garden|common|nature_reserve|pitch`); the trees in them stand where
  the Environment Agency 1 m LiDAR (DSM minus DTM, Open Government Licence v3.0) sees a crown, at its measured height. Back-garden
  crowns 10 m or taller, which show over a terrace's roofs, are planted out to 200 m of the network; the borough street trees
  (London Datastore, above) reach 200 m too.
- The silver birch (`tools/assets/trees.py`) is an original model like the other seven species; the understorey uses the urban
  kit's own shrubs.

## Rich-materials textures, 14 December 2026 (network-wide on Ultra from 1.4)

The tiling set (`game/assets/textures/rich/`, two 6-layer 1024 px WebP strips, 3.3 MB since 1.4; `docs/art/rich-materials-pilot.md`) is
packed by `tools/assets/rich_textures.py` from six CC0 scans on Poly Haven (https://polyhaven.com/license: CC0, no attribution required;
credited here all the same). The script divides each colour map by its own mean, so the game's vertex colours stay the tint, and packs
the OpenGL normal, roughness and ambient occlusion into one RGBA layer. No Google imagery: Street View, 3D Tiles and Places are
look-only references and no texture comes from them.

| layer | Poly Haven asset | author | real width |
|---|---|---|---|
| brick (London stock) | [Yellow Brick](https://polyhaven.com/a/yellow_brick) | Rob Tuytel | 2.0 m |
| stone (Portland, Anston ashlar) | [Sandstone Blocks 08](https://polyhaven.com/a/sandstone_blocks_08) | Rob Tuytel | 3.0 m |
| slate (Welsh slate, iron roof tiles) | [Roof Slates 03](https://polyhaven.com/a/roof_slates_03) | Rob Tuytel | 3.0 m |
| metal (lead, copper) | [Metal Plate 02](https://polyhaven.com/a/metal_plate_02) | Rob Tuytel | 2.0 m |
| paving (York stone flags) | [Rectangular Paving](https://polyhaven.com/a/rectangular_paving) | Dimitrios Savva | 2.0 m |
| asphalt | [Asphalt 01](https://polyhaven.com/a/asphalt_01) | Dario Barresi, Charlotte Baglioni | 2.08 m |

## London forecourts and front gardens

The Chiswick trade store uses © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
(ODbL), building [1237806831](https://www.openstreetmap.org/way/1237806831),
shop [4547852748](https://www.openstreetmap.org/node/4547852748), parking
[193346814](https://www.openstreetmap.org/way/193346814) and access
[131959349](https://www.openstreetmap.org/way/131959349). Height checks use the
Environment Agency 1 m LiDAR Composite DSM and DTM (Open Government Licence v3.0).
The cladding, colours, plain text lettering, railings, garden walls and planting are
original interpretations. Other streets use mapped building uses, setbacks and
materials where available, with the surface scans credited above.

## Victoria and Chelsea Embankment river walls

The quay control lines in WestElevation.Quay.cs use © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
(ODbL) ways 159663101, 1453910407, 204032970, 1467972274 and 908301691, with
the Thames shoreline from the London water polygons between mapped wall sections.
Pier access follows Embankment, Temple and Crown pier locations. Pavement levels
use the Environment Agency 1 m LiDAR Composite DTM sampled inland of the drop
(Open Government Licence v3.0). Coping profiles, coursing and the spacing of the
existing dolphin standards are modelled approximations. The lifebuoy by OSM node
11222183486 is supplemented by illustrative rings on selected lamp bases.

## London road detail (1.7.5)

Carriageway geometry and road classifications come from the London extract © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The grade follows the existing Environment Agency LiDAR terrain. The game's Oxford Street and Leicester Square links include pedestrian areas. Circulation around the three islands, kerb and drain spacing, road wear, paint and suspension wires for the Oxford Street Union flags are gameplay and art decisions. The grates and flags reuse the existing OpenBike meshes.
