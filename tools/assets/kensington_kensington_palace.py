"""Kensington Palace, Kensington Gardens (Wren, Hawksmoor and Kent, 1689-1727; Historic England list entry 1223861, grade I). OSM way
904705.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensington_kensington_palace.py

The model, in the building's frame (x along AZ 17.5 degrees, the outline's dominant edges; y north; z metres OD): the red-brick ranges
with stone parapet bands and cornices round the two northern courts and Clock Court, three storeys of tall sash windows in
rubbed-brick surrounds, hipped slate roofs with dormers and tall stacks; the King's Gallery front on the south with its central
attic and urns; the state apartments' higher block on the east; the low south-west wings; and the clock tower over the west range of
Clock Court, its clock faces, stone cornice and lead cupola with the weathervane.

Heights from the EA 1 m LiDAR (lm162_kensington_survey.json and the DSM over the plan): the ground 23.3 m OD on the south and in Clock
Court, rising to 24-25 on the north (the DTM's lowest 21.1 on the south-west); the northern ranges' eaves 35-36 and ridges 37.8-39;
Clock Court's ranges 32.5-33.6 under ridges of 34.4-36.3; the King's Gallery 37.6 to a 40.1 ridge; the state apartments' block 40.2
to 43.2; the south-west wings' flat roofs 28.3 and 32.2; the clock tower's cupola at 43.5 (the vane to 45.5, the survey's top
45.5). The ranges' positions follow the DSM where the OSM outline's west edge lies 3 m inside it (Clock Court's west range). The
window rhythm, dressings, dormers, stacks, urns and the cupola are stylised from the palace's well-known composition, not measured
or traced from any photograph. No lettering. Sources: content/landmarks/SOURCES.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensington import gable, hip, outline, run, window  # noqa: E402

NAME = "kensington-palace"
AZ = 17.5
INSCRIPTIONS = []
PALETTE = {"kp-brick": "c2684a", "kp-rubbed": "d7896a", "kp-stone": "e1d6c0", "kp-slate": "877f86", "kp-lead": "a9a6ae",
           "kp-white": "eee9de", "kp-gilt": "d9a52a", "kp-dial": "2f3a4c"}
BR, RB, ST, SL, LD = "kp-brick", "kp-rubbed", "kp-stone", "kp-slate", "kp-lead"
GS, GN = 23.3, 24.2   # the ground on the south and in Clock Court; on the north
# the ranges: x0, x1, y0, y1, eaves (the parapet's top), ridge (None: a flat lead roof)
RANGES = (
    (-37.4, -23.0, 9.0, 54.6, 35.0, 37.8),    # the west range of the north courts
    (-23.0, 5.1, 41.2, 52.9, 35.1, 38.0),     # the north range
    (5.1, 29.4, 41.2, 50.8, 35.15, 38.0),
    (19.6, 29.4, -8.5, 41.3, 36.0, 39.0),     # the east range of the north courts
    (-8.5, 2.5, 9.0, 41.3, 34.8, 36.2),       # the range between the north courts
    (-37.4, 19.6, -1.2, 9.0, 33.2, 36.3),     # Clock Court's north range
    (-31.0, -23.8, -55.0, -1.2, 32.6, 34.6),  # Clock Court's west range, under the clock tower
    (-23.8, 18.2, -37.6, -24.0, 33.6, 35.8),  # Clock Court's south range
    (18.2, 53.5, -40.8, -18.3, 37.6, 40.1),   # the King's Gallery
    (18.2, 55.6, -18.3, -8.5, 40.2, 43.2),    # the state apartments
    (39.8, 53.4, -8.5, 3.5, 37.2, 39.2),
    (10.5, 18.3, -15.0, -1.2, 27.5, None),    # low offices on Clock Court's east side
    (-43.9, -31.0, -55.0, -34.9, 32.2, None),  # the south-west wings
    (-48.05, -31.0, -34.9, -17.4, 28.3, None),
)
# the outward faces with windows: from a to b with the outside on the right, the ground, the storeys' count
FACES = (
    ((18.2, -40.8), (53.5, -40.8), GS, 3), ((-23.8, -37.6), (18.2, -37.6), GS, 3), ((-43.9, -55.0), (-31.0, -55.0), GS, 3),
    ((-31.0, -55.0), (-23.8, -55.0), GS, 3), ((53.5, -40.8), (53.5, -18.3), GS, 3), ((55.6, -18.3), (55.6, -8.5), GS, 3),
    ((53.4, -8.6), (53.4, 3.5), GS, 3), ((29.4, 3.7), (29.4, 50.8), GN, 3), ((29.4, 50.8), (5.1, 50.8), GN, 3),
    ((5.1, 52.9), (-23.0, 52.9), GN, 3), ((-23.0, 54.6), (-37.4, 54.6), GN, 3), ((-37.4, 54.6), (-37.4, -.2), GN, 3),
    ((-48.05, -17.4), (-48.05, -34.9), GS, 2), ((-43.9, -34.9), (-43.9, -55.0), GS, 3),
    ((-23.8, -24.0), (-23.8, -1.2), GS, 3), ((-23.8, -24.0), (10.5, -24.0), GS, 3), ((10.5, -1.2), (-23.8, -1.2), GS, 3),
)
CLOCK = (-27.4, -10.5)   # the clock tower's axis (the DSM's 43.5 m peak)


def dormers(m, x0, x1, y0, y1, top):
    """Pedimented dormers along a hipped range's two long sides, clear of the clock tower and the King's Gallery's attic."""
    from city_landmarks import box
    from civic import wall
    along_x = x1 - x0 > y1 - y0
    length = (x1 - x0) if along_x else (y1 - y0)
    n = int((length - 6.0) // 6.5)
    for j in range(n):
        t = -length / 2 + 3.0 + (j + .5) * (length - 6.0) / n
        for side in (-1, 1):
            if along_x:
                x, y = (x0 + x1) / 2 + t, (y0 + .7 if side < 0 else y1 - .7)
                if y0 < -40 and side < 0 and abs(x - 35.85) < 8.2:
                    continue
                a, b = ((x - .7, y), (x + .7, y)) if side < 0 else ((x + .7, y), (x - .7, y))
                bx0, bx1, by0, by1 = x - .7, x + .7, min(y, y - 1.6 * side), max(y, y - 1.6 * side)
            else:
                x, y = (x0 + .7 if side < 0 else x1 - .7), (y0 + y1) / 2 + t
                if abs(x - CLOCK[0]) < 6 and abs(y - CLOCK[1]) < 3.6:
                    continue
                a, b = ((x, y + .7), (x, y - .7)) if side < 0 else ((x, y - .7), (x, y + .7))
                bx0, bx1, by0, by1 = min(x, x - 1.6 * side), max(x, x - 1.6 * side), y - .7, y + .7
            box(m, bx0, bx1, by0, by1, top - .4, top + 1.5, "kp-white")
            if along_x:
                gable(m, bx0 - .1, bx1 + .1, by0 - .1 * (side < 0), by1 + .1 * (side > 0), top + 1.5, top + 2.2, SL, along="y")
            else:
                gable(m, bx0 - .1 * (side < 0), bx1 + .1 * (side > 0), by0 - .1, by1 + .1, top + 1.5, top + 2.2, SL, along="x")
            with wall(m, a, b):
                window(m, 0, -.01, top + .05, .8, 1.15, "kp-white")


def build(p):
    from city_landmarks import box, lathe, prism
    from civic import wall
    from urban import KitMesh

    m = KitMesh()
    k = [0]

    def lift():
        k[0] += 1
        return k[0] * .007

    prism(m, outline(p, AZ), p["ground_min"] - .3, GS + .3, RB)          # a plinth on the whole outline
    for x0, x1, y0, y1, top, ridge in RANGES:
        g = GS if y0 < 0 else GN
        e = lift()                                   # no two ranges share a horizontal plane
        top += e
        box(m, x0, x1, y0, y1, GS - .5 + e, top - .9, BR)
        box(m, x0 - .12, x1 + .12, y0 - .12, y1 + .12, top - .9, top - .55, ST)    # the cornice
        box(m, x0 - .02, x1 + .02, y0 - .02, y1 + .02, top - .56, top, BR)        # the parapet
        box(m, x0 - .08, x1 + .08, y0 - .08, y1 + .08, top - .02, top + .14, ST)   # its coping
        zb = g + .4 * (top - .9 - g)
        box(m, x0 - .05, x1 + .05, y0 - .05, y1 + .05, zb, zb + .3, ST)            # the first-floor band
        if ridge is None:
            box(m, x0 + .3, x1 - .3, y0 + .3, y1 - .3, top - .5, top + .05, LD)
            continue
        hip(m, x0 + .45, x1 - .45, y0 + .45, y1 - .45, top - .3, ridge, SL)
        dormers(m, x0, x1, y0, y1, top)
        # stacks and dormers along the roof's longer sides
        along_x = x1 - x0 > y1 - y0
        length = (x1 - x0) if along_x else (y1 - y0)
        n = max(1, int(length // 11))
        for j in range(n):
            t = (j + .5) / n
            sx, sy = (x0 + t * (x1 - x0), (y0 + y1) / 2) if along_x else ((x0 + x1) / 2, y0 + t * (y1 - y0))
            hw, hd = (1.3, .55) if along_x else (.55, 1.3)
            box(m, sx - hw, sx + hw, sy - hd, sy + hd, ridge - 1.5, ridge + 2.4, BR)
            box(m, sx - hw - .12, sx + hw + .12, sy - hd - .12, sy + hd + .12, ridge + 2.0, ridge + 2.3, ST)

    for a, b, g, storeys in FACES:
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        top = min(r[4] for r in RANGES if r[0] - .3 <= mx <= r[1] + .3 and r[2] - .3 <= my <= r[3] + .3)
        h = top - .9 - g                             # the wall up to the cornice
        with wall(m, a, b) as w:
            n = max(1, int((w - 2.0) // 3.4))
            for j in range(n):
                x = -w / 2 + 1.0 + (j + .5) * (w - 2.0) / n
                window(m, x, -.01, g + .09 * h, 1.3, .28 * h, RB)
                if storeys > 2:
                    window(m, x, -.01, g + .47 * h, 1.3, .3 * h, RB)
                    window(m, x, -.01, g + .83 * h, 1.3, .11 * h, RB)
                else:
                    window(m, x, -.01, g + .5 * h, 1.3, .36 * h, RB)

    # the King's Gallery's central attic with its urns
    cx, y = 35.85, -40.8
    box(m, cx - 7.0, cx + 7.0, y + .1, y + 4.0, 37.5, 40.3, BR)
    box(m, cx - 7.15, cx + 7.15, y - .05, y + 4.15, 40.25, 40.55, ST)
    for x in (cx - 6.0, cx - 2.0, cx + 2.0, cx + 6.0):
        lathe(m, x, y + .7, [(40.5, .22), (40.7, .22), (40.8, .35), (41.3, .42), (41.6, .2), (41.9, .05)], ST, 8)

    # the clock tower over Clock Court's west range
    tx, ty = CLOCK
    box(m, tx - 2.4, tx + 2.4, ty - 2.4, ty + 2.4, 32.0, 38.3, BR)
    box(m, tx - 2.6, tx + 2.6, ty - 2.6, ty + 2.6, 38.25, 38.7, ST)
    for a, b in (((tx + 2.4, ty - 2.4), (tx + 2.4, ty + 2.4)), ((tx - 2.4, ty + 2.4), (tx - 2.4, ty - 2.4))):
        with wall(m, a, b) as w:
            m.beam((0, .05, 36.1), (0, -.12, 36.1), 1.0, "kp-white", 12)        # the dial
            m.beam((0, -.1, 36.1), (0, -.16, 36.1), .82, "kp-dial", 12)
            box(m, -.05, .05, -.2, -.14, 36.1, 36.85, "kp-gilt")               # the hands
            box(m, .05, .45, -.19, -.15, 36.05, 36.15, "kp-gilt")
    lathe(m, tx, ty, [(38.65, 1.7), (40.8, 1.7), (40.8, 1.9), (41.1, 1.9)], "kp-white", 8)   # the cupola's open stage
    lathe(m, tx, ty, [(41.05, 1.75), (42.2, 1.4), (43.0, .8), (43.5, .25)], LD, 8)
    lathe(m, tx, ty, [(43.45, .12), (45.0, .06)], "kp-gilt", 6)
    box(m, tx - .03, tx + .03, ty - .5, ty + .5, 45.0, 45.5, "kp-gilt")          # the vane
    return m


if __name__ == "__main__":
    run(sys.modules[__name__])
