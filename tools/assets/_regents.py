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
  Ionic columns: Ulster Terrace).
- balcony: a continuous cast-iron balcony at the first floor.  attic: "mansard" (slate, dormered) or "storey" (stucco, arched windows).
- features, each centred at a fraction "at" of the part's front with a width "w" in metres:
  portico (giant columns on the podium, free-standing "free" or attached, "cols" of them, the entablature breaking forward,
  "pediment", "statues" on it), pilasters (giant pilasters, "n" of them), pavilion (giant pilasters paired at the angles under a raised
  attic block, "pediment" optional).
- arches: triumphal arch screens joining consecutive parts (Chester and Cumberland Terraces).
- order: the giant order (corinthian unless named); batch: the mesh RegentsDressing merges the terrace into (one draw a batch).
- domes: Sussex Place's pointed domes over its canted bay-turrets, where the DSM peaks.
"""

TERRACES = [
    # Cumberland Terrace (NHLE 1067386, Nash and J Thomson, c.1827): three blocks joined by triumphal arches (an archway flanked by
    # paired Ionic columns). The central block: a giant Ionic decastyle portico on the rusticated podium, pediment with allegorical
    # figures and figurative acroteria, Ionic pilasters through the upper floors of the eleven-bay flanks, end bays as pavilions,
    # first-floor cast-iron balcony, balustraded parapet with vases and statues. The outer blocks: eleven bays, pilastered porticoes.
    # Cumberland Place (way 211683015) closes the run to the south.
    dict(name="cumberland-terrace", batch="east", order="ionic", front=251, parts=[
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
    # pilasters) linked by thin triumphal arches (a round-arched carriageway between footways, "Chester Terrace" on the panel). OSM draws
    # the end pavilions against the main block, the arches behind them (way 37281135, off the Outer Circle's view): not built here.
    dict(name="chester-terrace", batch="east", front=267, parts=[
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
    # over the third floor, slate mansard with dormers.
    dict(name="cambridge-terrace", batch="east", front=267, parts=[
        dict(ways=[634233417, 634233418, 634233419, 634233420, 634233421, 634233422, 634233423], storeys=4, ground="rusticated",
             balcony=True, attic="mansard",
             features=[dict(kind="pilasters", at=f, w=7, n=2) for f in (.08, .5, .92)]),
    ]),
    # Gloucester Gate (Nos 2-11, Nash and J J Scoles, 1827): its own list entry was not reachable; the front follows the park's
    # register (NHLE 1000246) and the set's vocabulary: rusticated podium, a giant Ionic centre under a pediment, pilastered ends.
    dict(name="gloucester-gate", batch="east", order="ionic", front=251, parts=[
        dict(ways=[211497181], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=.5, w=22, cols=6, free=False, pediment=True),
                       dict(kind="pavilion", at=.06, w=10), dict(kind="pavilion", at=.94, w=10)]),
    ]),
    # Park Crescent (NHLE 1225956, Nash, 1812-21): coupled Ionic columns on square plinths across the front, a balustraded terrace on
    # the entablature, three windows a house, four storeys with the attic, slightly advanced terminal pavilions. Its two quadrants,
    # either side of the gap Park Crescent's road leaves for Park Square, are two GLBs.
    dict(name="park-crescent-west", batch="south", toward=(528655, 182120), parts=[
        dict(ways=[191755837, 80888194, 191755887], storeys=3, ground="colonnade", balcony=False, attic="storey",
             features=[dict(kind="pavilion", at=.03, w=9), dict(kind="pavilion", at=.97, w=9)]),
    ]),
    dict(name="park-crescent-east", batch="south", toward=(528655, 182120), parts=[
        dict(ways=[107176545], storeys=3, ground="colonnade", balcony=False, attic="storey",
             features=[dict(kind="pavilion", at=.03, w=9), dict(kind="pavilion", at=.97, w=9)]),
    ]),
    # Ulster Terrace (NHLE 1357331, Nash, c.1824): an engaged Ionic colonnade on the ground floor as Park Crescent's, three-storey
    # bows on the end pairs (the OSM outline draws them), balustraded parapet screening the dormers.
    dict(name="ulster-terrace", batch="south", front=355, parts=[
        dict(ways=[502371367], storeys=3, ground="engaged", balcony=False, attic="mansard", features=[]),
    ]),
    # York Terrace East and West (NHLE 1066044, 1066047, Nash, c.1821-26): a Greek Doric colonnaded loggia with a balustraded balcony
    # parapet, a pedimented hexastyle centre portico, five-window end pavilions with a giant Ionic order in antis, four storeys with
    # the attic (arched windows between pilaster strips), entrances at the rear so the park front is all palace.
    dict(name="york-terrace-east", batch="south", order="ionic", front=345, parts=[
        dict(ways=[226881884], storeys=3, ground="loggia", balcony=False, attic="storey",
             features=[dict(kind="portico", at=.5, w=16, cols=6, free=False, pediment=True),
                       dict(kind="portico", at=.05, w=13, cols=4, free=False), dict(kind="portico", at=.83, w=13, cols=4, free=False)]),
    ]),
    dict(name="york-terrace-west", batch="west", order="ionic", front=345, parts=[
        dict(ways=[684695070, 538733627, 684695069, 684695072], storeys=3, ground="loggia", balcony=False, attic="storey",
             features=[dict(kind="portico", at=.5, w=16, cols=6, free=False, pediment=True),
                       dict(kind="portico", at=.16, w=13, cols=4, free=False), dict(kind="portico", at=.95, w=13, cols=4, free=False)]),
    ]),
    # Cornwall Terrace (NHLE 1356971, Decimus Burton under Nash, 1821-23): channelled ground floor, a giant hexastyle Corinthian
    # portico at the centre with its pediment against the attic, tetrastyle porticoes on the end pavilions, first-floor cast-iron
    # balcony, balustraded parapets screening the dormers, a two-storey bow on No. 1's north return (the OSM outline draws it).
    dict(name="cornwall-terrace", batch="west", front=35, parts=[
        dict(ways=[438285386], storeys=3, ground="rusticated", balcony=True, attic="mansard",
             features=[dict(kind="portico", at=.5, w=15, cols=6, free=True, pediment=True),
                       dict(kind="portico", at=.12, w=10, cols=4, free=True, pediment=True),
                       dict(kind="portico", at=.88, w=10, cols=4, free=True, pediment=True)]),
    ]),
    # Clarence Terrace (NHLE 1357311, Decimus Burton under Nash, 1823, rebuilt 1965): a 15-window main range with a hexastyle giant
    # Corinthian portico and shallow pediment, links set back behind screens of giant paired Ionic columns, advanced pavilions with
    # giant Corinthian pilasters paired at the angles, channelled podium, balustraded parapet, dormered mansards.
    dict(name="clarence-terrace", batch="west", front=60, parts=[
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
    # on the terminal pavilions, pedimented first-floor windows, dormers behind the blocking course.
    dict(name="hanover-terrace", batch="west", order="doric", front=45, parts=[
        dict(ways=[684940107], storeys=3, ground="arcade", balcony=False, attic="mansard", hoods="pediment",
             features=[dict(kind="portico", at=.5, w=15, cols=6, free=False, pediment=True, statues=3),
                       dict(kind="portico", at=.07, w=10, cols=4, free=False, pediment=True, statues=3),
                       dict(kind="portico", at=.93, w=10, cols=4, free=False, pediment=True, statues=3)]),
    ]),
]

# The park lodges at its gates, on their OSM footprints (Historic England: Clarence Gate Lodge, Grade II).
LODGES = [
    dict(name="clarence-gate-lodge", batch="west", ways=[684901994]),
    dict(name="hanover-gate-lodge", batch="west", ways=[684995188]),
]

# Gate piers stand where the network's barriers close a side street named "... Gate" (worldbuild.chunks.barriers) inside this box.
PARK = (527250.0, 182000.0, 528950.0, 183700.0)
