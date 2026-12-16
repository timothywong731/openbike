"""The former Midland Bank, 27-35 Poultry (Sir Edwin Lutyens, 1924-29, extended 1935-37; Historic England 1064598, grade I;
OSM way 159646583).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_former_midland_bank.py

Lutyens' Portland stone bank on Poultry, at the corner of Princes Street. The list entry (britishlistedbuildings.co.uk's copy of
the Historic England text) gives the composition: five storeys and attics recessed in one and two stages, a low central dome and
obelisks at each end of the roofline; to Poultry a rusticated, arcaded ground storey, the recessed entrance with a pair of Doric
columns in antis, a mezzanine as a pedestal to the upper floors (with carved boys at each end, not modelled), three storeys above
partly channelled and set with a simple tall arcade, and the modelled central attic projection with its large arched opening,
Corinthian pilasters, pediment and urns; a short return to Grocers' Hall Court, beyond it a plain elevation of white glazed brick on
a stone ground storey; the Princes Street front similar to Poultry's, with three simple entrances.
Nothing is lettered: no bank, hotel or other name is modelled.

Built in the building's frame: u along the Poultry front (13.3 degrees clockwise of the survey's x, +u east), v across (+v north),
z metres OD, then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey.json and DSM
probes in this frame): the Poultry front at v -21.2 from u -27.1 to 25.6, Princes Street at u -26 (a bay out to u -30 between v -18
and -7), the court and the east wing to u 31; the ground 12.7 m OD on Poultry, 12.1 at the lowest; the front's cornice and blocking
at about 38.4 m OD, the first attic (to 43.6) 1.5 m back, the second (to 47.2) 6 m back, the main block at 49.6 and its north range
at 52; the centre of the front (u -8..-4) standing to 47 at the front line, and behind it the low dome's peak at 54.8 m OD; the
entrance recess (u -11..-1) open to the ground; a light well over the banking hall (u -16..4, v 0..7, roof about 27 m OD), left
solid here (ponytail: only seen from above). The bay rhythm (3.4 m), storey heights, window sizes and the attic projection's and
obelisks' proportions are guessed from the list text.

Lane rule: every wall stands 0.3 m or more inside the outline, so the windows, doors, rustication and bands (at most 0.25 m proud)
stay in; the cornices that reach further are above 2.3 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import door, feat, guard, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_y   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "former-midland-bank"
FINISH = {"mb-stone": "dcd0b8", "mb-dress": "e6dbc4", "mb-joint": "c4b79e", "mb-lead": "8a8790", "mb-white": "e4e0d6"}
STONE, DRESS, JOINT, LEAD, WHITE = FINISH
INSCRIPTIONS = {}
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
TH = math.radians(-13.3)
FRONT, U0, U1 = -20.9, -26.8, 25.3       # the Poultry front's face and ends
UC = -6.0                                # its centre
PITCH = 3.4
RU0, RU1, RBACK = -11.1, -0.9, -19.0     # the entrance recess
G, MEZZ, UPPER, CORNICE, TOP = 12.7, 19.3, 22.6, 36.6, 38.4
ATTIC1, ATTIC2, MAIN, NORTH = 43.6, 47.2, 49.6, 52.0


def bays():
    return [UC + PITCH * k for k in range(-5, 9) if UC + PITCH * k < U1 - 1.5]


def front(m, z0):
    """The Poultry front: rusticated arcaded ground storey round the recessed entrance, mezzanine, the tall arcade, the cornice."""
    box(m, U0, U1, RBACK, -7.5, z0, CORNICE + .2, STONE)
    box(m, U0 + .05, RU0, FRONT, RBACK + .1, z0 - .01, CORNICE + .3, STONE)
    box(m, RU1, U1 - .05, FRONT, RBACK + .1, z0 - .02, CORNICE + .35, STONE)
    box(m, RU0 - .05, RU1 + .05, FRONT, RBACK + .1, MEZZ, CORNICE + .25, STONE)
    for x in (UC - 1.7, UC + 1.7):                                                     # the Doric columns in antis
        lathe(m, x, -20.0, [(G - .15, .62), (G + .2, .62), (G + .2, .48), (MEZZ - .6, .4), (MEZZ - .6, .58), (MEZZ + .01, .58)],
              DRESS, 12)
    door(m, (UC, RBACK), S, 3.0, G + .05, G + 4.9, "round", DRESS)
    for x in (UC - 3.6, UC + 3.6):
        door(m, (x, RBACK), S, 1.3, G + .05, G + 3.2, "square", DRESS)
    edges = [U0]
    for k, u in enumerate(bays()):
        recess = RU0 < u < RU1
        if not recess:
            if abs(u - (UC + 7 * PITCH)) < .1:                                          # the passage to Grocers' Hall Court
                door(m, (u, FRONT), S, 2.4, G + .05, G + 5.2, "round", DRESS)
            else:
                window(m, (u, FRONT), S, 2.0, G + .9, G + 5.6, "round", DRESS, fw=.22, proud=.14, depth=.2, n=4)
            edges += [u - 1.35, u + 1.35]
        window(m, (u, FRONT), S, 1.2, MEZZ + 1.0, MEZZ + 2.6, "square", DRESS, fw=.12, proud=.08, depth=.12, sill=False)
        if abs(u - UC) < 2.5 * PITCH:                                                   # the tall arcade over the centre
            window(m, (u, FRONT), S, 2.3, UPPER + .6, CORNICE - .8, "round", DRESS, fw=.2, proud=.12, depth=.2, n=5)
        else:
            for z in (UPPER + .8, UPPER + 4.4, UPPER + 8.0):
                window(m, (u, FRONT), S, 1.4, z, z + 2.2, "square", DRESS, fw=.14, proud=.08, depth=.12)
    edges.append(U1)
    piers = []
    for a, b in zip(edges[::2], edges[1::2]):
        piers += [(a, RU0), (RU1, b)] if a < RU1 and b > RU0 else [(a, b)]
    for a, b in piers:                                                                  # channelled rustication on the piers
        if b - a < .3:
            continue
        for j in range(10):
            z = G + .1 + j * .64
            feat(m, (0, FRONT), S, rect(a + .03, b - .03, z, z + .54), -.02, .05, STONE)
    for z, h, p, back in ((MEZZ - .45, .45, .15, -7.55), (UPPER - .3, .3, .1, -7.58)):  # the mezzanine's courses
        box(m, U0 - p, U1 + p, FRONT - p, back, z, z + h, DRESS)
    box(m, U0 - .1, U1 + .1, FRONT - .1, -7.62, CORNICE - 1.0, CORNICE, DRESS)          # frieze, cornice and blocking
    box(m, U0 - .35, U1 + .35, FRONT - .35, -7.7, CORNICE, CORNICE + .7, DRESS)
    box(m, U0 - .05, U1 + .05, FRONT - .05, -7.66, CORNICE + .65, TOP, STONE)


def attics(m):
    """The two recessed attic stages, the central attic projection with its arch, pilasters, pediment and urns, and the low dome."""
    box(m, U0 + .8, U1 - .8, FRONT + 1.5, -7.4, TOP - .2, ATTIC1, STONE)
    box(m, U0 + .7, U1 - .7, FRONT + 1.4, -7.45, ATTIC1 - .35, ATTIC1 + .05, DRESS)
    box(m, U0 + 1.6, U1 - 1.7, FRONT + 5.7, -7.3, ATTIC1 - .5, ATTIC2, STONE)
    box(m, U0 + 1.5, U1 - 1.6, FRONT + 5.6, -7.35, ATTIC2 - .35, ATTIC2 + .05, DRESS)
    for u in bays():
        if abs(u - UC) > 4:
            window(m, (u, FRONT + 1.5), S, 1.2, TOP + .9, TOP + 2.8, "square", DRESS, fw=.12, proud=.08, depth=.1, sill=False)
            window(m, (u, FRONT + 5.7), S, 1.2, ATTIC1 + .7, ATTIC1 + 2.5, "square", DRESS, fw=.12, proud=.08, depth=.1, sill=False)
    a, b, f = UC - 3.5, UC + 3.5, FRONT + .3
    box(m, a, b, f, -12.0, TOP - .9, ATTIC2 + .2, STONE)
    window(m, (UC, f), S, 3.4, TOP + .7, ATTIC2 - .9, "round", DRESS, fw=.25, proud=.15, depth=.25, n=6)
    for x in (UC - 3.2, UC - 2.5, UC + 2.5, UC + 3.2):                                  # Corinthian pilasters
        feat(m, (x, f), S, rect(-.25, .25, TOP + .1, ATTIC2 - .6), -.05, .25, DRESS)
        feat(m, (x, f), S, rect(-.33, .33, ATTIC2 - .62, ATTIC2 - .15), -.05, .32, DRESS)
    box(m, a - .15, b + .15, f - .4, -12.1, ATTIC2 - .17, ATTIC2 + .55, DRESS)          # the entablature
    slab_y(m, [(a - .2, ATTIC2 + .5), (b + .2, ATTIC2 + .5), (UC, ATTIC2 + 2.0)], f - .45, f + 1.2, DRESS)   # the pediment
    for x in (a, UC, b):
        z = ATTIC2 + (1.95 if x == UC else .53)
        lathe(m, x, f + .3, [(z, .22), (z + .3, .35), (z + .7, .3), (z + .95, .06)], DRESS, 8)
    # the raised centre behind and its low lead dome
    box(m, UC - 4.2, UC + 4.2, -11.6, -3.4, MAIN - .4, 52.4, STONE)
    box(m, UC - 4.35, UC + 4.35, -11.75, -3.25, 52.1, 52.5, DRESS)
    lathe(m, UC, -7.5, [(52.45, 3.7), (53.2, 3.4), (54.0, 2.5), (54.55, 1.3), (54.8, .35)], LEAD, 16)
    for x in (U0 + .9, U1 - .9):                                                         # the obelisks at the ends
        box(m, x - .5, x + .5, FRONT + .25, FRONT + 1.25, TOP - .05, TOP + 1.0, DRESS)
        lathe(m, x, FRONT + .75, [(TOP + .95, .38 * 1.414), (TOP + 5.2, .22 * 1.414)], DRESS, 4)
        lathe(m, x, FRONT + .75, [(TOP + 5.15, .3 * 1.414), (TOP + 5.9, .01)], DRESS, 4)


def ranges(m, z0):
    """The main block behind, the Princes Street bay and front, the north range and the white glazed brick east wing."""
    box(m, -25.5, 21.1, -12.3, 18.4, z0 - .03, MAIN, STONE)
    box(m, -25.65, 21.25, -12.2, 18.55, MAIN - .3, MAIN + .15, DRESS)
    box(m, -22.0, 19.0, 9.5, 18.0, MAIN - .5, NORTH, STONE)
    box(m, -22.15, 19.15, 9.35, 18.15, NORTH - .3, NORTH + .1, DRESS)
    box(m, -29.4, U0 + .2, -17.7, -7.4, z0 - .05, ATTIC1, STONE)                          # the Princes Street bay
    box(m, -29.55, U0 + .1, -17.85, -7.25, ATTIC1 - .3, ATTIC1 + .1, DRESS)
    box(m, -25.45, -15.5, 18.3, 20.6, z0 - .07, MAIN - .2, STONE)
    box(m, 3.6, 14.3, 18.3, 22.4, z0 - .09, NORTH - .4, WHITE)
    box(m, 21.0, 30.6, 1.2, 14.1, z0 - .11, 46.5, WHITE)
    box(m, 21.05, 28.0, 13.9, 18.4, z0 - .13, 46.3, WHITE)
    for i, (u0, u1, v0, v1) in enumerate(((3.6, 14.3, 18.3, 22.4), (21.0, 30.6, 1.2, 14.1), (21.05, 28.0, 13.9, 18.4))):
        d = .04 + .015 * i                                                              # their stone ground storey
        box(m, u0 - d, u1 + d, v0 - d, v1 + d, z0 - .15 - .02 * i, MEZZ + .03 * i, STONE)
    # Princes Street: three simple entrances, the arcaded ground storey, then storeys of windows to the main block's top
    for v, kind in ((-12.5, "door"), (-1.0, "door"), (13.5, "door"), (-15.6, "w"), (-9.4, "w"), (2.4, "w"), (5.8, "w"),
                    (9.2, "w"), (16.8, "w")):
        u, ang = (-29.4, W) if v < -7.4 else (-25.5, W)
        if kind == "door":
            door(m, (u, v), ang, 1.8, G + .1, G + 4.2, "square", DRESS)
        else:
            window(m, (u, v), ang, 1.9, G + .9, G + 5.4, "round", DRESS, fw=.2, proud=.12, depth=.2)
        rows = (MEZZ + 1.0, UPPER + .8, UPPER + 4.4, UPPER + 8.0) + ((TOP + .9, ATTIC1 + .7) if u > -26 and v > -7 else ())
        for z in rows:
            window(m, (u, v), ang, 1.3, z, z + (1.6 if z == MEZZ + 1.0 else 2.2), "square", DRESS, fw=.12, proud=.08, depth=.1,
                   sill=z != MEZZ + 1.0)
    box(m, -25.75, -25.4, -7.2, 18.3, CORNICE, CORNICE + .7, DRESS)
    box(m, -25.65, -25.4, -7.2, 18.25, MEZZ - .45, MEZZ, DRESS)
    # the east wing's windows (white glazed brick), the court face, the north faces
    for v in (3.5, 7.6, 11.7):
        for z in (UPPER + .8, UPPER + 4.4, UPPER + 8.0, TOP + .9, ATTIC1 - .2):
            window(m, (30.6, v), E, 1.4, z, z + 2.2, "square", DRESS, fw=.12, proud=.08, depth=.1)
        if v == 7.6:
            door(m, (30.6, v), E, 1.4, G + .15, G + 3.0, "square", DRESS)
        else:
            window(m, (30.6, v), E, 1.4, G + 1.2, G + 4.6, "square", DRESS, fw=.14, proud=.08, depth=.12)
    for u in (5.8, 9.0, 12.2):
        for z in (UPPER + .8, UPPER + 4.4, UPPER + 8.0, TOP + .9, ATTIC1 + .7):
            window(m, (u, 22.4), N, 1.3, z, z + 2.2, "square", DRESS, fw=.12, proud=.08, depth=.1)
    for u in (-23.0, -18.0):
        for z in (UPPER + .8, UPPER + 4.4, UPPER + 8.0, TOP + .9, ATTIC1 + .7):
            window(m, (u, 20.6), N, 1.3, z, z + 2.2, "square", DRESS, fw=.12, proud=.08, depth=.1)
    for v in (-16.0, -12.0):                                                            # the return to Grocers' Hall Court
        for z in (UPPER + .8, UPPER + 4.4, UPPER + 8.0):
            window(m, (U1, v), E, 1.3, z, z + 2.2, "square", DRESS, fw=.12, proud=.08, depth=.1)


def build(p):
    m = KitMesh()
    z0 = p["ground_min"] - .3
    front(m, z0)
    attics(m)
    ranges(m, z0)
    turn(m, TH)
    guard(m, p, p["ground_min"])
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
