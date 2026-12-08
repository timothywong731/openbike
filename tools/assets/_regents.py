"""Regent's Park (M11, delivery plan E6): what tools/assets/_regents_survey.py measures and tools/assets/regents.py builds. Data only.

Each terrace is a Nash palace front assembled from one kit (regents.py) on its OSM footprint (ODbL), its heights from the EA LiDAR
1 m DSM/DTM (OGL v3, measured by _regents_survey.py into regents_survey.json). A terrace is one or more blocks (parts), each the union
of its OSM ways, listed in order along the front. "front": the compass bearing the park front faces (the footprint edges facing within
60 degrees of it are dressed), or "toward": a point the front faces (Park Crescent's circus). The composition of each front follows
its Historic England list entry (content/landmarks/SOURCES.md, "Regent's Park terraces"), read through the British Listed Buildings
mirror; Wikimedia Commons and Geograph photographs were looked at only, never traced.

Kit vocabulary, per part:
- storeys: storeys below the main cornice, the ground floor (podium) included.
- ground: "rusticated" (channelled), "loggia" (a Greek Doric colonnade screening the ground floor, balustraded on top), "arcade"
  (a segmental arcaded loggia), "colonnade" (coupled Ionic columns on square plinths, balustraded: Park Crescent), "engaged" (engaged
  Ionic columns: Ulster Terrace), "plain" (a stucco ground floor under a string course: Doric Villa).
- ground_heads: "arched" gives the front's ground-floor windows semicircular heads (21-22 York Terrace East); door_heads: "arched"
  gives its front doors semicircular fanlights in round-headed architraves (Ulster Terrace).
- balcony: a continuous cast-iron balcony at the first floor.  attic: "mansard" (slate), "storey" (stucco, arched windows) or
  "none" (a blocking course before a low roof: Doric Villa).
- per terrace, from its list entry: dormers (on the mansard, one over each front window, behind the parapet), doors (a front door
  with its fanlight, hood and steps at the first window of each house), railings (cast-iron area railings along the front, or in a
  colonnade's intercolumniations), links (Chester Terrace's thin triumphal arches from an end pavilion across its private road to
  the main block: (pavilion part, block part)).
- features, each centred at a fraction "at" of the part's front with a width "w" in metres:
  portico (giant columns on the podium, free-standing "free" or attached, "cols" of them, the entablature breaking forward,
  "pediment", "statues" on it, "full": its columns rise from the ground floor, as Doric Villa's), pilasters (giant pilasters, "n" of
  them), pavilion (giant pilasters paired at the angles under a raised attic block, "pediment" optional; "pilasters": False for a plain
  advanced block under its attic, as Park Square's).
- arches: triumphal arch screens joining consecutive parts (Chester and Cumberland Terraces).
- order: the giant order (corinthian unless named); batch: descriptive only (the east/south/west group); not used for merging.
- domes: Sussex Place's pointed domes over its canted bay-turrets, where the DSM peaks.
"""
import json
from pathlib import Path

