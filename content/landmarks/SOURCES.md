# Palace pilot sources

## Original authored models

`buckingham-palace.blend`, `game/assets/models/landmarks/buckingham-palace.glb`, `victoria-memorial.glb` and `palace-furniture.glb` are original OpenBike geometry, authored with `tools/assets/palace.py`, under the project's MIT licence. No third-party landmark model, photographic texture, scan or generated concept bitmap is embedded in these assets.

The saved Blender file uses metres and a local BNG anchor at E529076, N179683. Blender +Y is north; glTF export converts to Godot's north -Z. It contains separately named Palace, memorial and furniture collections, a review camera and a daylight rig. Source camera/lights are excluded from the three GLB exports. Use an isolated/background Blender process when rebuilding; the script resets that process's scene.

Rebuild from the repository root, with the existing London world data present:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 --python tools/assets/palace.py
```

The Victoria Memorial's pool floor is the lowest ground on its 25.8 m rim, which is where the terrain pipeline carves the pools. Three steps rise 1.04 m from the pool to the raised podium. The top step is at 7.62 m, matching the DTM platform, and the Victory's top is 30.21 m. Core's `PalaceSite.MemorialGround` draws the terrain no higher than the pool floor within 34 m, and the script's paving follows the same rule. A paved surround covers that step down to the floor between the pool and the plaza. `tools/assets/tests/test_memorial.py` checks that:
- nothing floats;
- the side figures are clear of the shaft;
- the lowered ground stays hidden;
- the other two exports change only where allowed.

The ring of water is continuous for now. OSM shows two pools with dry approaches between them, which waits for the Palace-group rebuild.

`tools/assets/qa_check.py` and `tools/assets/_bpyx.py` are the mesh QA check, vendored unchanged from blender-agent-skills (`blender-asset-qa` v1.2.0). SPDX-License-Identifier: MIT. Copyright (c) the blender-agent-skills authors. `tools/assets/README.md` shows how to run it on a GLB.

The generator asserts finite geometry, the Palace frame, road clearance for placed lamps/trees, output existence and triangle ceilings. `asset-stats.json` records the resulting source counts. Godot's import presets generate mesh LODs and shadow meshes. Repeated static ornament is merged per material; the exported entire site is below 100k source triangles. The GLBs contain no external texture dependencies.

## Site data and visual references

- Palace footprint `osm-5208404`, memorial `osm-374945234`, sculpture groups `osm-554703202` / `osm-554703205`, road placement and local tree/height context: the project's existing OpenStreetMap/Environment Agency world build. **© OpenStreetMap contributors**, ODbL; **Contains Environment Agency information © Environment Agency and database right**, Open Government Licence v3.0. These credits remain in the game's existing world-data attribution.
- Architectural interpretation: [Royal Household Palace report, architectural history on page 7](https://www.royal.uk/sites/default/files/media/buckingham_palace_reservicing_programme_summary_report.pdf#page=11).
- Monument interpretation and initial registration reference: [Historic England, Queen Victoria Memorial](https://historicengland.org.uk/listing/the-list/list-entry/1273864).
- Formal gardens and scarlet planting direction: [The Royal Parks, St James's Park monuments and Memorial Gardens](https://www.royalparks.org.uk/visit/parks/st-jamess-park/monuments).
- Gate, lantern and paving observations: historical Street View panoramas identified in the [approved design](../../docs/superpowers/specs/2026-12-05-buckingham-palace-design.md). Used for observation only; no imagery was traced, extracted or converted into meshes/textures.
- Timothy's supplied concepts and the generated design preview establish style. They are review documents only and are not shipped in the game.

Sculptures, coats of arms, roof details and rear elevations are deliberately simplified into readable low-poly shapes, rather than claimed as exact architectural/sculptural reproductions. The cycling graph and terrain measurements are retained.

## People and shaders

Gate visitors reuse the existing Kenney Animated Characters models/skins and idle animation, CC0, already documented in `game/assets/SOURCES.md`. Their visible count is reserved from the existing walker budget only near the Palace. Leaves reuse OpenBike's foliage sway shader; fountain water reuses its water shader. No new asset licence or runtime service is required.
## Nearby London landmarks

Apsley Gate and Marble Arch use original Blender meshes, with the supplied concepts and photos for visual reference and cached OpenStreetMap and Environment Agency data for fitting. The [London design](../../docs/superpowers/specs/2026-12-05-london-nearby-design.md) records the Historic England and Royal Parks references. Gate lettering and relief are simplified. The Marble Arch southeast return tapers to fit the mapped cycle ribbon.

Admiralty Arch was rebuilt in M10 (`tools/assets/admiralty.py`, checked by `tools/assets/tests/test_admiralty.py`) from open references only. The crescent's plan comes from the cached OpenStreetMap footprint (relation 17074208, a multipolygon, © OpenStreetMap contributors, ODbL). Its heights come from the Environment Agency LiDAR 1 m DSM/DTM composites (Open Government Licence v3): the street at 7.35-7.5 m OD, the blind attic and its end blocks at 29.2-29.3 m, the wings' mansards at a flat 26.0 m. The storeys, orders and parapets follow [Historic England list entry 1238982](https://historicengland.org.uk/listing/the-list/list-entry/1238982): two storeys over a basement under the giant order, an attic storey, a balustraded parapet, a dormered slate mansard, the blind attic with the bronze inscription, and pedimented end pavilions facing the Mall. The levels between were scaled from these look-only Wikimedia Commons photographs, none traced or textured: David Iliff ("Diliff"), *Admiralty Arch, London, England*, June 2009, CC BY-SA 3.0; VirtuallyLondonBecky, *Admiralty Arch from the Mall*, June 2011, CC0. The arcade was measured on the Diliff photograph, which is frontal and perspective-corrected, scaled from the LiDAR street at the central arch's piers (7.5 m) to the LiDAR attic top (29.25 m); the pedestrian bays, nearer the camera, by the giant column beside each. The reading error is about 0.1 m. The carriage arches are semicircular, 6.07 m across, springing at 14.13 m OD with the crown at 17.16 m. The pedestrian arches are 2.28 m (north) and 2.16 m (south) across, springing at 10.49 and 10.70 m (the model takes 10.60) under 1.10-1.17 m heads. The central gate's transom stands at 14.1 m and its gilt crest at 15.7 m. Gameplay fits, not measurements: the three carriage openings span 10.30 m so the Mall's 9 m ride passes through the northern one, keeping the measured springing and crown, so their heads are segmental; the wider arcade (an 11.95 m pitch where the real one is 8.0 m) sets the pedestrian arches' places, and the south one narrows to 2.06 m to keep a pier beside the widened arch; the arcade is centred on the ridden arch, so the centrepiece stands about 4.7 m south of the LiDAR attic.

From the repository root, run `blender -b --factory-startup --python-exit-code 1 --python tools/assets/admiralty.py` and `blender -b --factory-startup --python-exit-code 1 --python tools/assets/park_landmarks.py`. Each script saves editable sources and exports metre-scale GLBs and validates the routed passages. The Palace script accepts `-- --furniture-only` to update the fitted approaches while retaining the two existing monument exports.

## Wellington Arch

[wellington-arch.blend](wellington-arch.blend) and its GLB replace the generated passage at OSM footprint `osm-24923117`. The fitted monument uses one barrel vault, fluted Corinthian columns, carved cornice bands and a faceted bronze quadriga with four horses and a winged Peace figure. The model uses the supplied Wellington Arch concept and the observed Portland stone structure. [Historic England listing](https://historicengland.org.uk/listing/the-list/list-entry/1278092) · [Google Street View, August 2022](https://www.google.com/maps/@?api=1&map_action=pano&pano=0Z6Q5HHgsc8JnCVxQf2Q4Q&heading=236&pitch=14)

Rebuild using `blender -b --factory-startup --python-exit-code 1 --python tools/assets/wellington.py` with London world data present. The original geometry is anchored at BNG E528445.05, N179799.05. The generator verifies the route's full width and 6 m of clearance through the vault using the actual track elevations. It exports 11,628 triangles in two materials and rises 21.42 m above pavement. Blender’s game asset check passed. The assembly retains hidden contact faces and uses overlapping planar UVs for the procedural stone finish. The arch is on **Hyde Park Corner ⇄ Charing Cross**.
## London park and square models

The London route additions are authored low-poly meshes, fitted against the existing OpenStreetMap footprints and Environment Agency terrain. The supplied OpenBike concepts set the direction for silhouette, colours, reveal depth, materials and shadows. The landmark sources and their matching GLBs cover Apsley House, the two Serpentine galleries, Serpentine Bridge, the Commonwealth Memorial Gates, Nelson's Column and the Trafalgar Square fountains and National Gallery frontage. The facade and planting kits remain editable in `content/urban`.

- Apsley House portico, sash rhythm and forecourt ironwork. [English Heritage](https://www.english-heritage.org.uk/visit/places/apsley-house/history/description/) · [Historic England forecourt listing](https://historicengland.org.uk/listing/the-list/list-entry/1265623)
- Serpentine South tea-room massing and cupola, and the Magazine and curving canopy at Serpentine North. [Serpentine Galleries](https://www.serpentinegalleries.org/our-history/)
- Serpentine Bridge stonework with five segmental spans and two shore footways. [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1217600)
- Commonwealth Memorial Gates' four stone pillars and domed pavilion. [The Royal Parks](https://www.royalparks.org.uk/visit/parks/green-park/monuments) · [Imperial War Museums](https://memorials.iwm.org.uk/memorial/47929)
- Nelson's Column, its four lions and bronze reliefs, the memorial fountains and the National Gallery portico. [Historic England column listing](https://historicengland.org.uk/listing/the-list/list-entry/1276052/) · [City Hall square plan](https://www.london.gov.uk/media/36242/download) · [Historic England gallery listing](https://historicengland.org.uk/listing/the-list/list-entry/1066236)
- Regent's Park stucco terraces and railings. [Historic England park listing](https://historicengland.org.uk/listing/the-list/list-entry/1000246) · [Cornwall Terrace listing](https://historicengland.org.uk/listing/the-list/list-entry/1356971)

With the London world data present, generate them from the repository root in Blender 5.3:

```powershell
blender -b --factory-startup --python-exit-code 1 --python tools/assets/route_landmarks.py
blender -b --factory-startup --python-exit-code 1 --python tools/assets/frontages.py
blender -b --factory-startup --python-exit-code 1 --python tools/assets/high_street.py
```

The National Gallery model covers the visible south frontage and dome. Sculpture and rear elevations use simplified shapes sized for the game's cameras.
## London building variety

The London network uses one batched building material with deterministic facade families for York and Portland-style stone, warm stock brick, Georgian and red-brick masonry, stucco, modern stone and glass, mews and utility buildings. Building outlines remain based on the existing OpenStreetMap data. Only near-rectangular footprints receive a raised, inset roof. Known historic buildings use distinct finishes and, where appropriate, authored facade modules.

- The Mall's stone terraces, lower colonnade, slate roofs and end pavilions follow [Historic England’s Carlton House Terrace listing](https://historicengland.org.uk/listing/the-list/list-entry/1209780) and [the south elevation archive photograph](https://historicengland.org.uk/images-books/photos/item/AA077535).
- The large red-brick facade combines pale stone bands and slate above the window bays. The modules draw on [the Old Admiralty Building facade reference](https://www.building.co.uk/focus/the-old-admiralty-building-back-in-her-majestys-service/5109511.article).
- The coach-house bay uses London stock brick, painted double doors and sash windows. [Historic England’s Park Square Mews listing](https://historicengland.org.uk/listing/the-list/list-entry/1221986?section=comments-and-photos)
- Street View was checked at [St James's](https://www.google.com/maps/@?api=1&map_action=pano&pano=k7w1foVdFPsHSTjR2pc07Q&heading=265&pitch=5) and [Carlton House Terrace](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.505879%2C-0.130776&heading=330&pitch=10). Images were used for visual reference.
- The Mall's garden walls (M10, `tools/assets/mall_walls.py`) follow existing OSM ways `868706035` and `868706040` (wall=brick, 2.12 m and 2.5 m) and [Historic England list entry 1236547](https://historicengland.org.uk/listing/the-list/list-entry/1236547): the Lancaster House boundary wall, c. 1833, stock brick with Portland stone coping. See `content/urban/SOURCES.md`.
- [Duke of York Column](https://historicengland.org.uk/listing/the-list/list-entry/1239383) and [Royal Artillery Memorial on The Mall](https://historicengland.org.uk/listing/the-list/list-entry/1273903) replace two placeholder building footprints. Rebuild the metre-scale sculptures and plinths with `blender -b --factory-startup --python-exit-code 1 --python tools/assets/mall_monuments.py`.

## Horse Guards, St Martin-in-the-Fields and London Central Mosque

The supplied London concepts guided the deep window surrounds, warm masonry, crisp rooflines and shadowed shopfronts. The landmark models use existing OpenStreetMap placements and terrain heights. For St Martin-in-the-Fields and the mosque, Street View was used to check elevations and street context.

- Horse Guards was rebuilt in M10 (`tools/assets/horse_guards.py`, checked by `tools/assets/tests/test_horse_guards.py`) from open references only. Its plan follows the cached OSM footprint (way 133153176, ODbL) and the EA LiDAR 1 m DSM (OGL v3), which also gives every height: the Parade at 3.9 m OD, the cupola at 35.4, the corner towers' pyramids at 23.9, the pavilion ridges at 20.3, the links at 17.6 behind single-storey fronts at 9.5. The 0.12 model stood 16 m east of the real Parade front. The composition follows [Historic England list entry 1066100](https://historicengland.org.uk/listing/the-list/list-entry/1066100), read through the [British Listed Buildings mirror](https://britishlistedbuildings.co.uk/101066100-horse-guards-st-jamess-ward): Portland stone, slate roofs, the centre block with inscribed Venetian windows and a balustraded parapet, the vaulted carriage archway with side footways, the octagonal domed clock tower with a cupola lantern, set-back five-window wings with arcaded ground floors, pedimented terminal pavilions with Venetian windows, and pyramidal slate roofs over the towers.
- St Martin-in-the-Fields uses a stepped six-column portico, arched side windows, stacked clock tower and spire. [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1217661) · [Street View](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.508408%2C-0.127177&heading=40&pitch=15)
- London Central Mosque uses a stone arcade and courtyard, a ribbed golden dome and a separate minaret. [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1452906) · [Street View](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.529261%2C-0.164407&heading=247&pitch=12)
- The reusable frontage kit adds stock-brick shops with produce displays and dormers, Edwardian houses with projecting bays, and terracotta retail blocks with ribbon windows. [Baker Street](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.520634%2C-0.156833&heading=164&pitch=9) · [Oxford Street](https://www.google.com/maps/@?api=1&map_action=pano&pano=-dsu5384fIH0q9CaSj9mLQ&heading=263&pitch=14)

Rebuild the landmarks with `blender -b --factory-startup --python-exit-code 1 --python tools/assets/london_landmarks.py` and the bays with `tools/assets/frontages.py`. The assets use overlapping planar UVs for procedural finishes, buried foundations at the game terrain datum, and single-sided glass and decorative parts fitted to the structural mesh.

## Modular London streets and planting

The London frontage library has 36 editable bays. Each original bay has a compatible second elevation. The route chooses a style, finish, sign and window treatment from the building and shop unit, which gives adjacent shops their own identity and keeps the same storefront when the chunk reloads. Groups of windows in large shops share a fascia. The expanded atlas uses fictional shops and combines with glass treatments and procedurally placed display graphics.

The street kit adds two streetlights, two signal heads, stone and banded bollards, two cast-iron covers, two 2 m rail sections, and crowd and works barriers. The park library adds six tree forms, six shrubs and five understory or flower patches. The game places these in batches and fits them to the existing road edges, rail lines and planting areas. Traffic heads are scenery with a fixed aspect.

The supplied Baker Street, Oxford Street and Regent Street concepts guided materials and silhouettes. [Oxford Street reference](https://www.google.com/maps/@?api=1&map_action=pano&pano=-dsu5384fIH0q9CaSj9mLQ&heading=263&pitch=14) · [Cumberland Gate crossing reference](https://www.google.com/maps/@?api=1&map_action=pano&pano=34MGe_rU6wwF43kRSayNOg&heading=71&pitch=2)

Rebuild with Blender 5.3 using `tools/assets/frontages.py` and `tools/assets/london_streets.py`. The latter writes the editable `content/urban/london-streets.blend` library. Regenerate the sign atlas with `python tools/assets/frontage_signs.py`.

## London shops and window treatments

The editable frontage library contains 72 elevations. Retail additions include tiled pubs, cafés, restaurants, tearooms, bookshops, florists, tailors and grocers. Residential and civic variants add fanlights, projecting oriels, balconies and gabled rooflines. The four elevation choices in each family use the same fitting dimensions. Formal terraces select a coherent architecture and independent retail units can vary by storefront.

The 64-sign atlas reserves dedicated rows for food service and specialist retail. Shop identity and masonry use stable building and unit data when loading a street. Detailed windows vary their fabrics, blind coverage and room lighting independently. Tables, counters, cups and light fixtures have geometry behind the glazing. The glass uses a lightweight procedural finish.

The supplied OpenBike concepts and published London architecture informed the original assets. [The Prince Regent’s terracotta frontage](https://historicengland.org.uk/listing/the-list/list-entry/1239813) · [The Red Lion’s etched glass and joinery](https://historicengland.org.uk/listing/the-list/list-entry/1066873) · [The Old Crown’s plate-glass frontage](https://historicengland.org.uk/listing/the-list/list-entry/1486033)

Rebuild the library with `tools/assets/frontages.py` in Blender 5.3 and the signage with `python tools/assets/frontage_signs.py`.
