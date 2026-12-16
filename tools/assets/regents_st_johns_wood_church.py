"""St John's Wood Church (the Church of St John the Baptist, St John's Wood Chapel), Park Road (Thomas Hardwick, 1813-14; OSM way
24168098). Historic England list entry 1264852, grade II*.

python tools/assets/build_assets.py regents_st_johns_wood_church

Survey (lm163_regents_survey.json "st-johns-wood-church", no --route: no ride passes within 200 m, so the survey frame is x east, y north).
The model is built in the axis frame of the entrance front (u along it, v back, the front facing -v: south-east), from the outline's
edge 3 -> 4, and turned back. In that frame the OSM outline is the body's rectangle (u -10.1 to 10.2, v -17.1 to 16.8), the portico
in front of its middle (u -5 to 5.4, out to v -20.2) and the chancel behind (u -3.8 to 3.6, back to v 21.9). EA LiDAR DSM and DTM on
a 1.5 m grid in that frame (m OD):
- the ground: 39.6-39.8 in front, 40.0 round the sides and back (ground_min 39.13);
- the body's parapets at 49.5-50 under a low leaded roof rising to 53.0 on the axis; the portico's pediment at 50.6;
- the cupola over the front, centred near u 0.4, v -14.5: its case to about 55.5 and its bellcote's top at 59.5, the DSM top;
- the chancel at 45.5-50 (the DSM behind it is trees).
The composition follows the list entry (read through the British Listed Buildings mirror): a chaste neo-classical chapel, a simple
rectangle with a narrower, lower chancel; a Portland stone front of five bays, its centre screened by a giant tetrastyle Ionic portico
whose pediment holds a clock face; a corniced central doorway between niches, plain square-headed doorways in the outer bays under
recessed semicircular arches; stone-dressed stock brick sides of two storeys, the upper lighting the galleries; plinth, sill band,
crowning cornice and parapet; a leaded roof; a small stone domed cupola on an octagonal case with detached pairs of Doric columns on
the diagonals, topped by a columned bellcote. Bay counts, window sizes and the cupola's proportions are stylised. No lettering; the
clock dial has no numerals.

Lane rule: the church stands in its own grounds, well clear of Park Road; every part stays inside the outline.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _regents163 import (GLASS, S, box, column, disc, door, feat, front_angle, lathe, loft, normal, plinth, rect, run, spots,   # noqa: E402,F401
                         to_uv, turn, window)
from urban import KitMesh   # noqa: E402

NAME = "st-johns-wood-church"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"sj-stone": "e2d6bf", "sj-shade": "c9bca2", "sj-brick": "d6b06c", "sj-lead": "a8a6ae", "sj-dial": "ece6d6",
          "sj-hand": "3d3537"}
STONE, SHADE, BRICK, LEAD, DIAL, HAND = FINISH
F0 = 39.7                                  # the forecourt
U0, U1, V0, V1 = -10.08, 10.13, -17.09, 16.75   # the body
TOP = 49.8                                 # the parapet
CU, CV = .3, -14.5                         # the cupola's axis


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    th = front_angle(p["outline"], 3)
    # the body: stock brick walls, the Portland stone front, plinth, sill band, cornice and parapet, a low hipped leaded roof
    box(m, U0, U1, V0, V1, G - .3, TOP, BRICK)
    box(m, U0 - .08, U1 + .08, V0 - .08, V0 + .05, G - .31, TOP + .05, STONE)
    box(m, U0 - .1, U1 + .1, V0 - .14, V1 + .1, G - .32, F0 + .7, SHADE)
    box(m, U0 - .12, U1 + .12, V0 - .16, V1 + .12, 44.45, 44.7, STONE)
    box(m, U0 - .3, U1 + .3, V0 - .34, V1 + .3, 48.7, 49.2, STONE)
    loft(m, [[(U0 + .4, V0 + .4, 49.4), (U1 - .4, V0 + .4, 49.4), (U1 - .4, V1 - .4, 49.4), (U0 + .4, V1 - .4, 49.4)],
             [(-.3, -11.0, 53.0), (.5, -11.0, 53.0), (.5, 12.0, 53.0), (-.3, 12.0, 53.0)]], LEAD)
    # the chancel: narrower and lower, its east window
    ch = [(-3.82, V1 - .3), (3.6, V1 - .3), (3.59, 21.85), (-3.82, 21.85)]
    plinth(m, ch, G - .33, 47.2, BRICK)
    box(m, -4.0, 3.78, V1, 22.03, 46.3, 46.7, STONE)
    loft(m, [[(-3.5, V1, 47.0), (3.3, V1, 47.0), (3.3, 21.5, 47.0), (-3.5, 21.5, 47.0)],
             [(-.3, V1, 48.6), (.1, V1, 48.6), (.1, 19.6, 48.6), (-.3, 19.6, 48.6)]], LEAD)
    window(m, (-.1, 21.85), math.pi / 2, 2.2, 41.4, 45.6, "round", STONE, fw=.2, proud=.12, depth=.14, lights=3)
    # the sides: square-headed windows below, round-headed gallery windows above
    for a, b in (((U0, V1), (U0, V0)), ((U1, V0), (U1, V1))):
        ang = normal(a, b)
        for o in spots(a, b, 5.6, 3.0):
            window(m, o, ang, 1.4, 41.0, 43.6, "square", STONE, fw=.18, proud=.12, depth=.14)
            window(m, o, ang, 1.5, 45.2, 48.2, "round", STONE, fw=.18, proud=.12, depth=.14)
    # the front's outer bays: a plain doorway under a recessed arch with its window
    fv = V0 - .08
    for u in (-7.6, 7.8):
        door(m, (u, fv), S, 1.3, F0 + .05, 43.0, "square", SHADE)
        feat(m, (u, fv), S, rect(-1.25, 1.25, 43.9, 44.3), -.05, .1, SHADE)
        window(m, (u, fv), S, 1.6, 44.9, 48.1, "round", SHADE, fw=.3, proud=.1, depth=.2)
    # the centre bays behind the portico: the corniced doorway between niches, three gallery windows over them
    door(m, (.2, fv), S, 1.8, F0 + .75, 44.0, "square", SHADE)
    feat(m, (.2, fv), S, rect(-1.45, 1.45, 44.3, 44.75), -.05, .35, SHADE)
    for u in (-2.6, 3.0):
        window(m, (u, fv), S, .9, 41.2, 43.6, "round", SHADE, fw=.12, proud=.08, depth=.3, pane="sj-shade", sill=False)
    for u in (-2.6, .2, 3.0):
        window(m, (u, fv), S, 1.2, 45.4, 47.6, "round", SHADE, fw=.15, proud=.1, depth=.14)
    # the portico: steps, four giant Ionic columns, the entablature and the pediment with its clock
    box(m, -4.98, 5.39, -20.2, V0 + .2, G - .34, F0 + .25, STONE)
    box(m, -4.9, 5.31, -19.75, V0 + .21, F0 + .2, F0 + .75, STONE)
    for u in (-3.95, -1.0, 1.4, 4.35):
        column(m, u, -19.0, F0 + .72, 47.72, .42, STONE)
    box(m, -4.95, 5.36, -19.95, V0 + .02, 47.7, 48.9, STONE)
    box(m, -5.1, 5.51, -20.12, V0 + .03, 48.6, 48.95, SHADE)
    apex = 50.6
    ped = [(-5.0, 48.93), (5.4, 48.93), (.2, apex)]
    feat(m, (0, -20.0), S, ped, -2.9, .0, STONE)
    for sx in (-5.15, 5.55):
        m.beam((sx, -20.06, 48.95), (.2, -20.06, apex + .1), .17, SHADE, 4)
    disc(m, (.2, -20.0), S, 49.65, .52, -.05, .08, SHADE, sides=12)
    disc(m, (.2, -20.0), S, 49.65, .42, -.03, .11, DIAL, sides=12)
    feat(m, (.2, -20.0), S, rect(-.03, .03, 49.62, 49.98), .1, .14, HAND)
    feat(m, (.2, -20.0), S, rect(-.02, .26, 49.63, 49.68), .105, .13, HAND)
    # the cupola: a pedestal, the octagonal case with paired Doric columns on the diagonals, the stone dome and the columned bellcote
    lathe(m, CU, CV, [(49.0, 2.4), (52.6, 2.4)], STONE, sides=8)
    lathe(m, CU, CV, [(52.5, 2.6), (52.85, 2.6)], SHADE, sides=8)
    lathe(m, CU, CV, [(52.8, 1.75), (56.0, 1.75)], STONE, sides=8)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        for d in (-.28, .28):
            x = CU + 2.15 * math.cos(a) - d * math.sin(a)
            y = CV + 2.15 * math.sin(a) + d * math.cos(a)
            column(m, x, y, 52.83, 55.8, .14, STONE, ionic=False, sides=6)
    lathe(m, CU, CV, [(55.78, 2.55), (56.4, 2.55)], SHADE, sides=8)
    lathe(m, CU, CV, [(56.35, 1.95), (57.0, 1.8), (57.5, 1.45), (57.9, .9), (58.1, .3)], STONE, sides=12)
    lathe(m, CU, CV, [(58.0, .55), (58.2, .55)], SHADE, sides=8)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.beam((CU + .4 * math.cos(a), CV + .4 * math.sin(a), 58.15), (CU + .4 * math.cos(a), CV + .4 * math.sin(a), 58.95), .07,
               STONE, 4)
    lathe(m, CU, CV, [(58.9, .6), (59.1, .6), (59.2, .35), (59.5, .04)], STONE, sides=8)
    turn(m, th)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
