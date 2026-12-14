"""The Victoria and Albert Museum (Historic England 1190187, grade I; OSM way 29795): Aston Webb's 1899-1909 Cromwell Road and
Exhibition Road fronts, and the museum's back ranges as plain blocks at their LiDAR heights.

Survey frame (albert_bridge_survey.json "v-and-a"): x across, +y south-south-east at Cromwell Road, z metres OD; +x is the
Exhibition Road side (west), -x the Brompton Oratory side (east). Heights from the EA 1 m LiDAR: DSM 73.2 m OD on the figure of Fame
over the lantern (x 4, y 75); the octagonal lantern's top stage 57-61 m, its lower stage 52 m, the square stage of the tower 43-45 m;
the fronts' roofs 31-33 m over ground at 8.0-8.6 m (DTM; 5.9 m in the basement areas behind the pavement walls); the two mid-front
pavilions and the two corner pavilions peak at 43-44 m (turret and dome tops). Composition from Commons photographs (look-only, never
traced): the stone central block with the great round-arched entrance, the niche group over it, the attic with roundels and the
segmental balustraded gable; the tower's square stage with corner aedicules, the two colonnaded octagonal stages, and the crown of
four pinnacles and open flying ribs under the small lantern and Fame; the wings' stone ground-floor arcade and first-floor windows
with statues in niches, the tall red brick frieze, the bracketed cornice and balustrade; the pedimented pavilions with banded brick
and stone and striped octagonal turrets with spirelets; the domed corner pavilions. Webb's carving, reliefs, arms and lettering are
left out (no inscription: the list text cites none).

The back ranges (the 1860s-1880s courts, the Henry Cole Wing) are BACK: rectangles of a 5 m grid in this frame, each at the 70th
percentile of the EA DSM over it (two 3x3 median passes, cells merged within 2.5 m, rounded to 0.5 m), clipped to the OSM outline
outside the two fronts' ranges (y >= 68.5 m, and the Exhibition Road range 14 m deep).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import clip, lathe, obox, prism, solid  # noqa: E402
from urban import KitMesh  # noqa: E402

FINISH = {"va-brick": "cd673d", "va-brick-back": "b4603f", "va-glass": "3d4850", "va-recess": "7a6d5d", "va-door": "4b3a30",
          "va-roof": "7d7476"}
INSCRIPTIONS = {}
# 22000: the museum's footprint is 32 789 m2 with a 230 m Cromwell Road front and an 86 m Exhibition Road front, each modelled bay by
# bay (about 30 bays of arcade, windows and niche statues), on top of the 65 m tower and four pavilions; 15000 left the fronts bare.
BUDGET = {"v-and-a": 22000}

STONE, SHADE, BRICK = "portland", "portland-shade", "va-brick"
BASE_TOP = 9.0          # the base solid's top: just over the pavement (8.0-8.6 m OD) and the garden court (7-8 m DSM)
FRONT_Y = 68.5          # the Cromwell Road range: the outline north of this line (the DSM's 31-35 m band)
TOWER = (4.5, 75.4)     # the tower's axis (the DSM's 73.2 m point is at x 4, y 75)
CUTS = (-91.0, -60.0, -45.3, -16.6, 25.6, 52.7, 69.1, 99.5)   # the front's parts: corner, wing, pavilion, wing, centre, ...
KINDS = ("corner", "wing", "pav", "wing", "central", "wing", "pav", "wing", "corner")
TURRETS = (-52.65, 60.9)                         # the pavilions' striped turrets (DSM peaks x -54, 61)
DOMES = ((-98.0, 73.4, 5.3), (106.5, 76.0, 5.6))  # the corner pavilions' domes: axis and drum apothem (DSM peaks 43.4, 44.0 m)


def exh_inner(y):
    """The Exhibition Road range's inner wall: 14 m in from the front (100.2, -3.6)-(114.2, 81.2)."""
    return 100.2 + 14.0 * (y + 3.6) / 84.8 - 14.0


