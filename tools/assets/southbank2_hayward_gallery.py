"""The Hayward Gallery, South Bank (LCC/GLC Architects' Department, Norman Engleback's team; opened 1968; Grade II, NHLE 1492622):
stacked board-marked concrete trays round ribbed gallery boxes, the upper galleries' roofs lined with glass pyramid roof lights.

python tools/assets/build_assets.py southbank2_hayward_gallery

Survey (lm164_southbank2_survey.json, OSM way 25913653). The plan is built in the building's own grid, turned 30 degrees from east (u
along Belvedere Road's side, v towards the river), where nearly every OSM edge runs at 30 or 120 degrees. The masses are read from the
EA LiDAR DSM on 2 m and 1 m grids in that frame (heights m OD; the ground round it is 2.9-4 m OD, the raised walkways outside it 10):
- the sculpture courts' floors at 17.4 over most of the outline, the north-east court at 16.5, the west wing at 15.3 and the glazed
  foyer at the north corner at about 14.5;
- the west upper gallery (u -27..-8.5, v -2..10.5) with its roof at 25.1, the east upper gallery (u -1.5..20.5, v -22.4..-2.6) at
  26.4, each with pyramids to 26.2 and 27.8;
- the link between them at 21.2, the stair and plant block at 27 and the lift tower at 30.2, the DSM top; the north stair tower at 26.7.
Each court is a deep board-marked tray cantilevered over the ribbed lower walls (set 1.6 m in), with its parapet; each upper gallery
is a ribbed box set back on a board-marked tray band. Rib pitch, course heights, pyramid count (about 60, Wikipedia: "the 60 odd
steel and glass pyramids") and spacing and the tones are stylised. No lettering: the gallery's name sign over the foyer is left out.

Lane rule: everything stands on or inside the OSM outline; the lower walls are set 1.6 m in and the ribs stand 6 cm proud of them.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import at, offset, run, stack, turn

NAME = "hayward-gallery"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"hg-board": "a69d90", "hg-board2": "9b9286", "hg-soffit": "8d857a", "hg-floor": "9c958b", "hg-panel": "857e74",
           "hg-rib": "a39b8f", "hg-roof": "a19a8f", "hg-kerb": "b3ab9f", "hg-glass": "33414e", "hg-pyramid": "a9b9bb"}
SURVEY = json.loads((Path(__file__).resolve().parent / "lm164_southbank2_survey.json").read_text(encoding="utf-8"))
UV = turn(30)
GLASS, PYR = ("hg-glass", True), ("hg-pyramid", True)
SOFFIT, FLOOR, ROOF = ("hg-soffit", False), ("hg-floor", False), ("hg-roof", False)
TRAY = 13.9      # the courts' trays' soffit, m OD
LOWER = 14.2     # the lower walls' top (inside the trays)
PARAPET = .7     # a court parapet over its floor
SETBACK = 1.6    # the lower walls under the trays' cantilever

# The courts, CCW in (u, v): (polygon, floor m OD). Each tray's edges stand on the outline; where two meet, the lower one runs 0.3 m
# under the higher; the main court's inner edges run inside the upper masses.
COURTS = [
    ([(-18.78, -24.88), (-8.8, -22.89), (0.83, -22.41), (0.81, -24.29), (20.46, -23.82), (20.5, -14.4), (20.45, -11.6),
      (23.25, -11.57), (23.72, -3.19), (23.66, 14.48), (19.03, 14.59), (-4.0, 14.6), (-4.0, 20.84), (-3.94, 24.82), (-16.3, 24.7),
      (-16.36, 8.0), (-12.0, 8.0), (-7.92, -1.98), (-8.33, -8.46), (-24.22, -8.8)], 17.4),
    ([(-4.25, 14.3), (19.03, 14.3), (19.1, 20.9), (-4.25, 20.84)], 16.5),
    ([(-22.74, 9.3), (-16.1, 9.3), (-16.1, 20.62), (-16.36, 20.62), (-22.65, 20.23)], 15.3),
]
FOYER = [(9.81, 20.94), (19.1, 20.94), (19.2, 22.4), (14.18, 26.43)]
# The upper galleries: (footprint, band top, roof m OD, pyramid apex m OD): ribbed boxes set 0.7 m in on a board-marked band.
GALLERIES = [
    ([(-27.24, -1.6), (-8.5, -1.6), (-8.5, 10.5), (-22.5, 10.5), (-22.5, 9.45), (-27.24, 9.45)], 20.8, 25.1, 26.25,
     (-27.24, -8.5, -1.6, 9.45)),
    ([(-1.5, -22.4), (19.9, -22.4), (19.9, -2.6), (-1.5, -2.6)], 20.6, 26.4, 27.8, (-1.5, 19.9, -22.4, -2.6)),
]
# the link between them, kept off the notch west of it
LINK = ([(-8.6, -21.0), (1.3, -21.0), (1.3, 10.3), (-8.6, 10.3), (-8.6, -1.6), (-7.7, -1.6), (-8.1, -8.7), (-8.6, -8.7)], 21.25)
# (polygon, top m OD): the stair and plant block, the lift tower's shaft, the north stair tower
TOWERS = [
    ([(-7.65, -7.4), (-3.4, -7.4), (-3.4, 0.2), (-7.65, 0.2)], 27.0),
    ([(-7.9, -10.3), (-3.6, -10.3), (-3.6, -7.2), (-7.9, -7.2)], 28.0),
    ([(-8.7, 10.8), (-5.0, 10.8), (-5.0, 14.6), (-8.7, 14.6)], 26.7),
]
LIFT_HEAD = ([(-8.2, -10.9), (-2.9, -10.9), (-2.9, -6.9), (-8.2, -6.9)], 27.7, 30.2)


def simplify(ring, tol):
    def dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    ring = list(ring)
    while len(ring) > 4:
        d, i = min((dist(ring[i], ring[i - 1], ring[(i + 1) % len(ring)]), i) for i in range(len(ring)))
        if d >= tol:
            break
        ring.pop(i)
    return ring


def xy(poly):
    return [UV(u, v) for u, v in poly]


def courses(m, ring, z0, z1, top, height=.6):
    """Board-marked concrete: courses height tall in two tones from z0 to z1."""
    zs = [z0]
    while zs[-1] + height < z1 - .3:
        zs.append(zs[-1] + height)
    zs.append(z1)
    tones = [("hg-board" if k % 2 else "hg-board2", False) for k in range(len(zs) - 1)]
    stack(m, [at(ring, z) for z in zs], tones, SOFFIT, top)


def ribs(m, ring, z0, z1, pitch=1.2):
    """Vertical ribs 0.14 m wide standing 6 cm proud of each wall of ring (the precast panels' joints), none within 0.5 m of a corner."""
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        if length < 1.6:
            continue
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        out = (d[1], -d[0])
        n = int((length - 1.0) // pitch) + 1
        start = (length - (n - 1) * pitch) / 2
        for k in range(n):
            c = start + k * pitch
            p = lambda s, w: (a[0] + d[0] * s + out[0] * w, a[1] + d[1] * s + out[1] * w)
            q = [p(c - .07, -.03), p(c - .07, .06), p(c + .07, .06), p(c + .07, -.03)]
            stack(m, [at(q, z0), at(q, z1)], [("hg-rib", False)], ("hg-rib", False), ("hg-rib", False))


def court(m, poly, floor, k):
    """A board-marked tray from its chamfered soffit (0.7 m in at TRAY, out to the edge 0.6 m up) to its parapet's top, the court's
    floor sunk inside the parapet."""
    ring = xy(poly)
    inner = offset(ring, .3)
    z0, top = TRAY + .013 * k, floor + PARAPET
    zs = [z0 + .6]
    while zs[-1] + .6 < top - .3:
        zs.append(zs[-1] + .6)
    zs.append(top)
    tones = [("hg-board" if j % 2 else "hg-board2", False) for j in range(len(zs) - 1)]
    stack(m, [at(offset(ring, .7), z0)] + [at(ring, z) for z in zs] + [at(inner, top), at(inner, floor)],
          [SOFFIT] + tones + [("hg-kerb", False), ("hg-board", False)], SOFFIT, FLOOR)


def pyramids(m, rect, roof, apex):
    """Rows of square glass pyramids on low kerbs over a gallery roof (rect: u0 u1 v0 v1), 2.9 m apart, kept 1 m in."""
    u0, u1, v0, v1 = rect
    size, pitch = 2.4, 2.9
    nu = int((u1 - u0 - 2.0 - size) // pitch) + 1
    nv = int((v1 - v0 - 2.0 - size) // pitch) + 1
    cu = (u0 + u1) / 2 - (nu - 1) * pitch / 2
    cv = (v0 + v1) / 2 - (nv - 1) * pitch / 2
    for i in range(nu):
        for j in range(nv):
            u, v = cu + i * pitch, cv + j * pitch
            h = size / 2
            kerb = xy([(u - h - .1, v - h - .1), (u + h + .1, v - h - .1), (u + h + .1, v + h + .1), (u - h - .1, v + h + .1)])
            stack(m, [at(kerb, roof - .05), at(kerb, roof + .3)], [("hg-kerb", False)], ("hg-kerb", False), ("hg-kerb", False))
            base = [(*q, roof + .287) for q in xy([(u - h, v - h), (u + h, v - h), (u + h, v + h), (u - h, v + h)])]
            tip = len(m.verts) + 4
            m.verts.extend(base + [(*UV(u, v), apex)])
            b = len(m.verts) - 5
            m.faces.extend([(b + 3, b + 2, b + 1, b)] + [(b + q, b + (q + 1) % 4, tip) for q in range(4)])
            m.finishes.extend([PYR] * 5)


def gallery(m, poly, band, roof, apex, rect, k):
    """A ribbed gallery box set 0.7 m in on a board-marked band over its footprint, down into the courts' trays."""
    ring = xy(poly)
    courses(m, offset(ring, .02), TRAY + .05 + .011 * k, band, FLOOR)
    box = offset(ring, .7)
    stack(m, [at(box, band - .2), at(box, roof)], [("hg-panel", False)], SOFFIT, ROOF)
    ribs(m, box, band - .02, roof - .013)
    pyramids(m, rect, roof, apex)


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    outline = simplify([tuple(q) for q in p["outline"]], .9)
    lower = offset(outline, SETBACK)
    stack(m, [at(lower, foot), at(lower, LOWER)], [("hg-panel", False)], SOFFIT, FLOOR)   # the ribbed lower walls
    ribs(m, lower, foot + .011, LOWER - .2)
    for k, (poly, floor) in enumerate(COURTS):
        court(m, poly, floor, k)
    # the glazed foyer at the north corner, under a concrete roof slab
    foyer = xy(FOYER)
    stack(m, [at(foyer, foot + .02), at(foyer, 13.6)], [GLASS], SOFFIT, GLASS)
    courses(m, offset(foyer, .05), 13.45, 14.5, ROOF, height=.5)
    # the west gallery stands from the ground where it is the outline
    a = xy(GALLERIES[0][0])
    stack(m, [at(offset(a, .25), foot + .015), at(offset(a, .25), TRAY + .4)], [("hg-panel", False)], SOFFIT, FLOOR)
    for k, (poly, band, roof, apex, rect) in enumerate(GALLERIES):
        gallery(m, poly, band, roof, apex, rect, k)
    courses(m, xy(LINK[0]), TRAY + .07, LINK[1], ROOF)
    for k, (poly, top) in enumerate(TOWERS):
        courses(m, xy(poly), TRAY + .09 + .011 * k, top, ROOF, height=1.2)
    poly, z0, z1 = LIFT_HEAD
    courses(m, xy(poly), z0, z1, ROOF, height=.8)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE, survey=SURVEY)
