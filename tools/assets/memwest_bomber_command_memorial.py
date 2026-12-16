"""The RAF Bomber Command Memorial, Green Park, Piccadilly (Liam O'Connor, architect; Philip Jackson, sculptor; unveiled 2012; not
listed). A Portland stone pavilion in the Greek Doric order: an open hall, its long fronts to Piccadilly and to the park screened by
Doric columns between solid end bays, a triglyph frieze and a plain blocking course over them, its roof a stainless-steel
geodetic frame open over the middle; in the hall, on a stone plinth, Jackson's bronze group of seven aircrew, 9 ft (2.7 m) tall,
as if just back from a raid; and lower Doric colonnades running from the hall's ends along the park's boundary.
OSM way 2403931 (the hall and both wings in one outline), which the game drew as a generic block.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memwest_bomber_command_memorial.py

Built in the memorial's own frame (u along its long axis, AZ 37.3 degrees, toward the east wing; v across, +v north-west to
Piccadilly; z metres OD) on the OSM outline, then turned into the survey frame. Proportions: Wikipedia ("RAF Bomber Command
Memorial": Portland stone, the bronze's 2.7 m), the architect's and the engineer's project pages (the open-roofed pavilion, the
colonnaded wings along the park boundary, the geodetic roof frame), and the EA 1 m LiDAR (the hall's blocking course at 24.8 m OD,
8.5 m over its floor; the wings about 20.9; the open middle of the roof, where the DSM drops to the bronzes at about 19). The column
count and pitch, the storey heights and the group's facing (out to the park) are estimated. No lettering: the frieze's carved
words are not read here. The figures are simple faceted massing (no image pipeline). Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "bomber-command-memorial"
INSCRIPTIONS = {}
TOPS = {"bomber-command-memorial": (24.85, "the hall's blocking course, 24.8 m OD in the LiDAR DSM (8.5 m over the floor, as "
                                           "published); the survey's 36.97 m top is the plane trees over it")}
BUDGET = 15000
FINISH = {"bc-stone": "ddd0b8", "bc-shade": "c9bca4", "bc-joint": "b5a891", "bc-bronze": "4a4440", "bc-steel": "a9adb3",
          "bc-floor": "cfc3ad"}
STONE, SHADE, JOINT, BRONZE, STEEL, FLOOR = "bc-stone", "bc-shade", "bc-joint", "bc-bronze", "bc-steel", "bc-floor"


def build(p):
    from _memwest_kit import KitMesh, figure, grade, lathe, prism, put, solid

    out = [tuple(q) for q in p["outline"]]
    a = math.atan2(out[5][1] - out[4][1], out[5][0] - out[4][0])            # the hall's park front, run toward the east wing
    c, s = math.cos(a), math.sin(a)
    uv = [(x * c + y * s, -x * s + y * c) for x, y in out]
    U0, U1 = uv[11][0] + .05, uv[5][0] - .05                                  # the hall's ends
    V0, V1 = uv[4][1] + .05, uv[11][1] - .05                                  # its park and Piccadilly fronts
    W0, W1 = uv[3][1] + .05, uv[0][1] - .05                                   # the wings' park and Piccadilly faces
    WU0, WU1 = uv[1][0] + .1, uv[7][0] - .1                                   # the wings' far ends
    base = p["ground_min"] - .1
    F = round(max(grade(p, x, y) for x, y in out[4:6] + out[10:12]), 2) + .05   # the hall's floor, a step over the paving
    m = KitMesh()

    def box(u0, u1, v0, v1, z0, z1, color):
        prism(m, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, color)

    def column(u, v, z0, z1, r, sides):
        """A Greek Doric column: no base, a shaft with entasis, the echinus and a square abacus."""
        lathe(m, u, v, [(z0 - .02, r), (z0 + (z1 - z0) * .45, r * .93), (z1 - .32, r * .8), (z1 - .3, r * .74), (z1 - .14, r * 1.12)],
              STONE, sides)
        box(u - r * 1.18, u + r * 1.18, v - r * 1.18, v + r * 1.18, z1 - .16, z1 + .02, STONE)

    # ---- the hall -------------------------------------------------------------------------------------------------------------
    TOP_COL, ARCH, FRIEZE, CORNICE, TOP = F + 5.55, F + 6.25, F + 7.15, F + 7.6, F + 8.45
    box(U0, U1, V0, V1, base, F - .3, JOINT)                                                  # the podium down to the ground
    solid(m, [[(u, v, F - .32) for u, v in ((U0 - .35, V0 - .35), (U1 + .35, V0 - .35), (U1 + .35, V1 + .35), (U0 - .35, V1 + .35))],
              [(u, v, F - .15) for u, v in ((U0 - .35, V0 - .35), (U1 + .35, V0 - .35), (U1 + .35, V1 + .35), (U0 - .35, V1 + .35))],
              [(u, v, F - .15) for u, v in ((U0 - .05, V0 - .05), (U1 + .05, V0 - .05), (U1 + .05, V1 + .05), (U0 - .05, V1 + .05))],
              [(u, v, F) for u, v in ((U0 - .05, V0 - .05), (U1 + .05, V0 - .05), (U1 + .05, V1 + .05), (U0 - .05, V1 + .05))]], FLOOR)
    END = 3.6                                                                                  # the solid end bays
    for u0, u1 in ((U0, U0 + END), (U1 - END, U1)):
        box(u0, u1, V0, V1, F - .02, ARCH + .02, STONE)
        for v in (V0, V1):                                                                     # a sunk panel on each front
            vv = sorted((v, v + .03 if v > 0 else v - .03))
            box(u0 + .55, u1 - .55, *vv, F + .7, TOP_COL - .5, SHADE)
    n = 4
    pitch = (U1 - U0 - 2 * END) / (n + 1)
    for v in (V0 + .62, V1 - .62):
        for i in range(n):
            column(U0 + END + pitch * (i + 1), v, F, TOP_COL, .55, 16)
    # the entablature over the fronts: the architrave beam, the frieze with its triglyphs, the cornice and the blocking course
    for v0, v1, side in ((V0, V0 + 1.25, -1), (V1 - 1.25, V1, 1)):
        box(U0 + END - .02, U1 - END + .02, v0 + .01 * (side < 0), v1 - .01 * (side > 0), TOP_COL - .02, ARCH + .01, STONE)
    inner = [(U0 + 1.25, V0 + 1.25), (U1 - 1.25, V0 + 1.25), (U1 - 1.25, V1 - 1.25), (U0 + 1.25, V1 - 1.25)]
    def frame(z0, z1, grow, color, depth=1.25):
        """A rectangular frame round the hall from z0 to z1, its outer faces grow off the walls, depth deep, the middle open: the
        long bars run full length, the end bars sit between them a centimetre inside their ends (no shared corner, no shared
        plane)."""
        box(U0 - grow, U1 + grow, V0 - grow, V0 - grow + depth, z0, z1, color)
        box(U0 - grow, U1 + grow, V1 + grow - depth, V1 + grow, z0, z1, color)
        for u0 in (U0 - grow + .01, U1 + grow - .01 - depth):
            box(u0, u0 + depth, V0 - grow + depth - .02, V1 + grow - depth + .02, z0 + .003, z1 - .003, color)
    frame(ARCH, FRIEZE, .01, STONE)
    for v, side in ((V0 - .01, -1), (V1 + .01, 1)):                                            # the triglyphs on the long fronts
        k = int((U1 - U0 - .4) / 1.05)
        for i in range(k + 1):
            u = U0 + .2 + (U1 - U0 - .4) * i / k
            vv = sorted((v - side * .03, v + side * .06))
            box(u - .24, u + .24, *vv, ARCH + .08, FRIEZE - .06, SHADE)
    for u, side in ((U0 - .01, -1), (U1 + .01, 1)):                                            # and on the ends
        k = int((V1 - V0 - .4) / 1.05)
        for i in range(1, k):
            v = V0 + .2 + (V1 - V0 - .4) * i / k
            uu = sorted((u - side * .03, u + side * .06))
            box(*uu, v - .24, v + .24, ARCH + .08, FRIEZE - .06, SHADE)
    # the cornice in two projecting courses, and the blocking course
    frame(FRIEZE - .02, FRIEZE + .22, .17, STONE, 1.4)
    frame(FRIEZE + .2, CORNICE, .32, SHADE, 1.55)
    frame(CORNICE - .02, TOP, -.12, STONE, 1.1)

    # the roof: stone over the end bays, the geodetic stainless-steel frame over the open middle
    for u0, u1 in ((U0 + 1.2, U0 + END + .4), (U1 - END - .4, U1 - 1.2)):
        box(u0, u1, V0 + 1.2, V1 - 1.2, ARCH - .3, ARCH + .3, SHADE)
    gu0, gu1, gv0, gv1, gz = U0 + END + .35, U1 - END - .35, V0 + 1.2, V1 - 1.2, FRIEZE + .1
    span = gv1 - gv0
    k, u = 0, gu0 - span
    while u < gu1:
        for v0, v1 in ((gv0, gv1), (gv1, gv0)):                                                  # diagonals both ways
            t0, t1 = max(0.0, (gu0 - u) / span), min(1.0, (gu1 - u) / span)
            if t1 - t0 > .05:
                pa, pb = [(u + span * t, v0 + (v1 - v0) * t, gz + .003 * k) for t in (t0, t1)]
                m.beam(pa, pb, .06, STEEL, 4)
            k += 1
        u += 1.6
    for v in (gv0 + .1, gv1 - .1):
        m.beam((gu0 - .1, v, gz - .02), (gu1 + .1, v, gz - .02), .09, STEEL, 4)

    # the bronze group on its plinth, the seven aircrew facing out to the park
    box(-3.2, 3.2, -1.7, 1.1, F - .05, F + 1.25, STONE)
    box(-3.32, 3.32, -1.82, 1.22, F + 1.2, F + 1.4, SHADE)
    crew = [(-2.45, -.3, -.25, "flying"), (-1.6, -.7, -.12, "cap"), (-.8, -.25, .05, "flying"), (0, -.9, 0, "flying"),
            (.82, -.3, .1, "flying"), (1.62, -.75, .16, "cap"), (2.45, -.2, .28, "flying")]
    for i, (u, v, turn, hat) in enumerate(crew):
        arms = [[(.25, 0, 1.42), (.32, .05, 1.12), (.2, .16, .92)], [(.25, 0, 1.42), (.3, -.02, 1.1), (.3, .03, .84)]]
        if i in (1, 4):
            arms[0] = [(.25, 0, 1.42), (.28, .12, 1.2), (.15, .3, 1.3)]                           # a flying helmet in his hand
        f = figure(BRONZE, hat=hat if hat == "flying" else "helmet", coat=.6, arms=arms)
        put(m, f, math.pi + turn, u, v, F + 1.38, 1.5)

    # ---- the wings: a Piccadilly screen wall and Doric columns on the park side --------------------------------------------
    WT = F + 3.7
    for side, u_hall, u_end in ((-1, U0, WU0), (1, U1, WU1)):
        lo_u, hi_u = sorted((u_hall - side * .2, u_end))
        g = min(grade(p, *_xy(u, v, a)) for u in (lo_u, hi_u, (lo_u + hi_u) / 2) for v in (W0, W1))
        box(lo_u, hi_u, W0 - .02, W1 + .02, max(min(g, F) - .5, p["ground_min"] - .6), F - .02, JOINT)                    # the wing's podium
        box(lo_u, hi_u, W1 - .5, W1, F - .05, WT - .3, STONE)                                        # the screen wall
        L = hi_u - lo_u
        cols = max(2, round(L / 2.7))
        for i in range(cols):
            uc = lo_u + .6 + (L - 1.2) * i / (cols - 1) if side > 0 else hi_u - .6 - (L - 1.2) * i / (cols - 1)
            if abs(uc - u_hall) < .7:
                continue
            column(uc, W0 + .45, F, WT - .65, .34, 12)
            box(uc - .3, uc + .3, W1 - .02, W1 + .06, F - .03, WT - .31, SHADE)                       # its pilaster on the street side
        box(lo_u + .02, hi_u - .02, W0 + .05, W1 - .02, WT - .67, WT, STONE)                                        # the architrave and frieze
        box(lo_u - (.25 if side < 0 else 0), hi_u + (.25 if side > 0 else 0), W0 - .2, W1 + .18, WT - .02, WT + .35, SHADE)
        box(lo_u - (.1 if side < 0 else 0) + (.4 if side > 0 else 0), hi_u + (.1 if side > 0 else 0) - (.4 if side < 0 else 0),
            W0 + .1, W1 - .1, WT + .33, WT + .62, STONE)

    m.verts = [(u * c - v * s, u * s + v * c, z) for u, v, z in m.verts]
    return m


def _xy(u, v, a):
    c, s = math.cos(a), math.sin(a)
    return u * c - v * s, u * s + v * c


if __name__ == "__main__":
    import _memwest_kit
    _memwest_kit.run(NAME, build, FINISH, BUDGET)
