"""The Old Fire Station, Shepherd's Bush Road, Hammersmith (Grade II, Historic England list entry 1079777; OSM 13132325 and
osm-13132325-1).

The list entry: fire station, 1913, W. E. Riley; red brick with stone dressings and stone to the ground floor; tiled roof; five
storeys including dormers in a mansard; seven windows wide with an extension to the south; almost symmetrical; the ground and first
floors united by a giant arcade; the main cornice above the second floor, a subsidiary one above the third; two-storey stone
pavilions breaking forward left and right; tall slab chimneys. Look-only photographs (Wikimedia Commons, not traced or measured):
The Old Fire Station, Shepherds Bush Road - geograph.org.uk - 1203994 (the whole front: three brick arches with stone piers, the
pavilions with an oculus over each door and hipped tiled roofs, white segmental-headed dormers, the lower south wing, the stacks),
Old Fire Station, Hammersmith 11 and 01 (the arch bays; LONDON COUNTY COUNCIL cut in the stone fascia over the centre doors).

The plan: the survey outline is only the rear way (13132325, a one-storey shed behind, its roof flat at 9.0 m OD in the DSM): the
union of the two ways is two pieces, so _landmark_survey kept the larger. The street block is the other way (osm-13132325-1), its
front at y = 13.0 to 13.7 (the pavilions break forward of it, the south wing's front is at 13.6). The DSM puts the same block about
2 m nearer the rear (its front edge at y = 11), the usual OSM offset; the model keeps the OSM plan, which the road graph shares.
Heights from the DSM (barnes_survey.json; EA 1 m LiDAR): the main block's eaves at 19.8 m OD (the subsidiary cornice; the survey's
"eaves", 13.7, is the 60th percentile over the shed), its mansard to a flat ridge at 24.6 about 5.5 m behind the front, the pavilions
to about 14.3, the south wing's hipped roof to 18.4, the rear stair block flat at 20.3; the survey's top (26.16) is the northern
stack. Built by barnes_landmarks.py.
"""
import math

NAME = "old-fire-station-hammersmith"
INSCRIPTIONS = [
    ("LONDON COUNTY COUNCIL", "cut in the stone fascia over the centre arch's doors (the LCC built the station, list entry 1079777); "
                              "seen in Wikimedia Commons File:Old_Fire_Station,_Hammersmith_01.JPG (Edwardx, 2014, CC BY-SA 3.0, "
                              "look only)"),
]

