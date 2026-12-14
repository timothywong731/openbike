"""Swan House (Old Swan House), 17 Chelsea Embankment (Grade II*, Historic England list entry 1294208; OSM osm-902224518).

The list entry: 1876 by R. Norman Shaw, Queen Anne Revival; red brick, tiled roof with a carved eaves cornice, four storeys,
basement and dormers, mostly seven windows wide; leaded panes; the first and second floors overhang, the second beyond the first,
brick piers flanking the upper floors; three wide first-floor oriels with curved returns and semicircular-headed central lights; on
the second floor long narrow windows with glazing bars, alternate ones three-sided oriels on single brackets; a swan motif at the
central entrance. Look-only photographs (never traced or measured): Henry Bedford Lemere, "Old Swan House. Chelsea Embankment,
London" (Commons 3610808323, no known restrictions; the whole front with its three pedimented dormers and the two tall party-wall
stacks); "Chelsea, Swan House, Chelsea Embankment" (Geograph 7964572, CC BY-SA 2.0; the white jetty fascia and cornice, the three
oriels with their carved aprons, the second floor's three slim oriels between four flat sashes, the railings and white gate piers);
Love Art Nouveau's "Old Swan House, London" set (Commons, Flickr 8474940531 and the uncaptioned "Old Swan House, London.jpg",
CC BY 2.0; the black door's two white swans facing each other, a swan relief in the centre of each oriel's apron); "Swan House 17
Chelsea Embankment 2024-10-23" (Commons) and "Swan House, 17 Chelsea Embankment 01" (Commons) for the apron and door details.
Street View consulted for comparison only: the route rides Royal Hospital Road behind Cheyne House, so the river front is not
seen from the route; only the roof, its dormers and the stacks show over Cheyne House.
Heights from chelsea_bridge_palace_survey.json (EA 1 m LiDAR): the DSM is g + 17 at the front wall, g + 21 over the roof's flat
from about 3 m in, g + 13-15 over the rear wing; the survey's top (28.85) is the party-wall stacks (DSM 28.5 at 3.8 m and 5.5 m
back from the front on the west and east party walls), so no TOP. The survey's eaves (23.25, its 60th percentile) lands on the
roof's slopes; the carved cornice is at g + 15.7 under them. The party walls stand clear of both neighbours (Cheyne House's OSM top
14.27 m OD, osm-902224519's 15.49 m) and are seen from Royal Hospital Road: there they are a darker, weathered brick with the front's
upper string courses carried round and chimney breasts up to the stacks; below the neighbours' tops they stay plain. The front (V1-V2) faces the river; V0-V1 and V2-V3 are party walls
(Cheyne House, number 18); the rear wing (V4-V10) faces the gardens. No lettering: the door's "OLD SWAN HOUSE" is a house name and
"17" a number, neither is lettered. Built by chelsea_bridge_palace_landmarks.py.
"""
import math

NAME = "swan-house"
INSCRIPTIONS = []   # the house name on the door is never lettered; the swans are reliefs, no words
PALETTE = {"swan-house-brick": "964233", "swan-house-brick-party": "7c3a2d", "swan-house-paint": "ece6d8",
           "swan-house-tile": "6b3a33"}
BRICK, PARTY, PAINT, TILE = "swan-house-brick", "swan-house-brick-party", "swan-house-paint", "swan-house-tile"
# The neighbours' tops (metres OD, their OSM heights over their bases in the game's chunks): the party walls are exposed above them
CHEYNE_HOUSE, EAST_NEIGHBOUR = 4.673 + 9.6, 2.688 + 12.8     # osm-902224517 (west, number 18) and osm-902224519 (east)

# A swan in profile facing +x, wing raised (the door's and the aprons' swans), unit height; x about the breast-to-tail middle
SWAN = [(0.0, .15), (.15, .02), (.38, .02), (.48, .12), (.46, .26), (.36, .34), (.30, .48), (.33, .64), (.38, .76), (.47, .76),
        (.38, .86), (.29, .84), (.26, .66), (.22, .48), (.24, .37), (.18, .42), (.12, .70), (.04, .92), (.01, .60), (-.02, .35)]

# Over the ground g: the jetty fascia, the first floor, the second jetty's cornice, the carved eaves cornice, the roof's flat
FASCIA, JETTY, EAVES, FLAT = 2.9, 6.75, 15.7, 21.0
ROOF_FRONT, ROOF_BACK, ROOF_IN = 1.0, .3, 3.0   # the roof's eaves out from the front and back walls; its flat starts 3 m in


