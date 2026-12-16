"""The Institute of Directors, 116 Pall Mall, the former United Service Club (John Nash, 1826-28, remodelled and extended by Decimus
Burton, 1858-59; Historic England 1225843, grade I; OSM way 38446590).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/pallmall_institute_of_directors.py

The cream stucco club house at the corner of Pall Mall and Waterloo Place: two principal storeys over a basement, the ground floor
rusticated with round-headed windows, a balcony course under the first floor's tall windows with their balustraded balconettes and
pediments, a sculpted frieze under the cornice, a balustraded parapet and a dormered slate mansard. On Pall Mall, Nash's projecting
two-storey portico: paired Doric columns to the porch, single Corinthian columns to the upper loggia over it, and the pediment on
top. The Waterloo Place front is similar without its portico, and the Carlton House Terrace front keeps a Doric porch (the list
entry).

Built in the club's axis frame (u along Pall Mall, 30 degrees north of east; v across it, +v facing Pall Mall, -u facing Waterloo
Place; z metres OD), then turned into the survey frame. Heights from the EA 1 m LiDAR: Pall Mall's pavement 9.8-10 m OD,
Waterloo Place falling to 7-8 at the south and the basement areas to 6.8; the cornice and parapet 28-29, the mansard 29-31, a
roof storey over the middle of Burton's extension to 36; the portico's pediment 27-29. The portico stands in the OSM outline's
projection on Pall Mall and the porch in the one on Carlton House Terrace. Bay counts, window sizes and the frieze (a plain
darker band here) are stylised, after the look-only Wikimedia Commons photograph "116 Pall Mall.jpg". No lettering, no names or
emblems.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _pallmall_kit import (at, balustrade, band, box, cornice, door, edges, feat, normal, order, pediment, plinth, rect,  # noqa: E402
                           run, spots, to_uv, turn, window)
from city_landmarks import solid   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "institute-of-directors"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"id-stucco": "eee3cd", "id-trim": "f5ecda", "id-shade": "dccfb4", "id-frieze": "c8b897", "id-roof": "877d80"}
STUCCO, TRIM, SHADE, FRIEZE, ROOF = FINISH
TH = math.radians(30.0)
Z0 = 9.8
RUST = .06
TOP = 26.5
BODY = [(-26.4, -16.3), (23.8, -16.3), (23.8, -11.2), (26.9, -11.2), (26.9, 17.3), (6.85, 17.3), (6.85, 14.4), (-26.4, 14.4)]
P0, P1, PV = -17.55, -4.65, 17.8         # the Pall Mall portico's ends and its front
N, S, W = math.pi / 2, -math.pi / 2, math.pi


def grown(r, d):
    out = []
    for i, p in enumerate(r):
        a0, a1 = normal(r[i - 1], p), normal(p, r[(i + 1) % len(r)])
        out.append((p[0] + d * round(math.cos(a0) + math.cos(a1)), p[1] + d * round(math.sin(a0) + math.sin(a1))))
    return out


def bay(m, o, ang, ground=True, upper=True):
    """One bay: a round-headed window in the rustication, and the first floor's tall window on its balconette under a pediment."""
    if ground:
        window(m, at(o, ang, 0, RUST), ang, 1.5, 11.2, 15.3, "round", TRIM, fw=.15, proud=.1, depth=.2)
    if upper:
        window(m, o, ang, 1.7, 17.7, 22.0, "square", TRIM, fw=.17, proud=.12, depth=.14, sill=False)
        feat(m, o, ang, rect(-1.25, 1.25, 16.9, 17.62), -.05, .3, TRIM)                       # the balconette
        feat(m, o, ang, rect(-1.3, 1.3, 22.16, 22.38), -.05, .3, TRIM)
        pediment(m, o, ang, 2.6, 22.37, .7, -.05, .26, TRIM)


