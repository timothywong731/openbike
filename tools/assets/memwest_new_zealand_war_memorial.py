"""The New Zealand War Memorial, "Southern Stand", Hyde Park Corner (John Hardwick-Smith, architect, and Paul Dibble, sculptor;
dedicated 11 November 2006): sixteen bronze standards, each a girder of cross-shaped section cut off diagonally at the top, set on
the grass slope at the island's east end, leaning toward the south: nine in a regular grid with a tenth leading them, and six apart
in the pattern of the Southern Cross. Each stands in a concrete foundation with a surround of slate. OSM maps it only as a node
(260278473), so it is sited on that node and replaces nothing.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memwest_new_zealand_war_memorial.py

Built in the survey frame. The layout's dimensions are estimated, none being published: the grid's 2.1 m pitch, the formation
facing south-west down the slope with the leader in front and the Southern Cross group uphill behind it, the standards' heights (2.4
to 5.4 m), their 0.62 m cross arms, the 10 degree lean and the slate surrounds' size. The EA 1 m DSM does not catch the thin bronzes.
The texts, patterns and small sculptures on the bronze and the Southern Cross group's lights are left off. The buried slab under the
standards stands for their concrete foundations (it holds the formation together as one piece). Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "new-zealand-war-memorial"
OSM = "node 260278473"
WALL = "granite"
NODE = (528486.1, 179857.1)
FACE = math.radians(225)                       # the formation's front, as a compass bearing: south-west, down the slope
FWD = (math.sin(FACE), math.cos(FACE))
RIGHT = (FWD[1], -FWD[0])
LEAN = math.radians(10)                        # toward the south

# (right, forward) metres from the node, height over the grass, the diagonal cut's fall across the arms
_GRID = [(r * 2.1, 1.6 + f * 2.1, 3.0 + .6 * (1 - f)) for f in (1, 0, -1) for r in (-1, 0, 1)]
_LEADER = [(0.0, 1.6 + 2.1 + 2.5, 2.4)]
_CROSS = [(.0, -9.6, 5.4), (.35, -4.6, 4.7), (-1.9, -7.0, 5.0), (1.8, -7.8, 4.9), (1.0, -5.9, 4.2), (-4.4, -4.4, 4.5)]
STANDARDS = [(NODE[0] + r * RIGHT[0] + f * FWD[0], NODE[1] + r * RIGHT[1] + f * FWD[1], h) for r, f, h in _GRID + _LEADER + _CROSS]


def _outline(margin=1.0):
    rs = [r for r, _, _ in _GRID + _LEADER + _CROSS]
    fs = [f for _, f, _ in _GRID + _LEADER + _CROSS]
    corners = [(min(rs) - margin, min(fs) - margin), (max(rs) + margin, min(fs) - margin), (max(rs) + margin, max(fs) + margin),
               (min(rs) - margin, max(fs) + margin)]
    return [(round(NODE[0] + r * RIGHT[0] + f * FWD[0], 2), round(NODE[1] + r * RIGHT[1] + f * FWD[1], 2)) for r, f in corners]


OUTLINE_BNG = _outline()
INSCRIPTIONS = {}
TOPS = {"new-zealand-war-memorial": (23.97, "estimated: no height is published; the tallest standard, at the back of the Southern "
                                            "Cross group, taken as 5.4 m along its lean over the slope; the 1 m DSM does not "
                                            "catch the thin bronzes")}
BUDGET = 15000
FINISH = {"nz-bronze": "3f3a35", "nz-bronze-edge": "4d4640", "nz-slate": "3e4246", "nz-footing": "8a8780"}
BRONZE, EDGE, SLATE, FOOTING = "nz-bronze", "nz-bronze-edge", "nz-slate", "nz-footing"


def build(p):
    from _memwest_kit import KitMesh, grade, local, prism, solid

    m = KitMesh()
    ring = [local(p, *q) for q in OUTLINE_BNG]
    floor = min(p["ground_min"], min(grade(p, x, y) for x, y in ring)) - .45
    prism(m, ring, floor - .3, floor, FOOTING)                               # the foundations, under the grass
    lean = (0.0, -math.tan(LEAN))                         # the top's shift per metre of height, south
    fx, fy = FWD
    rx, ry = RIGHT
    for e, n, h in STANDARDS:
        x, y = local(p, e, n)
        g = grade(p, x, y)
        # the slate surround: a square slab, its top a little proud of the grass at its highest corner
        sq = [(x + a * rx * .55 + b * fx * .55, y + a * ry * .55 + b * fy * .55) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        gs = [grade(p, *q) for q in sq]
        prism(m, sq, min(gs) - .15, max(gs) + .03, SLATE)
        top = g + h * math.cos(LEAN)
        for k, (ux, uy, w, t, color, drop) in enumerate(((rx, ry, .31, .05, BRONZE, 0), (fx, fy, .31, .05, EDGE, .02))):
            # one arm of the cross: a plate leaning south, its top cut on a plane falling .45 m across the right-hand arm
            vx, vy = -uy, ux

            def at(a, b, z):
                px, py = x + ux * a + vx * b, y + uy * a + vy * b
                return (px + lean[0] * (z - g), py + lean[1] * (z - g), z)

            corners = ((-w, -t), (w, -t), (w, t), (-w, t))
            bottom = [at(a, b, floor - .05) for a, b in corners]
            cut = []
            for a, b in corners:
                s = a * (ux * rx + uy * ry) + b * (vx * rx + vy * ry)     # the corner's offset along the right-hand arm
                z = top - .45 * (s / .31 + 1) / 2 - drop
                cut.append(at(a, b, z))
            solid(m, [bottom, cut], color)
    return m


if __name__ == "__main__":
    import _memwest_kit
    _memwest_kit.run(NAME, build, FINISH, BUDGET)