def build(p):
    from civic import bars, opening, wall
    from city_landmarks import box, lathe, prism, slab_x, slab_y, solid
    from urban import KitMesh
    from _barnes_sun_inn_barnes import offset

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    V = [tuple(q) for q in p["outline"]]
    main = V[:4]                 # the house: party walls V0-V1 (west) and V2-V3 (east), the river front V1-V2, the back V3-V0
    wing = V[4:]                 # the rear wing (its V10-V4 side on the back wall's line)

    def sash(x, y, z, w, h, color="glass"):
        opening(m, x, y, z, w, h, color, trim=PAINT)
        bars(m, x, y, z, w, h, PAINT)

    # The body, the rear wing and its lead flat, the tiled roof between the brick party walls
    prism(m, main, base, g + EAVES + .1, BRICK)
    prism(m, wing, base + .03, g + 13.8, BRICK)
    prism(m, offset(wing, [-.08] * len(wing)), g + 13.75, g + 14.0, "lead")   # the flat lead roof and its roll
    solid(m, [[(x, y, z) for x, y in ring] for ring, z in
              ((offset(main, [.2, -ROOF_FRONT, .2, -ROOF_BACK]), g + EAVES - .1),
               (offset(main, [.2, ROOF_IN, .2, ROOF_IN]), g + FLAT))], TILE)

    def party(a, b, front, neighbour, stack, width, top, pots):
        """A party wall where it stands clear of its lower neighbour (whose top is neighbour, metres OD) and on over the roof
        (front: +1 when b is the front corner, -1 when a is): weathered darker brick, the front's two upper string courses carried
        round it (at the third-floor sills and under the eaves), a chimney breast up to the stack, and the stack: centred stack
        metres back from the front, width wide, its pots' tops at top (metres OD). Below the neighbour's top the wall stays plain."""
        with wall(m, a, b) as length:
            h = length / 2
            fs, bs = ((FLAT - EAVES + .1) / (ROOF_IN + r) for r in (ROOF_FRONT, ROOF_BACK))   # the slopes' rise per metre
            sec = [(-h - .05, neighbour), (h + .6, neighbour), (h + .6, g + EAVES - .1 + .4 * fs + .3),
                   (h - ROOF_IN, g + FLAT + .3), (-h + ROOF_IN, g + FLAT + .3), (-h - .05, g + EAVES - .1 + .25 * bs + .3)]
            slab_y(m, [(front * x, z) for x, z in sec], -.05, .35, PARTY)
            x0, x1 = sorted((-front * h, front * (h + .55)))
            for z in (11.45, 14.8):
                box(m, x0, x1, -.17, -.02, g + z, g + z + .2, BRICK)
            xc = front * (h - stack)
            cap = top - .62
            box(m, xc - width / 2 - .2, xc + width / 2 + .2, -.42, .1, neighbour + .3, cap - .02, BRICK)   # the breast
            box(m, xc - width / 2, xc + width / 2, -.06, 1.0, g + 15.0, cap, BRICK)
            box(m, xc - width / 2 - .32, xc + width / 2 + .32, -.54, 1.12, cap - .05, cap + .17, BRICK)
            for k in range(pots):
                lathe(m, xc + (k - (pots - 1) / 2) * .5, .47, [(cap + .15, .15), (top - .05, .12), (top, .14)], "clay", 8)

    party(V[0], V[1], 1, CHEYNE_HOUSE, 3.8, 2.4, 28.62, 4)      # the broad west stack (DSM 28.5 at 3.8 m back)
    party(V[2], V[3], -1, EAST_NEIGHBOUR, 5.5, 1.2, p["top"], 2)  # the tall slim east stack (the survey's top)

    # The river front (V1-V2): local x across, -y out toward the Embankment
    with wall(m, V[1], V[2]) as W:
        h = W / 2
        # the ground storey: the swan door, four sashes each side, and the jetty's white fascia over them
        opening(m, 0, 0, g + .2, 1.25, 2.45, "black", trim=PAINT)
        swan(m, -.27, g + 1.3, .95, 1, -.12, -.03)
        swan(m, .27, g + 1.3, .95, -1, -.12, -.03)
        box(m, -.9, .9, -.9, .05, base + .05, g + .18, "limestone")
        for x in (1.35, 2.75, 4.1, 5.45):
            for s in (-1, 1):
                sash(s * x, 0, g + .95, .8, 1.6)
                box(m, s * x - .5, s * x + .5, -.2, .05, g + .8, g + .93, PAINT)
        slab_x(m, [(.1, g + FASCIA), (-.3, g + FASCIA), (-.3, g + FASCIA + .15), (-.42, g + FASCIA + .25), (-.42, g + FASCIA + .42),
                   (.1, g + FASCIA + .42)], -h - .01, h + .01, PAINT)
        # the first floor, jettied 0.25 m, its three wide oriels with curved returns, then the second jetty's white cornice
        box(m, -h + .03, h - .03, -.25, .15, g + FASCIA + .35, g + JETTY + .05, BRICK)
        for cx in (-4.15, 0, 4.15):
            oriel(m, cx, g)
        slab_x(m, [(.12, g + JETTY), (-.92, g + JETTY), (-.92, g + JETTY + .2), (-1.02, g + JETTY + .3), (-1.02, g + JETTY + .53),
                   (.12, g + JETTY + .53)], -h - .015, h + .015, PAINT)
        # the second and third floors, 0.55 m out, between brick piers: seven windows a floor, alternate second-floor ones oriels
        top2 = g + 14.97
        box(m, -h + .05, h - .05, -.55, .18, g + JETTY + .45, top2 + .03, BRICK)
        for s in (-1, 1):
            box(m, min(s * (h - .75), s * (h - .08)), max(s * (h - .75), s * (h - .08)), -.7, -.5, g + JETTY + .5, top2, BRICK)
        for i in range(7):
            x = (i - 3) * 1.95
            if i % 2:
                slim_oriel(m, x, g)
            else:
                sash(x, -.55, g + 7.75, .8, 2.85)
                box(m, x - .5, x + .5, -.7, -.45, g + 7.6, g + 7.74, PAINT)
            sash(x, -.55, g + 11.65, .8, 1.95)
            box(m, x - .5, x + .5, -.7, -.45, g + 11.5, g + 11.64, PAINT)
        # the carved eaves cornice
        slab_x(m, [(.1, g + 14.95), (-.75, g + 14.95), (-.75, g + 15.2), (-.95, g + 15.2), (-.95, g + 15.45), (-1.15, g + 15.45),
                   (-1.15, g + EAVES), (.1, g + EAVES)], -h - .02, h + .02, PAINT)
        # three pedimented dormers over the oriels
        for x in (-4.15, 0, 4.15):
            box(m, x - .75, x + .75, -.7, 2.7, g + 15.5, g + 17.9, BRICK)
            slab_y(m, [(x - .95, g + 17.85), (x + .95, g + 17.85), (x, g + 18.7)], -.75, 2.6, TILE)
            slab_y(m, [(x - .98, g + 17.8), (x + .98, g + 17.8), (x, g + 18.73)], -.82, -.68, PAINT)
            sash(x, -.7, g + 16.05, .85, 1.55)
        # the front area's railings on a brick plinth, white gate piers either side of the path and at the ends
        for s in (-1, 1):
            x0, x1 = sorted((s * 1.2, s * (h - .6)))
            box(m, x0, x1, -3.2, -2.85, base + .03, g + .35, BRICK)
            for xa in (s * 1.0, s * (h - .45)):
                xb = xa + s * .45
                box(m, min(xa, xb), max(xa, xb), -3.27, -2.78, base, g + 1.55, PAINT)
                box(m, min(xa, xb) - .05, max(xa, xb) + .05, -3.32, -2.73, g + 1.53, g + 1.7, PAINT)
            r0, r1 = sorted((s * 1.4, s * (h - .4)))
            box(m, r0, r1, -3.05, -3.0, g + 1.2, g + 1.27, "black")
            n = int((r1 - r0) / .2)
            for k in range(n):
                xb = r0 + (r1 - r0) * (k + .5) / n
                box(m, xb - .015, xb + .015, -3.04, -3.01, g + .3, g + 1.33, "black")

    # The back (V3-V0): windows either side of the wing, two flat-topped dormers
    with wall(m, V[3], V[0]):
        for x in (-5.85, 3.35, 5.75):
            for z, hh in ((1.0, 1.6), (4.2, 2.2), (7.9, 2.2), (11.6, 1.8)):
                sash(x, 0, g + z, .9, hh)
        for x in (-3.0, 3.0):
            box(m, x - .65, x + .65, -.05, 2.4, g + 15.7, g + 17.5, BRICK)
            box(m, x - .75, x + .75, -.15, 2.3, g + 17.45, g + 17.62, "lead")
            sash(x, -.05, g + 16.1, .8, 1.2)
    # The wing's back and east side
    for a, b, xs in ((V[7], V[8], (-3.0, 0, 3.0)), (V[6], V[7], (0,))):
        with wall(m, a, b):
            for x in xs:
                for z, hh in ((1.0, 1.6), (4.2, 2.0), (7.6, 2.0), (10.9, 1.8)):
                    sash(x, 0, g + z, .9, hh)
    return m


