"""St Katharine Cree, Leadenhall Street (the body 1628-31, the south-west tower about 1504, its cupola later; Historic England 1064627,
grade I; OSM way 145692496).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/citychurches_st_katharine_cree.py

The City's Jacobean church on Leadenhall Street, which survived the Fire: an aisled body with a clerestory, of squared rubble with
Portland stone dressings, three-light windows of Gothic form under flat heads in the aisles and the clerestory, the clerestory's
cornice, plain parapets, the square-headed east window with its circular glazing (the wheel), and the short Tudor tower at the
south-west corner with round-arched openings, a plain parapet and a wooden cupola: a ring of Doric columns under a lead dome. The
composition follows the list entry (britishlistedbuildings.co.uk's copy) and Wikipedia ("St Katharine Cree": the body 28 by 16 m,
the tower of about 1504 kept when the church was rebuilt).

Built in the church's frame: u along its axis (3.8 degrees clockwise of the survey's x, +u east), v across (+v north), z metres OD,
then turned into the survey frame. Measured from OSM and the EA 1 m LiDAR (lm164_citychurches_survey.json and DSM probes on a 2 m
grid): the ground flat at 16.3-16.5 m OD; the body u -15..14.2 by v -8.6..6.1 (the south wall on Leadenhall Street at v -8.86); the
nave's roof at 30-31 m OD between v -4 and 4, the aisles' at about 26; a low north range at 20-24 (u -7.6..9.9, v 6..8.8); the
tower's parapet at about 34 and the cupola's top 38 over the outline's south-west corner. The tower's plan (4.3 m square, held
inside the outline), the stage heights, the window counts and the cupola's proportions are guessed. No lettering.

Lane rule: every wall stands inside the outline, so the windows, parapets and the cornice (at most 0.3 m proud) stay in; Leadenhall
Street's centreline is 15 m south.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citychurches_kit import door, feat, guard, rect, run, turn, window   # noqa: E402
from city_landmarks import box, lathe, slab_x   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "st-katharine-cree"
INSCRIPTIONS = {}
FINISH = {"kc-rag": "978d78", "kc-dress": "e2d7c1", "kc-lead": "8a8790", "kc-white": "e8e4da", "kc-louvre": "4f4840"}
RAG, DRESS, LEAD, WHITE, LOUVRE = FINISH
E, W, N, S = 0.0, math.pi, math.pi / 2, -math.pi / 2
TH = math.radians(-3.83)
STREET = 16.27                                # the lowest ground
Z0 = STREET - .3                              # every wall's foot
U0, U1 = -15.0, 14.2                          # the body
VS, VN = -8.6, 6.1                            # the aisles' outer walls
NS, NN = -4.0, 4.0                            # the nave (clerestory) walls
AISLE, CLERE, RIDGE = 25.9, 29.6, 30.9
TU0, TU1, TV0, TV1 = -16.3, -12.0, -8.62, -4.3   # the tower
TPAR = 33.2


def aisle_windows(m):
    """Three-light windows under flat heads: the south aisle on Leadenhall Street, the north aisle, the clerestory over both."""
    for u in (-8.4, -3.0, 2.4, 7.8, 12.0):
        window(m, (u, VS), S, 2.4, 19.4, 23.8, "square", DRESS, fw=.18, proud=.12, depth=.15, lights=3)
    for u in (-12.6, -9.6):
        window(m, (u, VN), N, 2.0, 19.8, 23.6, "square", DRESS, fw=.18, proud=.12, depth=.15, lights=3)
    for u in (11.8,):
        window(m, (u, VN), N, 2.0, 19.8, 23.6, "square", DRESS, fw=.18, proud=.12, depth=.15, lights=3)
    for u in (-10.6, -5.6, -0.6, 4.4, 9.4):
        for v, ang in ((NS, S), (NN, N)):
            window(m, (u, v), ang, 2.2, 26.5, 28.9, "square", DRESS, fw=.19, proud=.1, depth=.12, lights=3, sill=False)


def east_end(m):
    """The east window: square-headed, five lights below, and the wheel over them (spokes round a hub, in the nave's gable)."""
    window(m, (U1, 0), E, 5.6, 18.6, 28.0, "square", DRESS, fw=.24, proud=.14, depth=.2, lights=5, sill=True)
    cu, cv, cz, r = U1 + .1, 0.0, 25.4, 2.3
    lathe_x(m, cu, cv, cz, r)
    for k in range(10):
        a = k * math.tau / 10
        c, s = math.cos(a + .05), math.sin(a + .05)   # off the axes: a spoke along v would have no cross-section
        m.beam((cu + .02, cv + .22 * c, cz + .22 * s), (cu + .02, cv + r * c, cz + r * s), .06, DRESS, 4)
    for v in (-6.3, 5.1):                         # the aisles' east windows
        window(m, (U1, v), E, 1.6, 19.4, 23.6, "square", DRESS, fw=.19, proud=.12, depth=.15, lights=2)


def lathe_x(m, u, v, z, r):
    """The wheel's rim and hub: a ring of short beams on the east face, and a knob."""
    n = 16
    pts = [(u, v + r * math.cos(k * math.tau / n), z + r * math.sin(k * math.tau / n)) for k in range(n)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        m.beam(a, b, .08, DRESS, 4)
    m.beam((u - .02, v, z), (u + .1, v, z), .32, DRESS, 8)


def tower(m):
    """The Tudor tower: rubble with stone quoins, a doorway to Leadenhall Street, a Gothic west window, round-arched belfry openings,
    a string course, the plain parapet and the cupola: eight Doric columns round a core, a cornice and a lead dome with a vane."""
    box(m, TU0, TU1, TV0, TV1, Z0 - .02, TPAR, RAG)
    for u in (TU0, TU1):                                                 # quoins: stone strips at the corners, 6 cm proud
        for v in (TV0, TV1):
            du = (-.06, .45) if u == TU0 else (-.45, .06)
            dv = (-.06, .45) if v == TV0 else (-.45, .06)
            box(m, u + du[0], u + du[1], v + dv[0], v + dv[1], STREET + .4, TPAR - .5, DRESS)
    cu, cv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    door(m, (cu, TV0), S, 1.5, STREET + .1, 19.2, "round", DRESS)
    window(m, (TU0, cv), W, 1.3, 21.0, 24.4, "pointed", DRESS, fw=.19, proud=.1, depth=.15, lights=2)
    box(m, TU0 - .12, TU1 + .12, TV0 - .12, TV1 + .12, 26.3, 26.6, DRESS)                   # the string course under the belfry
    for o, ang in (((cu, TV0), S), ((TU0, cv), W), ((cu, TV1), N), ((TU1, cv), E)):
        window(m, o, ang, 1.3, 28.0, 31.4, "round", DRESS, fw=.18, proud=.1, depth=.2, pane=LOUVRE, sill=True)
    box(m, TU0 - .15, TU1 + .15, TV0 - .15, TV1 + .15, TPAR - .55, TPAR - .3, DRESS)        # the parapet's string and coping
    box(m, TU0 - .08, TU1 + .08, TV0 - .08, TV1 + .08, TPAR - .02, TPAR + .2, DRESS)
    # the cupola
    z = TPAR + .15
    box(m, cu - 1.25, cu + 1.25, cv - 1.25, cv + 1.25, z, z + .4, WHITE)
    lathe(m, cu, cv, [(z + .38, .8), (z + 2.5, .8)], LOUVRE, sides=8)
    for k in range(8):
        a = k * math.tau / 8 + math.pi / 8
        x, y = cu + 1.0 * math.cos(a), cv + 1.0 * math.sin(a)
        m.beam((x, y, z + .39), (x, y, z + 2.45), .1, WHITE, 6)
    lathe(m, cu, cv, [(z + 2.42, 1.22), (z + 2.8, 1.22)], WHITE, sides=8)
    lathe(m, cu, cv, [(z + 2.75, 1.05), (z + 3.3, .95), (z + 3.9, .7), (z + 4.35, .35), (z + 4.55, .1)], LEAD, sides=8)
    m.beam((cu, cv, z + 4.5), (cu, cv, z + 5.3), .03, DRESS, 4)
    m.beam((cu - .1, cv, z + 5.0), (cu + .5, cv, z + 5.0), .025, DRESS, 4)


def build(p):
    m = KitMesh()
    # ---- the aisles' walls with plain parapets, their flat lead roofs ----
    box(m, U0, U1, VS, VN, Z0, AISLE, RAG)
    box(m, U0 - .08, U1 + .08, VS - .08, VN + .08, AISLE - .45, AISLE - .25, DRESS)      # the string course under the parapet
    for v0, v1 in ((VS, VS + .35), (VN - .35, VN)):                                       # the parapets
        box(m, U0 + .01, U1 - .01, v0 + .01, v1 - .01, AISLE - .1, AISLE + .9, RAG)
        box(m, U0 - .04, U1 + .04, v0 - .04, v1 + .04, AISLE + .88, AISLE + 1.05, DRESS)
    # ---- the low north range ----
    box(m, -7.6, 9.9, VN - .3, 8.7, Z0 - .01, 21.0, RAG)
    box(m, -7.66, 9.96, VN - .25, 8.76, 20.9, 21.25, DRESS)
    for u in (-4.0, 0.5, 5.0):
        window(m, (u, 8.7), N, 1.8, 17.6, 20.0, "square", DRESS, fw=.19, proud=.1, depth=.12, lights=3)
    # ---- the clerestory, its cornice and the nave's low-pitched lead roof ----
    box(m, U0 + .02, U1 - .02, NS, NN, AISLE - 1.0, CLERE, RAG)
    box(m, U0 - .12, U1 + .12, NS - .25, NN + .25, CLERE - .05, CLERE + .35, DRESS)      # the cornice
    slab_x(m, [(NS - .05, CLERE + .3), (NN + .05, CLERE + .3), (0, RIDGE)], U0 + .15, U1 - .15, LEAD)
    for u, ang in ((U0, W), (U1, E)):                                                     # stone gables over the ends
        u0, u1 = (u - .1, u + .3) if ang == W else (u - .3, u + .1)
        slab_x(m, [(NS - .3, CLERE + .2), (NN + .3, CLERE + .2), (0, RIDGE + .3)], u0, u1, DRESS)
    aisle_windows(m)
    east_end(m)
    window(m, (U0, 0), W, 4.2, 20.0, 27.6, "pointed", DRESS, fw=.22, proud=.12, depth=.15, pane=RAG, lights=4)   # the blocked west
    door(m, (U0, 2.8), W, 1.4, STREET + .1, 18.8, "square", DRESS)
    tower(m)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
