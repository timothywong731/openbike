"""The Sun Inn, Church Road, Barnes, on Barnes Green opposite the pond (Grade II, Historic England list entry 1261429; OSM osm-574526415).

The list entry: mid C18, altered; stuccoed brick, slated mansard roof, three windows wide, two storeys plus an attic storey, two
entrances to the centre, small-paned sashes. The route walk adds pavement tables and a clipped hedge in front. Proportions from the
list entry and look-only photographs (Geograph 1309214, CC BY-SA 2.0, not traced); heights from barnes_survey.json (EA 1 m LiDAR).
The DSM across the plan: the front edge at 11.0 m OD (the cornice, ground + 6.2), the steep slope to about 12.5, a flat hip to the
ridge at 13.4-14.0 m about 0.6 m behind the middle; the survey's eaves (its 60th percentile, 12.99) lands on that upper slope.
No pub name: the sign board is blank. Built by barnes_landmarks.py.
"""
import math

NAME = "sun-inn-barnes"
INSCRIPTIONS = []   # the list entry cites no inscription; a shop or brand name is never lettered
PALETTE = {"sun-stucco": "efe8d8", "sun-trim": "fbf8f0", "sun-slate": "5f5c66"}

FRONT, REAR, WEST = 3, 1, 2        # the outline's edges; the east end (0) abuts a low neighbour
CORNICE = 6.2                       # over the ground: the DSM's front edge
BREAK = 1.5                         # the mansard's steep slope, over the cornice
BAYS = (-4.0, 0.0, 4.0)             # the three windows, across the front from its middle


def offset(ring, ds):
    """A convex counter-clockwise ring with edge i (ring[i] to ring[i + 1]) moved ds[i] metres inward (negative: outward)."""
    lines = []
    for (x1, y1), (x2, y2), d in zip(ring, ring[1:] + ring[:1], ds):
        length = math.hypot(x2 - x1, y2 - y1)
        tx, ty = (x2 - x1) / length, (y2 - y1) / length
        lines.append(((x1 - ty * d, y1 + tx * d), (tx, ty)))
    out = []
    for ((px, py), (rx, ry)), ((qx, qy), (sx, sy)) in zip(lines[-1:] + lines[:-1], lines):
        u = ((qx - px) * sy - (qy - py) * sx) / (rx * sy - ry * sx)
        out.append((px + rx * u, py + ry * u))
    return out