def extrude(m, plan, z0, z1, color):
    """A wall-local plan run up from z0 to z1 (an oriel's band)."""
    from city_landmarks import solid
    solid(m, [[(x, y, z) for x, y in plan] for z in (z0, z1)], color)


def swan(m, x0, z0, h, facing, y0, y1):
    from city_landmarks import slab_y
    slab_y(m, [(x0 + facing * (sx - .23) * h, z0 + sz * h) for sx, sz in SWAN], y0, y1, PAINT)


def oriel(m, cx, g):
    """A first-floor oriel, 3.3 m wide and 0.6 m out from the jettied wall, its returns curved: a moulded base on the fascia, a
    carved apron with the swan, leaded lights with white mullions and the semicircular-headed central light, a white head."""
    from civic import opening
    from city_landmarks import box
    hw, yf, yb, r = 1.65, -.85, -.15, .55

    def ring(d, yb=yb):
        left = [(cx - hw - d + r - r * math.cos(t), yf - d + r - r * math.sin(t)) for t in (k * math.pi / 6 for k in range(4))]
        right = [(2 * cx - x, y) for x, y in reversed(left)]
        return [(cx - hw - d, yb)] + left + right + [(cx + hw + d, yb)]

    def band(z0, z1, d, back, color):
        extrude(m, ring(d, back), z0, z1, color)

    # each band's back in the wall at its own depth, so no two share a plane
    band(g + 3.28, g + 3.46, .05, -.12, PAINT)            # the moulded base on the fascia
    band(g + 3.44, g + 3.96, 0, -.14, PAINT)              # the apron
    band(g + 3.94, g + 4.07, .04, -.16, PAINT)            # the sill
    band(g + 4.05, g + 6.37, -.03, -.1, "glass")          # the leaded lights
    band(g + 5.66, g + 5.74, .02, -.18, PAINT)            # the transom
    band(g + 6.35, g + JETTY + .08, .03, -.2, PAINT)      # the head, into the cornice
    for x, y in ring(-.03)[1:-1] + [(cx - .65, yf + .03), (cx + .65, yf + .03)]:
        box(m, x - .035, x + .035, y - .035, y + .035, g + 4.06, g + 6.36, PAINT)
    opening(m, cx, yf + .03, g + 4.15, 1.0, 2.15, "glass", arch=8, trim=PAINT)
    swan(m, cx + .02, g + 3.49, .42, 1, yf - .05, yf + .06)
    for s in (-1, 1):
        box(m, min(cx + s * .6, cx + s * 1.0), max(cx + s * .6, cx + s * 1.0), yf - .04, yf + .05, g + 3.53, g + 3.88, PAINT)


