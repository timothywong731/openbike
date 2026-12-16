"""Heron Tower, 110 Bishopsgate (Kohn Pedersen Fox, 2007-11; not listed; OSM way 96937598), from open data and look-only photographs.

python tools/assets/build_assets.py citycluster_heron_tower

Survey (lm164_citycluster_survey.json "heron-tower", bearing 0: x east, y north, metres about the outline's centroid; z metres OD).
The plan is square to a frame turned 26.2 degrees clockwise from east (the OSM outline's edges: u east-south-east along Camomile
Street, v north-north-east along Bishopsgate), so the model is built in that frame and turned back. The office floors fill the north
of the plan and its south-east corner; the service core is the strip along the south side (Camomile Street), as published. Heights are
the EA LiDAR DSM's: the office block's west strip stops at 147 m over the 15.4 m ground, its middle at 162 m and its east part at 173 m;
the core rises to 187 m in the middle and to 202.5 m at its west end (the DSM top, 217.96 m OD). The DSM misses the slim mast: Wikipedia's
"Heron Tower" gives 230 m with its 28 m mast, so the mast's tip is cited at 245.4 m OD (TOPS).

Facade, from look-only Wikimedia Commons photographs ("Heron Tower 2015-04-19.jpg", "Heron Tower north elevation (12747293795).jpg",
"Heron Tower - Bishopsgate - South 2011-05-04.jpg"): the office faces are blue-grey glass behind a white braced frame, a tie every three
storeys (the three-storey office "villages"), columns at the bays' edges and one diagonal across each bay in each three-storey band,
alternating; the core's south face is clad in grey panels (the photovoltaic cladding), banded at each floor. The office block's three
roofs and the core's two step up towards the mast. The floor height (4.2 m) and the bay widths are estimates. No lettering, no logo.

Lane rule: every wall stands 0.4 m inside the OSM outline and the frame 0.35 m off the glass (guard()).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citycluster_kit import glass, guard, plinth, run, tier, turn   # noqa: E402
from _tower import ccw   # noqa: E402
from city_landmarks import box, inside, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "heron-tower"
INSCRIPTIONS = {}
TOPS = {"heron-tower": (245.4, "Wikipedia, Heron Tower: 230 m including its 28 m mast, over the 15.4 m ground")}
BUDGET = 15000
FINISH = {"ht-glass": "5f7d92", "ht-band": "aab1b6", "ht-frame": "e6e6e2", "ht-pv": "6c7378", "ht-pvband": "8a9095",
          "ht-roof": "9a9ea2", "ht-joint": "39434c", "ht-pave": "cfc3ab"}
GLASS, BAND, FRAME, PV, PVBAND, ROOF, JOINT, PAVE = FINISH
OFFICE_C = {"glass": GLASS, "band": BAND, "louvre": ROOF, "coping": FRAME}
CORE_C = {"glass": PV, "band": PVBAND, "louvre": ROOF, "coping": ROOF}
TH = math.radians(-26.2)
STREET = 15.0
FLOOR, ROW = 4.2, 12.6               # a floor; the braced frame's three-storey row
G = 15.4                              # the DSM's ground: the heights below are over it
# (u, v) rings: the office block (its three roofs) and the core (its two), each 0.4 m inside the outline, each roof's ring 0.3 m inside
# the one below; the core stands 0.5 m off the office, the joint between them dark
OFFICE = [(-25.3, -7.4), (6.4, -7.4), (6.4, -16.4), (18.1, -16.4), (18.1, -15.3), (23.7, -15.2), (23.7, -7.5), (25.5, -7.4),
          (25.5, -3.9), (26.8, -3.9), (26.8, 15.2), (23.0, 15.2), (23.0, 16.9), (5.6, 16.8), (5.6, 15.5), (-5.4, 15.5), (-5.4, 18.5),
          (-19.6, 18.5), (-19.6, 16.8), (-25.3, 16.7)]
OFFICE2 = [(-20.5, -7.1), (6.7, -7.1), (6.7, -16.1), (17.8, -16.1), (17.8, -15.0), (23.4, -14.9), (23.4, -7.2), (25.2, -7.1),
           (25.2, -3.6), (26.5, -3.6), (26.5, 14.9), (22.7, 14.9), (22.7, 16.6), (5.9, 16.5), (5.9, 15.2), (-5.7, 15.2), (-5.7, 18.2),
           (-19.3, 18.2), (-19.3, 16.5), (-20.5, 16.5)]
OFFICE3 = [(7.3, -15.8), (17.5, -15.8), (17.5, -14.7), (23.1, -14.6), (23.1, -6.9), (24.9, -6.8), (24.9, -3.3), (26.2, -3.3),
           (26.2, 14.6), (22.4, 14.6), (22.4, 16.3), (7.3, 16.2)]
CORE = [(-22.0, -21.0), (-16.5, -20.9), (-16.3, -19.4), (-6.3, -19.4), (-6.3, -17.8), (6.1, -17.8), (6.1, -7.9), (-20.2, -7.9),
        (-20.2, -10.6), (-21.0, -10.6), (-21.0, -16.7), (-21.9, -16.7)]
CORE2 = [(-21.6, -20.7), (-16.8, -20.6), (-16.6, -19.1), (-6.6, -19.1), (-6.6, -17.5), (-5.3, -17.5), (-5.3, -8.2), (-19.9, -8.2),
         (-19.9, -10.9), (-20.7, -10.9), (-20.7, -17.0), (-21.6, -17.0)]
TOP = {"office": G + 147.0, "office2": G + 162.0, "office3": G + 173.0, "core": G + 187.0, "core2": 217.9}
MAST = (-13.5, -14.0)


def member(m, a, b, r=.22):
    m.beam(a, b, r, FRAME, 4)


def frame(m, ring, z0, z1, avoid):
    """The white braced frame 0.35 m off the glass on the ring's outward edges (not those facing avoid): columns at the bays' edges,
    a tie every three storeys and one diagonal per bay and row, alternating."""
    ring = ccw(ring)
    rows = [z0 + ROW * k for k in range(int((z1 - 1.0 - z0) // ROW) + 1)]
    if z1 - rows[-1] > 4.0:
        rows.append(z1 - .6)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        if L < 6.0:
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (d[1], -d[0])
        mid = ((a[0] + b[0]) / 2 + n[0], (a[1] + b[1]) / 2 + n[1])
        if any(inside(mid, q) for q in avoid):
            continue
        at = lambda t, z: (a[0] + d[0] * t + n[0] * .35, a[1] + d[1] * t + n[1] * .35, z)
        k = max(1, round(L / 9.0))
        ts = [.5 + (L - 1.0) * j / k for j in range(k + 1)]
        for t in ts:
            member(m, at(t, z0), at(t, rows[-1] + .2))
        for r, (za, zb) in enumerate(zip(rows, rows[1:])):
            member(m, at(ts[0] - .2, za), at(ts[-1] + .2, za), .2)
            for j, (t0, t1) in enumerate(zip(ts, ts[1:])):
                if (j + r) % 2:
                    t0, t1 = t1, t0
                s = .1 if t1 > t0 else -.1
                member(m, at(t0 + s, za + .1), at(t1 - s, zb - .1), .18)
        member(m, at(ts[0] - .2, rows[-1]), at(ts[-1] + .2, rows[-1]), .2)


def build(p):
    m = KitMesh()
    lo = p["ground_min"] - .3
    core = [CORE, CORE2]
    tier(m, OFFICE, lo, TOP["office"], OFFICE_C, FLOOR, first=STREET + 8.4)
    tier(m, OFFICE2, TOP["office"] - .05, TOP["office2"], OFFICE_C, FLOOR, first=TOP["office"] + 4.2)
    tier(m, OFFICE3, TOP["office2"] - .05, TOP["office3"], OFFICE_C, FLOOR, first=TOP["office2"] + 4.2)
    tier(m, CORE, lo, TOP["core"], CORE_C, FLOOR, first=STREET + 8.4, sheen=False)
    tier(m, CORE2, TOP["core"] - .05, TOP["core2"], CORE_C, FLOOR, first=TOP["core"] + 4.2, sheen=False)
    glass(m, [(-19.9, -8.1), (6.3, -8.1), (6.3, -7.2), (-19.9, -7.2)], lo + .02, TOP["office2"] - .3, JOINT, False)   # the joints
    glass(m, [(5.95, -16.25), (6.6, -16.25), (6.6, -7.25), (5.95, -7.25)], lo + .03, TOP["office2"] - .35, JOINT, False)
    frame(m, OFFICE, STREET + 12.6, TOP["office"] - .3, core)
    frame(m, OFFICE2, TOP["office"] + .3, TOP["office2"] - .3, core)
    frame(m, OFFICE3, TOP["office2"] + .3, TOP["office3"] - .3, core)
    box(m, 10.0, 22.0, -10.0, 10.0, TOP["office3"] + .1, TOP["office3"] + 2.4, ROOF)   # roof plant
    box(m, -18.0, -8.0, -18.0, -10.0, TOP["core2"] + .1, TOP["core2"] + 1.6, ROOF)
    lathe(m, MAST[0], MAST[1], [(TOP["core2"] + .05, .9), (TOP["core2"] + 8.0, .6), (TOP["core2"] + 20.0, .35),
                                (TOPS[NAME][0], .12)], FRAME, 8)                       # the mast
    turn(m, TH)
    plinth(m, [tuple(q) for q in p["outline"]], lo - .02, STREET - .05, PAVE)          # the ground under it (survey frame)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