TERRACES = [
    # Cumberland Terrace (NHLE 1067386, Nash and J Thomson, c.1827): three blocks joined by triumphal arches (an archway flanked by
    # paired Ionic columns). The central block: a giant Ionic decastyle portico on the rusticated podium, pediment with allegorical
    # figures and figurative acroteria, Ionic pilasters through the upper floors of the eleven-bay flanks, end bays as pavilions,
    # first-floor cast-iron balcony, balustraded parapet with vases and statues. The outer blocks: eleven bays, pilastered porticoes.
    # Cumberland Place (way 211683015) closes the run to the south. Square-headed doorways with patterned fanlights, cast-iron railings
    # with tasselled spearhead finials to the areas; the entry names slated roofs, no dormers.
    dict(name="cumberland-terrace", batch="east", order="ionic", front=251, doors=True, railings=True, parts=[
        dict(ways=[211683015], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="pilasters", at=.5, w=12, n=4)]),
        dict(ways=[26710189], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=.1, w=7, cols=4, free=False), dict(kind="portico", at=.9, w=7, cols=4, free=False)]),
        dict(ways=[26709978], storeys=3, ground="rusticated", balcony=True, attic="mansard", statues=True,
             features=[dict(kind="portico", at=.5, w=40, cols=10, free=True, pediment=True, statues=3),
                       dict(kind="pilasters", at=.2, w=24, n=7), dict(kind="pilasters", at=.8, w=24, n=7),
                       dict(kind="pavilion", at=.03, w=7), dict(kind="pavilion", at=.97, w=7)]),
        dict(ways=[26710186], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=.12, w=7, cols=4, free=False), dict(kind="portico", at=.88, w=7, cols=4, free=False)]),
    ], arches=[(1, 2), (2, 3)]),
    # Chester Terrace (NHLE 1271885, Nash, c.1825): the longest unbroken front, about 280 m, its bays A-B-C-B-A-B-C-B-A: A, eight
    # free-standing fluted Corinthian columns; C, slightly advanced, six attached Corinthian columns under a pediment; B between,
    # round-arched ground floor, continuous cast-iron balcony. End pavilions (paired Corinthian columns at the angles, Corinthian
    # pilasters) linked by thin triumphal arches (a round-arched carriageway between footways, attached Corinthian columns on the inner
    # face, pilasters and the inscribed panel on the outer, left plain here). The pavilions stand forward of the main block across its
    # private road; the arches span the road near each pavilion's inner end, where the DSM stands 13-17 m over it (0.16: seen from the
    # Outer Circle at both ends). Slate mansard roofs with attic dormers; doorways with panelled doors and fanlights; railings to areas.
    dict(name="chester-terrace", batch="east", front=267, dormers=True, doors=True, railings=True, links=[(0, 1), (2, 1)], parts=[
        dict(ways=[211683761, 1393247041], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="pavilion", at=.5, w=12)]),
        dict(ways=[26709927], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=f, w=19, cols=8, free=True) for f in (.04, .5, .96)]
                      + [dict(kind="portico", at=f, w=14, cols=6, free=False, pediment=True) for f in (.27, .73)]),
        dict(ways=[211683014], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="pavilion", at=.5, w=12)]),
    ]),
    # Cambridge Terrace (NHLE 1244296, Nash, 1825): a 26-window range, rusticated ground floor, projecting bays with paired Doric
    # porches carrying a first-floor balustrade, pilaster strips through the upper floors, continuous cast-iron balcony, dentil cornice
    # over the third floor, slated mansard roof with dormers, panelled doors with overlights, railings to the areas.
    dict(name="cambridge-terrace", batch="east", front=267, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[634233417, 634233418, 634233419, 634233420, 634233421, 634233422, 634233423], storeys=4, ground="rusticated",
             balcony=True, attic="mansard",
             features=[dict(kind="pilasters", at=f, w=7, n=2) for f in (.08, .5, .92)]),
    ]),
    # Gloucester Gate (Nos 2-11, NHLE 1078322, Grade I, Nash and J J Scoles, 1827): rusticated ground floor, a hexastyle Ionic portico
    # on No 6 under a pediment, the end houses advanced under their attics (their tetrastyle porticoes are simplified to pavilions),
    # a balustraded parapet screening the dormers of slate mansards, doorways with fanlights, railings with pineapple finials to areas.
    dict(name="gloucester-gate", batch="east", order="ionic", front=251, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[211497181], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=.5, w=22, cols=6, free=False, pediment=True),
                       dict(kind="pavilion", at=.06, w=10), dict(kind="pavilion", at=.94, w=10)]),
    ]),
    # Park Crescent (NHLE 1225956, Nash, 1812-21): coupled Ionic columns on square plinths across the front, a balustraded terrace on
    # the entablature, three windows a house, four storeys with the attic, slightly advanced terminal pavilions. Its two quadrants,
    # either side of the gap Park Crescent's road leaves for Park Square, are two GLBs. Recessed doorways in the channelled ground
    # floor, spearhead area railings in the intercolumniations; no dormers (an attic storey).
    dict(name="park-crescent-west", batch="south", toward=(528655, 182120), doors=True, railings=True, parts=[
        dict(ways=[191755837, 80888194, 191755887], storeys=3, ground="colonnade", balcony=False, attic="storey",
             features=[dict(kind="pavilion", at=.03, w=9), dict(kind="pavilion", at=.97, w=9)]),
    ]),
    dict(name="park-crescent-east", batch="south", toward=(528655, 182120), doors=True, railings=True, parts=[
        dict(ways=[107176545], storeys=3, ground="colonnade", balcony=False, attic="storey",
             features=[dict(kind="pavilion", at=.03, w=9), dict(kind="pavilion", at=.97, w=9)]),
    ]),
    # Park Square West (NHLE 1265975, Nos 1-12, Nash, 1823-25), the mirror of Park Square East across the square: an engaged Ionic
    # colonnade framing the ground floor's doors and windows, arcaded first-floor windows, the end and centre blocks advanced and
    # four storeys with their attic (the centre seven windows, the ends three), dormered slate mansards between them behind
    # balustraded parapets, panelled doors up flights of steps under loop-patterned fanlights, Grecian spearhead area railings. Its
    # front faces the square's garden; OSM draws it house by house (No 1 to No 11).
    dict(name="park-square-west", batch="south", order="ionic", front=78, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[683993586, 683993585, 683993584, 683993583, 683993582, 683993581, 683993580, 683993579, 683993578, 683993577,
                   683993576], storeys=3, ground="engaged", balcony=False, attic="mansard",
             features=[dict(kind="pavilion", at=f, w=w, pilasters=False) for f, w in ((.04, 8), (.5, 18), (.96, 8))]),
    ]),
    # Park Square East (NHLE 1322054, Nos 13-24, Nash, c.1823-25): the same composition, three windows at each end and a centre of
    # seven advanced to four storeys, an attached Ionic order on the ground floor under a continuous cast-iron balcony, dentil
    # cornice, balustraded parapets screening slated mansards with dormers, square-headed doorways with patterned fanlights,
    # cast-iron area railings with urn finials. OSM draws it house by house (No 13 to the south end); No 12's outline (way
    # 129373081) stands apart in the garden, outside the listed terrace: a single-storey garden office (LODGES).
    dict(name="park-square-east", batch="south", order="ionic", front=258, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[672994211, 673507810, 673507809, 673507808, 673507807, 673507806, 673507805], storeys=3, ground="engaged",
             balcony=True, attic="mansard",
             features=[dict(kind="pavilion", at=f, w=w, pilasters=False) for f, w in ((.04, 8), (.5, 18), (.96, 8))]),
    ]),
    # St Andrew's Place (NHLE 1246155, Nos 1-8, Nash, c.1823): Park Square East's north return, No 1 part of its No 13. As Ulster
    # Terrace: an attached Ionic order on the arcaded ground floor, paired bows at each end (the OSM outline draws them), dentil
    # cornice and balustraded parapet before a slate mansard with dormers, doorways with cornice heads and fanlights, cast-iron
    # railings. It faces north across St Andrew's Place.
    dict(name="st-andrews-place", batch="south", front=342, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[672994228, 672994227, 672994226, 672994225, 672994224, 672994223, 672994222, 672994220], storeys=3,
             ground="engaged", balcony=False, attic="mansard", features=[]),
    ]),
    # Ulster Terrace (NHLE 1357331, Nash, c.1824): an engaged Ionic colonnade on the ground floor as Park Crescent's, three-storey
    # bows on the end pairs (the OSM outline draws them), a balustraded parapet screening the dormers of its slate mansard,
    # "semicircular arched doorways" in the colonnade, Grecian cast-iron area railings.
    dict(name="ulster-terrace", batch="south", front=355, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[502371367], storeys=3, ground="engaged", balcony=False, attic="mansard", door_heads="arched", features=[]),
    ]),
    # York Terrace East and West (NHLE 1066044, 1066047, Nash, c.1821-26): a Greek Doric colonnaded loggia with a balustraded balcony
    # parapet, a pedimented hexastyle centre portico, five-window end pavilions with a giant Ionic order in antis, four storeys with
    # the attic (arched windows between pilaster strips), entrances at the rear so the park front is all palace.
    dict(name="york-terrace-east", batch="south", order="ionic", front=345, parts=[
        dict(ways=[226881884], storeys=3, ground="loggia", balcony=False, attic="storey",
             features=[dict(kind="portico", at=.5, w=16, cols=6, free=False, pediment=True),
                       dict(kind="portico", at=.05, w=13, cols=4, free=False), dict(kind="portico", at=.83, w=13, cols=4, free=False)]),
    ]),
    # Doric Villa (19 and 20 York Terrace East, NHLE 1357399, Grade I, Nash c.1826; OSM ways 226881887 and 875242362): a semi-detached
    # pair as one villa, two storeys, its centre fronted by an engaged Greek Doric pedimented portico, recessed one-window wings
    # under a cornice and blocking course, stucco, slate roof. 23 m from the Outer Circle.
    dict(name="doric-villa", batch="south", order="doric", front=345, parts=[
        dict(ways=[226881887, 875242362], storeys=2, ground="plain", balcony=False, attic="none",
             features=[dict(kind="portico", at=.5, w=9, cols=4, free=False, pediment=True, full=True)]),
    ]),
    # 21 and 22 York Terrace East (NHLE 1066045, Grade II: an exact facsimile, rebuilt after war damage, of Nash's c.1821 design; OSM
    # way 684220962): four storeys with the attic, channelled stucco, semicircular-arched ground floor windows, a two-storey central
    # giant portico of attached Corinthian columns, the principal modillion cornice over the second floor, an attic cornice and
    # blocking course. Its park front is all windows (the entrances are behind, as York Terrace's).
    dict(name="york-terrace-east-21-22", batch="south", front=345, parts=[
        dict(ways=[684220962], storeys=3, ground="rusticated", balcony=False, attic="storey", ground_heads="arched",
             features=[dict(kind="portico", at=.5, w=8, cols=4, free=False)]),
    ]),
    dict(name="york-terrace-west", batch="west", order="ionic", front=345, parts=[
        dict(ways=[684695070, 538733627, 684695069, 684695072], storeys=3, ground="loggia", balcony=False, attic="storey",
             features=[dict(kind="portico", at=.5, w=16, cols=6, free=False, pediment=True),
                       dict(kind="portico", at=.16, w=13, cols=4, free=False), dict(kind="portico", at=.95, w=13, cols=4, free=False)]),
    ]),
    # Cornwall Terrace (NHLE 1356971, Decimus Burton under Nash, 1821-23): channelled ground floor, a giant hexastyle Corinthian
    # portico at the centre with its pediment against the attic, tetrastyle porticoes on the end pavilions, first-floor cast-iron
    # balcony, balustraded parapets screening the dormers of the mansards, a two-storey bow on No. 1's north return (the OSM outline
    # draws it), square-headed doorways in the channelled ground floor, spearhead area railings.
    dict(name="cornwall-terrace", batch="west", front=35, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[438285386], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=.5, w=15, cols=6, free=True, pediment=True),
                       dict(kind="portico", at=.12, w=10, cols=4, free=True, pediment=True),
                       dict(kind="portico", at=.88, w=10, cols=4, free=True, pediment=True)]),
    ]),
    # Clarence Terrace (NHLE 1357311, Decimus Burton under Nash, 1823, rebuilt 1965): a 15-window main range with a hexastyle giant
    # Corinthian portico and shallow pediment, links set back behind screens of giant paired Ionic columns, advanced pavilions with
    # giant Corinthian pilasters paired at the angles, channelled podium, balustraded parapet, dormered slate mansards, doorways to
    # the portico's podium, tasselled spearhead area railings.
    dict(name="clarence-terrace", batch="west", front=60, dormers=True, doors=True, railings=True, parts=[
        dict(ways=[684901993], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=.5, w=14, cols=6, free=True, pediment=True),
                       dict(kind="portico", at=.22, w=8, cols=4, free=True), dict(kind="portico", at=.78, w=8, cols=4, free=True),
                       dict(kind="pavilion", at=.05, w=9), dict(kind="pavilion", at=.95, w=9)]),
    ]),
    # Sussex Place (NHLE 1264092, Nash, 1822-23): a segmental arcaded loggia-podium with a balustraded parapet, a giant Corinthian
    # colonnade across the front, a pedimented six-bay centre, curved quadrants ending in canted bay-turrets under spike-finialed
    # pointed domes, the attic set back behind the balustrade.
    dict(name="sussex-place", batch="west", front=45, domes=True, parts=[
        dict(ways=[8076186], storeys=3, ground="arcade", balcony=False, attic="storey",
             features=[dict(kind="portico", at=.5, w=16, cols=6, free=False, pediment=True),
                       dict(kind="pilasters", at=.27, w=28, n=9), dict(kind="pilasters", at=.73, w=28, n=9)]),
    ]),
    # Hanover Terrace (NHLE 1279085, Nash, 1822-23): a segmental arcaded, rusticated loggia with a Grecian cast-iron balustrade, a
    # hexastyle pedimented Roman Doric centre portico with a high-relief tympanum and three acroteria statues, tetrastyle porticoes
    # on the terminal pavilions, pedimented first-floor windows, dormers behind the blocking course, doorways in the loggia (its
    # Grecian cast-iron balustrade stands on the loggia: no area railings).
    dict(name="hanover-terrace", batch="west", order="doric", front=45, dormers=True, doors=True, parts=[
        dict(ways=[684940107], storeys=3, ground="arcade", balcony=False, attic="mansard", hoods="pediment",
             features=[dict(kind="portico", at=.5, w=15, cols=6, free=False, pediment=True, statues=3),
                       dict(kind="portico", at=.07, w=10, cols=4, free=False, pediment=True, statues=3),
                       dict(kind="portico", at=.93, w=10, cols=4, free=False, pediment=True, statues=3)]),
    ]),
]

