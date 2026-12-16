"""The standpipe tower of the London Museum of Water and Steam, Kew Bridge (1867; OSM way 23699364).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensw_kew_standpipe_tower.py

The Italianate yellow-brick tower of the Kew Bridge waterworks, 200 ft (61 m) tall, that housed the standpipes the beam engines
pumped into, and the landmark a rider sees over Kew Bridge: a broad square base stage with two tall blind round arches on each face
and a stone ledge over them; a slender square shaft, tapering, with pilaster strips at its corners and down the middle of each face
and small slit windows in the panels between; a round-arched opening at the head of each face, a corbelled cornice with dentils;
then an octagonal lantern of arched openings under a lead dome, a ball and a vane.

Built in the building's frame (u, v along the footprint's sides, TH from the survey frame; z metres OD). The 9.4 by 9.2 m footprint
and the ground (7.0 m OD) are from OSM and the EA 1 m LiDAR (lm163_kensw_survey.json). The LiDAR DSM does not see the slender shaft
(its maximum inside the footprint is 24.7 m OD), so the height is OSM's height tag, 60.96 m (200 ft, as Wikipedia's article on the
museum gives it): the vane's tip stands at 68.0 m OD. The stage heights and widths are scaled from the look-only Commons photographs
"The Standpipe Tower (geograph 6069796).jpg" and "Standpipe Tower, Kew Waterworks.jpg". No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensw_kit import feat, guard, plinth, run, square, to_uv, turn, window   # noqa: E402
from city_landmarks import box, lathe, solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "kew-standpipe-tower"
INSCRIPTIONS = {}
TOPS = {"kew-standpipe-tower": (68.0, "OSM way 23699364 height 60.96 m (200 ft, Wikipedia 'London Museum of Water & Steam') over 7.0 m OD ground")}
FINISH = {"kt-brick": "d0b882", "kt-brick-shade": "b9a270", "kt-recess": "a28c5e", "kt-stone": "e3d5bc", "kt-lead": "9c9aa3",
          "kt-louvre": "5e5244", "kt-gilt": "d9a52a"}
BRICK, SHADE, RECESS, STONE, LEAD, LOUVRE, GILT = FINISH
TH = math.radians(16.3)          # the footprint's sides
C = (-.05, .03)                   # the tower's axis in the building frame
H0 = 4.4                         # the base stage's half-width, inside the (slightly skewed) OSM square
Z0, LEDGE, SH0, SH1, CORN, LANT, TIP = 7.0, 22.2, 23.0, 55.0, 57.0, 58.0, 68.0
FACES = [0, math.pi / 2, math.pi, -math.pi / 2]


def half(z):
    """The shaft's half-width: 3.75 m at its foot tapering to 2.95 m at the arch stage, straight above it."""
    return 3.75 + (2.95 - 3.75) * min(max((z - SH0) / (52.0 - SH0), 0), 1)


def strip(m, ang, a0, a1, z0, z1, out, color):
    """A pilaster on the shaft's face that looks at ang, standing out proud of the tapering face; a0 and a1, across the face, are
    (k, c) pairs: a = k * half(z) + c, so the corner pilasters follow the taper."""
    c, s = math.cos(ang), math.sin(ang)
    rings = []
    for z in (z0, z1):
        h = half(z)
        a0_, a1_ = a0[0] * h + a0[1], a1[0] * h + a1[1]
        rings.append([(C[0] + n * c - a * s, C[1] + n * s + a * c, z) for a, n in ((a0_, h - .4), (a1_, h - .4), (a1_, h + out),
                                                                                  (a0_, h + out))])
    solid(m, rings, color)


