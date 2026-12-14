"""Olympia Central, Hammersmith Road (Historic England list entry 1456674, grade II, "Olympia National and Olympia Central,
Olympia Exhibition Centre"; OSM way 991442039, no name).

The list entry: Olympia Central is Joseph Emberton's Empire Hall of 1929-30, "an early, well-composed example of Modern architecture
in England", fronting the country's first four-storey exhibition building: three exhibition floors over a ground-floor service level,
a front of reconstructed stone (concrete with a Portland stone aggregate); horizontal bands of high-level windows light the
exhibition floors; a vertical panel of glazing rises over the low entrance; "Olympia" in relief at each end of the facade (the 1929
under it is lost); small angle windows and other small windows; the horizontal fixing bars for the electric exhibition
advertisements survive; the original canopy runs along most of the facade. Olympia National (Holman and Goodrham, 1923) and the
Grand Hall (Henry Edward Coe, 1886; list entry 1096048, grade II*) are not in this footprint: the EA DSM puts the Grand Hall's
barrel vault (40.3 m OD, a 50 m span) and National's smaller vault (29 m) east of it (x < -80 in this frame), each its own OSM
building, so neither vault is modelled here (they would stand in another building's footprint).

What the footprint holds, from the EA 1 m LiDAR (albert_hall_survey.json "olympia": x across, +x south-west along Hammersmith Road,
+y south-east toward the road, z metres OD): Central's block, x -72.6 to 27.8 and back to y -10.5, its roof at 27.8-28.4
(median 28.4) on ground at 5.3-6.1; a raised storey 4-8 m behind the front (x -34 to 2, 31 m) and a plant block over the back
(x -26 to -4, y -9 to 16, 33.4-33.8 m); a 3.8 m strip at the east end at 18.3 m against the neighbouring stone building; the back
ranges behind Central at 19.9-20.0 m, lower to the south-west (13.7 m) and at the north tail (16.1 m); and the west part
(x 27.8 to 70.4) whose DSM is the ground: the redevelopment had West Hall's roof off at the survey (its two-storey front range,
just outside the outline at y 44-52, reads 18.0-18.4 m), so the west part is a plain two-storey block at 18.0 m. The front wall
stands 1.6 m behind the OSM edge (the DSM's drop), the canopy 5 m over the pavement reaches 1.9 m past the edge.

Composition from look-only photographs (Wikimedia Commons, from Geograph; never traced or measured):
"Olympia facade - Hammersmith Road - geograph.org.uk - 3238682.jpg" (the relief OLYMPIA, the bands of steel windows, the fixing bars,
the small square windows, the fins and pipes of the east end), "Olympia Exhibition Centre, Hammersmith Road, London W14 -
geograph.org.uk - 4329737.jpg" (the whole east half: the raised parapet over the lettering, the finned east pavilion with its two
wide windows, louvre and vehicle opening, the dark canopy, the stair window stack) and "Olympia building, Hammersmith Road -
geograph.org.uk - 6448214.jpg" (the west end in 2012 and the long front receding east). Built as two end pavilions, each with
OLYMPIA on the raised parapet beside it, four window bands between them, the entrance bay with its glazing panel in the middle,
the canopy, the east pavilion's four tall dark pipes and the roof rail. Left off: the lamp brackets, the later signs, banners and
the modern main doors' detail, and anything of the redevelopment the LiDAR did not catch (the music hall over West Hall, the new
building behind the retained front). Built by albert_hall_landmarks.py.
"""
NAME = "olympia"
INSCRIPTIONS = [("OLYMPIA", "Historic England list entry 1456674 (Olympia Central, Joseph Emberton 1929-30): 'Olympia' in relief "
                            "at each end of the Hammersmith Road facade; seen in the Commons photographs Olympia_facade_-_Hammersmith_"
                            "Road_-_geograph.org.uk_-_3238682.jpg and Olympia_Exhibition_Centre,_Hammersmith_Road,_London_W14_-_"
                            "geograph.org.uk_-_4329737.jpg")]
TOP = (33.8, "the survey's 122.93 m is a tower crane over the West Hall works (the site was being redeveloped; a second crane reads "
             "86.7 m and a third 55.8 m); the real top is the plant block over Central's roof, 33.4-33.8 m in the EA DSM over its "
             "550 m2 (median 33.4)")
PALETTE = {"oly-render": "dccfb6", "oly-shade": "c6b89f", "oly-glass": "3c4750", "oly-frame": "2f3438", "oly-iron": "26282c",
           "oly-canopy": "3f322b", "oly-copper": "634634", "oly-door": "2a2d30", "oly-roof": "8a8285", "oly-back": "b9ab96",
           "oly-west": "a8a39b", "oly-plinth": "b5ab9c"}

