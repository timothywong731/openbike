"""30 St Mary Axe, the "Gherkin" (Foster + Partners, 2001-04; not listed), from open data only.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/city_30_st_mary_axe.py

The plan is the OSM outline (way 4959489, lm162_city_survey.json): a circle of radius 28.4 m, the tower's widest floor. The apex is the
EA LiDAR DSM top (195.2 m OD, 180.3 m over the plaza; the DSM holds no returns off the glass below it). The profile, from look-only
Commons photographs and the commonly published figures (49 m across at the base, 56 m at its widest about a third of the way up,
narrowing to the dome): a ring of flat facets every 8.3 m (two floors, the diagrid's node rings), each ring turned half a bay on the one
below, so the triangles read as the diagrid's diamonds. Every triangle is a glass pane inset in a dark steel border 0.5 m wide (the
diagrid and its hoops); the six dark bands (the light wells) spiral up anticlockwise seen from above, about 5 degrees a floor; the dome
over the top floors and its lens are dark glass. 36 bays round. One closed skin: nothing stands outside the OSM circle.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _lm162_city import face, run

NAME = "30-st-mary-axe"
FINISH = {"gk-glass": "8fa4ae", "gk-dark": "2e3942", "gk-grid": "434e58", "gk-lens": "1f262d", "gk-base": "6d7378"}
INSCRIPTIONS = {}

SIDES, NODE = 36, 8.3          # bays round; the diagrid's node rings, two floors apart
R0, RM, HM = 24.6, 28.1, 66.0  # radius at the plaza, at the widest floor, and that floor's height
BANDS, TWIST, SHARE = 6, math.radians(5) / 4.15, .34   # light wells, their turn a metre up, their share of each sixth
BORDER = .5


def radius(h, top):
    if h <= HM:
        return R0 + (RM - R0) * math.sin(math.pi / 2 * max(h, 0) / HM)
    t = (h - HM) / (top - HM)
    return RM * math.sqrt(max(0.0, 1 - t ** 1.9))


def inset(m, tri, hint, pane, grid):
    """A pane inset BORDER inside the triangle, the border round it in the grid colour."""
    a, b, c = (math.dist(tri[1], tri[2]), math.dist(tri[2], tri[0]), math.dist(tri[0], tri[1]))
    per = a + b + c
    inc = [(a * tri[0][i] + b * tri[1][i] + c * tri[2][i]) / per for i in range(3)]
    s0 = (per / 2 * (per / 2 - a) * (per / 2 - b) * (per / 2 - c)) ** .5
    k = max(.3, 1 - BORDER / (2 * s0 / per))
    inner = [tuple(inc[i] + k * (v[i] - inc[i]) for i in range(3)) for v in tri]
    face(m, inner, hint, pane, True)
    for i in range(3):
        j = (i + 1) % 3
        face(m, [tri[i], tri[j], inner[j], inner[i]], hint, grid)


def build(p):
    from urban import KitMesh
    m = KitMesh()
    g, top = p["ground"], p["top"] - p["ground"]
    room = min(math.dist((0, 0), q) for q in p["outline"]) - .2
    assert room > RM, room
    heights = [p["ground_min"] - .3 - g] + [NODE * k for k in range(1, 21)] + [171.0, 175.5, 178.5]
    dome = 166.0                       # above this: the dark dome and its lens
    rings = []
    for k, h in enumerate(heights):
        r = radius(h, top)
        rings.append([(r * math.cos((i + .5 * (k % 2)) * math.tau / SIDES), r * math.sin((i + .5 * (k % 2)) * math.tau / SIDES), g + h)
                      for i in range(SIDES)])
    centre = (0, 0, g + HM)

    def facet(tri):
        cx, cy, cz = (sum(v[i] for v in tri) / 3 for i in range(3))
        hint = (cx - centre[0], cy - centre[1], cz - centre[2])
        if cz - g > dome:
            face(m, list(tri), hint, "gk-lens", True)
            return
        well = ((math.atan2(cy, cx) - TWIST * (cz - g)) * BANDS / math.tau) % 1
        if cz - g < 4.5:   # the lobby behind the ground floor's diagrid
            inset(m, tri, hint, "gk-base", "gk-grid")
        else:
            inset(m, tri, hint, "gk-dark" if well < SHARE else "gk-glass", "gk-grid")

    for k in range(len(rings) - 1):
        lo, hi = rings[k], rings[k + 1]
        for i in range(SIDES):
            j = (i + 1) % SIDES
            if k % 2 == 0:   # the ring above is turned half a bay forward
                facet((lo[i], lo[j], hi[i]))
                facet((hi[i], lo[j], hi[j]))
            else:            # this ring is the turned one
                facet((lo[i], hi[j], hi[i]))
                facet((lo[i], lo[j], hi[j]))
    apex = (0, 0, g + top)
    for i in range(SIDES):
        facet((rings[-1][i], rings[-1][(i + 1) % SIDES], apex))
    face(m, rings[0], (0, 0, -1), "gk-base")
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
