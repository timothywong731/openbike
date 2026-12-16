"""The Royal National Theatre, South Bank (Denys Lasdun, 1967-76; Grade II*, NHLE 1272324): stacked concrete terraces and two fly towers.

python tools/assets/build_assets.py southbank_national_theatre

Survey (lm162_southbank_survey.json, OSM way 2023676). The plan is built in the building's own grid, turned 30 degrees from east (u along
Upper Ground's front, v towards the river), where every OSM edge runs at 30 or 120 degrees. Every mass is a rectangle read from the EA
LiDAR DSM on a 4 m grid in that frame (heights m OD; the ground round it is 4-5 m OD):
- the podium over the whole outline at about 10 m OD, the river and Waterloo Bridge terraces at that level;
- the low south range along Upper Ground at 13-14 and the workshop annex south of it at 16-18;
- the west terraces at 15-18, stepping up to the main block at 21 and the Olivier's stepped crown at 24-33;
- the Lyttelton fly tower (u -37..-17, v -16..4) at 34 and the Olivier fly tower (u 15..35, v 8..28) at 47.6, the DSM top, with a
  lower block at 37-39 east of it.
Each terrace is a deep concrete fascia over glazing set 0.8 m back, the strata the building is known by; the fly towers are plain
board-marked concrete. Concrete tones, fascia depth and glazing are stylised (content/landmarks/SOURCES.md). No lettering: the
building's name signs and its illuminated sign tower are left out.

Lane rule: everything stands on or inside the OSM outline; the glazing is set back and the fascias stand on the outline.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import at, offset, run, stack, turn

NAME = "national-theatre"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"nt-concrete": "a69d90", "nt-board": "9d9488", "nt-fascia": "b2a99b", "nt-soffit": "8d857a", "nt-roof": "9c958b",
           "nt-glass": "33414e"}
UV = turn(30)
GLASS = ("nt-glass", True)
FASCIA = 1.5     # the depth of a terrace's concrete fascia
SETBACK = .8     # the glazing behind it
STOREY = 3.9     # fascia to fascia down a terrace
PODIUM = 9.8     # the podium's roof, m OD (DSM 10)

# (name, polygon in (u, v), top m OD): the terraces over the podium
TERRACES = [
    ("south", [(-54.0, -55.2), (46.2, -55.2), (46.2, -23.6), (-54.0, -23.6)], 13.6),
    ("annex", [(2.6, -71.5), (46.0, -71.5), (46.0, -54.8), (2.6, -54.8)], 17.6),
    ("west", [(-53.6, -24.0), (-13.5, -24.0), (-13.5, 44.5), (-57.5, 44.5), (-57.5, 9.5), (-53.6, 9.5)], 15.6),
    ("river", [(-19.5, 44.0), (28.2, 44.0), (28.2, 62.1), (-19.5, 62.1)], 15.4),
    ("main", [(-11.0, -26.0), (56.2, -26.0), (56.2, 54.5), (-14.5, 54.5), (-14.5, 8.0), (-11.0, 8.0)], 21.2),
    ("olivier1", [(-14.0, 6.5), (49.0, 6.5), (49.0, 56.4), (-14.0, 56.4)], 24.6),
    ("olivier2", [(-6.5, 9.5), (45.0, 9.5), (45.0, 50.5), (-6.5, 50.5)], 27.4),
    ("olivier3", [(-1.5, 14.0), (33.5, 14.0), (33.5, 47.5), (-1.5, 47.5)], 30.6),
    ("olivier4", [(4.0, 18.0), (28.0, 18.0), (28.0, 44.0), (4.0, 44.0)], 33.0),
]
# (polygon in (u, v), bottom m OD, top m OD): the fly towers and the block east of the Olivier's
TOWERS = [
    ([(-38.5, -18.0), (-15.5, -18.0), (-15.5, 6.0), (-38.5, 6.0)], 14.9, 34.0),
    ([(13.5, 6.8), (36.0, 6.8), (36.0, 29.0), (13.5, 29.0)], 24.33, 47.4),
    ([(33.5, -2.0), (41.5, -2.0), (41.5, 8.5), (33.5, 8.5)], 20.7, 37.5),
]


def simplify(ring, tol):
    """Drops, smallest first, each vertex within tol of the chord between its neighbours (the OSM ring's jogs and stubs)."""
    import math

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


def terrace(m, ring, z0, z1, floor=PODIUM):
    """Glazing set SETBACK in from z0, under a FASCIA-deep concrete band on the ring itself and a flat roof, with a band at each
    STOREY below it down to the podium's roof (floor)."""
    glass = offset(ring, SETBACK)
    stack(m, [at(glass, z0), at(glass, z1 - FASCIA + .05)], [GLASS], GLASS, GLASS)
    top = z1
    while top - FASCIA > floor + 1.0:
        stack(m, [at(ring, top - FASCIA), at(ring, top - FASCIA + .25), at(ring, top)], [("nt-soffit", False), ("nt-fascia", False)],
              ("nt-soffit", False), ("nt-roof", False))
        top -= STOREY


def tower(m, ring, z0, z1):
    """A plain board-marked concrete box: courses 1.2 m tall in two tones, a coping that stands 0.15 m proud."""
    zs = [z0]
    while zs[-1] + 1.2 < z1 - .7:
        zs.append(zs[-1] + 1.2)
    zs.append(z1 - .6)
    tones = [("nt-concrete" if k % 2 else "nt-board", False) for k in range(len(zs) - 1)]
    stack(m, [at(ring, z) for z in zs], tones, ("nt-soffit", False), ("nt-roof", False))
    cap = offset(ring, -.15)
    stack(m, [at(cap, z1 - .7), at(cap, z1)], [("nt-fascia", False)], ("nt-soffit", False), ("nt-roof", False))


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    outline = simplify([tuple(q) for q in p["outline"]], .9)
    terrace(m, outline, foot, PODIUM, floor=PODIUM - FASCIA - 1.01)   # its own fascia only
    for k, (_, poly, top) in enumerate(TERRACES):
        terrace(m, [UV(u, v) for u, v in poly], 9.55 - .013 * k, top)   # down into the podium; each bottom its own height
    for poly, z0, z1 in TOWERS:
        tower(m, [UV(u, v) for u, v in poly], z0, z1)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE)