RENDER, SHADE, GLASS, FRAME, IRON = "oly-render", "oly-shade", "oly-glass", "oly-frame", "oly-iron"
FW, FE = (27.821, 54.601), (-76.452, 60.095)   # the OSM front edge, west end to east end (u 0 to 104.4 along it)
J1 = (27.734, 46.405)                           # the jog back to West Hall's front: Central's west wall is the line J1-FW
G = 5.85               # the pavement in front (DTM 5.6-6.0); the base's top
WALL = -1.6            # the front wall's face behind the OSM edge (the DSM's drop)
ROOF = 28.0            # Central's roof and front parapet (DSM 27.8-28.4)
BACK_Y = -10.5         # Central's back (the DSM's step down to the 20 m ranges)
EAST_U = 100.6         # Central's east end along the front (x -72.6); the 18.3 m strip beyond
PAV_W, PAV_E = (-.25, 12.0), (87.0, 100.45)     # the end pavilions (u)
LET_W, LET_E = (11.8, 32.0), (67.0, 87.2)       # the raised parapets with OLYMPIA
BAY = (45.5, 58.5)                              # the entrance bay with its glazing panel
SPANS = ((12.5, 45.0), (59.0, 86.5))            # the window bands' runs (head and sill ends)
BANDS = (6.6, 10.2, 13.8, 17.4)                 # band sills over the pavement; each 1.7 m of steel windows
NARROW = .75            # the relief letters' width against the sans face's (the photographs' letters are condensed)


