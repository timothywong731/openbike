"""The London Palladium, Argyll Street (Frank Matcham, 1910; Grade II*, Historic England list entry 1210130), from OSM way 65489484 in
lm162_westend_survey.json and look-only photographs (Wikimedia Commons). Original geometry; sources in content/landmarks/SOURCES.md.

The list entry: stucco and slate, two storeys and an attic; an octastyle pedimented temple front of giant fluted Corinthian columns on
tall pedestals with a full entablature, the two centre columns left out for the entrance (steps, glazed doors under a cantilevered
glazed canopy); round-arched doorways and arched windows in the outer bays, an open arcaded loggia over the three centre bays; an
overall pediment with three oculi, sculptured figure groups on it.

The front is the outline's edge on Argyll Street (bearing 242). The DSM over the front is 14-15.6 m over the survey ground (the
pediment's apex 39.6 m OD, the street 25.4 m OD); its last 3.5 m to the south is Palladium House's parapet over the party wall,
so the temple front stands on the 23.5 m north of it. The auditorium behind is 15 m (DSM 14-19 m), the stage house 22.3 m (the DSM
over it, 46.3 m OD: TOPS) and the dressing-room tail to the south 9 m. The DSM top, 51.7 m OD, is the neighbour, not the theatre.
The columns stand inside the outline, the wall 1.2 m behind them; the cornice and the canopy are 0.25 and 0.35 m proud, over 3.4 m.
No lettering or signs. The figure groups are stylised blocks; column pitch, storey heights and the canopy are drawn from photographs.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westend import KitMesh, edges, gable, lathe, obox, offset, offset_edges, prism, run, sheen, solid  # noqa: E402

FINISH = {"pl-stucco": "e6dcc6", "pl-shade": "cfc4ad", "pl-brick": "a8806a", "pl-slate": "8a8e95", "pl-glass": "33414e",
          "pl-canopy": "9a9ea4"}
GLASS = {"pl-glass"}
INSCRIPTIONS = {}   # no lettering or signs
TOPS = {"london-palladium": (46.26, "the DSM over the stage house, 22.3 m over the survey ground; the DSM top (51.69 m OD) is "
                                    "Palladium House's parapet over the party wall")}
MAIN = [(-6.48, -4.31), (1.03, -19.0), (22.87, -19.0), (31.95, -14.72), (13.63, 25.67), (4.27, 21.38), (-2.32, 35.1), (-22.1, 24.89),
        (-19.31, 19.5), (-38.61, 9.34), (-25.81, -14.41)]
TAIL = [(19.43, -20.62), (22.87, -19.0), (1.03, -19.0), (13.11, -42.65), (26.88, -35.9)]
FRONT = 9                              # MAIN's edge on Argyll Street
A, B = MAIN[FRONT], MAIN[FRONT + 1]
LEN = math.dist(A, B)
D = ((B[0] - A[0]) / LEN, (B[1] - A[1]) / LEN)
N = (D[1], -D[0])                      # outward, bearing 242
ANG = math.atan2(D[1], D[0])
S = 25.4                               # the street at the front, m OD
WALL = 1.2                             # the front wall, in from the outline
SPAN = 23.5                            # the temple front, from the north end of the edge
MID = SPAN / 2
PITCH = 3.2
COLS = [MID + k * PITCH for k in (-3.5, -2.5, -1.5, 1.5, 2.5, 3.5)]   # octastyle, the centre two left out
PED, CAP, ENT, COR = 3.6, 10.0, 10.6, 12.2   # pedestals' top, capitals, entablature, cornice (over the street)
RISE = 2.1                             # the pediment's


def P(u, w):
    """A point u along the front from its north end, w in from the outline."""
    return A[0] + D[0] * u - N[0] * w, A[1] + D[1] * u - N[1] * w


def box(m, u, w, hu, hw, z0, z1, color):
    x, y = P(u, w)
    obox(m, x, y, hu, hw, z0, z1, ANG, color)
    if color in GLASS:
        sheen(m, len(m.finishes) - 6, GLASS)


def group(m, u, z):
    """A sculptured figure group: a plinth and three stylised figures, the middle one standing."""
    box(m, u, .7, .9, .45, z - .05, z + .35, "pl-stucco")
    for k, h in ((-.55, 1.5), (0, 2.1), (.55, 1.5)):
        x, y = P(u + k, .7)
        lathe(m, x, y, [(z + .3, .26, "pl-stucco"), (z + h - .45, .2, "pl-stucco"), (z + h - .4, .13, "pl-stucco"),
                        (z + h - .35, .15, "pl-stucco"), (z + h, .1, "pl-stucco")], 6)


def front(m, foot):
    for u in COLS:   # pedestals, columns and capitals
        box(m, u, .6, .55, .58, foot, S + PED - .2, "pl-shade")
        box(m, u, .6, .62, .62, S + PED - .22, S + PED, "pl-stucco")
        x, y = P(u, .6)
        lathe(m, x, y, [(S + PED - .02, .46, "pl-stucco"), (S + PED + .3, .42, "pl-stucco"), (S + CAP, .36, "pl-stucco"),
                        (S + CAP + .02, .36, "pl-stucco")], 10)
        box(m, u, .6, .5, .5, S + CAP, S + ENT - .05, "pl-stucco")   # the capital, a block
        box(m, u, .6, .58, .55, S + ENT - .1, S + ENT, "pl-stucco")   # its abacus, behind the entablature's face
    box(m, MID, .7, MID - .2, .68, S + ENT - .02, S + COR - .4, "pl-stucco")   # the entablature
    box(m, MID, .58, MID, .83, S + COR - .45, S + COR, "pl-stucco")            # its cornice, 0.25 m proud
    gable(m, A, D, N, .3, SPAN - .3, S + COR - .02, RISE, -.1, 1.25, "pl-stucco", "pl-slate")   # the pediment
    for k in (-1, 0, 1):   # its three oculi
        box(m, MID + k * 5.0, .07, .32, .03, S + COR + .25, S + COR + .85 - abs(k) * .2, "pl-glass")
    group(m, MID, S + COR + RISE - .3)
    for u in (1.0, SPAN - 1.0):
        group(m, u, S + COR)
    # the wall behind: the outer bays' arched doorways and windows, the loggia over the three centre bays, the entrance
    for u in (MID - 3 * PITCH, MID - 2 * PITCH, MID + 2 * PITCH, MID + 3 * PITCH):
        box(m, u, WALL - .01, .75, .03, S + .2, S + 3.0, "pl-glass")
        box(m, u, WALL - .01, .65, .03, S + 5.2, S + 8.6, "pl-glass")
        box(m, u, WALL - .03, .85, .03, S + 4.7, S + 5.0, "pl-stucco")   # the sill on its brackets
    box(m, MID, WALL - .01, 1.5 * PITCH - .3, .03, S + PED + .6, S + ENT - .6, "pl-glass")   # the loggia, open and dark
    for k in (-.5, .5):
        box(m, MID + k * PITCH, WALL - .25, .3, .22, S + PED + .55, S + ENT - .55, "pl-stucco")   # its piers
    box(m, MID, WALL - .01, PITCH / 2 + .4, .03, S + .45, S + 3.1, "pl-glass")    # the doors
    for k, (w0, z) in enumerate(((.0, .15), (.35, .3), (.7, .45))):   # the steps, inside the outline
        back = WALL + .1 + .05 * k   # into the wall, each step's ends and back on their own planes
        box(m, MID, (w0 + back) / 2, PITCH / 2 + 1.2 - .1 * k, (back - w0) / 2, foot + .02 + .01 * k, S + z, "pl-shade")
    box(m, MID, (WALL - .35) / 2, PITCH + .4, (WALL + .35) / 2, S + 3.45, S + 3.7, "pl-canopy")   # the canopy, 0.35 m proud


def london_palladium(p):
    m = KitMesh()
    G, foot = p["ground"], p["ground_min"] - .3
    ds = [0.0] * len(MAIN)
    ds[FRONT] = -WALL
    body = offset_edges(MAIN, ds)
    tone = ["pl-stucco" if i == FRONT else "pl-brick" for i in range(len(MAIN))]
    solid(m, [[(x, y, foot) for x, y in body], [(x, y, G + 15.0) for x, y in body]], ["pl-brick"] + tone + ["pl-slate"])
    prism(m, offset(body, .08), G + 14.6, G + 15.4, "pl-shade")   # the parapet's coping band
    prism(m, TAIL, foot - .01, G + 9.0, "pl-brick")
    prism(m, offset([tuple(v) for v in p["outline"]], .04), foot - .02, G + .6, "pl-shade")   # footings, under the street at the front
    prism(m, offset(TAIL, .06), G + 8.7, G + 9.3, "pl-shade")
    x, y = 12.0, -11.0   # the stage house, over the DSM's block of 18-22 m
    obox(m, x, y, 4.5, 6.0, G + 14.9, TOPS["london-palladium"][0], ANG, "pl-brick")
    obox(m, x, y, 4.6, 6.1, TOPS["london-palladium"][0] - .5, TOPS["london-palladium"][0] - .3, ANG, "pl-shade")
    for a, b, L, d, n in edges(TAIL):   # a few rows of windows on the dressing rooms and the auditorium's sides
        if L > 8 and not (a[1] == b[1] == -19.0):   # not on the cut to MAIN
            for u in range(2, int(L) - 1, 3):
                for z in (G + 2.5, G + 5.6):
                    obox(m, a[0] + d[0] * u + n[0] * .01, a[1] + d[1] * u + n[1] * .01, .5, .03, z, z + 1.6, math.atan2(d[1], d[0]),
                         "pl-glass")
                    sheen(m, len(m.finishes) - 6, GLASS)
    front(m, foot)
    return m


MODELS = {"london-palladium": london_palladium}

if __name__ == "__main__":
    run(MODELS, FINISH)
