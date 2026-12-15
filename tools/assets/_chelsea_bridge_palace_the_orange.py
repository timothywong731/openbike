"""The Orange, 37 Pimlico Road, on Orange Square (Grade II, Historic England list entry 1226938; OSM osm-147249462).

A cream-painted stucco corner pub of four storeys: a pub front of large windows between pilasters under a fascia, hanging lanterns on
brackets, a corner door on the chamfer, sash windows with moulded surrounds (first-floor hoods on small brackets, sills and glazing
bars), a stucco band, a deep cornice and a plain parapet with a stack or two. Recognition cues from the list entry and look-only
open photographs (Geograph and Wikimedia Commons views of the Pimlico Road corner), not traced or measured; Street View consulted
for comparison only. Heights from chelsea_bridge_palace_survey.json (EA 1 m LiDAR): eaves 19.2 OD, top 21.0 (the stacks).
Ground: the survey's single ground (6.36) suits the street fronts (DTM 6.56-6.86), but the west flank falls from 6.3 to 4.7 and the
back rises from 4.8 to 6.6, so those walls stand on the stucco block down to the lowest ground (the plinth course) and their ground-floor
door and sashes are set on the local DTM, not on g. The chamfer's short V1-V2 stripe (0.74 m) gets only a fascia, no openings.
No pub name anywhere: the fascia and lantern panes are plain coloured facets. Built by chelsea_bridge_palace_landmarks.py.
"""
NAME = "the-orange"
INSCRIPTIONS = []   # the pub's name is never lettered
PALETTE = {"orange-stucco": "e9dcb8", "orange-green": "2e4a3b", "orange-lamp": "f1c768"}