def build(p):
    from civic import edges, opening, wall
    from city_landmarks import box, lathe, prism, solid
    from urban import KitMesh

    m = KitMesh()
    g, base, top = p["ground"], p["ground_min"] - .25, p["top"]
    eave = g + CORNICE
    ridge = top - .45                                    # the DSM's ridge cells; the chimney's cap is at the survey's top
    ring = [tuple(q) for q in p["outline"]]

    def sash(x, z, w, h):
        """A small-paned sash in wall coordinates: a trim surround, glass, three panes across and four up, a sill."""
        opening(m, x, 0, z, w, h, "glass", trim="sun-trim")
        a = w / 2 - min(.16, w * .095)
        for k in (-1, 1):
            box(m, x + k * a / 3 - .025, x + k * a / 3 + .025, -.115, -.045, z + .1, z + h - .1, "sun-trim")
        for k in (1, 2, 3):
            box(m, x - a, x + a, -.11, -.04, z + h * k / 4 - .025, z + h * k / 4 + .025, "sun-trim")
        box(m, x - w / 2 - .17, x + w / 2 + .17, -.33, .15, z - .14, z + .05, "sun-trim")

    # The body: a plinth, the stuccoed walls, a dark cornice band, the slated mansard hipped at both ends
    prism(m, offset(ring, [-.05] * 4), base, g + .4, "stone-dark")
    prism(m, ring, base + .02, eave - .1, "sun-stucco")
    prism(m, offset(ring, [-.25] * 4), eave - .4, eave, "iron")
    roof = [offset(ring, [-.12] * 4), offset(ring, [.38] * 4), offset(ring, [3.8, 2.71, 3.8, 3.82])]
    solid(m, [[(x, y, z) for x, y in r] for r, z in zip(roof, (eave - .05, eave + BREAK, ridge))], "sun-slate")

    for i, (a, b) in edges(ring):
        with wall(m, a, b) as w:
            if i == FRONT:
                for x in BAYS:
                    sash(x, g + 3.55, 1.1, 1.75)                                       # first floor
                    if x:
                        sash(x, g + .95, 1.2, 1.25)                                    # ground floor, either side of the doors
                        box(m, x - .75, x + .75, -.3, .1, g + 3.31, g + 3.39, "iron")   # the balconettes' ledges, rails, bars
                        box(m, x - .72, x + .72, -.3, -.26, g + 4.05, g + 4.1, "iron")
                        for k in range(7):
                            u = x - .66 + .22 * k
                            box(m, u - .015, u + .015, -.29, -.27, g + 3.38, g + 4.06, "iron")
                    # the attic: a dormer in the steep slope over each bay, its face over the wall's
                    box(m, x - .65, x + .65, -.02, 1.8, eave + .1, eave + 1.45, "sun-trim")
                    opening(m, x, -.02, eave + .35, .85, .9, "glass", trim="sun-trim")
                    box(m, x - .75, x + .75, -.12, 1.85, eave + 1.42, eave + 1.6, "sun-slate")
                for x in (-.85, .85):                                                  # the two entrances to the centre
                    opening(m, x, 0, g + .1, .95, 2.3, "black", trim="sun-trim")
                box(m, -1.6, 1.6, -.4, .1, base + .03, g + .12, "stone")                 # the step
                box(m, -2.0, 2.0, -.9, .05, g + 2.7, g + 2.85, "iron")                   # the flat canopy over both doors
                box(m, -3.05, -.95, -.07, .1, g + 3.75, g + 4.95, "gold")                # the blank sign board in its frame
                box(m, -2.95, -1.05, -.1, .08, g + 3.85, g + 4.85, "navy")
                box(m, w / 2 - .5, w / 2 - .02, -.1, .1, g + .3, eave - .3, "sun-stucco")  # the pier at the chimney end
            elif i == REAR:
                for x in (-2.5, 2.5):
                    sash(x, g + .95, 1.1, 1.5)
                    sash(x, g + 3.55, 1.1, 1.6)
            elif i == WEST:                                                            # toward Station Road
                sash(0, g + .95, 1.1, 1.5)
                sash(0, g + 3.55, 1.1, 1.6)

    # The chimney stack on the ridge's east end, two pots
    cx, cy = min(x for x, _ in ring) + 1.6, -.6
    box(m, cx - .55, cx + .55, cy - .4, cy + .4, ridge - 1.3, top - .12, "sun-stucco")
    box(m, cx - .65, cx + .65, cy - .5, cy + .5, top - .15, top, "sun-stucco")
    for dx in (-.25, .25):
        lathe(m, cx + dx, cy, [(top - .05, .14), (top + .45, .12)], "clay", 8)

    # The forecourt in front, to a clipped hedge either side of the path, with pavement tables and benches
    front = sum(y for x, y in ring if y > 0) / 2
    x0, x1 = min(x for x, _ in ring) - .2, max(x for x, _ in ring) + .2
    box(m, x0, x1, front - .3, front + 4.0, base, g - .01, "stone")
    for a, b in ((x0 + .1, -1.3), (1.3, x1 - .1)):
        m.rectangular((a + b) / 2, front + 3.5, [(g - .1, b - a, .8), (g + .95, b - a, .8), (g + 1.15, b - a - .2, .6)], "leaf")
    for x in (-4.6, -2.6, 2.6, 4.6):
        y = front + 1.9
        box(m, x - .6, x + .6, y - .35, y + .35, g + .72, g + .78, "umber")
        box(m, x - .06, x + .06, y - .06, y + .06, g - .05, g + .73, "iron")
        for dy in (-.7, .7):
            box(m, x - .6, x + .6, y + dy - .15, y + dy + .15, g + .42, g + .47, "umber")
            box(m, x - .05, x + .05, y + dy - .05, y + dy + .05, g - .05, g + .43, "iron")
    return m
