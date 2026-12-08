# Ground surfaces (art bible, chapter 2)

The surface chapter: what the concept art's ground measures, the material set chosen from it, the road markings and the kerbs. Delivery
plan items B3 (surface materials), B4 (road markings) and B5 (kerbs, dropped kerbs, tactile paving). Owners of the values:
`game/style/materials/road.tres` (carriageways), `terrain.tres` (the ground between them), `high_street_paving.tres` (the high streets'
raised pavements), `markings.tres` (paint, kerbs, tactile paving), `src/OpenBike.Core/World/RoadMarkings.cs` (TSRGD sizes and placement)
and `RoadMarkingMesh.cs` (paint, granite and tactile colours).

## 1. How it was measured

`tools/art/sample_surfaces.py <concept folder> [--boxes sheet.png]` samples hand-picked boxes on clear stretches of road, red road, pavement
flags and grass (lane paint, cars and people kept out; `--boxes` draws them for checking) and reports each surface's median, sunlit
(brightest quarter) and shade (darkest quarter) colour. Our captures were measured the same way with boxes on the same surfaces.

| surface | concept median | sunlit | shade | images |
|---|---|---|---|---|
| road (asphalt) | #7a6f7c | #8b7981 | #5c5b6f | 7 |
| red road (The Mall, Constitution Hill) | #7e535e | #9f6265 | #68464f | 2 |
| pavement (York stone flags) | #c6a69a | #ecc3a8 | #766a78 | 6 |
| grass | #789c18 | #b4cb15 | - | 2 |

What it says: the concept's asphalt is a mauve grey that sits near the middle of the frame's range in sun and only ~2.4 times darker in
shade (linear); the red road is a muted plum, not a saturated red; the flags are a pale warm stone with visible joints; the grass is a
strongly saturated yellow-green in sun.

## 2. What the 0.11 renderer did with the old values

