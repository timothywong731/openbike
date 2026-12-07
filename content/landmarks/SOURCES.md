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
- Gates, piers, lanterns and railings (M10): [Historic England list entry 1239251](https://historicengland.org.uk/listing/the-list/list-entry/1239251), Buckingham Palace Forecourt Gate Piers, Gates, Railings and Lamps (Grade I, Aston Webb, 1901-11); the OSM railing `osm-153405712` and Australia Gate piers `osm-374947921` to `-926`; heights from the EA LiDAR DSM. Paving: OSM surface tags and the world build's landcover. **© OpenStreetMap contributors**; **Contains Environment Agency information © Environment Agency and database right**.
- Timothy's supplied concepts and the generated design preview establish style. They are review documents only and are not shipped in the game.

Sculptures, coats of arms, roof details and rear elevations are deliberately simplified into readable low-poly shapes, rather than claimed as exact architectural/sculptural reproductions. The cycling graph and terrain measurements are retained.

## People and shaders

Gate visitors reuse the existing Kenney Animated Characters models/skins and idle animation, CC0, already documented in `game/assets/SOURCES.md`. Their visible count is reserved from the existing walker budget only near the Palace. Leaves reuse OpenBike's foliage sway shader; fountain water reuses its water shader. No new asset licence or runtime service is required.
## Nearby London landmarks

Marble Arch uses an original Blender mesh, with the supplied concepts and photos for visual reference and cached OpenStreetMap and Environment Agency data for fitting. The [London design](../../docs/superpowers/specs/2026-12-05-london-nearby-design.md) records the Historic England and Royal Parks references. Lettering and relief are simplified. The Marble Arch southeast return tapers to fit the mapped cycle ribbon.

Admiralty Arch was rebuilt in M10 (`tools/assets/admiralty.py`, checked by `tools/assets/tests/test_admiralty.py`) from open references only. The crescent's plan comes from the cached OpenStreetMap footprint (relation 17074208, a multipolygon, © OpenStreetMap contributors, ODbL). Its heights come from the Environment Agency LiDAR 1 m DSM/DTM composites (Open Government Licence v3): the street at 7.35-7.5 m OD, the blind attic and its end blocks at 29.2-29.3 m, the wings' mansards at a flat 26.0 m. The storeys, orders and parapets follow [Historic England list entry 1238982](https://historicengland.org.uk/listing/the-list/list-entry/1238982): two storeys over a basement under the giant order, an attic storey, a balustraded parapet, a dormered slate mansard, the blind attic with the bronze inscription, and pedimented end pavilions facing the Mall. The levels between were scaled from these look-only Wikimedia Commons photographs, none traced or textured: David Iliff ("Diliff"), *Admiralty Arch, London, England*, June 2009, CC BY-SA 3.0; VirtuallyLondonBecky, *Admiralty Arch from the Mall*, June 2011, CC0. The arcade was measured on the Diliff photograph, which is frontal and perspective-corrected, scaled from the LiDAR street at the central arch's piers (7.5 m) to the LiDAR attic top (29.25 m); the pedestrian bays, nearer the camera, by the giant column beside each. The reading error is about 0.1 m. The carriage arches are semicircular, 6.07 m across, springing at 14.13 m OD with the crown at 17.16 m. The pedestrian arches are 2.28 m (north) and 2.16 m (south) across, springing at 10.49 and 10.70 m (the model takes 10.60) under 1.10-1.17 m heads. The central gate's transom stands at 14.1 m and its gilt crest at 15.7 m. Gameplay fits, not measurements: the three carriage openings span 10.30 m so the Mall's 9 m ride passes through the northern one, keeping the measured springing and crown, so their heads are segmental; the wider arcade (an 11.95 m pitch where the real one is 8.0 m) sets the pedestrian arches' places, and the south one narrows to 2.06 m to keep a pier beside the widened arch; the arcade is centred on the ridden arch, so the centrepiece stands about 4.7 m south of the LiDAR attic.

From the repository root, run `blender -b --factory-startup --python-exit-code 1 --python tools/assets/admiralty.py` and `blender -b --factory-startup --python-exit-code 1 --python tools/assets/park_landmarks.py`. Each script saves editable sources and exports metre-scale GLBs and validates the routed passages. The Palace script accepts `-- --furniture-only` to update the fitted approaches while retaining the two existing monument exports.

## Wellington Arch

[wellington-arch.blend](wellington-arch.blend) and its GLB (M10 rebuild) replace the generated passage at OSM footprint `osm-24923117`. Open references only:

- Plan: the OpenStreetMap outline (way 24923117, ODbL) and the Environment Agency 1 m LiDAR DSM/DTM (Open Government Licence): the cornice about 16 x 18 m at 15.0 m above the pavement, the attic about 10 x 14 m at 18.6-18.9 m, the quadriga plinth 7 m across at 19.6-19.9 m, centred on N 179799.
- Elevations, look-only (the proportions read off frontal photos at a known plan width): [Wellington Arch 2025-02-02](https://commons.wikimedia.org/wiki/File:Wellington_Arch_2025-02-02.jpg) (Tom Page, CC BY-SA 2.0); [Side view of the Wellington Arch, August 2022](https://commons.wikimedia.org/wiki/File:Side_view_of_the_Wellington_Arch_-_August_2022.jpg) (Captain Galaxy, CC BY 4.0); [Wellington Arch, City of Westminster](https://commons.wikimedia.org/wiki/File:Wellington_Arch,_City_of_Westminster.jpg) (Tristan Surtel, CC BY-SA 4.0); [View of Quadriga from the West Viewing Platform of the Wellington Arch (01)](https://commons.wikimedia.org/wiki/File:View_of_Quadriga_from_the_West_Viewing_Platform_of_the_Wellington_Arch_(01).jpg) and [its East counterpart](https://commons.wikimedia.org/wiki/File:View_of_Quadriga_from_the_East_Viewing_Platform_of_the_Wellington_Arch_(01).jpg) (Doyle of London, 28 March 2026, CC BY-SA 4.0: the horses lead west); Geograph [1463120](https://www.geograph.org.uk/photo/1463120), [1463121](https://www.geograph.org.uk/photo/1463121) and [1000668](https://www.geograph.org.uk/photo/1000668) (CC BY-SA 2.0).
- [Historic England list entry 1278092](https://historicengland.org.uk/listing/the-list/list-entry/1278092): a single archway, coupled fluted Corinthian columns and pilasters, a heavy cornice, sculptured plaques; the bronze quadriga of 1912.

What the model carries: on the west and east faces, coupled fluted Corinthian columns standing proud of the piers and a corner column on each set-back end bay; the entablature breaking forward over the columns, a modillion cornice; five roundels at capital height; bronze plaques between the coupled columns; a moulded archivolt and keystone; a 4.9 m passage with an 8.55 m crown, a coffered vault and the green gates folded back against its walls. The side faces are plain ashlar with a door, a window, a relief panel and three roundels. A plain attic carries the two-step plinth. The bronze quadriga is the ring-fenced statue `wellington-quadriga` ([statues](../../tools/assets/statues/README.md)), installed by `game/assets/manifest/statues-hpc.json` on the plinth (19.6 m) at 0.82 scale (7.6 m, the height the photos give), facing west down the passage.

Rebuild using `blender -b --factory-startup --python-exit-code 1 --python tools/assets/wellington.py` with London world data present (or `python tools/assets/build_assets.py wellington`). The original geometry is anchored at BNG E528445.05, N179799.05. The generator checks the route's full width and 6 m of clearance through the vault on the actual track heights; `tools/assets/tests/test_hpc.py` checks the footprint, the passage and the statue's seat. 13,580 triangles in two materials; the asset pipeline's QA passes with no errors. The arch is on **Hyde Park Corner ⇄ Charing Cross**.

## Achilles statue (Westmacott, 1822)

[achilles-pedestal.blend](achilles-pedestal.blend) and its GLB: the three-stage pedestal of grey Dartmoor and pink Peterhead granite ([Historic England list entry 1231393](https://historicengland.org.uk/listing/the-list/list-entry/1231393), The Achilles Statue, Grade I), 3.7 m over the grass round its low mound (EA LiDAR DSM), centred at E 528307.0, N 180014.0 and square to the OSM enclosure (way 643034011, ODbL), the inscribed front to the south (bearing 172.35). The bronze is the ring-fenced statue `achilles`, installed by `game/assets/manifest/statues-hpc.json`. Rebuild: `tools/assets/achilles_pedestal.py`.

## Apsley Gate, Apsley House and the Commonwealth Memorial Gates (M10 refit)

Refitted with open data only: OpenStreetMap (ODbL) ways 185548919 (the Screen), 120316250 (Apsley House) and 1185531228-31 (the four gate piers), the Environment Agency 1 m LiDAR DSM/DTM (Open Government Licence v3) and the Historic England list entries [1278089](https://historicengland.org.uk/listing/the-list/list-entry/1278089) (the Screen) and [1226873](https://historicengland.org.uk/listing/the-list/list-entry/1226873) (Apsley House). Wikimedia Commons and Geograph photos were looked at only, never traced or copied. Apsley Gate keeps its OSM outline and opening widths and now stands at the DSM's heights, sampled along the Screen's axis over ground at 16.2-16.7 m: the side arches' cornices at 26.35 and 26.4 m (DSM 26.3-26.4), the colonnades' at 25.7 m (25.6-25.8) and the central attic at 28.05 m (28.0-28.1), 2.0-2.5 m higher than before; each section rises whole, and the colonnade columns thicken to keep about twelve diameters. The DSM's sections sit about 1.5 m west of the OSM outline along the axis; the plan stays on OSM. Over the middle of the mapped east gateway the DSM reads bare ground for about 2 m. OSM maps that gateway the same size as the west one and the listed Screen is symmetrical, so the model keeps the OSM extent and takes the gateway's height from the DSM over its west pier. `tools/assets/tests/test_hpc.py` checks each section's top against these heights. Its trim passes the asset QA with no errors (the spandrel walls are single pieces, the voussoirs stand apart by real joints and the trim is let into the wall, the coffers and the railing finials touch what holds them). Apsley House moves 0.7 m to centre on its mapped front (bearing 21.05 degrees), stands on the front pavement and rises to the DSM's 18.4 m parapet. It gains the east wing and the open north court of its footprint. The memorial gates' piers stand on OSM, except that the north pair keeps 0.6 m south of it, so that their plinths stay 0.3 m clear of Constitution Hill's riding corridor. Rebuild: `tools/assets/park_landmarks.py` and `tools/assets/route_landmarks.py`. Review: `tools/assets/turntable.py`.

## London park and square models

The London route additions are authored low-poly meshes, fitted against the existing OpenStreetMap footprints and Environment Agency terrain. The supplied OpenBike concepts set the direction for silhouette, colours, reveal depth, materials and shadows. The landmark sources and their matching GLBs cover Apsley House, the two Serpentine galleries, Serpentine Bridge, and the Commonwealth Memorial Gates; Trafalgar Square has its own section below (M11). The facade and planting kits remain editable in `content/urban`.

- Apsley House portico, sash rhythm and forecourt ironwork. [English Heritage](https://www.english-heritage.org.uk/visit/places/apsley-house/history/description/) · [Historic England forecourt listing](https://historicengland.org.uk/listing/the-list/list-entry/1265623)
- Serpentine South tea-room massing and cupola, and the Magazine and curving canopy at Serpentine North. [Serpentine Galleries](https://www.serpentinegalleries.org/our-history/)
- Serpentine Bridge stonework with five segmental spans and two shore footways. [Historic England](https://historicengland.org.uk/listing/the-list/list-entry/1217600)
- Commonwealth Memorial Gates' four stone pillars and domed pavilion. [The Royal Parks](https://www.royalparks.org.uk/visit/parks/green-park/monuments) · [Imperial War Museums](https://memorials.iwm.org.uk/memorial/47929)
- Regent's Park stucco terraces and railings. [Historic England park listing](https://historicengland.org.uk/listing/the-list/list-entry/1000246) · [Cornwall Terrace listing](https://historicengland.org.uk/listing/the-list/list-entry/1356971)

With the London world data present, generate them from the repository root in Blender 5.3:

```powershell
blender -b --factory-startup --python-exit-code 1 --python tools/assets/route_landmarks.py
blender -b --factory-startup --python-exit-code 1 --python tools/assets/frontages.py
blender -b --factory-startup --python-exit-code 1 --python tools/assets/high_street.py
```

## Trafalgar Square (M11)

Rebuilt in M11 from open references only, all scripted Blender geometry (`tools/assets/trafalgar.py` for Nelson's Column and the
square, `tools/assets/trafalgar_buildings.py` for the buildings round it, with their shared primitives in `_square_kit.py`), checked
by `tools/assets/tests/test_nelson.py`, `test_trafalgar.py` and `test_trafalgar_buildings.py`. Plans follow OpenStreetMap (ODbL),
heights the EA LiDAR 1 m DSM and DTM (OGL v3), and the ground the game's own terrain; composition follows the Historic England
list descriptions, read through the [British Listed Buildings mirror](https://britishlistedbuildings.co.uk/); Wikimedia Commons
photographs were looked at, never traced. No Google imagery of any kind was used. Rebuild with
`blender -b --factory-startup --python-exit-code 1 --python tools/assets/trafalgar.py` and `... trafalgar_buildings.py` (the London
world data must be present).

- Nelson's Column ([Historic England 1276052](https://historicengland.org.uk/listing/the-list/list-entry/1276052/)): OSM way 150920358
  and its building:parts give the podium (1.7 m, with the four diagonal lion plinths), the three tiers, the 14 m pedestal and the
  46 m column; the LiDAR gives the square at 9.3 m OD and the podium at 11.0. Fluted granite shaft, bronze Corinthian capital, and
  four bronze reliefs in scripted low relief (figure groups, masts and rigging: compositions of our own, not copies). The ring-fenced
  Nelson statue stands on the drum facing Whitehall (163°) and the four Landseer lions on their OSM nodes (346364635, ..721, ..767,
  ..819; 13.35 m out on the diagonals, within 0.21 m of each node), each facing outward along its diagonal
  (`game/assets/manifest/statues-trafalgar.json`).
- The square: Lutyens's two fountains on the OSM basins (multipolygons 5257684 and 13047719), the Napier and Havelock pedestals
  (OSM 153342464, 153342457; 2 m), George IV on the north-east plinth (node 12877095810), the north terrace wall and balustrade (OSM
  267205319, 267212515), the central and corner steps (150915471, 267217552), the side walls (221671316, 221671318), and lamps on
  the square's 20 OSM `highway=street_lamp` nodes. The lamp design is OpenBike's own.
- The National Gallery ([Historic England 1066236](https://historicengland.org.uk/listing/the-list/list-entry/1066236)): OSM 1387097848 and
  its building:parts (portico columns 13 m, entablature 13-15 m, pediment to 17 m, the dome 15-27 m, the cupolas to 23 m, the wing
  porticoes); LiDAR: the dome 40.2 m OD, the east cupola 36.0, the front 28.5-30, the glazed gallery roofs 29-32. 32 windows wide,
  two storeys on a plinth, the octastyle portico two columns deep with flanking steps, the terminal pavilions' paired pilasters.
  Rear elevations are simplified.
- St Martin-in-the-Fields ([Historic England 1217661](https://historicengland.org.uk/listing/the-list/list-entry/1217661)): OSM 30734422;
  LiDAR eaves 28-29 m OD, ridge 31-32, the spire 59 m OD within 2 m of its axis (68 at its top: the LiDAR misses the thin tip).
  The hexastyle Corinthian portico two columns deep on its steps, its pediment the leaded roof's gable; the tower bays' columns in
  antis; five bays of two tiers of round-headed windows in Gibbs surrounds; the staged steeple (clock stage, belfry, two octagonal
  stages, obelisk spire) to 58.5 m. This replaces the 0.12 model and its Street View citation (E8).
- Canada House ([Historic England 1217724](https://historicengland.org.uk/listing/the-list/list-entry/1217724)): OSM 20346396; Bath stone,
  fifteen windows wide to the square, the giant engaged Ionic tetrastyle in antis at the centre with the attic over it (LiDAR 33 m
  OD), the main entablature and balustrade (28-29 m), the Cockspur Street and Pall Mall East porticoes. The LiDAR shows a taller
  block behind (43-46 m OD) inside the same OSM outline: it stands as plain masonry with windows.
- South Africa House ([Historic England 1066238](https://historicengland.org.uk/listing/the-list/list-entry/1066238)): OSM 30734455;
  Portland stone on a granite base, thirteen windows wide, the giant order through the first and second storeys, the convex
  Corinthian screen round the southern apex, four Corinthian columns carrying the central balcony, two attic storeys above the
  cornice and balustrade (LiDAR 29-30 m OD, then 36).
- Grand Buildings: OSM 179717015 (the 1880 Grand Hotel's front, rebuilt 1986-91; not listed). LiDAR 42-44 m OD over the mansard.
  Six storeys of stone round the prow, shopfronts without names, a slate mansard with dormers.

Design calls made under "be realistic" (open data and copyright decide):
- The Fourth Plinth stands empty: its rotating commissions are recent works still in copyright.
- The fountains keep Lutyens's basins and bowls, with jets in place of the 1948 bronze groups (Sir Charles Wheeler, died 1974, and
  William McMillan, died 1977: still in copyright).
- South Africa House's springbok (Wheeler, 1930s) is left off for the same reason.
- The north plinths stand 6.6 m (the LiDAR over George IV, 16.3-16.8 m OD) and the south pedestals 2 m (OSM).
- The Landseer lions, Nelson, Chantrey's George IV, Adams's Napier and Behnes's Havelock, and the architecture of Wilkins, Gibbs,
  Smirke, Baker and Lutyens are long out of copyright.
## London building variety

The London network uses one batched building material with deterministic facade families for York and Portland-style stone, warm stock brick, Georgian and red-brick masonry, stucco, modern stone and glass, mews and utility buildings. Building outlines remain based on the existing OpenStreetMap data. Only near-rectangular footprints receive a raised, inset roof. Known historic buildings use distinct finishes and, where appropriate, authored facade modules.

- The Mall's stone terraces, lower colonnade, slate roofs and end pavilions follow [Historic England’s Carlton House Terrace listing](https://historicengland.org.uk/listing/the-list/list-entry/1209780) and [the south elevation archive photograph](https://historicengland.org.uk/images-books/photos/item/AA077535).
- The large red-brick facade combines pale stone bands and slate above the window bays. The modules draw on [the Old Admiralty Building facade reference](https://www.building.co.uk/focus/the-old-admiralty-building-back-in-her-majestys-service/5109511.article).
- The coach-house bay uses London stock brick, painted double doors and sash windows. [Historic England’s Park Square Mews listing](https://historicengland.org.uk/listing/the-list/list-entry/1221986?section=comments-and-photos)
- Street View was checked at [St James's](https://www.google.com/maps/@?api=1&map_action=pano&pano=k7w1foVdFPsHSTjR2pc07Q&heading=265&pitch=5) and [Carlton House Terrace](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=51.505879%2C-0.130776&heading=330&pitch=10). Images were used for visual reference.
- The Mall's garden walls (M10, `tools/assets/mall_walls.py`) follow existing OSM ways `868706035` and `868706040` (wall=brick, 2.12 m and 2.5 m) and [Historic England list entry 1236547](https://historicengland.org.uk/listing/the-list/list-entry/1236547): the Lancaster House boundary wall, c. 1833, stock brick with Portland stone coping. See `content/urban/SOURCES.md`.
- [Duke of York Column](https://historicengland.org.uk/listing/the-list/list-entry/1239383) and [Royal Artillery Memorial on The Mall](https://historicengland.org.uk/listing/the-list/list-entry/1273903) replace two placeholder building footprints. Rebuild the metre-scale sculptures and plinths with `blender -b --factory-startup --python-exit-code 1 --python tools/assets/mall_monuments.py`.

## Horse Guards, St Martin-in-the-Fields and London Central Mosque

The supplied London concepts guided the deep window surrounds, warm masonry, crisp rooflines and shadowed shopfronts. The landmark models use existing OpenStreetMap placements and terrain heights. For the mosque, Street View was used to check elevations and street context.

- Horse Guards was rebuilt in M10 (`tools/assets/horse_guards.py`, checked by `tools/assets/tests/test_horse_guards.py`) from open references only. Its plan follows the cached OSM footprint (way 133153176, ODbL) and the EA LiDAR 1 m DSM (OGL v3), which also gives every height: the Parade at 3.9 m OD, the cupola at 35.4, the corner towers' pyramids at 23.9, the pavilion ridges at 20.3, the links at 17.6 behind single-storey fronts at 9.5. The 0.12 model stood 16 m east of the real Parade front. The composition follows [Historic England list entry 1066100](https://historicengland.org.uk/listing/the-list/list-entry/1066100), read through the [British Listed Buildings mirror](https://britishlistedbuildings.co.uk/101066100-horse-guards-st-jamess-ward): Portland stone, slate roofs, the centre block with inscribed Venetian windows and a balustraded parapet, the vaulted carriage archway with side footways, the octagonal domed clock tower with a cupola lantern, set-back five-window wings with arcaded ground floors, pedimented terminal pavilions with Venetian windows, and pyramidal slate roofs over the towers.
- St Martin-in-the-Fields was rebuilt in M11 from open references only: see Trafalgar Square (M11) above.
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
