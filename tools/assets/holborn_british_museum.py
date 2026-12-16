"""The British Museum, Great Russell Street (Sir Robert Smirke, 1823-47; the Great Court roof by Foster and Partners, 2000; Historic
England 1130404, grade I; OSM way 177044).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/holborn_british_museum.py

Smirke's Greek Revival south front is the building Londoners know: a Portland stone colonnade of fluted Ionic columns 14 m (45 ft)
high (Wikipedia, "British Museum"), running along the main front and round the two wings that project towards Great Russell Street,
with the central portico of eight columns, two deep, under the pediment of Westmacott's sculpture (plain masses here). The model
stands 44 columns on the front and the wings, and four more behind the portico's front row. Behind the front the quadrangle's ranges
ring the Great Court, its glass and steel roof rising from the ranges to the round Reading Room (43 m across), whose pale dome stands
above the glass.

Built in the museum's axis frame (u along the south front, bearing 53.6 deg; v towards the back, bearing 323.6 deg; z metres OD), then
turned into the survey frame (x east, y north: no ride passes within 250 m). Measured from the EA 1 m LiDAR (lm163_holborn_survey.json
and DSM probes in this frame): the forecourt at 25.8-26.2 m OD; the wings 15-18 m wide, their ends 33 m in front of the main front;
the colonnade's entablature at about 44 and the ranges behind at 45-47; the portico's pediment to 52 on the axis (u = 14); the court
96 by 72 m; the Reading Room's drum about 21.8 m in radius under the glass at about 48, its dome to 62.6 m OD. The ranges behind the
front are the DSM blocks of lm163_holborn_mass.json (_holborn_kit.py). The column spacing, storey and entablature heights, the
windows and the portico's steps are stylised after look-only Wikimedia Commons photographs ("British Museum (aerial).jpg",
"England; London - The British Museum, Facade South Front ~ -Main Entrance + West Wing- Collonade + The Africa Garden.1.JPG", "View
of the British Museum from Great Russell Street - geograph.org.uk - 5072845.jpg"). The OSM outline also takes in two flat-roofed
blocks in the forecourt that are not Smirke's; they are not modelled. Neither is the King Edward VII Galleries' colonnade on Montague
Place: the north ranges are the DSM blocks only. No lettering.

"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import door, feat, rect, turn, window   # noqa: E402
from _holborn_kit import blocks, column, mass, run   # noqa: E402
from city_landmarks import box, lathe, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "british-museum"
INSCRIPTIONS = {}
FINISH = {"bm-stone": "d8ccb4", "bm-shade": "c6b9a0", "bm-trim": "e4d8c2", "bm-roof": "8f8a8c", "bm-dome": "cfd8cf",
          "bm-court": "8faaa4", "bm-figure": "cbbfa6"}
STONE, SHADE, TRIM, ROOF, DOME, COURT, FIGURE = FINISH
TH = math.radians(36.4)
UC = 14.0                     # the axis of the portico and the wings
Z0, ZS, ZC, ZE = 25.8, 27.1, 41.0, 44.0   # forecourt, stylobate, column tops, entablature top
R = .78                       # column radius (1.56 m across, 14 m high)
COURT_BOX = (-23.5, -49.5, 48.5, 46.5)
DRUM = (12.5, 0.5, 21.8)      # the Reading Room's centre (u, v) and radius
S = -math.pi / 2              # the front's outward normal (-v)


_low = iter(range(1000))


def low():
    """A foot under the forecourt, a centimetre lower for every box, so no two bottoms share a plane."""
    return Z0 - .8 - .01 * next(_low)


def mirror(u):
    return 2 * UC - u


def entablature(m, u0, u1, v0, v1, k):
    """Architrave and frieze, then the projecting cornice, over a colonnade bay from u0 to u1 and v0 to v1. k steps each run's
    heights and edges by a centimetre so overlapping runs never share a plane."""
    e = .01 * k
    box(m, u0 + e, u1 - e, v0 + e, v1 - e, ZC - .02 - e, ZE - .6 + e, STONE)
    box(m, u0 - .35 + e, u1 + .35 - e, v0 - .35 + e, v1 + .35 - e, ZE - .62 + e, ZE + e, TRIM)
    box(m, u0 + .3 + e, u1 - .3 - e, v0 + .3 + e, v1 - .3 - e, ZE - .02 + e, ZE + 1.4 + e, SHADE)          # the attic over it


def build(p):
    m = KitMesh()
    # the ranges behind the front: the DSM blocks
    mass(m, blocks(NAME), STONE, ROOF)
    for side in (1, -1):
        f = (lambda u: u) if side == 1 else mirror
        lo, hi = sorted((f(-74.07), f(-62.93)))
        cl, ch = sorted((f(-74.6), f(-58.0)))
        # the wing: its body, its podium and the colonnade's entablature round its inner side and end
        box(m, lo, hi, -113.0, -69.83, low(), ZE + 1.5 + .02 * side, STONE)
        box(m, cl - .03, ch + .03, -118.6, -77.87, low(), ZS, SHADE)
        entablature(m, cl, ch, -118.0, -78.5, 2 + side)
        inner = f(-59.8)
        for k in range(6):                                                    # the inner side, the corner first
            column(m, inner, -116.2 + k * 5.2, ZS, ZC, R, STONE, along_u=False)
        for uu in (-64.2, -68.6, -73.0):                                      # the end
            column(m, f(uu), -116.2, ZS, ZC, R, STONE)
        for k in range(5):                                                    # the windows on the wing's inner wall and end
            vv = -110.6 + k * 5.2
            window(m, (hi if side == 1 else lo, vv), 0 if side == 1 else math.pi, 1.7, 30.4, 35.2, "square", TRIM, fw=.2)
        for uu in (-66.4, -70.8):
            window(m, (f(uu), -113.0), S, 1.7, 30.4, 35.2, "square", TRIM, fw=.2)
        # the main front's colonnade between the wing and the portico: nine columns on the podium, the wall's windows behind
        a, b = sorted((f(-61.6), f(-8.0)))
        box(m, a, b, -90.0, -77.91, low(), ZS + .01 * side, SHADE)
        entablature(m, a, b, -89.7, -78.6, 5 + side)
        for k in range(9):
            uu = f(-54.0 + k * 5.375)
            column(m, uu, -88.8, ZS, ZC, R, STONE)
            if k < 8:
                window(m, (f(-51.3 + k * 5.375), -79.5), S, 1.8, 30.4, 35.4, "square", TRIM, fw=.22)
                feat(m, (f(-51.3 + k * 5.375), -79.5), S, rect(-1.25, 1.25, 35.75, 36.05), -.05, .26, TRIM)   # its hood
    # the front range behind the colonnades, between the wings
    box(m, -62.97, mirror(-62.97), -79.5, -65.87, low(), ZE + 1.62, STONE)
    # the portico: its podium and steps, eight columns two deep, the entablature and the pediment
    for k, (dv, dz) in enumerate(((-93.8, Z0 + .35), (-93.0, Z0 + .7), (-92.2, Z0 + 1.05))):
        box(m, UC - 22.0 + .3 * k, UC + 22.0 - .3 * k, dv, -86.0 + .02 * k, low(), dz, SHADE)
    box(m, UC - 21.0, UC + 21.0, -91.4, -75.9, low(), ZS + .015, SHADE)
    for k in range(8):
        uu = UC - 19.0 + k * 38.0 / 7
        column(m, uu, -89.4, ZS, ZC, R, STONE)
        if k in (0, 1, 6, 7):
            column(m, uu, -84.0, ZS, ZC, R, STONE)
    door(m, (UC, -79.5), S, 3.4, ZS, 34.5, "square", TRIM)
    for uu in (UC - 7.0, UC + 7.0):
        window(m, (uu, -79.5), S, 1.8, 30.4, 35.4, "square", TRIM, fw=.22)
    box(m, UC - 21.4, UC + 21.4, -90.6, -76.4, ZC - .03, ZE - .58, STONE)
    box(m, UC - 21.8, UC + 21.8, -91.0, -76.3, ZE - .6, ZE + .085, TRIM)
    slab_y(m, [(UC - 21.8, ZE + .02), (UC + 21.8, ZE + .02), (UC, 51.8)], -90.7, -70.5, ROOF)                # the pediment's roof
    slab_y(m, [(UC - 20.2, ZE + .06), (UC + 20.2, ZE + .06), (UC, 51.15)], -90.9, -90.5, SHADE)              # the tympanum
    for sgn in (-1, 1):                                                                       # the raking cornices
        feat(m, (UC, -90.7), S, [(-sgn * .03, 51.73), (-sgn * .03, 52.37), (sgn * 22.3, ZE - .05), (sgn * 21.0, ZE - .05)], -.1 - .01 * sgn, .38 + .01 * sgn, TRIM)
    for k, (du, h) in enumerate(((-15, 1.1), (-11.5, 2.0), (-8, 2.9), (-4.5, 3.6), (0, 4.4), (4.5, 3.6), (8, 2.9), (11.5, 2.0),
                                 (15, 1.1))):                                  # the sculpture's fifteen figures, as plain masses
        box(m, UC + du - .9, UC + du + .9, -91.3, -90.6, ZE + .25, ZE + .25 + h, FIGURE)
    # the Great Court: its roof of glass rising from the ranges to the Reading Room, and the room's drum and dome
    u0, v0, u1, v1 = COURT_BOX
    uc, vc, rd = DRUM
    n, lv = 40, [(0, 45.25), (.38, 46.75), (.7, 47.8), (1, 48.45)]
    rings = []
    for t, z in lv:
        ring = []
        for k in range(n):
            a = k * math.tau / n
            c, s = math.cos(a), math.sin(a)
            hit = min(((u1 + .45 if c > 0 else u0 - .45) - uc) / c if abs(c) > 1e-9 else 1e9,
                      ((v1 + .45 if s > 0 else v0 - .45) - vc) / s if abs(s) > 1e-9 else 1e9)
            r = hit + (rd - .4 - hit) * t
            ring.append((uc + r * c, vc + r * s, z))
        rings.append(ring)
    verts = [q for ring in rings for q in ring]
    faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(lv) - 1) for k in range(n)]
    m.add(verts, faces, COURT, True)
    lathe(m, uc, vc, [(24.0, rd), (48.9, rd), (49.0, rd - .1), (49.4, rd - .1)], STONE, 32)
    lathe(m, uc, vc, [(49.35, rd - .2), (52.6, rd - 1.5), (55.9, rd - 4.3), (58.9, rd - 8.6), (61.1, rd - 14.0), (62.0, 3.6)], DOME, 32)
    lathe(m, uc, vc, [(61.9, 2.9), (62.55, 2.9), (62.6, 1.2)], TRIM, 12)                                      # the lantern ring
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