BACK = [
    (26.0, [(-12.0, 63.5), (-97.96, 63.5), (-98.21, 65.09), (-102.0, 64.73), (-102.0, 68.5), (-12.0, 68.5)]),
    (28.5, [(-2.0, 58.5), (-12.0, 58.5), (-12.0, 68.5), (-2.0, 68.5)]),
    (31.0, [(13.0, 58.5), (-2.0, 58.5), (-2.0, 68.5), (13.0, 68.5)]),
    (25.0, [(73.0, 63.5), (13.0, 63.5), (13.0, 68.5), (73.0, 68.5)]),
    (25.0, [(98.0, 67.87), (94.8, 48.5), (73.0, 48.5), (73.0, 68.5), (98.0, 68.5)]),
    (25.5, [(-97.0, 53.5), (-97.0, 63.5), (-12.0, 63.5), (-12.0, 53.5)]),
    (24.5, [(13.0, 58.5), (13.0, 63.5), (33.0, 63.5), (33.0, 58.5)]),
    (24.5, [(33.0, 43.5), (33.0, 63.5), (73.0, 63.5), (73.0, 43.5)]),
    (24.0, [(-97.0, 58.5), (-97.0, 48.5), (-110.58, 48.5), (-111.64, 55.8), (-97.08, 57.94), (-97.17, 58.5)]),
    (25.5, [(-12.0, 48.5), (-12.0, 58.5), (-2.0, 58.5), (-2.0, 48.5)]),
    (27.0, [(-2.0, 18.5), (-2.0, 58.5), (13.0, 58.5), (13.0, 18.5)]),
    (24.5, [(13.0, 53.5), (13.0, 58.5), (33.0, 58.5), (33.0, 53.5)]),
    (25.5, [(-97.0, 48.5), (-97.0, 53.5), (-27.0, 53.5), (-27.0, 48.5)]),
    (23.0, [(-27.0, 18.5), (-27.0, 53.5), (-12.0, 53.5), (-12.0, 18.5)]),
    (21.5, [(13.0, 18.5), (13.0, 53.5), (33.0, 53.5), (33.0, 18.5)]),
    (26.0, [(-102.0, 48.5), (-82.0, 48.5), (-82.0, 43.5), (-101.87, 43.5), (-102.0, 44.31)]),
    (32.5, [(-82.0, 43.5), (-82.0, 48.5), (-47.0, 48.5), (-47.0, 43.5)]),
    (28.0, [(-47.0, 43.5), (-47.0, 48.5), (-42.0, 48.5), (-42.0, 43.5)]),
    (25.0, [(-42.0, 43.5), (-42.0, 48.5), (-27.0, 48.5), (-27.0, 43.5)]),
    (23.5, [(-12.0, 18.5), (-12.0, 48.5), (-2.0, 48.5), (-2.0, 18.5)]),
    (25.5, [(73.0, 38.5), (73.0, 48.5), (93.0, 48.5), (93.0, 38.5)]),
    (26.0, [(-87.0, 43.5), (-87.0, 23.5), (-98.78, 23.5), (-101.87, 43.5)]),
    (34.0, [(-87.0, 38.5), (-87.0, 43.5), (-57.0, 43.5), (-57.0, 38.5)]),
    (36.5, [(-57.0, 8.5), (-57.0, 43.5), (-42.0, 43.5), (-42.0, 8.5)]),
    (28.0, [(-42.0, 3.5), (-42.0, 43.5), (-32.0, 43.5), (-32.0, 3.5)]),
    (24.0, [(-32.0, 38.5), (-32.0, 43.5), (-27.0, 43.5), (-27.0, 38.5)]),
    (25.5, [(33.0, 38.5), (33.0, 43.5), (63.0, 43.5), (63.0, 38.5)]),
    (28.5, [(63.0, -1.5), (63.0, 43.5), (73.0, 43.5), (73.0, -1.5)]),
    (35.0, [(-87.0, 33.5), (-87.0, 38.5), (-57.0, 38.5), (-57.0, 33.5)]),
    (26.5, [(-32.0, -1.5), (-32.0, 38.5), (-27.0, 38.5), (-27.0, -1.5)]),
    (26.0, [(33.0, 33.5), (33.0, 38.5), (58.0, 38.5), (58.0, 33.5)]),
    (27.0, [(58.0, -1.5), (58.0, 38.5), (63.0, 38.5), (63.0, -1.5)]),
    (29.0, [(73.0, 18.5), (73.0, 38.5), (83.0, 38.5), (83.0, 18.5)]),
    (26.0, [(83.0, 18.5), (83.0, 38.5), (93.0, 38.5), (93.0, 37.59), (89.85, 18.5)]),
    (34.5, [(-87.0, 8.5), (-87.0, 33.5), (-82.0, 33.5), (-82.0, 8.5)]),
    (37.5, [(-82.0, 8.5), (-82.0, 33.5), (-72.0, 33.5), (-72.0, 8.5)]),
    (34.0, [(-72.0, 8.5), (-72.0, 33.5), (-57.0, 33.5), (-57.0, 8.5)]),
    (25.0, [(33.0, -6.5), (33.0, 33.5), (38.0, 33.5), (38.0, -6.5)]),
    (26.0, [(38.0, -1.5), (38.0, 33.5), (58.0, 33.5), (58.0, -1.5)]),
    (26.0, [(-97.0, 23.5), (-87.0, 23.5), (-87.0, -6.5), (-94.15, -6.5), (-97.0, 11.96)]),
    (25.5, [(-27.0, -1.5), (-27.0, 18.5), (33.0, 18.5), (33.0, -1.5)]),
    (26.0, [(73.0, -1.5), (73.0, 18.5), (88.0, 18.5), (88.0, 7.3), (86.55, -1.5)]),
    (27.5, [(-87.0, -1.5), (-87.0, 8.5), (-82.0, 8.5), (-82.0, -1.5)]),
    (34.0, [(-82.0, 3.5), (-82.0, 8.5), (-47.0, 8.5), (-47.0, 3.5)]),
    (28.0, [(-47.0, 3.5), (-47.0, 8.5), (-42.0, 8.5), (-42.0, 3.5)]),
    (26.0, [(-82.0, -1.5), (-82.0, 3.5), (-77.0, 3.5), (-77.0, -1.5)]),
    (21.0, [(-77.0, -21.5), (-77.0, 3.5), (-62.0, 3.5), (-62.0, -21.5)]),
    (28.0, [(-62.0, -1.5), (-62.0, 3.5), (-47.0, 3.5), (-47.0, -1.5)]),
    (25.0, [(-47.0, -1.5), (-47.0, 3.5), (-32.0, 3.5), (-32.0, -1.5)]),
    (23.5, [(-87.0, -6.5), (-87.0, -1.5), (-77.0, -1.5), (-77.0, -6.5)]),
    (22.0, [(-62.0, -1.5), (-42.0, -1.5), (-42.0, -91.5), (-60.42, -91.5), (-60.79, -89.41), (-62.0, -89.6)]),
    (24.0, [(-42.0, -6.5), (-42.0, -1.5), (-22.0, -1.5), (-22.0, -6.5)]),
    (25.0, [(38.0, -31.5), (38.0, -1.5), (58.0, -1.5), (58.0, -2.3), (57.08, -2.27), (54.62, -31.5)]),
    (22.5, [(-77.0, -6.5), (-77.0, -11.5), (-93.37, -11.5), (-94.15, -6.5)]),
    (22.0, [(-42.0, -6.5), (-27.0, -6.5), (-27.0, -96.5), (-36.52, -96.5), (-42.0, -95.82)]),
    (21.0, [(-92.0, -11.5), (-77.0, -11.5), (-77.0, -41.5), (-88.74, -41.5), (-92.0, -20.39)]),
    (21.5, [(-77.0, -76.5), (-77.0, -21.5), (-62.0, -21.5), (-62.0, -76.5)]),
    (13.5, [(68.0, -36.5), (58.0, -36.5), (58.0, -30.9), (66.13, -28.87), (65.47, -35.61), (68.0, -36.01)]),
    (16.0, [(-27.0, -36.5), (-27.0, -31.5), (-22.0, -31.5), (-22.0, -36.5)]),
    (25.5, [(38.0, -91.5), (38.0, -31.5), (53.0, -31.5), (53.0, -69.76), (51.94, -69.62), (49.92, -91.5)]),
    (17.5, [(58.0, -31.5), (58.0, -70.4), (53.0, -69.76), (53.0, -31.5), (54.62, -31.5), (54.6, -31.75), (55.6, -31.5)]),
    (23.5, [(-27.0, -56.5), (-27.0, -36.5), (-22.0, -36.5), (-22.0, -56.5)]),
    (16.0, [(-22.0, -41.5), (-22.0, -36.5), (-17.0, -36.5), (-17.0, -41.5)]),
    (12.5, [(-17.0, -41.5), (-17.0, -36.5), (-12.0, -36.5), (-12.0, -41.5)]),
    (25.0, [(33.0, -61.5), (33.0, -36.5), (38.0, -36.5), (38.0, -61.5)]),
    (17.5, [(58.0, -36.5), (63.0, -36.5), (63.0, -71.05), (58.0, -70.4)]),
    (22.0, [(63.0, -41.5), (63.0, -36.5), (68.0, -36.5), (68.0, -41.5)]),
    (40.0, [(93.0, -50.31), (92.61, -50.26), (91.72, -56.5), (68.0, -56.5), (68.0, -36.5), (71.14, -36.5), (93.0, -39.94)]),
    (21.5, [(-87.0, -41.5), (-77.0, -41.5), (-77.0, -76.5), (-83.33, -76.5), (-87.0, -52.74)]),
    (23.5, [(-22.0, -46.5), (-22.0, -41.5), (-7.0, -41.5), (-7.0, -46.5)]),
    (32.0, [(-7.0, -46.5), (-7.0, -41.5), (18.0, -41.5), (18.0, -46.5)]),
    (24.0, [(18.0, -46.5), (18.0, -41.5), (33.0, -41.5), (33.0, -46.5)]),
    (40.0, [(63.0, -41.5), (68.0, -41.5), (68.0, -86.5), (63.0, -86.5), (63.0, -77.11), (63.85, -71.16), (63.0, -71.05)]),
    (40.0, [(93.0, -46.5), (93.0, -41.5), (94.57, -41.5), (94.57, -41.51), (95.25, -41.66), (94.56, -46.5)]),
    (23.5, [(-22.0, -56.5), (-22.0, -46.5), (-12.0, -46.5), (-12.0, -56.5)]),
    (32.0, [(-12.0, -51.5), (-12.0, -46.5), (3.0, -46.5), (3.0, -51.5)]),
    (33.0, [(3.0, -56.5), (3.0, -46.5), (23.0, -46.5), (23.0, -56.5)]),
    (25.5, [(23.0, -56.5), (23.0, -46.5), (33.0, -46.5), (33.0, -56.5)]),
    (31.5, [(-12.0, -56.5), (-12.0, -51.5), (-2.0, -51.5), (-2.0, -56.5)]),
    (33.0, [(-2.0, -61.5), (-2.0, -51.5), (3.0, -51.5), (3.0, -61.5)]),
    (19.5, [(-27.0, -66.5), (-27.0, -56.5), (-12.0, -56.5), (-12.0, -66.5)]),
    (23.5, [(-12.0, -61.5), (-12.0, -56.5), (-7.0, -56.5), (-7.0, -61.5)]),
    (30.5, [(-7.0, -61.5), (-7.0, -56.5), (-2.0, -56.5), (-2.0, -61.5)]),
    (33.0, [(3.0, -61.5), (3.0, -56.5), (18.0, -56.5), (18.0, -61.5)]),
    (26.0, [(18.0, -61.5), (18.0, -56.5), (23.0, -56.5), (23.0, -61.5)]),
    (22.5, [(23.0, -61.5), (23.0, -56.5), (28.0, -56.5), (28.0, -61.5)]),
    (20.0, [(28.0, -61.5), (28.0, -56.5), (33.0, -56.5), (33.0, -61.5)]),
    (41.5, [(68.0, -71.5), (68.0, -56.5), (91.72, -56.5), (89.58, -71.5)]),
    (15.5, [(-12.0, -76.5), (-12.0, -61.5), (-7.0, -61.5), (-7.0, -76.5)]),
    (21.5, [(-7.0, -66.5), (-7.0, -61.5), (-2.0, -61.5), (-2.0, -66.5)]),
    (31.5, [(-2.0, -66.5), (-2.0, -61.5), (13.0, -61.5), (13.0, -66.5)]),
    (16.5, [(13.0, -71.5), (13.0, -61.5), (38.0, -61.5), (38.0, -71.5)]),
    (21.5, [(-27.0, -96.5), (-27.0, -66.5), (-17.0, -66.5), (-17.0, -95.95), (-26.79, -96.5)]),
    (15.5, [(-17.0, -71.5), (-17.0, -66.5), (-12.0, -66.5), (-12.0, -71.5)]),
    (17.5, [(-7.0, -76.5), (-7.0, -66.5), (13.0, -66.5), (13.0, -76.5)]),
    (19.0, [(-17.0, -81.5), (-17.0, -71.5), (-12.0, -71.5), (-12.0, -81.5)]),
    (16.0, [(13.0, -76.5), (13.0, -71.5), (33.0, -71.5), (33.0, -76.5)]),
    (25.5, [(33.0, -71.5), (38.0, -71.5), (38.0, -94.56), (33.0, -94.65)]),
    (40.0, [(68.0, -86.5), (68.0, -71.5), (88.0, -71.5), (88.0, -86.5)]),
    (23.5, [(-82.0, -76.5), (-62.0, -76.5), (-62.0, -86.5), (-77.82, -86.5), (-78.23, -82.37), (-82.0, -82.86)]),
    (19.5, [(-12.0, -81.5), (-12.0, -76.5), (-2.0, -76.5), (-2.0, -81.5)]),
    (26.0, [(-2.0, -91.5), (-2.0, -76.5), (33.0, -76.5), (33.0, -91.5)]),
    (23.5, [(-17.0, -91.5), (-17.0, -81.5), (-12.0, -81.5), (-12.0, -91.5)]),
    (26.5, [(-12.0, -81.5), (-2.0, -81.5), (-2.0, -95.27), (-6.47, -95.35), (-12.0, -95.66)]),
    (23.5, [(-67.0, -86.5), (-62.0, -86.5), (-62.0, -89.6), (-67.0, -90.37)]),
    (34.5, [(88.0, -86.5), (88.0, -88.43), (87.69, -90.63), (85.46, -90.31), (85.29, -91.5), (60.95, -91.5), (61.66, -86.5)]),
    (20.5, [(-57.0, -91.5), (-42.0, -91.5), (-42.0, -95.82), (-57.0, -93.98)]),
    (24.5, [(-17.0, -91.5), (-12.0, -91.5), (-12.0, -95.66), (-17.0, -95.95)]),
    (26.0, [(-2.0, -91.5), (33.0, -91.5), (33.0, -94.65), (-2.0, -95.27)]),
    (25.0, [(38.0, -91.5), (48.0, -91.5), (48.0, -94.39), (38.0, -94.56)]),
    (34.5, [(63.0, -91.5), (85.29, -91.5), (84.57, -96.5), (82.14, -96.5), (63.0, -93.76)]),]