# The park lodges at its gates, on their OSM footprints, and No 12 Park Square East's garden office. A lodge is one or more outlines
# (OSM ways) under one set of heights, one tall storey with full-height sashes from the sill to under the cornice. "arched": their
# sashes are round-headed (the list entries' semicircular or round-arched windows). "bays": windows a side (default one every
# 2.6 m). "roof_over": its roof is measured on the DSM points standing this far over the ground only (its outlines overhang the
# lawn: No 1's eastern half reads 0-3 m). "under_canopy": its own low roof shows between the branches (the DSM's low quartile).
# "storeys": 2 builds the two-storey lodge (regents.lodge2) at fixed heights, its LiDAR being canopy; "blind": the bearing its
# blind first-floor windows face (the two faces turned most nearly that way).
LODGES = [
    # Clarence Gate Lodge (NHLE 1291503): one storey, three windows wide, semicircular glazing-bar sashes recessed for one order.
    dict(name="clarence-gate-lodge", batch="west", ways=[684901994], arched=True),
    # Hanover Gate Lodge (NHLE 1066689, Nash c.1822-23, on the island between the arms of Hanover Gate): two storeys, square with
    # chamfered corners, a doorway and one window to each face (two of the windows blind), the ground floor channelled, its corners
    # built out into semicircular-arched niches, pairs of scrolled consoles on a blocking course under the first floor, a dentil
    # cornice, a leaded pyramidal roof to an octagonal central stack. The list entry's two storeys stand over OSM's building:levels
    # 1, as Gloucester Gate Lodge's entry stands over OSM's 2. Its LiDAR is canopy, so the heights are chosen: the ground storey to
    # its blocking course as tall as Clarence Gate Lodge's measured storey (4.6 m), a lower first storey, eaves at 7.5 m (under the
    # canopy's 7.75 m). The entry does not say which windows are blind: the two turned most nearly east, into the park, are; the
    # glazed ones look west over Park Road and north up it, the public approach.
    dict(name="hanover-gate-lodge", batch="west", ways=[684995188], storeys=2, blind=90),
    # Gloucester Gate Lodge (NHLE 1078330; OSM addr:housename, Nos 1-3), on the park side of Gloucester Gate: three outlines, 14-17 m
    # from the Outer Circle and 16 m north of the gate's barrier. The entry: single storey, a round-arched sash in each bay, rusticated
    # stucco, a Doric entablature; its LiDAR eaves at 5.4 m fit one lofty storey (OSM's building:levels 2 does not).
    dict(name="gloucester-gate-lodge", batch="east", ways=[129375938, 211496378, 211496377], roof_over=2.0, arched=True),
    # No 12 Park Square East (OSM way 129373081), a small office standing apart in the square's garden, outside the listed terrace:
    # one storey under a flat roof and parapet, its roof 3.2 m over the ground between the branches over it (the DSM's low
    # quartile; its median 4.9 m is the stack and the canopy), plain sashes.
    dict(name="park-square-garden-office", batch="south", ways=[129373081], under_canopy=True),
]

# Gate piers stand where the network's barriers close a side street named "... Gate" (worldbuild.chunks.barriers) inside this box:
# (e0, n0, e1, n1), BNG. Its one source is game/assets/manifest/regents.json's "park", which RegentsSet (C#) parses; regents.py's
# manifest() writes it back unchanged.
_MANIFEST = Path(__file__).resolve().parents[2] / "game/assets/manifest/regents.json"
PARK = tuple(json.loads(_MANIFEST.read_text(encoding="utf-8"))["park"][k] for k in ("e0", "n0", "e1", "n1"))