The 0.11 asphalt (#474c55 albedo, linear ~0.07, blue-biased) rendered #252d4d in Baker Street's shade (navy) because the golden-hour rig's
shade is lit by the sky alone: on a level surface the sun gives about 12 times the sky fill there, against the concept's 2.4. The paving
(#bdb6a6, linear ~0.47) clipped toward white under the 4.0 sun. Changing the albedo alone cannot fix the shade: a neutral 0.14 asphalt
still rendered #252d4d-ish navy (first capture of this work).

## 3. The material set

Albedos in sRGB (linear in brackets), against published real-world ranges:

| surface | albedo | real-world range | where |
|---|---|---|---|
| asphalt | #47454a (0.064, 0.060, 0.069) | 0.05 fresh to 0.18 aged | every carriageway and the terrain under the roads |
| red asphalt | #423036 (0.055, 0.030, 0.036) | red aggregate asphalt, as asphalt | The Mall, Constitution Hill, Queen's Gardens (OSM "Queens Gardens"), Spur Road (by name), OSM `surface:colour=red`; the terrain's road cells of the roundabout round the Victoria Memorial (`PalaceSite.InRedRing`) |
| granite setts | #666366 (0.13) | grey granite 0.2-0.35 worn darker by traffic | side streets with OSM `surface=sett/cobblestone` |
| York stone flags | #878280 (0.24, 0.22, 0.21) | sandstone flags 0.25-0.35 | the URBAN landcover (pavements, plazas), high-street paving, pedestrian streets with `surface=paving_stones` |
| gravel | #998c78 (0.31) | buff gravel 0.25-0.4 | Horse Guards Parade (site polygon), side streets with `surface=gravel/compacted` |
| grass | #69912b (0.14, 0.28, 0.03) | 0.15-0.26 | park landcover; wood floor #577833 |
| kerb granite | (0.24, 0.235, 0.225) linear | silver-grey granite 0.25-0.35 | every carriageway edge |
| road paint white / yellow | (0.62, 0.61, 0.58) / (0.66, 0.40, 0.035) linear | worn thermoplastic 0.5-0.7 | markings |
| tactile buff / red | (0.40, 0.30, 0.17) / (0.22, 0.07, 0.055) linear | DfT buff and red blister | behind dropped kerbs |

**Shade lift.** Every ground material emits a warm lift (tint #fff5eb), the light the sunlit facades and pavements bounce into the
shade, which the rig's sky fill does not carry. The hard surfaces emit `albedo x lift_tint x shade_lift`: asphalt and paint take 1.2,
red asphalt 1.2 x `red_lift` 1.6, setts 1.0, flags and gravel 0.6 (their concept sunlit/shade ratios are higher). Grass and the wood
floor take `grass_lift` 0.25 of their albedo half-greyed: at 0.6 of the full albedo the lawn in shade came out nearly as bright as in
the sun and neon green, and the tree shadows vanished (lawn sun/shade ~2.2 and saturation ~0.75 now, the concept's 1.3-2.4 and
0.6-0.8, its shaded lawn a muted green). The lift is the light rig's (`LightRig.GrassLift`, set on each ride's terrain): golden
hour and midday keep 0.25; Overcast takes 0.15, as its sky lights the shade itself and no sunlit facade bounces into it, and at
0.25 its lawn read brighter than 0.11's (green p50 161 against 156; 0.15 gives 156, saturation 0.81). Fitted to the concept: with the measured response of this renderer (sunlit roughly 3x
albedo, sky-only shade roughly 0.2x after AgX), a lift of about 1.2 brings the asphalt's sun/shade ratio from ~12 to ~2.5.
`shade_lift` is a material uniform: if a later light rig gives the shade more fill, lower it there, not the albedos. Open for that
work: park paths are asphalt and keep its 1.2, so tree shadows on them stay faint (0.12 review, the Hyde Park paths).

**Patterns** (world space or road space, no textures but the shared `surface-detail.png` and the markings atlas):

- asphalt: aggregate grain (3.2 m), large patches (72 m), gutter darkening and resurfaced patches on the high streets;
- setts: 100 x 200 mm blocks in courses across the road, a tone each, dark joints faded out with distance;
- flags: 900 x 600 mm stretcher bond, a tone each, joints faded with distance;
- gravel: fine grit over the grain;
- grass: low-poly facets (1.7 m triangles and a 6 m layer), the lighter facets warmer, over the large patches.

The terrain's landcover texture carries surface weights (RGBA: paving, grass, wood, gravel; the rest asphalt), filtered so class edges
blend over one 2 m cell. A second one-channel texture (`red_ground`, only in the chunk that has any) turns the asphalt red: the road cells
of the Memorial roundabout within 58 m of the Memorial, off its own ground and the Palace forecourt, so the gaps the road ribbons leave at
its junctions (the Mall's mouth, Spur Road, Constitution Hill) read as one red surface with the ribbons. Side streets are bucketed per 250 m tile and surface (5 materials), so the draw calls stay in check.

## 4. Road markings (B4)

Placement: `RoadMarkings.Place` from OSM tags (`markings.json`, `tools/worldbuild/worldbuild/markings.py`), after the Traffic Signs
Regulations and General Directions 2016 (Crown copyright, Open Government Licence v3.0) at the Traffic Signs Manual chapter 5 sizes for
streets up to 40 mph:

| mark | TSRGD | size here | where |
|---|---|---|---|
| centre line | 1004 | 4 m mark, 5 m gap, 100 mm | two-way roads 5 m wide or more; two-way tracks 3 m or more |
| lane line | 1005 | 4 m / 5 m, 100 mm | between same-direction lanes (OSM `lanes`, `lanes:forward/backward`) |
| hazard warning line | 1008 | 6 m / 3 m, 150 mm | the last 30 m before a give-way line |
| give way | 1003, 1023 | two broken lines (0.6 m / 0.3 m, 200 mm, 0.3 m apart) at the busier road's kerb; triangle 2.8 x 1.25 m 15 m before | OSM way ends on a busier road |
| stop line, advanced stop line | 1001, 1001.2 | 200 mm; ASL box 5 m with the cycle symbol | 2 m back from the junction at OSM traffic signals (at the node or up to 12 m ahead of it); 3 m before signal crossings. A signal node within a controlled crossing's reach (20.6 m: UK mappers put one each side of a signal crossing) is that crossing's; one with no junction near marks nothing |
| zebra | 1048 (stripes), 1003.1, 1001.3 | 0.6 m stripes 1.2 m apart across a 3 m crossing; give way 1.1 m before; 8 zig-zags of 2 m on each approach at both kerbs and the centre, each 500 mm across the 100 mm line's outer edges, their outer edge 250 mm from the kerb (the standard: Pedestrian Crossing Regulations 1997 schedule 1 diagram 1, carried on by TSRGD 2016; 0.12 drew 340 mm, which read as cracks from the saddle); Belisha beacon points on the footway 0.55 m behind each kerb at each end of the crossing (Marker3D `Belisha_*`, group `belisha_beacon`, for street dressing; no model yet) | OSM `crossing=zebra` |
| signal crossing | 1055.1, 1001, 1001.3 | studs as broken lines; stop lines; zig-zags only at a stand-alone crossing (a Pelican, Puffin or Toucan: no other carriageway within 15 m along the road, `RoadMarkings.JunctionCrossingM`); a signal junction's crossings have stop lines and studs, and the centre and kerbside lines run up to the stop lines. Every controlled area (zebras too) ends short of a side road's mouth (two marks or none), and two crossings' areas that meet run on as one zig-zag between them, laid once in step (Traffic Signs Manual chapter 5; 0.13-0.16 laid them at junctions too and twice where areas overlapped, the "jagged lines" of the 0.15 review). How far the street runs clear of another road comes with each crossing from worldbuild (markings.json `clear`, over the whole OSM road set; driveways and cycle tracks are no junctions), so every chunk a street crosses lays the same marks; a car-free track (Park Lane's, Constitution Hill's) has none | OSM `crossing=traffic_signals` |
| cycle crossing | elephant footprints | 0.5 m squares at 1 m | OSM marked cycle crossings |
| LOOK RIGHT / LOOK LEFT | legend | 2.4 x 0.6 m at each kerb, read from the kerb; LOOK LEFT at a one-way's far kerb | zebra and signal crossings |
| double / single yellow, red route | 1018.1, 1017 | 100 mm lines 0.25 m and 0.45 m from the kerb | OSM `parking:*:restriction` no_parking / no_stopping, `parking:*=no`; the town streets (Baker Street, Oxford Street ...) where OSM is silent |
| parking bay | 1028.4 | 2 m wide, end ticks | OSM `parking:*=lane` |
| bus lane | 1049 line, legend, red surfacing | 3 m red lane, 250 mm line, BUS LANE every 150 m | OSM `busway:*=lane`, and the lanes scheme: `psv:lanes`/`bus:lanes` designated in a direction's first lane, `lanes:psv`/`lanes:bus` (with `:forward`/`:backward`) |
| cycle lane | 1049, 1057 | 1.5 m, 150 mm line, symbol every 100 m | OSM `cycleway:*=lane` |
| lane arrows | 1038, 1039 | 4 x 1 m, 10 m and 32 m before the end | OSM `turn:lanes` |
| yellow box | 1043 | border and diagonals 2 m apart | OSM `junction=yellow_box` (none mapped in london_p1 today) |

| edge line | 1012.1 | 100 mm solid, 0.225 m in from the kerb face, cut at crossings, zig-zags and junction mouths | the Royal Parks' roads and tracks (`RoadMarkings.ParkRoad`: The Mall, Constitution Hill, Queen's Gardens, Spur Road, the Outer Circle, the Carriage Drives, Serpentine Road, the Wellington Arch track), on kerbs with no yellow, red, bay, bus or cycle line, as the concepts show |

London's town streets take no edge lines: their kerbs carry yellow lines or bays instead. Markings are flat
(6 mm over the road) in one mesh per chunk (`Road_Marks_<chunk>`). The lane check does not count that mesh as ground
(`LaneCheck.Ground` leaves `Road_Marks_` out): it also carries the granite kerbs, which stand like any prop, while the paint lies flat
under the corridor's floor and so never counts as an obstacle. Where two
carriageways overlap, the busier one owns the paint; the next OSM way of the same street is neither a junction nor an overlap.

## 5. Kerbs and tactile paving (B5)

Granite kerbs swept along every carriageway edge (the 0.19 m section of `tools/assets/urban.py` `kerb()`), 100 mm upstand (under the lane
corridor's 150 mm floor), each 1.8 m stone a slightly different tone, the back dropping to the terrain but never more than 0.35 m
below the kerb top (on a bridge deck over a lake or a railway the kerb is a stone, not a wall). They stop where another
carriageway is and where an authored landmark (the Palace kit's kerbs, the arches, the monuments) has its own. At every OSM crossing the
kerb drops to 20 mm over 3.2 m with 1 m ramps, and blister paving lies behind it on the footway: red and 1.2 m deep at controlled crossings
(zebra, signals), buff and 0.8 m at the rest (DfT guidance on tactile paving). Corduroy is not laid: it marks steps, level crossings and
shared-route ends, none of which meet these kerb lines.

## 6. Result against the target

The same boxes on our captures (1920 x 1080, Forward+, High, golden hour; `.superpowers/sdd/track-ground/evidence/final/`):

| surface | concept sunlit / shade | 0.11 | now |
|---|---|---|---|
| asphalt, Baker Street shade | #5c5b6f | #0c1b39 (navy) | #544e60 |
| asphalt, Oxford Street sun / shade | #8b7981 / #5c5b6f | #7b6b62 / #0b1a37 | #9b7f74 / #514c5d |
| red asphalt, Constitution Hill sun / shade | #9f6265 / #68464f | grey track: navy #0c1a38 in shade | #b77b6a / #683a4a |
| pavement shade (Baker Street, high-street flags) | #766a78 | #57545d | #8c8183 |
| grass sun | #b4cb15 | #bec444 | #bacd2f |

The shaded asphalt moved from navy to the concept's grey (within about 8 levels of 255 per channel); the red road is a plum in shade
like the concept's, its sunlit side still a little brighter and warmer (the warm sun); the flags no longer clip and show their joints; the
grass keeps its saturated sunlit green. Concept | 0.11 | now sheets for the ten viewpoints: `.superpowers/sdd/track-ground/evidence/sheets/`.