XN, XS, R, F = -13.85, 8.2, 3.4, 13.05   # the main block: north and south ends (+x is south), rear and front (+y to the street)
PAV = ((10.45, 13.85), (-8.2, -4.8))     # the pavilions in facade u (= -x, the street's right hand), north then south
BAYS = (7.908, 2.825, -2.258)            # the arcade's three arches, u
PIERS = (5.367, 0.283)
WINDOWS = [2.825 + 2.7 * (3 - i) for i in range(7)]   # seven windows wide, u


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
    from civic import opening, wall
    from city_landmarks import box, lathe, prism, rod, slab_y, solid
    from urban import KitMesh
    from _lettering import inscription

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    eave, brk, ridge = 19.8, 23.3, 24.6
    pav_top = g + 7.6

    def face(y):
        """The street face at y: local x = -x (u, the viewer's right), local y = depth behind the face (negative: proud)."""
        return wall(m, (100.0, y), (-100.0, y))

    def sash(u, y, z, w, h, trim="white"):
        opening(m, u, y, z, w, h, "glass", trim=trim)
        box(m, u - .025, u + .025, y - .11, y - .04, z + .1, z + h - .1, "white")
        box(m, u - w / 2 + .12, u + w / 2 - .12, y - .11, y - .04, z + h * .55 - .03, z + h * .55 + .03, "white")

    def stack(x0, x1, y0, y1, z0, top, pots=0):
        box(m, x0, x1, y0, y1, z0, top - .1, "brick")
        box(m, x0 - .12, x1 + .12, y0 - .12, y1 + .12, top - .4, top, "brick")
        for k in range(pots):
            cx = x0 + (x1 - x0) * (k + .5) / pots if x1 - x0 > y1 - y0 else (x0 + x1) / 2
            cy = (y0 + y1) / 2 if x1 - x0 > y1 - y0 else y0 + (y1 - y0) * (k + .5) / pots
            lathe(m, cx, cy, [(top - .05, .16), (top + .45, .13)], "clay", 8)

    # ---- the bodies --------------------------------------------------------------------------------------------------------
    prism(m, [tuple(q) for q in p["outline"]], base, 9.05, "brick")                  # the rear shed (the survey's way)
    box(m, XN, XS, R, F, base + .01, eave + .05, "brick")                                    # the main block
    box(m, -13.8, -8.6, 2.15, 3.6, base + .02, 19.5, "brick")                                # its deeper north end
    box(m, 5.05, 7.4, -1.2, 3.5, base + .03, 20.3, "brick")                                  # the rear stair block
    box(m, 7.35, 9.67, 1.1, 3.5, base + .04, 20.05, "brick")
    box(m, 8.15, 12.1, 11.1, 13.6, base + .05, g + 6.3, "brick")                             # the south wing: low front, upper wing
    box(m, 8.15, 12.1, 3.3, 11.2, base + .06, 15.4, "brick")
    for x0, x1 in ((-13.9, -10.45), (4.8, 8.25)):                                      # the stone pavilions
        box(m, x0, x1, F - .3, F + .85, base + .07, pav_top, "portland")
        box(m, x0 - .15, x1 + .15, F - .2, F + 1.05, pav_top - .35, pav_top + .02, "portland")
        solid(m, [[(x, y, pav_top) for x, y in ((x0 - .2, F - .25), (x1 + .2, F - .25), (x1 + .2, F + 1.1), (x0 - .2, F + 1.1))],
                  [(x, y, g + 9.0) for x, y in ((x0 + 1.3, F - .25), (x1 - 1.3, F - .25), (x1 - 1.3, F + .1), (x0 + 1.3, F + .1))]],
              "soot")

    # ---- cornices and the roofs --------------------------------------------------------------------------------------------
    ring = [(XN, R), (XS, R), (XS, F), (XN, F)]
    prism(m, offset(ring, [-.3] * 4), g + 11.55, g + 11.95, "portland")               # the main cornice, over the second floor
    prism(m, offset(ring, [-.35] * 4), g + 14.7, eave + .1, "portland")               # the subsidiary cornice, over the third
    solid(m, [[(x, y, z) for x, y in r] for r, z in
              ((offset(ring, [-.1] * 4), eave - .05), (offset(ring, [1.5] * 4), brk), (offset(ring, [3.6, 3.0, 5.0, 3.0]), ridge))],
          "soot")
    wing = [(8.15, 3.3), (12.1, 3.3), (12.1, 11.2), (8.15, 11.2)]
    solid(m, [[(x, y, z) for x, y in r] for r, z in
              ((offset(wing, [-.3] * 4), 15.35), ([(10.07, 5.25), (10.18, 5.25), (10.18, 9.25), (10.07, 9.25)], 18.4))], "soot")

    # Seven dormers in the mansard's steep slope: dark cheeks, a white sash, a white segmental hood over a lead roof
    for u in WINDOWS:
        x = -u
        box(m, x - .65, x + .65, F - 2.4, F - .3, eave - .2, eave + 2.25, "soot")
        for lo, hi, z, y0, y1, c in ((.95, .55, eave + 2.15, F - .42, F - .12, "white"), (.9, .5, eave + 2.18, F - 2.6, F - .38, "lead")):
            slab_y(m, [(x + lo * math.cos(math.pi * k / 6), z + hi * math.sin(math.pi * k / 6)) for k in range(7)], y0, y1, c)
    with face(F - .3):
        for u in WINDOWS:
            sash(u, 0, eave + .45, 1.0, 1.45)

    # The stacks: three broad slabs over the ridge, two tall edge-on ones at the south end
    for x, y, top in ((-12.0, 9.6, 26.6), (-5.5, 8.8, 26.2), (1.0, 7.8, 26.4)):
        stack(x - 1.1, x + 1.1, y - .4, y + .4, eave, top, 3)
    stack(7.7, 8.6, 5.6, 7.8, 15.0, 25.5, 2)
    stack(11.85, 12.6, 6.6, 7.9, base + .11, 25.0, 2)

    # ---- the street front --------------------------------------------------------------------------------------------------
    with face(F):
        box(m, -4.85, 10.5, -.15, .25, base + .08, g + 4.6, "portland")                     # the stone ground storey
        box(m, -4.85, 10.5, -.35, .1, g + 4.6, g + 4.85, "portland")                  # its ledge
        box(m, -8.25, 13.9, -.2, .1, g + 8.9, g + 9.1, "portland")                    # the string course over the arcade
        for c in PIERS:
            box(m, c - .55, c + .55, -.38, .13, base + .09, g + 4.7, "portland")
            box(m, c - .5, c + .5, -.3, .12, g + 4.8, g + 5.95, "portland")
            box(m, c - .6, c + .6, -.42, .14, g + 5.95, g + 6.2, "portland")
        for c in BAYS:
            opening(m, c, -.15, g + .05, 3.1, 3.55, "glass", trim="umber", reveal=.12)   # the old appliance-bay doors
            for d in (-.78, 0, .78):
                box(m, c + d - .05, c + d + .05, -.29, -.2, g + .15, g + 3.5, "umber")
            box(m, c - 1.45, c + 1.45, -.29, -.2, g + 2.65, g + 2.75, "umber")
            ri, ro, zs = 2.042, 2.53, g + 6.2                                           # the giant arch: rubbed brick, a keystone
            n = 10
            outer = [(c - ro * math.cos(math.pi * k / n), zs + ro * math.sin(math.pi * k / n)) for k in range(n + 1)]
            inner = [(c + ri * math.cos(math.pi * k / n), zs + ri * math.sin(math.pi * k / n)) for k in range(n + 1)]
            slab_y(m, outer + inner, -.12, .15, "clay")
            box(m, c - .25, c + .25, -.22, .09, zs + ri - .1, zs + ro + .15, "portland")
            sash(c, 0, g + 5.15, 1.75, 1.95, trim="portland")                         # the first floor in the arch
            box(m, c - 1.15, c + 1.15, -.3, .11, g + 4.8, g + 5.15, "portland")
            box(m, c - 1.15, c + 1.15, -.25, .1, g + 7.05, g + 7.3, "portland")
        inscription(m, "LONDON COUNTY COUNCIL", 3.9, -.15, g + 4.13, "flint", x=BAYS[1])
        for i, u in enumerate(WINDOWS):
            if i % 2 == 0:                                                              # stone surrounds over the piers and pavilions
                box(m, u - .95, u + .95, -.08, .1, g + 9.1, g + 11.6, "portland")
            sash(u, -.08 if i % 2 == 0 else 0, g + 9.35, 1.25, 2.05, "white")
            sash(u, 0, g + 12.4, 1.15, 1.75)
            box(m, u - .8, u + .8, -.2, .1, g + 12.25, g + 12.4, "portland")
        for u0, u1 in PAV:                                                              # each pavilion: a door, an oculus, a 3-light window
            c, y = (u0 + u1) / 2, -.85
            opening(m, c, y, g + .02, 1.25, 2.45, "umber", trim="portland")
            z = g + 3.45
            rod(m, (c, y + .15, z), (c, y - .03, z), .62, "glass", 12)
            pts = [(c + .72 * math.cos(math.tau * k / 12), z + .72 * math.sin(math.tau * k / 12)) for k in range(12)]
            for (a, b), (d, e) in zip(pts, pts[1:] + pts[:1]):
                rod(m, (a, y - .05, b), (d, y - .05, e), .09, "portland")
            box(m, c - .6, c + .6, y - .07, y - .01, z - .03, z + .03, "white")
            box(m, c - .03, c + .03, y - .07, y - .01, z - .6, z + .6, "white")
            opening(m, c, y, g + 4.95, 2.1, 1.55, "glass", trim="white")
            for d in (-.35, .35):
                box(m, c + d - .04, c + d + .04, y - .11, y - .04, g + 5.05, g + 6.4, "white")

    # ---- the south wing ----------------------------------------------------------------------------------------------------
    box(m, 8.1, 12.18, 13.4, 13.75, base + .1, g + 3.5, "portland")
    box(m, 8.1, 12.2, 13.35, 13.72, g + 6.2, g + 6.65, "portland")
    with face(13.6):
        for x in (9.3, 11.2):
            opening(m, -x, -.15, g + .02, 1.1, 2.4, "umber", trim="portland")
        for x in (9.2, 10.15, 11.1):
            sash(-x, 0, g + 4.2, .6, 1.0)
    with face(11.2):
        for x in (9.2, 11.1):
            for z, h in ((g + 7.0, 1.5), (g + 9.0, 1.35)):
                sash(-x, 0, z, 1.0, h)
    with wall(m, (12.1, -100.0), (12.1, 100.0)):                                        # its south face: local x = y
        for y in (5.0, 9.6):
            for z, h in ((g + 7.0, 1.5), (g + 9.0, 1.35)):
                sash(y, 0, z, 1.0, h)
    return m