# ---- helpers -------------------------------------------------------------------------------------------------------------------

def tidy(poly):
    """Without repeated points or points on the line through their neighbours (their caps would make zero-area triangles)."""
    pts = [tuple(p) for p in poly]
    changed = True
    while changed and len(pts) > 3:
        changed = False
        for i, p in enumerate(pts):
            a, c = pts[i - 1], pts[(i + 1) % len(pts)]
            if math.dist(p, a) < .05 or abs((c[0] - a[0]) * (p[1] - a[1]) - (c[1] - a[1]) * (p[0] - a[0])) < 1e-3:
                pts.pop(i)
                changed = True
                break
    return pts


class Solids:
    """Closed solids whose bottoms and tops each sit a hair apart, so no two of them share a vertex (the QA welds coincident
    vertices) and no two caps lie in one plane."""

    def __init__(self, m):
        self.m, self.k = m, 0

    def block(self, poly, z0, z1, wall, roof):
        self.k += 1
        pts = tidy(poly)
        n = len(pts)
        z0, z1 = z0 + 7e-5 * self.k, z1 + 3e-4 * self.k
        solid(self.m, [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]], [wall] * (n + 1) + [roof])


class Edge:
    """A wall of the outline in its own frame: u along it from a, v out of the building, z metres OD."""

    def __init__(self, a, b, k, turns=(True, True)):
        self.a, self.L, self.k, self.turns = a, math.dist(a, b), k, turns
        self.d = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.d[1], -self.d[0])   # outward: right of a counter-clockwise edge

    def p(self, u, v):
        return (self.a[0] + self.d[0] * u + self.n[0] * v, self.a[1] + self.d[1] * u + self.n[1] * v)


