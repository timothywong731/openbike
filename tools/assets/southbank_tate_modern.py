"""Tate Modern, Bankside: the former Bankside Power Station (Giles Gilbert Scott, 1947-63; the gallery conversion 2000, the Blavatnik
Building, a twisted brick pyramid, 2016). Not listed.

python tools/assets/build_assets.py southbank_tate_modern

Survey (lm162_southbank_survey.json, OSM way 24642569, one outline that takes in both the power station and the Blavatnik Building).
The plan is built in a frame turned -3.3 degrees from east (u along the river front, v towards the river), the outline's long edges'
bearing. EA LiDAR DSM on 4, 2.5 and 1 m grids in that frame (heights m OD; the ground 2.7, 1.6 below datum at its lowest):
- the power station's long brown brick body with its roof at 32-33 over u -72..84, and a lower east range at 12 beyond u 84;
- the glass roof box along the whole roof at 42 (v 15..35) and the turbine hall's glass roof light along it (v -4..2);
- the chimney, 9 m square (u 3.5..12.5, v 36.5..45.5) at the middle of the river front, to 98.1 m OD, the DSM top;
- the Blavatnik Building over the outline's south-west wedge: its foot on the wedge's four corners, its flat top at 70.6 over
  u -66.5..-37, v -58.5..-32, so its faces lean and twist between the two.
Walls are brick with tall slit windows between piers on the power station, horizontal glass ribbons on the Blavatnik Building's
brick; the roof box is frosted glass. Rhythm and colours are stylised (content/landmarks/SOURCES.md). No lettering, no gallery name.

Lane rule: the walls stand on the outline; the piers stand 0.06 m proud from 8 m OD (5 m over the ground) up. Sumner Street and
Holland Street run 6 m and more from the outline.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import at, offset, run, stack, turn

NAME = "tate-modern"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"tm-brick": "8f5a43", "tm-pier": "96604a", "tm-dark": "7a4d3b", "tm-sw-brick": "9c6c54", "tm-sw-dark": "8a5d48",
           "tm-stone": "cbbfa9", "tm-roof": "857d77", "tm-glass": "33414e", "tm-beam": "b7c3c6"}
UV = turn(-3.3)
BRICK, PIER, DARK, GLASS, BEAM = (("tm-brick", False), ("tm-pier", False), ("tm-dark", False), ("tm-glass", True),
                                  ("tm-beam", True))
MAIN = [(-72.3, -13.7), (-65.7, -13.6), (-65.4, -30.9), (60.0, -30.6), (60.0, -12.9), (84.5, -12.9), (84.5, 42.4), (14.6, 42.2),
        (14.6, 46.0), (3.4, 46.0), (3.4, 42.0), (-72.6, 42.2)]          # the power station (u, v): to u 84.5, the chimney's notch
EAST = [(84.3, -12.8), (91.4, -12.8), (91.6, 42.6), (84.3, 42.6)]   # the lower east range
SLIT_FOOT, SLIT_HEAD, ROOF = 8.0, 28.0, 32.4       # the slit windows' foot and head, the roof (DSM 32-33)
LOW = 12.5                                         # the east range's roof (DSM 12)
BEAM_BOX = (-71.5, 83.5, 15.0, 35.0, 42.0)         # the glass roof box: u0 u1 v0 v1 top (DSM 42)
LIGHT = (-70.0, 83.0, -4.0, 2.0)                   # the turbine hall's roof light
CHIMNEY = (8.0, 41.0, 4.5, 98.1)                   # centre u, v; half width at its foot; top (DSM 98.1)
SW_FOOT = [(-72.6, -58.8), (-68.8, -58.8), (-33.8, -77.0), (-33.9, -71.9), (-13.6, -31.2), (-65.6, -18.0)]   # the Blavatnik Building's foot (outline corners)
SW_TOP = [(-66.5, -58.0), (-64.5, -58.1), (-37.5, -58.5), (-37.45, -56.5), (-37.0, -32.5), (-66.0, -32.0)]   # its flat top (DSM 70-71), corner for corner
SW_Z = 70.6


def box(m, pts, z0, z1, finish, cap=None):
    stack(m, [at(pts, z0), at(pts, z1)], [finish], cap or finish, cap or finish)


def slit_piers(m, ring, z0, z1, pitch=3.6, slit=1.0):
    """Brick piers 0.06 m proud of the outline between tall slit windows, none within 1.6 m of a corner."""
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        inward = (-d[1], d[0])
        p = lambda u, w: (a[0] + d[0] * u + inward[0] * w, a[1] + d[1] * u + inward[1] * w)
        usable = length - 3.2
        n = int((usable - slit) // pitch)
        if n < 1:
            continue
        start = 1.6 + (usable - n * pitch - slit) / 2 + slit
        for k in range(n):
            u0 = start + k * pitch
            box(m, [p(u0, -.06), p(u0 + pitch - slit, -.06), p(u0 + pitch - slit, .6), p(u0, .6)], z0, z1, PIER)


def chimney(m, foot):
    cu, cv, half, top = CHIMNEY
    sq = lambda h: [UV(cu - h, cv - h), UV(cu + h, cv - h), UV(cu + h, cv + h), UV(cu - h, cv + h)]
    zs = [foot + k * (94.6 - foot) / 6 for k in range(7)]
    stack(m, [at(sq(half - .3 * k / 6), z) for k, z in enumerate(zs)], [BRICK, ("tm-pier", False)] * 3, BRICK, ("tm-roof", False))
    # vertical fins down each face, standing out of the slightly tapering shaft
    from city_landmarks import ccw
    for k, (nu, nv) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        tu, tv = -nv, nu
        for j, s in enumerate((-1, -1 / 3, 1 / 3, 1)):
            s *= half - .5
            quad = [UV(cu + tu * a + nu * w, cv + tv * a + nv * w) for a, w in
                    ((s - .22, half - .6), (s + .22, half - .6), (s + .22, half + .2), (s - .22, half + .2))]
            box(m, ccw(quad), SLIT_FOOT + .011 * (4 * k + j), 93.9 + .011 * (4 * k + j), PIER)
    box(m, sq(half), 93.8, 94.8, ("tm-stone", False))
    box(m, sq(half - .45), 94.7, top - .5, BEAM)                                   # the lit top
    box(m, sq(half - .2), top - .55, top, ("tm-stone", False), ("tm-roof", False))


def switch_house(m, foot):
    """The Blavatnik Building: a loft from its foot to its top, brick courses with a glass ribbon recessed in every third."""
    foot_ring, top_ring = [UV(u, v) for u, v in SW_FOOT], [UV(u, v) for u, v in SW_TOP]
    sect = lambda z: [(a[0] + (b[0] - a[0]) * (z - foot) / (SW_Z - foot), a[1] + (b[1] - a[1]) * (z - foot) / (SW_Z - foot))
                      for a, b in zip(foot_ring, top_ring)]
    rings, segs, _z = [at(sect(foot), foot)], [], foot
    for k, zk in enumerate([7.4 + 4.2 * j for j in range(15) if 7.4 + 4.2 * j < SW_Z - 2]):
        rings.append(at(sect(zk), zk))
        segs.append(("tm-sw-brick" if k % 2 else "tm-sw-dark", False))
        if k % 3 == 1:   # a ribbon window: set in 0.35 m, 1.1 m tall
            rings += [at(offset(sect(zk), .35), zk), at(offset(sect(zk + 1.1), .35), zk + 1.1), at(sect(zk + 1.1), zk + 1.1)]
            segs += [DARK, GLASS, DARK]
    rings += [at(sect(SW_Z - 1.2), SW_Z - 1.2), at(offset(sect(SW_Z - 1.2), .4), SW_Z - 1.2),
              at(offset(sect(SW_Z - 1.2), .4), SW_Z - .3), at(sect(SW_Z - .3), SW_Z - .3), at(sect(SW_Z), SW_Z)]
    segs += [("tm-sw-brick", False), DARK, GLASS, DARK, ("tm-sw-dark", False)]
    stack(m, rings, segs, DARK, ("tm-roof", False))


def build(p):
    from city_landmarks import solid
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    ring = [UV(u, v) for u, v in MAIN]
    stack(m, [at(offset(ring, .35), foot), at(offset(ring, .35), SLIT_HEAD + .3)], [GLASS], DARK, DARK)   # glazing behind the slits
    stack(m, [at(ring, foot - .02), at(ring, SLIT_FOOT)], [BRICK], BRICK, BRICK)
    slit_piers(m, ring, SLIT_FOOT - .1, SLIT_HEAD + .1)
    stack(m, [at(ring, SLIT_HEAD), at(ring, ROOF - .6), at(offset(ring, -.15), ROOF - .6), at(offset(ring, -.15), ROOF)],
          [BRICK, ("tm-stone", False), ("tm-stone", False)], BRICK, ("tm-roof", False))
    east = [UV(u, v) for u, v in EAST]
    box(m, east, foot + .013, LOW, BRICK, ("tm-roof", False))
    u0, u1, v0, v1, top = BEAM_BOX
    box(m, [UV(u0, v0), UV(u1, v0), UV(u1, v1), UV(u0, v1)], ROOF - .3, top - .35, BEAM)
    box(m, [UV(u0 - .1, v0 - .1), UV(u1 + .1, v0 - .1), UV(u1 + .1, v1 + .1), UV(u0 - .1, v1 + .1)], top - .4, top,
        ("tm-stone", False), ("tm-roof", False))
    a, b, c, d = LIGHT
    section = [(c, ROOF - .3), (d, ROOF - .3), (d, ROOF + .2), ((c + d) / 2, ROOF + 1.4), (c, ROOF + .2)]
    solid(m, [[(*UV(u, v), z) for v, z in section] for u in (a, b)], "tm-glass", sheen=True)
    chimney(m, foot + .017)   # from the ground, at the middle of the river front
    switch_house(m, foot - .01)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE)