def build(p):
    m = KitMesh()
    plinth(m, to_uv(p["outline"], TH), p["ground_min"] - .3, Z0 + .1, SHADE)
    plinth(m, BODY, p["ground_min"] - .1, TOP, STUCCO)
    plinth(m, grown(BODY, RUST), p["ground_min"] - .08, 16.4, SHADE)                        # the rusticated ground floor
    for i, (p0, p1) in enumerate(edges(BODY)):
        j = i % 2
        band(m, p0, p1, 16.35 + .01 * j, 16.85 + .01 * j, -.1, .32 + .01 * j, TRIM, .3 + .01 * j)     # the balcony course
        band(m, p0, p1, 24.0 + .01 * j, 25.65 + .01 * j, -.12, .07 + .01 * j, FRIEZE, .05 + .01 * j)  # the frieze
    cornice(m, BODY, TOP, TRIM, SHADE, 0, deep=.7)
    for i, (p0, p1) in enumerate(edges(BODY)):
        if p0[0] != 26.9 or p1[0] != 26.9:                                                      # not the party wall
            balustrade(m, p0, p1, TOP + .03, TRIM, i % 2, pitch=.5, h=1.0)
    # the mansard and its dormers, and the roof storey over Burton's extension
    lo, hi = (-25.1, 22.6, -15.0, 13.1), (-23.6, 21.1, -13.5, 11.6)
    rr = lambda u0, u1, v0, v1, z: [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)]
    solid(m, [rr(*lo, TOP - .2), rr(*hi, 30.8)], ROOF)
    box(m, -23.5, 21.0, -13.4, 11.5, 30.7, 31.0, SHADE)
    box(m, 11.0, 16.5, -3.0, 7.0, 30.9, 35.9, ROOF)
    for o, ang, n, pitch in (((-1.25, 13.1), N, 10, 4.4), ((-1.25, -15.0), S, 10, 4.4), ((-25.1, -1.0), W, 6, 4.4)):
        for k in range(n):
            a = (k - (n - 1) / 2) * pitch
            c = at(o, ang, a, -.75)
            w, d = (1.0, .7) if ang != W else (.7, 1.0)
            box(m, c[0] - w / 2 - (.35 if ang == W else 0), c[0] + w / 2 + (.35 if ang == W else 0),
                c[1] - d / 2 - (0 if ang == W else .35), c[1] + d / 2 + (0 if ang == W else .35), 27.4, 29.6, TRIM)
            window(m, at(c, ang, 0, .7), ang, .7, 27.9, 29.1, "square", TRIM, fw=.08, proud=.06, depth=.1, sill=False)
    # the fronts' bays: Pall Mall (the portico's three behind it), Waterloo Place, Carlton House Terrace, the extension's end
    for o in spots((-26.4, 14.4), (-26.4, -16.3), 4.3, 2.5):
        bay(m, o, W)
    for u in (-24.2, -20.2, -15.3, -11.1, -6.9, -2.1, 2.3, 9.0, 13.2, 17.4, 21.6, 24.9):
        v = 17.3 if u > 6.85 else 14.4
        bay(m, (u, v), N, ground=not P0 < u < P1)
    for u in (-24.1, -20.1, -14.9, -10.7, -6.5, -1.0, 3.2, 7.4, 11.6, 15.8, 20.0):
        bay(m, (u, -16.3), S, ground=not -18.4 < u < -3.0)
    # Nash's portico on Pall Mall: paired Doric columns to the porch, Corinthian columns to the loggia, the pediment
    for uc in (-16.85, -12.95, -9.25, -5.35):
        for du in (-.36, .36):
            order(m, uc + du, PV - .5, Z0 + .14, 15.95, .28, TRIM, "doric")
    box(m, P0, P1, 14.24, PV - .02, Z0 - .02, Z0 + .16, SHADE)
    box(m, P0 + .05, P1 - .05, 14.22, PV - .08, 15.93, 16.95, TRIM)
    box(m, P0 - .1, P1 + .1, 14.2, PV, 16.93, 17.2, SHADE)
    balustrade(m, (P1, PV - .1), (P0, PV - .1), 17.18, TRIM, 3, pitch=.45, h=.85, back=.15)
    for uc in (-16.85, -12.95, -9.25, -5.35):
        order(m, uc, PV - .55, 17.16, 23.25, .3, TRIM)
    door(m, (-11.1, 14.4 + RUST), N, 2.0, Z0 + .18, 15.0, "round", TRIM)
    box(m, P0 + .05, P1 - .05, 14.23, PV - .1, 23.23, 24.3, TRIM)
    box(m, P0 - .1, P1 + .1, 14.21, PV + .05, 24.28, 24.75, SHADE)
    pediment(m, ((P0 + P1) / 2, PV + .02), N, P1 - P0 + .2, 24.73, 3.1, -3.4, .05, TRIM)
    # the Doric porch on the Carlton House Terrace front
    for u in (-17.6, -14.6, -11.6, -9.8, -6.8, -3.8):
        order(m, u, -17.55, 9.3, 15.25, .28, TRIM, "doric")
    box(m, -18.35, -3.1, -18.0, -16.25, 9.1, 9.32, SHADE)
    box(m, -18.3, -3.15, -17.95, -16.25, 15.23, 16.3, TRIM)
    balustrade(m, (-18.2, -17.95), (-3.25, -17.95), 16.3, TRIM, 4, pitch=.45, h=.8, back=.08)
    door(m, (-10.7, -16.3 - RUST), S, 1.9, 9.4, 14.6, "round", TRIM)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