BACKS = [0]


def back(v0):
    """A buried back face a hair off every recent one's, so parts overlapping in the wall never share its plane."""
    BACKS[0] += 1
    return v0 - .0015 * (BACKS[0] % 37) if v0 < 0 else v0


def ebox(m, e, u0, u1, v0, v1, z0, z1, color, sheen=False):
    v0 = back(v0)
    prism(m, [e.p(u0, v0), e.p(u1, v0), e.p(u1, v1), e.p(u0, v1)], z0, z1, color, sheen)


def esec(m, e, pts, v0, v1, color, sheen=False):
    """A section in u-z run out from v0 to v1."""
    v0 = back(v0)
    solid(m, [[(*e.p(u, v0), z) for u, z in pts], [(*e.p(u, v1), z) for u, z in pts]], color, sheen)


def arch(u, r, z0, zs, n=4):
    """A round-headed opening's section: jambs from z0, the semicircle springing at zs."""
    return [(u - r, z0), (u + r, z0)] + [(u + r * math.cos(math.pi * i / n), zs + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def ring(u, r0, r1, zs, n=4):
    """An archivolt's section: the half annulus between r0 and r1 springing at zs."""
    return ([(u + r1 * math.cos(math.pi * i / n), zs + r1 * math.sin(math.pi * i / n)) for i in range(n + 1)]
            + [(u + r0 * math.cos(math.pi * i / n), zs + r0 * math.sin(math.pi * i / n)) for i in range(n, -1, -1)])


def figure(m, x, y, z, h=1.9):
    """A standing statue: robe, shoulders, head."""
    lathe(m, x, y, [(z, .27 * h / 1.9), (z + .76 * h, .2 * h / 1.9), (z + .84 * h, .11 * h / 1.9), (z + h, .05)], STONE, 5)


def octagon(m, x, y, levels, color, sheen=False):
    """An octagon about (x, y) at (z, apothem) levels, flats square to the axes."""
    lathe(m, x, y, [(z, a / math.cos(math.pi / 8)) for z, a in levels], color, 8, sheen)


# ---- the fronts ------------------------------------------------------------------------------------------------------------------

def bands(m, e, kind):
    """The courses that run round every front: plinth, stone facing to the first floor's head, string course, cornice and
    balustrade. Each edge's set sits a few millimetres off its neighbours' so corner overlaps never share a plane."""
    dz = .004 * (e.k % 3)
    rows = [(8.2, 11.4, .32, SHADE), (11.35, 11.6, .38, STONE), (18.15, 18.65, .3, STONE), (27.55, 27.9, .22, STONE),
            (27.85, 28.7, .45, SHADE), (28.65, 29.15, .95, STONE)]
    if kind != "central":
        rows.append((11.0, 25.0, .12, STONE))
    if kind in ("wing", "corner", "side"):
        rows += [(29.14, 29.5, .32, STONE), (29.45, 30.55, .12, SHADE), (30.5, 30.85, .34, STONE)]
    for j, (z0, z1, out, color) in enumerate(rows):
        # past a corner by its own projection; short of a straight joint by a few millimetres, each course its own (no two end
        # faces in one plane)
        ext = [out + .05 if e.L > 2 and t else -.003 * (j + 1) for t in e.turns]
        ebox(m, e, -ext[0], e.L + ext[1], -.3, out, z0 + dz, z1 + dz, color)


def ground_arch(m, e, uc, r=1.75):
    esec(m, e, arch(uc, r, 11.7, 15.9, 5), .05, .17, "va-glass", True)
    esec(m, e, ring(uc, r, r + .4, 15.9, 5), -.1, .26, STONE)
    ebox(m, e, uc - 1.1, uc + 1.1, .2, .36, 9.3, 10.9, "va-glass", True)   # the basement's window over the area
    ebox(m, e, uc - r - .4, uc - r, -.08, .24, 11.62, 15.88, STONE)
    ebox(m, e, uc + r, uc + r + .4, -.08, .24, 11.62, 15.88, STONE)
    ebox(m, e, uc - r + .05, uc + r - .05, .1, .21, 15.75, 15.95, SHADE)
    ebox(m, e, uc - .25, uc + .25, -.1, .32, 15.9 + r + .1, 18.2, STONE)


def ground_rect(m, e, uc):
    """The centre block's ground-floor windows: two lights of two tiers."""
    ebox(m, e, uc - 2.15, uc + 2.15, -.1, .2, 11.7, 17.4, STONE)
    for s in (-1.2, 1.2):
        ebox(m, e, uc + s - .72, uc + s + .72, .1, .235, 11.95, 17.15, "va-glass", True)
        ebox(m, e, uc + s - .7, uc + s + .7, .2, .25, 15.0, 15.2, SHADE)


def first_floor(m, e, uc, w=6.2):
    hw = min(2.15, w / 2 - .05)
    ebox(m, e, uc - hw, uc + hw, -.1, .2, 18.9, 24.5, STONE)
    for s in (-1.2, 1.2):
        ebox(m, e, uc + s - .72, uc + s + .72, .1, .235, 19.15, 24.2, "va-glass", True)


def niche(m, e, ub):
    """A pier with a statue in its niche between two bays."""
    ebox(m, e, ub - .5, ub + .5, -.1, .28, 18.7, 24.9, STONE)
    ebox(m, e, ub - .36, ub + .36, -.1, .52, 19.4, 19.8, SHADE)
    ebox(m, e, ub - .44, ub + .44, -.1, .56, 22.05, 22.5, STONE)
    figure(m, *e.p(ub, .42), 19.78, 2.0)


def shaft(m, e, u0, u1, top=27.5):
    """A pavilion's banded corner: red brick with stone courses."""
    u0, u1 = u0 - (.25 if u0 <= 0 else 0), u1 + (.25 if u1 >= e.L else 0)   # round the corner
    dz = .006 * (e.k % 3)   # the corner's two shafts overlap: their courses a hair apart
    ebox(m, e, u0, u1, -.1, .5, 11.4 + dz, top + dz, BRICK)
    for z in (13.0, 15.8, 18.6, 21.4, 24.2):
        ebox(m, e, u0 - .04, u1 + .04, -.1, .56, z + dz, z + .5 + dz, STONE)


def roof_slab(m, e, depth):
    """A slate roof behind the balustrade, ridge at 31.9 m (the DSM's 31-33 m)."""
    if depth < 6:
        return
    sec = [(-1.6, 29.05), (-depth + 1.0, 29.05), (-depth + 3.2, 31.9), (-3.8, 31.9)]
    solid(m, [[(*e.p(.3, v), z) for v, z in sec], [(*e.p(e.L - .3, v), z) for v, z in sec]], "va-roof")


def wing(m, e, bay=6.2):
    n = max(1, round((e.L - 2) / bay))
    w = (e.L - 2) / n
    for i in range(n):
        uc = 1 + w * (i + .5)
        ground_arch(m, e, uc, min(1.75, w / 2 - .62))
        first_floor(m, e, uc, w)
    for i in range(n + 1):
        ub = 1 + w * i
        ebox(m, e, ub - .4, ub + .4, -.1, .36, 11.45, 18.2, STONE)
        if 0 < i < n or e.L > 20:
            niche(m, e, ub)
        ebox(m, e, ub - .32, ub + .32, -.1, .36, 29.47, 30.6, STONE)   # the balustrade's pedestals


def corner(m, e):
    shaft(m, e, 0, 2.2)
    shaft(m, e, e.L - 2.2, e.L)
    n = max(1, round((e.L - 4.4) / 4.8))
    w = (e.L - 4.4) / n
    for i in range(n):
        uc = 2.2 + w * (i + .5)
        ground_arch(m, e, uc, min(1.6, w / 2 - .5))
        first_floor(m, e, uc, w)


def pavilion(m, e):
    """The mid-front pavilion: banded corners, the great arched window of both storeys, the pediment with its oculus."""
    shaft(m, e, 0, 2.4)
    shaft(m, e, e.L - 2.4, e.L)
    uc, r = e.L / 2, min(2.8, e.L / 2 - 3.6)
    esec(m, e, arch(uc, r, 11.8, 21.5, 6), .05, .17, "va-glass", True)
    esec(m, e, ring(uc, r, r + .5, 21.5, 6), -.1, .3, STONE)
    for s in (-1, 1):
        ebox(m, e, uc + s * r - .25 + s * .25, uc + s * r + .25 + s * .25, -.08, .28, 11.62, 21.48, STONE)
        ebox(m, e, uc + s * .95 - .07, uc + s * .95 + .07, .1, .2, 11.85, 23.8, SHADE)
    for z in (15.0, 18.4):
        ebox(m, e, uc - r + .05, uc + r - .05, .11, .21, z, z + .2, SHADE)
    ebox(m, e, uc - .3, uc + .3, -.1, .36, 21.5 + r + .2, 27.6, STONE)
    rise = 3.6
    esec(m, e, [(-.3, 29.13), (e.L + .3, 29.13), (uc, 29.13 + rise)], -1.2, .9, STONE)
    solid(m, [[(*e.p(uc + .62 * math.cos(a * math.tau / 8), .85), 30.75 + .62 * math.sin(a * math.tau / 8)) for a in range(8)],
              [(*e.p(uc + .62 * math.cos(a * math.tau / 8), .98), 30.75 + .62 * math.sin(a * math.tau / 8)) for a in range(8)]],
          "va-recess")


def central(m, e):
    """The centre block (u from its west end): two bays of windows either side of the entrance bay under the tower."""
    t0, t1 = 12.6, 29.6                       # the entrance bay, under the tower
    for uc in (3.4, 9.2, 33.0, 38.8):
        ground_rect(m, e, uc)
        first_floor(m, e, uc)
    for ub in (6.3, 36.1):
        niche(m, e, ub)
    for uc in (3.4, 9.2, 33.0, 38.8):          # the attic's roundels
        solid(m, [[(*e.p(uc + .85 * math.cos(a * math.tau / 8), -.1), 31.55 + .85 * math.sin(a * math.tau / 8)) for a in range(8)],
                  [(*e.p(uc + .85 * math.cos(a * math.tau / 8), .22), 31.55 + .85 * math.sin(a * math.tau / 8)) for a in range(8)]],
              SHADE)
    dz = .004 * (e.k % 3)
    ebox(m, e, -.46, e.L + .46, -.3, .45, 33.45 + dz, 33.95 + dz, STONE)          # the attic cornice
    ebox(m, e, -.16, e.L + .16, -.3, .15, 33.93 + dz, 34.65 + dz, STONE)          # and parapet
    # the entrance bay: a frontispiece to 34.6 m, the great arch, porch, doors and lunette, the niche group, the octagonal buttresses
    uc = (t0 + t1) / 2
    ebox(m, e, t0, t1, -.5, .6, 9.06, 34.6, STONE)
    esec(m, e, ring(uc, 4.6, 6.1, 16.8, 8), .3, 1.0, STONE)
    esec(m, e, ring(uc, 6.05, 6.5, 16.8, 8), .25, .9, SHADE)
    for s in (-1, 1):
        ebox(m, e, uc + s * 4.6 - .75 + s * .75, uc + s * 4.6 + .75 + s * .75, .32, 1.0, 9.1, 16.78, STONE)
    esec(m, e, arch(uc, 4.6, 9.12, 16.8, 8), .34, .64, "va-recess")
    esec(m, e, arch(uc, 3.9, 16.2, 16.8, 8), .5, .7, "va-glass", True)
    ebox(m, e, uc - 3.9, uc + 3.9, .5, .72, 15.7, 16.25, STONE)
    for s in (-1, 1):
        ebox(m, e, uc + s * 1.55 - 1.2, uc + s * 1.55 + 1.2, .5, .7, 9.13, 13.9, "va-door")
    ebox(m, e, uc - .35, uc + .35, .5, .8, 9.14, 15.75, STONE)
    figure(m, *e.p(uc, .78), 16.23, 2.4)
    ebox(m, e, uc - 5.0, uc + 5.0, .5, .75, 23.5, 27.4, SHADE)                   # the panel with the niche group
    for s in (-1.15, 0, 1.15):
        figure(m, *e.p(uc + s, .95), 24.0, 2.3 if s else 2.6)
    ebox(m, e, uc - 1.8, uc + 1.8, .6, 1.05, 23.6, 24.0, STONE)
    for s in (t0 + 1.3, t1 - 1.3):
        x, y = e.p(s, .9)
        octagon(m, x, y, [(9.1, 1.1), (36.0, 1.1), (36.0, 1.35), (36.6, 1.35), (36.6, 1.0), (38.2, .25)], STONE)
        figure(m, *e.p(s, 1.95), 13.2, 2.2)
        ebox(m, e, s - .5, s + .5, .9, 2.25, 12.9, 13.24, SHADE)
    # the segmental gable on the tower's face, its balustraded rim, and the arms (a plain boss)
    th0 = math.asin(4.58 / 9.4)
    angles = [th0 + (math.pi - 2 * th0) * i / 6 for i in range(7)]
    esec(m, e, [(uc + 9.4 * math.cos(a), 30.0 + 9.4 * math.sin(a)) for a in angles], -2.4, .45, SHADE)
    esec(m, e, [(uc + 10.6 * math.cos(a), 30.0 + 10.6 * math.sin(a)) for a in angles]
         + [(uc + 9.3 * math.cos(a), 30.0 + 9.3 * math.sin(a)) for a in angles[::-1]], -.9, .95, STONE)
    ebox(m, e, uc - 1.6, uc + 1.6, .3, .75, 35.0, 38.2, STONE)


# ---- the tower ---------------------------------------------------------------------------------------------------------------------

def tower(m):
    x, y = TOWER
    hx, hy = 8.5, 6.8
    prism(m, [(x - hx, y - hy), (x + hx, y - hy), (x + hx, y + hy), (x - hx, y + hy)], 33.9, 43.6, STONE)
    prism(m, [(x - hx - .4, y - hy - .4), (x + hx + .4, y - hy - .4), (x + hx + .4, y + hy + .4), (x - hx - .4, y + hy + .4)],
          43.2, 43.8, STONE)
    for sx in (-1, 1):                                       # the corner aedicules: pier, columns, cap, statue
        for sy in (-1, 1):
            cx, cy = x + sx * (hx - .5), y + sy * (hy - .5)
            prism(m, [(cx - 1.2, cy - 1.2), (cx + 1.2, cy - 1.2), (cx + 1.2, cy + 1.2), (cx - 1.2, cy + 1.2)], 34.5, 42.7, STONE)
            prism(m, [(cx - 1.45, cy - 1.45), (cx + 1.45, cy - 1.45), (cx + 1.45, cy + 1.45), (cx - 1.45, cy + 1.45)], 42.6, 44.6,
                  STONE)
            lathe(m, cx + sx * .2, cy + sy * 1.2, [(43.8, 1.05), (45.2, .05)], SHADE, 4)
            if sy > 0:
                for s in (-.75, .75):
                    lathe(m, cx + s, cy + 1.35, [(34.6, .2), (42.65, .2)], STONE, 6)
                figure(m, cx, cy + 1.45, 36.07, 2.3)
    octagon(m, x, y, [(43.55, 6.9), (45.65, 6.9)], STONE)                          # the octagon's podium
    for core, col, ent, z0, z1, n in ((5.4, 6.25, 7.0, 45.55, 51.4, 6), (4.2, 5.0, 5.7, 52.6, 58.2, 4)):
        octagon(m, x, y, [(z0, core), (z1 + .1, core)], "va-recess")
        octagon(m, x, y, [(z1, ent), (z1 + 1.25, ent)], STONE)
        for k in range(8):
            phi = k * math.pi / 4
            c, s = math.cos(phi), math.sin(phi)
            half = col * math.tan(math.pi / 8)
            for t in (-.5, 0, .5):
                px, py = x + col * c - s * half * t, y + col * s + c * half * t
                lathe(m, px, py, [(z0 + .08, .26 if n == 6 else .2), (z1 + .05, .23 if n == 6 else .18)], STONE, n)
            th = phi + math.pi / 8
            R = (col + .2) / math.cos(math.pi / 8)
            obox(m, x + R * math.cos(th), y + R * math.sin(th), .55, .55, z0 + .02, z1 + .03, th, STONE)
        if z1 < 55:
            octagon(m, x, y, [(z1 + 1.18, 5.75), (z1 + 1.32, 5.75)], SHADE)          # the step to the upper stage
    for k in range(8):                                                                # the top balustrade
        phi = k * math.pi / 4
        obox(m, x + 5.45 * math.cos(phi), y + 5.45 * math.sin(phi), 5.45 * math.tan(math.pi / 8) - .05, .15,
             59.38 + .01 * (k % 2), 60.3 + .02 * (k % 2), phi + math.pi / 2, STONE)
    # the crown: a low dome, four pinnacled turrets on the diagonals, four finials, four open flying ribs, the lantern and Fame
    octagon(m, x, y, [(59.3, 4.5), (60.9, 3.8), (62.2, 2.6), (63.0, 1.5)], "lead")
    for k in range(4):
        phi = math.pi / 4 + k * math.pi / 2
        px, py = x + 4.9 * math.cos(phi), y + 4.9 * math.sin(phi)
        lathe(m, px, py, [(59.25, .95), (62.7, .95)], STONE, 4)
        lathe(m, px, py, [(62.6, .8), (63.4, .75), (64.0, .45), (64.6, .08)], STONE, 8)
        fx, fy = x + 5.4 * math.cos(phi - math.pi / 4), y + 5.4 * math.sin(phi - math.pi / 4)
        lathe(m, fx, fy, [(59.4, .42), (61.6, .42), (61.55, .36), (62.4, .05)], STONE, 4)
        pts = []
        for i in range(4):
            a = i / 3 * math.pi / 2
            r, z = 1.3 + 3.4 * math.cos(a), 61.6 + 3.5 * math.sin(a)
            pts.append((x + r * math.cos(phi), y + r * math.sin(phi), z))
        for p0, p1 in zip(pts, pts[1:]):
            m.beam(p0, p1, .34, STONE, 4)
    octagon(m, x, y, [(62.5, 1.6), (66.2, 1.6), (66.2, 1.85), (66.8, 1.85), (66.8, 1.5), (67.9, .9), (68.4, .5)], STONE)
    octagon(m, x, y, [(68.3, .55), (69.2, .5), (69.2, .62), (69.6, .62)], STONE)
    # Fame: robe, shoulders, head, the raised arm with its wreath, the trumpet held low
    lathe(m, x, y, [(69.58, .5), (69.85, .48), (69.85, .42), (70.9, .36), (71.75, .3), (72.1, .26), (72.18, .1), (72.28, .13),
                    (72.52, .13), (72.65, .05)], STONE, 8)
    m.beam((x + .2, y, 72.05), (x + .36, y + .05, 72.85), .065, STONE, 4)
    lathe(m, x + .37, y + .05, [(72.8, .16), (73.15, .1)], STONE, 6)
    m.beam((x - .2, y, 72.05), (x - .5, y + .12, 71.4), .07, STONE, 4)


def turret(m, x, y):
    """A pavilion's hipped roof and its striped octagonal turret: open belfry and stone spirelet (to 47 m)."""
    lathe(m, x, y, [(29.05, 6.0 / math.cos(math.pi / 4)), (35.8, 2.6 / math.cos(math.pi / 4))], "va-roof", 4)
    zs = [33.0 + 1.2 * i for i in range(6)]
    levels = [(z, 2.0 / math.cos(math.pi / 8)) for z in zs]
    colors = [BRICK] + [(BRICK if i % 2 else STONE) for i in range(5) for _ in range(8)] + [STONE]
    lathe(m, x, y, levels, colors, 8)
    octagon(m, x, y, [(38.9, 1.45), (40.6, 1.45)], "va-recess")
    for k in range(4):
        th = math.pi / 8 + k * math.pi / 2
        R = 2.0 / math.cos(math.pi / 8) - .3
        lathe(m, x + R * math.cos(th), y + R * math.sin(th), [(38.92, .3), (40.55, .3)], STONE, 4)
    octagon(m, x, y, [(40.5, 2.25), (41.0, 2.25)], STONE)
    octagon(m, x, y, [(40.95, 1.85), (47.0, .06)], SHADE)


def dome(m, x, y, a):
    """A corner pavilion's dome: drum, lead dome, cupola (to 44.2 m)."""
    octagon(m, x, y, [(29.05, a), (32.8, a)], STONE)
    octagon(m, x, y, [(32.75, a + .35), (33.3, a + .35)], STONE)
    lathe(m, x, y, [(33.25, a), (35.5, a * .93), (37.5, a * .75), (39.2, a * .47), (40.4, a * .22)], "lead", 12)
    octagon(m, x, y, [(40.3, 1.1), (42.3, 1.1)], STONE)
    octagon(m, x, y, [(42.25, 1.3), (43.3, .5), (43.4, .2)], "lead")
    lathe(m, x, y, [(43.35, .12), (44.2, .03)], "lead", 4)


# ---- the museum --------------------------------------------------------------------------------------------------------------------

def front_run(outline):
    """The outline's fronts: from the Exhibition Road front's north end round the Cromwell Road corner to the east corner."""
    i0 = min(range(len(outline)), key=lambda i: math.dist(outline[i], (100.2, -3.6)))
    i1 = min(range(len(outline)), key=lambda i: math.dist(outline[i], (-104.0, 66.1)))
    run = [tuple(outline[(i0 + j) % len(outline)]) for j in range((i1 - i0) % len(outline) + 1)]
    pieces = []
    for a, b in zip(run, run[1:]):
        cuts = [0.0, 1.0]
        for c in CUTS:
            if (a[0] - c) * (b[0] - c) < 0:
                cuts.append((c - a[0]) / (b[0] - a[0]))
        if (a[1] - FRONT_Y) * (b[1] - FRONT_Y) < 0:
            cuts.append((FRONT_Y - a[1]) / (b[1] - a[1]))
        cuts.sort()
        for t0, t1 in zip(cuts, cuts[1:]):
            p = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            q = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            if math.dist(p, q) > .05:
                pieces.append((p, q))
    return pieces


def kind_at(mid):
    if mid[1] < FRONT_Y:
        return "wing" if mid[0] > exh_inner(mid[1]) else None
    for c, kind in zip(CUTS, KINDS):
        if mid[0] < c:
            return kind
    return KINDS[-1]


def v_and_a(p):
    m = KitMesh()
    s = Solids(m)
    outline = [tuple(q) for q in p["outline"]]
    s.block(outline, p["ground_min"] - .3, BASE_TOP, SHADE, SHADE)
    for h, poly in BACK:
        s.block(poly, BASE_TOP, h, "va-brick-back", "va-roof")
    front = clip(outline, lambda q: q[1] - FRONT_Y)
    edges = [-1e3, *(c - .7 for c in CUTS), 1e3]   # the masses part 0.7 m off the fronts' joints: no wall in a course's end plane
    for (lo, hi), kind in zip(zip(edges, edges[1:]), KINDS):
        part = clip(clip(front, lambda q, lo=lo: q[0] - lo), lambda q, hi=hi: hi - q[0])
        s.block(part, BASE_TOP, 29.1, STONE if kind == "central" else BRICK, "va-roof")
        if kind == "central":
            s.block(part, 29.1, 34.0, STONE, "va-roof")
    exh = clip(clip(clip(outline, lambda q: q[1] + 4.0), lambda q: FRONT_Y - q[1]), lambda q: q[0] - exh_inner(q[1]))
    s.block(exh, BASE_TOP, 29.1, BRICK, "va-roof")
    run = front_run(outline)
    dirs = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in run]
    turn = lambda i, j: 0 <= i < len(run) and 0 <= j < len(run) and abs(dirs[i][0] * dirs[j][1] - dirs[i][1] * dirs[j][0]) > .3
    for k, (a, b) in enumerate(run):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        kind = kind_at(mid)
        if kind is None:
            continue
        e = Edge(a, b, k, (turn(k - 1, k) or k == 0, turn(k, k + 1) or k == len(run) - 1))
        if e.L < 4:
            kind = "side"
            if e.L < 2:
                continue   # a jog: its neighbours' courses run past the corner over it
        bands(m, e, kind)
        if kind == "wing":
            wing(m, e)
            roof_slab(m, e, 14.0 if mid[1] < FRONT_Y else min(a[1], b[1]) - FRONT_Y)
        elif kind == "corner":
            corner(m, e)
        elif kind == "pav":
            pavilion(m, e)
        elif kind == "central":
            central(m, e)
    tower(m)
    for x in TURRETS:
        turret(m, x, 79.5)
    for x, y, a in DOMES:
        dome(m, x, y, a)
    # the entrance steps, up from Cromwell Gardens' pavement
    for i, (u0, u1, out, z1) in enumerate(((-6.6, 15.6, 4.4, 8.5), (-6.3, 15.3, 3.6, 8.75), (-6.0, 15.0, 2.8, 9.03))):
        prism(m, [(u0, 83.0 + .1 * i), (u1, 83.0 + .1 * i), (u1, 84.0 + out), (u0, 84.0 + out)], 7.9 + .05 * i, z1, SHADE)
    return m


MODELS = {"v-and-a": v_and_a}