def face_point(ang, n, a=0.0):
    c, s = math.cos(ang), math.sin(ang)
    return (C[0] + n * c - a * s, C[1] + n * s + a * c)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .35, SHADE)       # the base meets the lowest ground
    # ---- the base stage: two blind round arches a face, a stone ledge ----
    box(m, C[0] - H0, C[0] + H0, C[1] - H0, C[1] + H0, Z0 + .3, LEDGE, BRICK)
    for ang in FACES:
        for a in (-2.05, 2.05):
            window(m, face_point(ang, H0, a), ang, 2.5, Z0 + 1.2, 20.4, "round", SHADE, fw=.3, proud=.12, depth=.4, pane=RECESS, n=6,
                   sill=False, foot=.02)
    square(m, *C, [(LEDGE - .05, H0 - .02), (LEDGE + .35, H0 + .3), (SH0, H0 + .3)], STONE)
    # ---- the shaft: tapering, corner and middle pilasters, slit windows in the panels ----
    square(m, *C, [(SH0 - .1, half(SH0)), (52.0, half(52.0)), (SH1 + .05, half(52.0))], BRICK)
    square(m, *C, [(SH0 - .05, half(SH0) + .35), (SH0 + .9, half(SH0) + .35), (SH0 + 1.2, half(SH0) + .05)], SHADE)   # its foot
    for i, ang in enumerate(FACES):
        # the u faces' pilasters stand .18 proud and stop .16 past the corner, the v faces' .17 and .17: no two faces share a plane
        out, reach, dz = (.18, .16, 0) if i % 2 == 0 else (.17, .17, .05)
        for a0, a1 in (((-1, -reach), (-1, .75)), ((1, -.75), (1, reach))):
            strip(m, ang, a0, a1, SH0 + .5 - dz, SH1 + .2 + dz, out, BRICK)
        strip(m, ang, (0, -.42), (0, .42), SH0 + .5, 52.2, .16, BRICK)
        for z in (29.0, 37.0, 45.0):
            for a in (-1.55, 1.55):
                window(m, face_point(ang, half(z) + .01, a * half(z) / half(SH0)), ang, .32, z, z + 1.8, "round", SHADE, fw=.08,
                       proud=.08, depth=.12, n=3, sill=False)
        # the arched opening at the head of each face, an oculus over it
        window(m, face_point(ang, half(52.0)), ang, 2.0, 52.3, 54.7, "round", STONE, fw=.2, proud=.12, depth=.3, pane=LOUVRE, n=6,
               sill=True)
    # ---- the corbelled cornice: a band, a course of dentils, the slab ----
    square(m, *C, [(SH1, 3.22), (SH1 + .5, 3.22)], STONE)
    for ang in FACES:
        for k in range(11):
            a = -2.75 + k * .55
            o = face_point(ang, 3.0, a)
            feat(m, o, ang, [(-.13, SH1 + .45), (.13, SH1 + .45), (.13, SH1 + 1.15), (-.13, SH1 + 1.15)], -.1, .38, STONE)
    square(m, *C, [(SH1 + 1.1, 3.35), (SH1 + 1.55, 3.7), (CORN, 3.7)], STONE)
    # ---- the lantern: a pedestal, eight arched openings, the dome, ball and vane ----
    cu, cv = C
    lathe(m, cu, cv, [(CORN - .05, 2.45), (LANT, 2.45)], BRICK, 8)
    lathe(m, cu, cv, [(LANT - .05, 2.1), (63.2, 2.1)], BRICK, 8)
    f = 2.1 * math.cos(math.pi / 8)
    for k in range(8):
        ang = math.pi * k / 4
        window(m, (cu + f * math.cos(ang), cv + f * math.sin(ang)), ang, .95, 58.7, 62.4, "round", STONE, fw=.14, proud=.08,
               depth=.3, pane=LOUVRE, n=4, sill=True)
    lathe(m, cu, cv, [(63.15, 2.15), (63.45, 2.45), (63.75, 2.45)], STONE, 8)
    lathe(m, cu, cv, [(63.7, 2.1), (64.6, 2.0), (65.5, 1.6), (66.2, 1.0), (66.6, .25)], LEAD, 8)
    lathe(m, cu, cv, [(66.55, .1), (66.75, .24), (67.0, .1)], GILT, 6)
    m.beam((cu, cv, 66.95), (cu, cv, TIP), .04, GILT, 4)
    m.beam((cu - .15, cv, 67.55), (cu + .7, cv, 67.55), .03, GILT, 4)
    turn(m, TH)
    guard(m, p, Z0)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
