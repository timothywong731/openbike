# Palace pilot sources

## Original authored models

`buckingham-palace.blend`, `game/assets/models/landmarks/buckingham-palace.glb`, `victoria-memorial.glb` and `palace-furniture.glb` are original OpenBike geometry, authored with `tools/assets/palace.py`, under the project's MIT licence. No third-party landmark model, photographic texture, scan or generated concept bitmap is embedded in these assets.

The saved Blender file uses metres and a local BNG anchor at E529076, N179683. Blender +Y is north; glTF export converts to Godot's north -Z. It contains separately named Palace, memorial and furniture collections, a review camera and a daylight rig. Source camera/lights are excluded from the three GLB exports. Use an isolated/background Blender process when rebuilding; the script resets that process's scene.

Rebuild from the repository root, with the existing London world data present:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 --python tools/assets/palace.py
```

The Victoria Memorial was rebuilt at its surveyed layout in M10 (Palace group). It stands on a 7.6 m AOD platform, the EA LiDAR DTM's plateau. Two pools at 5.4 m span r 16-26 m, the south pool -66..66 degrees and the north pool 114..246 degrees (OSM `osm-374945234` and its water). Eleven-step flights rise east and west between them. The four lion pedestals stand at r 22.5 m, 60/120/240/300 degrees. The pylon, drum and gilt collar rise to Victory's base at 25.8 m, so Victory's top stands at 30.7 m AOD, the published 25 m above the pavement. The statues are the ring-fenced generated models: Victory, Queen Victoria (seated, facing The Mall) and the lion group four times. They are placed as `Statue_*` markers with their recipes' facings and plinth heights; provenance is in `game/assets/SOURCES.md` under Statues. The stonework is one marble mesh, and its granite steps, walls and shadowed panels are vertex tints. Core's `PalaceSite.MemorialGround` draws the terrain no higher than the pool floor within 30 m, and a paved surround covers that step out to the road's kerb at 37 m. `tools/assets/tests/test_memorial.py` checks that:
- the plan matches OSM and the LiDAR;
- nothing floats;
- the lowered ground stays hidden;
- the statue markers match their recipes and stand clear of the stone.

The east front's parapet meets the EA LiDAR DSM's 30.2-30.5 m AOD; the authored facade is stretched upright about its floor to reach it. The forecourt railings follow OSM `osm-153405712`: the front 39 m out, with the three gilded gates, and the returns round the wings. Two sentry boxes stand inside the forecourt; they are plain painted timber with no cypher. The Memorial Gardens' beds are OSM's `leisure=garden` outlines (`osm-374951657` to `-663` and `osm-1173052793` to `-799`), planted scarlet. Canada Gate is a five-portal gilded screen between statue-topped pillars on the Green Park boundary (WGS84 51.50253 N, 0.14135 W). The Australia Gate's two pedestrian gates stand on OSM's pier footprints (`osm-374947921` to `-926`) either side of Spur Road. `tools/assets/tests/test_palace.py` checks the parapet, the railing line, the sentry boxes, the beds and the park gates.

`tools/assets/qa_check.py` and `tools/assets/_bpyx.py` are the mesh QA check, vendored unchanged from blender-agent-skills (`blender-asset-qa` v1.2.0). SPDX-License-Identifier: MIT. Copyright (c) the blender-agent-skills authors. `tools/assets/README.md` shows how to run it on a GLB.

The generator asserts finite geometry, the Palace frame, road clearance for placed lamps/trees, output existence and triangle ceilings. `asset-stats.json` records the resulting source counts. Godot's import presets generate mesh LODs and shadow meshes. Repeated static ornament is merged per material; the exported entire site is below 100k source triangles. The GLBs contain no external texture dependencies.

## Site data and visual references

- Palace footprint `osm-5208404`, memorial `osm-374945234`, sculpture groups `osm-554703202` / `osm-554703205`, road placement and local tree/height context: the project's existing OpenStreetMap/Environment Agency world build. **© OpenStreetMap contributors**, ODbL; **Contains Environment Agency information © Environment Agency and database right**, Open Government Licence v3.0. These credits remain in the game's existing world-data attribution.
- Architectural interpretation: [Royal Household Palace report, architectural history on page 7](https://www.royal.uk/sites/default/files/media/buckingham_palace_reservicing_programme_summary_report.pdf#page=11).
- Monument interpretation and initial registration reference: [Historic England, Queen Victoria Memorial](https://historicengland.org.uk/listing/the-list/list-entry/1273864).
- M10 Palace-group measurements: EA LiDAR Composite DTM/DSM 1 m (platform, pools, parapet, Victory), OpenStreetMap ways named above, and the Wikipedia and Victorian Web descriptions of the Memorial, the east front (24 m) and the gates, used for dimensions and arrangement only. **Contains Environment Agency information © Environment Agency and database right**; **© OpenStreetMap contributors**.
- Formal gardens and scarlet planting direction: [The Royal Parks, St James's Park monuments and Memorial Gardens](https://www.royalparks.org.uk/visit/parks/st-jamess-park/monuments).
- Gate, lantern and paving observations: historical Street View panoramas identified in the [approved design](../../docs/superpowers/specs/2026-12-05-buckingham-palace-design.md). Used for observation only; no imagery was traced, extracted or converted into meshes/textures.
- Timothy's supplied concepts and the generated design preview establish style. They are review documents only and are not shipped in the game.

Sculptures, coats of arms, roof details and rear elevations are deliberately simplified into readable low-poly shapes, rather than claimed as exact architectural/sculptural reproductions. The cycling graph and terrain measurements are retained.

## People and shaders

Gate visitors reuse the existing Kenney Animated Characters models/skins and idle animation, CC0, already documented in `game/assets/SOURCES.md`. Their visible count is reserved from the existing walker budget only near the Palace. Leaves reuse OpenBike's foliage sway shader; fountain water reuses its water shader. No new asset licence or runtime service is required.
## Nearby London landmarks

Admiralty Arch, Apsley Gate and Marble Arch use original Blender meshes, with the supplied concepts and photos for visual reference and cached OpenStreetMap and Environment Agency data for fitting. The [London design](../../docs/superpowers/specs/2026-12-05-london-nearby-design.md) records the Historic England and Royal Parks references. Admiralty's widths and its southern connection were fitted to the user's follow-up photo. Its three carriage openings share a 10.30 m span and 3.28 m head rise. Gate lettering and relief are simplified. The Marble Arch southeast return tapers to fit the mapped cycle ribbon.

From the repository root, run `blender -b --factory-startup --python-exit-code 1 --python tools/assets/admiralty.py` and `blender -b --factory-startup --python-exit-code 1 --python tools/assets/park_landmarks.py`. Each script saves editable sources and exports metre-scale GLBs and validates the routed passages. The Palace script accepts `-- --furniture-only` to update the fitted approaches while retaining the two existing monument exports.

## Wellington Arch

[wellington-arch.blend](wellington-arch.blend) and its GLB (M10 rebuild) replace the generated passage at OSM footprint `osm-24923117`. Open references only:

- Plan: the OpenStreetMap outline (way 24923117, ODbL) and the Environment Agency 1 m LiDAR DSM/DTM (Open Government Licence): the cornice about 16 x 18 m at 15.0 m above the pavement, the attic about 10 x 14 m at 18.6-18.9 m, the quadriga plinth 7 m across at 19.6-19.9 m, centred on N 179799.
- Elevations, look-only (the proportions read off frontal photos at a known plan width): [Wellington Arch 2025-02-02](https://commons.wikimedia.org/wiki/File:Wellington_Arch_2025-02-02.jpg) (Tom Page, CC BY-SA 2.0); [Side view of the Wellington Arch, August 2022](https://commons.wikimedia.org/wiki/File:Side_view_of_the_Wellington_Arch_-_August_2022.jpg) (Captain Galaxy, CC BY 4.0); [Wellington Arch, City of Westminster](https://commons.wikimedia.org/wiki/File:Wellington_Arch,_City_of_Westminster.jpg) (Tristan Surtel, CC BY-SA 4.0); [View of Quadriga from the West Viewing Platform](https://commons.wikimedia.org/wiki/File:View_of_Quadriga_from_the_West_Viewing_Platform.jpg) and its East counterpart (Doyle of London, CC BY-SA 4.0: the horses lead west); Geograph [1463120](https://www.geograph.org.uk/photo/1463120), [1463121](https://www.geograph.org.uk/photo/1463121) and [1000668](https://www.geograph.org.uk/photo/1000668) (CC BY-SA 2.0).
- [Historic England list entry 1278092](https://historicengland.org.uk/listing/the-list/list-entry/1278092): a single archway, coupled fluted Corinthian columns and pilasters, a heavy cornice, sculptured plaques; the bronze quadriga of 1912.

What the model carries: on the west and east faces, coupled fluted Corinthian columns standing proud of the piers and a corner column on each set-back end bay; the entablature breaking forward over the columns, a modillion cornice; five roundels at capital height; bronze plaques between the coupled columns; a moulded archivolt and keystone; a 4.9 m passage with an 8.55 m crown, a coffered vault and the green gates folded back against its walls. The side faces are plain ashlar with a door, a window, a relief panel and three roundels. A plain attic carries the two-step plinth. The bronze quadriga is the ring-fenced statue `wellington-quadriga` ([statues](../../tools/assets/statues/README.md)), installed by `game/assets/manifest/statues-hpc.json` on the plinth (19.6 m) at 0.82 scale (7.6 m, the height the photos give), facing west down the passage.

Rebuild using `blender -b --factory-startup --python-exit-code 1 --python tools/assets/wellington.py` with London world data present (or `python tools/assets/build_assets.py wellington`). The original geometry is anchored at BNG E528445.05, N179799.05. The generator checks the route's full width and 6 m of clearance through the vault on the actual track heights; `tools/assets/tests/test_hpc.py` checks the footprint, the passage and the statue's seat. 13,580 triangles in two materials; the asset pipeline's QA passes with no errors. The arch is on **Hyde Park Corner ⇄ Charing Cross**.

## Achilles (the Wellington Monument)

[achilles-pedestal.blend](achilles-pedestal.blend) and its GLB: the three-stage pedestal of grey Dartmoor and pink Peterhead granite ([Historic England list entry 1231514](https://historicengland.org.uk/listing/the-list/list-entry/1231514)), 3.7 m over the grass round its low mound (EA LiDAR DSM), centred at E 528307.0, N 180014.0 and square to the OSM enclosure (way 643034011, ODbL), the inscribed front to the south (bearing 172.35). The bronze is the ring-fenced statue `achilles`, installed by `game/assets/manifest/statues-hpc.json`. Rebuild: `tools/assets/achilles_pedestal.py`.

## Apsley Gate, Apsley House and the Commonwealth Memorial Gates (M10 refit)

Refitted with open data only: OpenStreetMap (ODbL) ways 185548919 (the Screen), 120316250 (Apsley House) and 1185531228-31 (the four gate piers), the Environment Agency 1 m LiDAR DSM/DTM (Open Government Licence v3) and the Historic England list entries [1278089](https://historicengland.org.uk/listing/the-list/list-entry/1278089) (the Screen) and [1226873](https://historicengland.org.uk/listing/the-list/list-entry/1226873) (Apsley House). Wikimedia Commons and Geograph photos were looked at only, never traced or copied. Apsley Gate keeps its OSM outline and opening widths and now stands at the DSM's heights, sampled along the Screen's axis over ground at 16.2-16.7 m: the side arches' cornices at 26.35 and 26.4 m (DSM 26.3-26.4), the colonnades' at 25.7 m (25.6-25.8) and the central attic at 28.05 m (28.0-28.1), 2.0-2.5 m higher than before; each section rises whole, and the colonnade columns thicken to keep about twelve diameters. The DSM's sections sit about 1.5 m west of the OSM outline along the axis; the plan stays on OSM. Over the middle of the mapped east gateway the DSM reads bare ground for about 2 m. OSM maps that gateway the same size as the west one and the listed Screen is symmetrical, so the model keeps the OSM extent and takes the gateway's height from the DSM over its west pier. `tools/assets/tests/test_hpc.py` checks each section's top against these heights. Its trim passes the asset QA with no errors (the spandrel walls are single pieces, the voussoirs stand apart by real joints and the trim is let into the wall, the coffers and the railing finials touch what holds them). Apsley House moves 0.7 m to centre on its mapped front (bearing 21.05 degrees), stands on the front pavement and rises to the DSM's 18.4 m parapet. It gains the east wing and the open north court of its footprint. The memorial gates' piers stand on OSM, except that the north pair keeps 0.6 m south of it, so that their plinths stay 0.3 m clear of Constitution Hill's riding corridor. Rebuild: `tools/assets/park_landmarks.py` and `tools/assets/route_landmarks.py`. Review: `tools/assets/turntable.py`.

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
- Street View was checked at [St James's](https://www.google.com/maps/@?api=1&map_action=pano&pano=k7w1foVdFPsHSTjR2pc07Q&heading=265&pitch=5), [Carlton House Terrace](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.505879%2C-0.130776&heading=330&pitch=10) and the [western Mall garden boundary](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.503352%2C-0.136929&heading=334&pitch=8). The walls use existing map ways `868706035` and `868706040`. Images were used for visual reference.
- [Duke of York Column](https://historicengland.org.uk/listing/the-list/list-entry/1239383) and [Royal Artillery Memorial on The Mall](https://historicengland.org.uk/listing/the-list/list-entry/1273903) replace two placeholder building footprints. Rebuild the metre-scale sculptures and plinths with `blender -b --factory-startup --python-exit-code 1 --python tools/assets/mall_monuments.py`.

## Horse Guards, St Martin-in-the-Fields and London Central Mosque

The supplied London concepts guided the deep window surrounds, warm masonry, crisp rooflines and shadowed shopfronts. The landmark models use existing OpenStreetMap placements and terrain heights. Street View was used to check elevations and street context.

- Horse Guards uses the Parade elevation, including the three gateways, projected end pavilions and domed clock tower. [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1066100) · [Street View](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.504754%2C-0.128250&heading=84&pitch=9)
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
