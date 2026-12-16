"""The former Planetarium dome, Marylebone Road (George Watt, opened 1958 on the site of a cinema destroyed in the war), with the
waxworks museum's block it stands against (OSM way 684695074, one outline for both). Not listed.

python tools/assets/build_assets.py regents_planetarium_dome

Survey (lm163_regents_survey.json "planetarium-dome", run with --route regents-park-outer-circle). The model is built in the axis frame
of the Marylebone Road front (u east along the road, v north, the front facing -v), from the outline's edge 5 -> 6, and turned back.
In that frame the OSM outline runs 95 m along the road (u -36.6 to 59.2, the front at v -17.8), its south-west corner rounded round
the dome, and reaches back to v 27.5 at its west end. EA LiDAR DSM and DTM on 0.5-2 m grids in that frame (m OD):
- the ground: 27.4-27.8 all round (ground_min 25.39 under one outline vertex);
- the dome: a sphere fitted to the DSM (mean error 0.23 m) of radius 11.5 m centred at u -24.5, v -3.75, 37.44 m OD, so its crown is
  at 48.9; a slender finial on the crown to 52.6, the DSM top; the dome meets its drum about 11.4 m out at 39-40, and a low ring
  round the drum stands at 31-32 out to the rounded corner;
- the museum block: its front parapet at 44.3-44.6, a set-back roof storey at 48-48.5 and a plant room at 51.2; a lower link to the
  dome at 38-41.5; the west wing behind the dome at 36.5-42.6, rising to 44.2 at its north end; a canopy along the front at 30.4-31.
From general knowledge of the building (no photograph, Street View or 3D Tiles was used) and the Wikipedia article on the planetarium
(the dome about 18.3 m across inside): a green copper dome on a pale drum, beside a plain, nearly windowless museum block. The block's
pilaster strips, windows and doors and the drum's bands are stylised. No lettering, sign or name.

Lane rule: every part stands inside the outline; the canopy is the outline's front strip, 2.9 m over the pavement.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _regents163 import GLASS, S, box, feat, front_angle, grow, lathe, loft, plinth, rect, run, spots, to_uv, turn, window   # noqa: E402,F401
from city_landmarks import clip   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "planetarium-dome"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"pl-wall": "d9ccb0", "pl-shade": "c2b497", "pl-roof": "a9a39b", "pl-copper": "6e9f8b", "pl-copper-dark": "5a8a77",
          "pl-drum": "e0d4bc"}
WALL, SHADE, ROOF, COPPER, COPPER_D, DRUM = FINISH
DC, DR, DZ = (-24.5, -3.75), 11.5, 37.44   # the dome's sphere (fitted to the DSM)
FRONT = -16.6                               # the museum block's front wall, behind the canopy


def cut(ring, *sides):
    for side in sides:
        ring = clip(ring, side)
    return ring


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    th = front_angle(p["outline"], 5)
    ring = to_uv(p["outline"], th)
    # the low ring round the drum (the outline's rounded corner), the west wing behind it, the link and the museum block, cut from the
    # outline along shared lines (their touching faces are hidden back to back; their feet differ by 1 cm, so no edge is shared)
    low = cut(ring, lambda q: -13.9 - q[0], lambda q: 6.0 - q[1])
    plinth(m, low, G - .3, 31.8, WALL)
    plinth(m, grow(low, .2), 31.5, 31.95, SHADE)
    plinth(m, cut(ring, lambda q: -13.9 - q[0], lambda q: q[1] - 6.0, lambda q: 17.9 - q[1]), G - .31, 40.0, WALL)
    plinth(m, cut(ring, lambda q: -13.9 - q[0], lambda q: q[1] - 17.9), G - .32, 44.15, WALL)
    plinth(m, cut(ring, lambda q: q[0] + 13.9, lambda q: -11.5 - q[0], lambda q: q[1] - FRONT - .3), G - .33, 40.5, WALL)
    block = cut(ring, lambda q: q[0] + 11.5, lambda q: q[1] - FRONT)
    plinth(m, block, G - .34, 44.5, WALL)
    plinth(m, grow(block, .3), 43.7, 44.2, SHADE)                      # the cornice
    top = cut(block, lambda q: q[1] + 11.0, lambda q: 45.0 - q[0])
    loft(m, [[(x, y, 44.3) for x, y in grow(top, -.8)], [(x, y, 48.3) for x, y in grow(top, -.8)]], ROOF)
    box(m, -10.2, 12.0, .5, 3.5, 48.2, 51.2, ROOF)                     # the plant room
    # the canopy along the front, the entrance glazing under it, pilaster strips and a row of upper windows
    box(m, -14.0, 40.0, -17.7, FRONT + .05, 30.4, 30.8, SHADE)
    p0, p1 = (-11.5, FRONT), (58.4, FRONT)
    pts = spots(p0, p1, 5.0, 2.0)
    for i, (u, v) in enumerate(pts):
        window(m, (u, v), S, 1.4, 38.6, 42.4, "square", SHADE, fw=.18, proud=.1, depth=.12)
        if u < 38 and i % 2 == 0:
            window(m, (u, v), S, 2.6, 27.6, 30.0, "square", SHADE, fw=.14, proud=.1, depth=.15, lights=2, sill=False)
        if i:
            pu = (u + pts[i - 1][0]) / 2
            feat(m, (pu, FRONT), S, rect(-.4, .4, 31.0, 43.7), -.05, .16, SHADE)
    # the drum: a pale cylinder with a band, its cornice, then the green copper dome and the finial on its crown
    cx, cy = DC
    lathe(m, cx, cy, [(31.6, 11.55), (38.6, 11.55)], DRUM, sides=32)
    lathe(m, cx, cy, [(34.9, 11.68), (35.4, 11.68)], SHADE, sides=32)
    lathe(m, cx, cy, [(38.4, 11.85), (38.95, 11.85)], SHADE, sides=32)
    zs = [38.85, 39.8, 41.0, 42.4, 43.8, 45.2, 46.4, 47.4, 48.15, 48.65]
    lathe(m, cx, cy, [(z, math.sqrt(DR * DR - (z - DZ) ** 2)) for z in zs] + [(48.9, .6)], COPPER, sides=32)
    lathe(m, cx, cy, [(48.6, .75), (49.3, .75), (49.4, .55), (51.6, .4), (51.75, .55), (52.0, .55), (52.6, .05)], COPPER_D, sides=8)
    turn(m, th)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
