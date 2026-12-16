"""The Australian War Memorial, Hyde Park Corner (Tonkin Zulaikha Greer Architects with the artist Janet Laurence, unveiled 11
November 2003): a long, low, curved wall of grey-green Verde Laguna granite from Western Australia at the island's southern corner,
its face carrying the names of 23,844 towns where Australian servicemen were born, 47 battle names picked out in larger letters
over them, and water running down it in summer. OSM maps it only as a node (260279816), so it is
sited by its survey site and replaces nothing.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memwest_australian_war_memorial.py

The wall's line is the EA 1 m LiDAR DSM's: a ridge at about 15.1 m OD bowing south through three points (ARC_BNG), 2.6 m over the
grass that slopes down to it from the north (the "amphitheatre" of Wikipedia's account), so the inscribed face is the concave one,
facing north-north-east into the island; behind it the ground drops toward the subway ramp. The wall's thickness, the water
channel at its foot and the names' rows (raised strips: no lettering, 23,844 names do not read as text) are
estimated. Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "australian-war-memorial"
OSM = "node 260279816"
WALL = "granite"
ARC_BNG = ((528388.5, 179752.6), (528399.0, 179747.8), (528410.0, 179753.5))   # the DSM ridge: west end, middle, east end
TOP = 15.1                                                                      # the ridge, m OD
THICK = .9
INSCRIPTIONS = {}
TOPS = {}
BUDGET = 15000
FINISH = {"aw-granite": "8b9488", "aw-granite-dark": "7a8378", "aw-names": "a6ada0", "aw-battle": "bcc2b5", "aw-water": "52605f"}
GRANITE, DARK, NAMES, BATTLE, WATER = "aw-granite", "aw-granite-dark", "aw-names", "aw-battle", "aw-water"


def _circle(p0, p1, p2):
    (ax, ay), (bx, by), (cx, cy) = p0, p1, p2
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.dist((ux, uy), p0)


CENTRE, RADIUS = _circle(*ARC_BNG)
A0 = math.atan2(ARC_BNG[0][1] - CENTRE[1], ARC_BNG[0][0] - CENTRE[0])
A1 = math.atan2(ARC_BNG[2][1] - CENTRE[1], ARC_BNG[2][0] - CENTRE[0])


def ring_at(r, n=8):
    return [(CENTRE[0] + r * math.cos(A0 + (A1 - A0) * i / n), CENTRE[1] + r * math.sin(A0 + (A1 - A0) * i / n)) for i in range(n + 1)]


# the survey outline: the wall and the water channel in front of it (the concave, northern side is toward the centre)
OUTLINE_BNG = ring_at(RADIUS + THICK / 2) + ring_at(RADIUS - THICK / 2 - .55)[::-1]


def build(p):
    from _memwest_kit import KitMesh, grade, local, obox, ribbon

    c = local(p, *CENTRE)
    n = 18
    line = [(c[0] + RADIUS * math.cos(A0 + (A1 - A0) * i / n), c[1] + RADIUS * math.sin(A0 + (A1 - A0) * i / n)) for i in range(n + 1)]
    lows = [min(grade(p, c[0] + r * (x - c[0]) / RADIUS, c[1] + r * (y - c[1]) / RADIUS) for r in (RADIUS - 1, RADIUS + 1))
            for x, y in line]
    foot = max(min(min(lows), p["ground_min"]) - .1, p["ground_min"] - .95)
    m = KitMesh()
    # The wall: one curved granite body, its coping a darker course; the line runs west to east, so its left (+t) is the face
    ribbon(m, line, -THICK / 2, THICK / 2, foot, TOP - .12, GRANITE)
    cap = [(c[0] + RADIUS * math.cos(t), c[1] + RADIUS * math.sin(t))            # the coping, 2 cm past the wall's ends
           for t in (A0 + (A1 - A0) * i / n + (.02 / RADIUS) * (-(i == 0) + (i == n)) for i in range(n + 1))]
    ribbon(m, cap, -THICK / 2 - .02, THICK / 2 + .02, TOP - .14, TOP, DARK)

    # The names on the face: rows of raised strips, the battle names wider and paler, a slab joint every other facet
    for i in range(n):
        (x0, y0), (x1, y1) = line[i], line[i + 1]
        L = math.dist(line[i], line[i + 1])
        ang = math.atan2(y1 - y0, x1 - x0)
        nx, ny = -math.sin(ang), math.cos(ang)                 # the face's outward normal (left of the line)
        g = max(grade(p, (x0 + x1) / 2 + nx * 1.0, (y0 + y1) / 2 + ny * 1.0), lows[i])
        face = THICK / 2 + .005                                # the strips: 1 cm into the face, 2 cm proud of it
        at = lambda f, d: ((x0 + (x1 - x0) * f) + nx * d, (y0 + (y1 - y0) * f) + ny * d)
        rows = [z for z in (g + .55 + .19 * k for k in range(11)) if z < TOP - .35]
        for k, z in enumerate(rows):
            if (i * 3 + k) % 7 == 3:                           # a battle name over the towns
                cx, cy = at(.5, face)
                obox(m, cx, cy, L * .32, .015, z - .05, z + .07, ang, BATTLE)
                continue
            for f0, f1 in ((.06 + .05 * ((i + k) % 3), .46), (.54, .9 - .04 * ((i * k) % 3))):
                cx, cy = at((f0 + f1) / 2, face)
                obox(m, cx, cy, L * (f1 - f0) / 2, .015, z - .025, z + .025, ang, NAMES)
        if i % 2 == 0 and i:
            cx, cy = at(0, face - .005)
            obox(m, cx, cy, .012, .02, g + .1, TOP - .16, ang, DARK)          # a joint between the granite slabs
        # the water channel at the face's foot
        cx, cy = at(.5, THICK / 2 + .3)
        obox(m, cx, cy, L / 2 + .03 * (i % 2), .31, min(lows[i], g) - .2, g + .06 + .004 * (i % 2), ang, WATER)
    return m


if __name__ == "__main__":
    import _memwest_kit
    _memwest_kit.run(NAME, build, FINISH, BUDGET)