def slim_oriel(m, cx, g):
    """A second-floor three-sided oriel on its single bracket: sill, lights with white bars, head and a sloped cap."""
    from city_landmarks import box, slab_x, solid
    yb, yf = -.45, -.97

    def plan(d, yb=yb):
        return [(cx - .6 - d, yb), (cx - .38 - d, yf - d), (cx + .38 + d, yf - d), (cx + .6 + d, yb)]

    def band(z0, z1, d, back, color):
        extrude(m, plan(d, back), z0, z1, color)

    # each part's back in the wall at its own depth, so no two share a plane
    slab_x(m, [(yb, g + 7.25), (yb, g + 7.66), (yf + .1, g + 7.66)], cx - .1, cx + .1, PAINT)
    band(g + 7.62, g + 7.8, .04, -.44, PAINT)
    band(g + 7.78, g + 10.62, 0, -.46, "glass")
    band(g + 9.6, g + 9.66, .015, -.47, PAINT)
    band(g + 10.6, g + 10.85, .05, -.48, PAINT)
    solid(m, [[(x, y, g + 10.83) for x, y in plan(.05, -.42)],
              [(x, y, g + 11.12) for x, y in ((cx - .5, -.42), (cx - .3, -.54), (cx + .3, -.54), (cx + .5, -.42))]], PAINT)
    for x, y in plan(0)[1:3] + [(cx, yf)]:
        box(m, x - .03, x + .03, y - .03, y + .03, g + 7.79, g + 10.61, PAINT)