def build(p):
    from civic import opening, wall
    from city_landmarks import box, prism
    from urban import KitMesh
    from _barnes_sun_inn_barnes import offset

    m = KitMesh()
    g, base, top = p["ground"], p["ground_min"] - .25, p["top"]
    V = [tuple(q) for q in p["outline"]]
    off = lambda d: offset(V, [d] * len(V))
    EAVES = p["eaves"] - g            # cornice top over the ground
    PAR = EAVES + 1.0                 # parapet top

    # The body: stucco block, plinth, stucco band over the pub front, cornice, parapet
    prism(m, V, base, g + PAR, "orange-stucco")
    prism(m, off(-.12), base + .05, g + .7, "white")                           # the plinth course
    prism(m, off(-.1), g + 3.95, g + 4.3, "white")                        # the band over the pub front
    prism(m, off(-.2), g + EAVES - .75, g + EAVES - .3, "white")          # cornice: corbel
    prism(m, off(-.35), g + EAVES - .35, g + EAVES, "white")               # cornice: projecting cap
    prism(m, off(-.1), g + PAR - .05, g + PAR + .15, "white")                 # coping

    def sash(x, z, w, h, hood=False):
        opening(m, x, 0, z, w, h, "glass", trim="white")
        box(m, x - .02, x + .02, -.1, -.05, z + .1, z + h - .1, "white")             # meeting stile
        box(m, x - w / 2 + .1, x + w / 2 - .1, -.11, -.05, z + h * .55, z + h * .55 + .06, "white")   # meeting rail
        box(m, x - w / 2 - .12, x + w / 2 + .12, -.2, .06, z - .1, z - .02, "white")  # sill
        if hood:
            box(m, x - w / 2 - .22, x + w / 2 + .22, -.3, .06, z + h + .12, z + h + .28, "white")
            for s in (-1, 1):
                box(m, x + s * (w / 2 + .1) - .06, x + s * (w / 2 + .1) + .06, -.2, -.02, z + h - .1, z + h + .2, "white")

    def uppers(w, bays):
        for x in bays:
            sash(x, g + 4.75, 1.05, 2.25, hood=True)
            sash(x, g + 7.75, 1.0, 2.0)
            sash(x, g + 10.35, .95, 1.75)

    def pub_front(w, door=None, lamps=True):
        """Large windows between pilasters on a stall riser, under a fascia; an optional door bay; lanterns on brackets."""
        n = max(2, round(w / 2.7))
        s = w / n
        box(m, -w / 2 - .03, w / 2 + .03, -.17, .06, g, g + .9, "orange-green")                       # stall riser
        box(m, -w / 2 - .03, w / 2 + .03, -.25, .06, g + 3.15, g + 3.93, "orange-green")               # fascia (unlettered)
        box(m, -w / 2 - .04, w / 2 + .04, -.32, .07, g + 3.9, g + 4.05, "white")
        for i in range(n + 1):
            x = -w / 2 + i * s
            box(m, max(x - .2, -w / 2 - .03), min(x + .2, w / 2 + .03), -.28, .06, g + .8, g + 3.2, "white")
        for i in range(n):
            x = -w / 2 + (i + .5) * s
            if i == door:
                opening(m, x, -.02, g + .1, s - .8, 2.7, "black", trim="white")
                box(m, x - (s - .8) / 2, x + (s - .8) / 2, -.1, .06, g + 2.85, g + 3.1, "glass")   # fanlight
            else:
                opening(m, x, -.02, g + .95, s - .7, 2.05, "glass", trim="white")
                box(m, x - .02, x + .02, -.1, -.07, g + 1.05, g + 2.9, "white")
            if lamps and i != door:
                bx = -w / 2 + i * s
                box(m, bx - .02, bx + .02, -.75, -.25, g + 3.0, g + 3.06, "black")         # bracket
                prism(m, [(bx - .13, -.88), (bx + .13, -.88), (bx + .13, -.62), (bx - .13, -.62)], g + 2.55, g + 2.95, "orange-lamp")
                prism(m, [(bx - .17, -.92), (bx + .17, -.92), (bx + .17, -.58), (bx - .17, -.58)], g + 2.9, g + 3.05, "black")

    # The two street fronts: Pimlico Road along the long front (V3-V4), the east front (V0-V1, facing St Barnabas Street) beside the corner
    with wall(m, V[3], V[4]) as w:
        pub_front(w, door=1)
        uppers(w, [-w / 2 + (i + .5) * (w / 5) for i in range(5)])
    with wall(m, V[0], V[1]) as w:
        pub_front(w, door=0)
        uppers(w, [-w / 2 + (i + .5) * (w / 3) for i in range(3)])
    # The chamfered corner: a splayed door under a hood, a sash over it
    with wall(m, V[2], V[3]) as w:
        opening(m, 0, -.02, g + .1, 1.0, 2.7, "black", trim="white")
        box(m, -.55, .55, -.5, .06, g + 3.0, g + 3.15, "white")
        sash(0, g + 4.75, .9, 2.25, hood=True)
        sash(0, g + 7.75, .9, 2.0)
        sash(0, g + 10.35, .85, 1.75)
    with wall(m, V[1], V[2]) as w:
        box(m, -w / 2 - .03, w / 2 + .03, -.15, .06, g + 3.15, g + 3.93, "orange-green")
    # The west flank and the back stand on falling ground (EA DTM at 10/50/90 % along each edge); their ground-floor openings follow it
    def dtm(samples, x, w):
        t = x / w + .5
        (t0, h0), (t1, h1) = (samples[0], samples[1]) if t < .5 else (samples[1], samples[2])
        return h0 + (h1 - h0) * (t - t0) / (t1 - t0)   # linear, extrapolated past the 10 % and 90 % samples

    FLANK = [(.1, 6.32), (.5, 5.40), (.9, 4.71)]   # V4 -> V5
    BACK = [(.1, 4.76), (.5, 5.55), (.9, 6.63)]     # V5 -> V0
    with wall(m, V[4], V[5]) as w:
        uppers(w, [-w / 2 + (i + .5) * (w / 3) for i in range(3)])
        dx = -w / 2 + .1 * w + .2                     # the side door at the high (V4) end, on the ground there
        opening(m, dx, -.02, dtm(FLANK, dx, w) + .1, 1.1, 2.6, "black", trim="white")
        box(m, dx - .8, dx + .8, -.9, .06, dtm(FLANK, dx, w) - .2, dtm(FLANK, dx, w) + .05, "white")   # a step
        for x in (w / 6, w / 3 + .8):
            sash(x, dtm(FLANK, x, w) + 1.3, 1.0, 1.7)
    with wall(m, V[5], V[0]) as w:
        for i in range(6):
            x = -w / 2 + (i + .5) * (w / 6)
            sash(x, dtm(BACK, x, w) + 1.3, .95, 1.7)
            for z, h in ((g + 4.75, 2.25), (g + 7.75, 2.0), (g + 10.35, 1.75)):
                sash(x, z, .95, h)

    # Stacks on the party wall to the survey top
    for x, y in ((-5.2, -1.0), (-1.5, -1.0)):
        box(m, x - .55, x + .55, y - .35, y + .35, g + PAR, top - .15, "orange-stucco")
        box(m, x - .65, x + .65, y - .45, y + .45, top - .2, top, "white")
    return m