def build(p):
    from _albert_bridge_v_and_a import Edge, Solids, ebox
    from _lettering import inscription
    from city_landmarks import clip, prism
    from urban import KitMesh

    m = KitMesh()
    s = Solids(m)
    outline = [tuple(q) for q in p["outline"]]
    e = Edge(FW, FE, 0)

    def left(a, b):
        """Keeps the side left of a->b (clip keeps side >= 0)."""
        return lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])

    def along(q):
        return (q[0] - FW[0]) * e.d[0] + (q[1] - FW[1]) * e.d[1]

    behind = left(e.p(0, WALL), e.p(10, WALL))

    def xbox(u0, u1, v0, v1, z0, z1, color):
        """A box on the front with exact faces (ebox jitters a buried back, which can land two parts' backs in one plane)."""
        prism(m, [e.p(u0, v0), e.p(u1, v0), e.p(u1, v1), e.p(u0, v1)], z0, z1, color)
    z = lambda h: G + h

    # ---- the masses ----
    s.block(outline, p["ground_min"] - .3, G, "oly-plinth", "oly-plinth")
    front = clip(clip(clip(outline, behind), left(J1, FW)), lambda q: q[1] - BACK_Y)
    s.block(clip(front, lambda q: EAST_U - along(q)), G, ROOF, RENDER, "oly-roof")
    s.block(clip(front, lambda q: along(q) - EAST_U), G, 18.3, "portland-shade", "oly-roof")
    s.block([(2.0, 43.0), (2.0, 52.0), (-34.0, 52.0), (-34.0, 43.0)], ROOF, 31.0, RENDER, "oly-roof")
    s.block([(-4.0, -9.0), (-4.0, 16.0), (-26.0, 16.0), (-26.0, -9.0)], ROOF, 33.8, RENDER, "oly-roof")
    s.block(clip(clip(outline, left(FW, J1)), lambda q: q[1] - BACK_Y), G, 18.0, "oly-west", "oly-roof")
    back = clip(outline, lambda q: BACK_Y - q[1])
    s.block(clip(clip(back, lambda q: 25.0 - q[0]), lambda q: q[1] + 80.0), G, 20.0, "oly-back", "oly-roof")
    s.block(clip(clip(back, lambda q: q[0] - 25.0), lambda q: q[1] + 38.0), G, 20.0, "oly-back", "oly-roof")
    s.block(clip(clip(back, lambda q: q[0] - 25.0), lambda q: -38.0 - q[1]), G, 13.5, "oly-back", "oly-roof")
    s.block(clip(back, lambda q: -80.0 - q[1]), G, 16.0, "oly-back", "oly-roof")

    # ---- the Hammersmith Road front ----
    def window(u0, u1, z0, z1, face, glass_out=.04, reveal=.15, color=GLASS):
        """Glass a hair proud of the face, with a projecting head and sill so it reads set in."""
        ebox(m, e, u0, u1, face - .1, face + glass_out, z0, z1, color, color == GLASS)
        ebox(m, e, u0 - .1, u1 + .1, face - .1, face + reveal, z0 - .16, z0, SHADE)
        ebox(m, e, u0 - .1, u1 + .1, face - .1, face + reveal, z1, z1 + .14, SHADE)

    def band(u0, u1, sill, face=WALL):
        """A band of steel windows: glass, head and sill, and dark mullions every 1.4 m or so."""
        z0, z1 = z(sill), z(sill + 1.7)
        window(u0 + .1, u1 - .1, z0, z1, face)
        n = max(1, round((u1 - u0 - .2) / 1.4))
        for i in range(1, n):
            u = u0 + .1 + (u1 - u0 - .2) * i / n
            ebox(m, e, u - .05, u + .05, face - .1, face + .1, z0 - .05, z1 + .05, FRAME)

    def small(u, h, face=WALL, w=.8):
        window(u - w / 2, u + w / 2, z(h), z(h + w), face, .03, .2)

    def fixing_bars(u0, u1, sill):
        """The three horizontal bars on brackets in front of a band, for the exhibition advertisements."""
        for k, dz in enumerate((.35, .9, 1.45)):
            ebox(m, e, u0, u1, WALL + .38, WALL + .46, z(sill + dz) + .003 * k, z(sill + dz + .07), IRON)
        n = max(1, round((u1 - u0) / 5.0))
        for i in range(n + 1):
            u = u0 + .3 + (u1 - u0 - .6) * i / n
            ebox(m, e, u - .03, u + .03, WALL - .1, WALL + .42, z(sill + .3), z(sill + 1.57), IRON)

    for u0, u1 in SPANS:
        for sill in BANDS:
            band(u0, u1, sill)
        for sill in (BANDS[0], BANDS[2]):
            fixing_bars(u0 + 1.5, u1 - 1.5, sill)
        n = round((u1 - u0) / 4.5)
        for i in range(n):                                   # the small square windows between the lower bands
            small(u0 + (u1 - u0) * (i + .5) / n, 8.75)
    for u0, u1 in ((31.9, 45.6), (58.4, 67.1)):              # the plain parapet's coping
        ebox(m, e, u0, u1, WALL - .15, WALL + .13, z(22.05), z(22.3), SHADE)

    # the raised parapets with the relief OLYMPIA (list entry: at each end of the facade)
    for u0, u1 in (LET_W, LET_E):
        ebox(m, e, u0, u1, WALL - .3, WALL + .1, z(19.75), z(22.8), RENDER)
        ebox(m, e, u0 - .05, u1 + .05, WALL - .3, WALL + .16, z(22.8), z(23.0), SHADE)
        t = KitMesh()
        inscription(t, "OLYMPIA", (u1 - u0 - 3.0) / NARROW, 0, z(21.3), RENDER, font="sans", cap=2.95)
        cu, face = (u0 + u1) / 2, WALL + .1
        base = len(m.verts)
        # inscription builds the letters facing -y, 7 cm deep in its sans face (the lettering kit has no condensed one): turn -y
        # out of the wall, narrow the glyphs to the photographs' condensed Art Deco letters and stand them about 0.27 m proud
        m.verts += [(*e.p(cu + NARROW * x, face - 6 * y), zz) for x, y, zz in t.verts]
        m.faces += [tuple(base + i for i in f) for f in t.faces]
        m.finishes += t.finishes

    # the end pavilions: proud of the wall, plain, with fins, two wide windows, a stack of stair windows
    def pavilion(u0, u1, east):
        face = WALL + .25
        ebox(m, e, u0, u1, WALL - .3, face, G + .01, z(22.9), RENDER)
        ebox(m, e, u0 - .05, u1 + .05, WALL - .3, face + .06, z(22.9), z(23.1), SHADE)
        stair = u0 + 1.3 if east else u1 - 1.3
        for h in (6.6, 9.6, 12.6, 15.6, 18.6):
            small(stair, h, face, .9)
        lo, hi = (u0 + 3.3, u1 - 1.0) if east else (u0 + 1.0, u1 - 3.3)
        for sill in (9.4, 14.9):
            window(lo, hi, z(sill), z(sill + 1.8), face)
            n = round((hi - lo) / 1.3)
            for i in range(1, n):
                u = lo + (hi - lo) * i / n
                ebox(m, e, u - .05, u + .05, face - .1, face + .1, z(sill) - .05, z(sill + 1.85), FRAME)
        fins = [lo + (hi - lo) * k / 3 for k in (0, 1, 2, 3)][1:] if east else [lo + (hi - lo) * k / 3 for k in (0, 1, 2)]
        for f, top in zip(fins, (20.4, 18.6, 21.2)):
            ebox(m, e, f - .12, f + .12, face - .1, face + .45, z(5.4), z(top), RENDER)
        if east:
            ebox(m, e, lo + .6, hi - .6, face - .1, face + .03, G + .02, z(4.1), "oly-door")   # the vehicle opening
            ebox(m, e, lo + .2, hi - .2, face - .1, face + 1.1, z(4.1), z(4.6), RENDER)        # its concrete hood
            lu = u1 - .85                                                                     # the louvre
            ebox(m, e, lu - .7, lu + .7, face - .1, face + .03, z(11.8), z(14.2), FRAME)
            for k in range(5):
                ebox(m, e, lu - .66, lu + .66, face - .1, face + .12, z(12.0 + .45 * k), z(12.08 + .45 * k), SHADE)
            # the four tall dark pipes standing off the face, tops staggered (photograph 4329737), on brackets
            for k, top in zip((.12, .37, .62, .87), (19.0, 20.6, 18.2, 21.4)):
                pu = lo + (hi - lo) * k
                xbox(pu - .06, pu + .06, face + .19, face + .31, z(4.6), z(top), IRON)
                for h in (7.5, 13.0, 18.0):
                    xbox(pu - .04, pu + .04, face - .1, face + .25, z(h), z(h + .12), IRON)

    pavilion(*PAV_W, False)
    pavilion(*PAV_E, True)

    # the entrance bay: proud, the vertical glazing panel over the low entrance, framed by fins to the parapet
    u0, u1 = BAY
    face = WALL + .3
    ebox(m, e, u0, u1, WALL - .3, face, G + .015, z(22.55), RENDER)
    ebox(m, e, u0 - .05, u1 + .05, WALL - .3, face + .06, z(22.55), z(22.75), SHADE)
    c = (u0 + u1) / 2
    ebox(m, e, c - 3.0, c + 3.0, face - .1, face + .04, z(5.4), z(19.6), GLASS, True)
    for k in (-2, -1, 0, 1, 2):
        ebox(m, e, c + 1.2 * k - .05, c + 1.2 * k + .05, face - .1, face + .1, z(5.35), z(19.65), FRAME)
    for k in range(1, 6):
        ebox(m, e, c - 2.98, c + 2.98, face - .1, face + .09, z(5.4 + 2.37 * k) - .04, z(5.4 + 2.37 * k) + .04, FRAME)
    for side in (-1, 1):
        f = c + side * 3.35
        ebox(m, e, f - .3, f + .3, face - .1, face + .5, z(5.2), z(21.6), RENDER)
    ebox(m, e, c - 5.2, c + 5.2, face - .1, face + .03, G + .03, z(4.0), "oly-door")      # the doors under the canopy

    # the ground floor under the canopy: dark glazing between piers; the canopy, dark, with its fascia
    for u0, u1 in ((PAV_W[1], BAY[0]), (BAY[1], PAV_E[0])):
        ebox(m, e, u0 - .2, u1 + .2, WALL - .1, WALL + .03, G + .3, z(4.2), GLASS, True)
        n = round((u1 - u0) / 4.5)
        for i in range(n + 1):
            u = u0 + .5 + (u1 - u0 - 1.0) * i / n
            ebox(m, e, u - .3, u + .3, WALL - .1, WALL + .2, G + .02, z(4.45), RENDER)
    ebox(m, e, .6, 88.0, WALL - .1, 1.85, z(4.45), z(5.0), "oly-canopy")
    ebox(m, e, .55, 88.05, 1.8, 2.0, z(4.35), z(5.1), "oly-copper")

    # the roof rail behind the parapet
    rail = lambda u0, u1, v0, v1, z0, z1: xbox(u0, u1, v0, v1, z0, z1, IRON)
    for i in range(31):
        u = 1.0 + 98.0 * i / 30
        rail(u - .03, u + .03, -2.63, -2.57, ROOF - .1, ROOF + 1.13)
    rail(.95, 99.05, -2.65, -2.55, ROOF + 1.05, ROOF + 1.12)

    # West Hall's two-storey front: plain, a coping only
    w = Edge((70.414, 44.934), J1, 1)
    ebox(m, w, -.05, w.L + .2, -.3, .12, 17.85, 18.25, "oly-shade")
    return m
