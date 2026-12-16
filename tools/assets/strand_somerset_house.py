"""Somerset House, Strand and Victoria Embankment (Historic England 1237041, grade I, "Somerset House and King's College Old
Building"; Sir William Chambers, 1776-1801, the West Wing by Pennethorne, 1852-56). OSM ways 372841786 (the river range, the West Wing
and the courtyard's ranges), 60368357 (the river terrace) and 372841787 (the Strand block).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/strand_somerset_house.py

The list entry: the Strand block's 9-window entrance front, a rusticated arcaded ground floor with its central 3 bays open as carriage
arches, the main storeys articulated by a giant order of Corinthian columns, a full entablature with balustraded parapets flanking a
3-bay central attic, statues on the vertical accents and a crowning sculptural group; the river front a monumental palace elevation
raised on a mighty arcaded basement/terrace with a central semicircular water arch and water gates, a central 5-bay giant-order pavilion
with its pediment, attic and dome, and giant-ordered pedimented colonnade screens set on giant semicircular archways; 3 main storeys;
slate and lead roofs.

Heights from the EA LiDAR 1 m DSM and DTM (lm162_strand_survey.json and probes along the fronts): the Embankment 4.5 m OD, the terrace
13.3, the courtyard 13.8-15.3, the river range's parapet 30.3 and its roofs 31.5, the river dome's top 39.2 (centred on the central
pavilion, 10 m across); the Strand 15.2, the Strand block's parapet 38.6-40 and its attic and group to 42.1. The pavilions are the river
front's OSM jogs (1.3 m proud): the centre (5 bays), two outer pavilions, and the colonnade screen's 15 m gap at the West Wing's end.
Storey heights, bay pitch, the column count and the terrace's arch rhythm are read from look-only CC photographs, not measured. The
statues and the crowning group are plain masses (no modelling of the figures). No lettering.

Frame: the survey's (x across, y along bearing 153.2 deg: +y toward the river, -y toward the Strand; +x is west-south-west). Every wall
stands on the OSM outlines; the Strand front is set back 0.6 m so its columns and entablature stay within the footprint; the river front's
columns stand over the terrace's footprint; nothing else stands more than 0.3 m proud, and nothing proud below 2.3 m over the ground but the arches' fills (7 cm).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _strand_kit import Edge, KitMesh, bays, build, edges, offset, prism, rect, simplify  # noqa: F401

NAME = "somerset-house"
FINISH = {"arch": "8a8174", "arch-deep": "6f685e", "sh-sculpt": "c9bea9"}
T = 13.3                                   # the river terrace's top (DSM)
S0 = 15.2                                  # the Strand (DTM in front of the Strand block)
COURT = (-61.0, 5.0, -52.5, 29.0)          # the courtyard and the light well's mouth: no windows on walls facing them
WELL = (25.0, 38.5, -53.0, -24.0)
CHIMNEYS = (-64, -46, -16, -10, -4, 14, 40, 46, 50, 54)


def facing(E, box, d=2.0):
    x, y = E.at(E.L / 2, d)
    return box[0] < x < box[1] and box[2] < y < box[3]


def rows_for(site, E, rows, width):
    """Windows on an edge, in the given rows, wherever the row clears the ground in front by 2.3 m."""
    g = E.ground(site)
    return [(u, z0, z1, width) for z0, z1 in rows if z0 - .16 >= g + 2.3 for u in bays(E.L, 3.3)]


def river_range(site, m):
    ring = simplify(site.footprint(372841786), .35)
    base = site.lowest(ring) - .3
    # the colonnade screen's upper storeys stand 3 m back from the river face (DSM: the parapet line breaks there)
    ring = [(x, y - 3.0) if 22.0 < x < 38.6 and 43.5 < y < 44.5 else (x, y) for x, y in ring]
    prism(m, ring, base, 30.3, "st")
    prism(m, offset(ring, .08), T - .02, T + 5.9, "st-shade")            # the rusticated ground storey over the terrace
    for z in (T + 1.4, T + 2.9, T + 4.4):
        prism(m, offset(ring, .1), z, z + .1, "st-deep")                 # its channelled joints
    prism(m, offset(ring, .2), T + 5.85, T + 6.3, "st-light")            # the string course
    prism(m, offset(ring, .45), 28.3, 28.95, "st-light")                 # the cornice
    prism(m, offset(ring, .12), 28.9, 30.45, "st-light")                 # the balustraded parapet
    roof = simplify(ring, 1.5)
    prism(m, offset(roof, -.45), 30.2, 31.55, "slate")
    for x in CHIMNEYS:
        rect(m, x, 36.0, .7, 1.3, 31.4, 33.9, 0, "st-shade")
    rows = [(T + 1.1, T + 4.6), (T + 6.9, T + 10.4), (T + 11.8, T + 14.2)]
    for E in edges(ring):
        if E.L < 4 or facing(E, COURT) or facing(E, WELL):
            continue
        river = E.n[1] > .7 and E.mid[1] > 40
        screen = river and 22.5 < E.mid[0] < 38
        if screen:
            continue
        for u, z0, z1, w in rows_for(site, E, rows, 1.25):
            E.window(m, u, z0, z1, w, w=.08 if z0 < T + 5.9 and z0 > T else 0.0, head=z0 > T + 5)
    return ring


def pavilions(site, m, ring):
    """The river front's pavilions, its central dome and the colonnade screen at the West Wing's end."""
    front = [E for E in edges(ring) if E.n[1] > .7 and E.mid[1] > 40]
    centre = next(E for E in front if E.L > 15 and abs(E.mid[0] + 26.5) < 2)
    # the central pavilion: six giant columns through the main storeys, the entablature, the pediment, its attic and the dome
    us = [centre.L / 2 + k * 3.6 for k in (-2.5, -1.5, -.5, .5, 1.5, 2.5)]
    for u in us:
        centre.column(m, u, .15, T + 6.25, 28.3, .5)
    centre.box(m, us[0] - .9, us[-1] + .9, -.1, .82, 28.25, 29.1, "st-light")
    centre.pediment(m, us[0] - 1.0, us[-1] + 1.0, 29.05, 3.1, -.2, .7, "st")
    centre.box(m, us[0] - .95, us[-1] + .95, -.05, .6, 29.07, 29.4, "st-shade")
    x, y = centre.at(centre.L / 2, -9.5)
    rect(m, x, y, 5.6, 5.0, 30.0, 34.0, 0, "st")                          # the attic under the dome
    rect(m, x, y, 5.9, 5.3, 33.95, 34.5, 0, "st-light")
    m.lathe(x, y, [(34.4, 4.4), (35.8, 4.4), (35.8, 4.6), (36.1, 4.6)], "st", 16)   # the drum
    m.lathe(x, y, [(36.05, 4.3), (36.9, 4.05), (37.6, 3.4), (38.2, 2.35), (38.5, 1.2), (38.55, .7)], "lead", 16)
    m.lathe(x, y, [(38.5, .75), (39.15, .75), (39.15, .9), (39.3, .9)], "st-light", 8)   # the lantern
    # the outer pavilions: pilasters and a raised attic
    for E in front:
        if 10 < E.L < 14:
            for u in (.6, E.L / 2 - 1.65, E.L / 2 + 1.65, E.L - .6):
                E.box(m, u - .45, u + .45, -.05, .22, T + 6.25, 28.3, "st-light")
            E.box(m, .3, E.L - .3, -1.5, .2, 29.0, 31.9, "st")
            E.box(m, .1, E.L - .1, -1.6, .3, 31.85, 32.3, "st-light")
    # the colonnade screen on its giant archway (the 15 m gap at x 22.8-37.8)
    gap = next(E for E in front if E.L > 10 and 22.5 < E.mid[0] < 38)     # the recessed wall, 3 m behind the face
    gap.box(m, .02, gap.L - .02, -.1, 3.0, site.lowest([gap.a, gap.b]) - .3, T + 6.3, "st-shade")   # the archway storey
    gap.arched(m, gap.L / 2, T, T + 2.2, 7.6, 2.6, 3.02, "arch-deep", 8)
    gap.ring_arch(m, gap.L / 2, T + 2.2, 3.8, 4.6, 2.9, 3.16, "st", 8)
    for k in range(4):
        u = gap.L / 2 + (k - 1.5) * 3.5
        gap.column(m, u, 2.4, T + 6.28, 28.3, .5)
    gap.box(m, .03, gap.L - .03, -.1, 3.1, 28.25, 29.1, "st-light")
    gap.pediment(m, .1, gap.L - .1, 29.05, 2.6, 2.2, 3.1, "st")


def terrace(site, m):
    ring = site.footprint(60368357)
    base = site.lowest(ring) - .37   # not the river range's base: the two share their boundary's vertices
    prism(m, ring, base, T - .05, "st-shade")
    prism(m, offset(ring, .12), T - .65, T + .05, "st-light")              # the coping
    for z in (7.6, 9.3, 11.0):
        prism(m, offset(ring, .05), z, z + .12, "st-deep")
    for E in edges(ring):
        if not (E.n[1] > .7 and E.mid[1] > 55) or E.L < 6:
            continue
        E.box(m, .4, E.L - .4, -1.3, -.4, T - .1, T + 1.05, "st-light")    # the balustrade along the river edge
        g = E.ground(site)
        gates = []
        for x0, width, spring in ((-26.5, 9.0, 8.4), (17.2, 6.0, 7.8), (-70.7, 6.0, 7.8)):
            u = (x0 - E.a[0]) / E.d[0] if abs(E.d[0]) > .5 else -1
            if 2 < u < E.L - 2:
                gates.append(u)
                E.arched(m, u, g, spring, width, -.3, .07, "arch-deep", 8)
                E.ring_arch(m, u, spring, width / 2, width / 2 + .8, -.1, .16, "st", 8)
        k = 3.2
        while k < E.L - 3.2:                                               # the arcade's blind arches between the gates
            if all(abs(k - u) > 6.0 for u in gates):
                E.arched(m, k, g + .6, g + 3.6, 2.6, -.3, .07, "arch", 6)
                E.ring_arch(m, k, g + 3.6, 1.3, 1.85, -.1, .12, "st", 6)
            k += 6.4


def strand_block(site, m):
    ring = simplify(site.footprint(372841787), .35)
    # set the 9-bay front back 0.6 m: its columns and entablature then stand inside the footprint
    ring = [(x, y + .6) if y < -93 and -50 < x < -8 else (x, y) for x, y in ring]
    base = site.lowest(ring) - .3
    centre = [(x, y) for x, y in ring]
    prism(m, ring, base, 31.0, "st")
    roof = simplify(ring, 1.5)
    prism(m, offset(roof, -.5), 30.9, 32.2, "slate")
    E = next(E for E in edges(centre) if E.n[1] < -.7 and E.mid[1] < -90 and E.L > 30)
    for i, F in enumerate(edges(ring)):                                    # the wings' cornice (the centre front has its order)
        if F.L > 1.5 and (abs(F.mid[0] - E.mid[0]) > .01 or abs(F.mid[1] - E.mid[1]) > .01):
            z = 30.4 + .011 * (i % 5)
            F.box(m, -.33, F.L + .33, -.2, .4, z, z + .55, "st-light")
    # the centre block rises over the wings: body, rusticated arcade, giant order, entablature, balustrade, attic and group
    E.box(m, .02, E.L - .02, -15.5, .03, 30.5, 36.3, "st")
    E.box(m, -.02, E.L + .02, -15.7, -.4, 36.2, 39.8, "slate")
    E.box(m, .01, E.L - .01, -.02, .1, S0 - .5, S0 + 6.4, "st-shade")
    for z in (S0 + 1.6, S0 + 3.2, S0 + 4.8):
        E.box(m, -.05, E.L + .05, .05, .12, z, z + .1, "st-deep")
    pitch = E.L / 9
    for k in range(9):
        u = pitch * (k + .5)
        if 3 <= k <= 5:                                                     # the carriage arches
            E.arched(m, u, S0, S0 + 3.6, 3.2, -.3, .13, "arch-deep", 8)
        else:
            E.arched(m, u, S0 + 1.2, S0 + 3.7, 2.2, -.3, .13, "glass", 6, True)
        E.ring_arch(m, u, S0 + 3.7 if not 3 <= k <= 5 else S0 + 3.6, 1.1 if not 3 <= k <= 5 else 1.6, 1.85, .06, .25, "st", 6)
        E.window(m, u, S0 + 7.4, S0 + 11.0, 1.4, w=0.0)
        E.pediment(m, u - 1.0, u + 1.0, S0 + 11.2, .55, -.05, .2, "st-light")
        E.window(m, u, S0 + 13.0, S0 + 15.6, 1.3, head=False)
    E.box(m, -.05, E.L + .05, -.05, .3, S0 + 6.35, S0 + 6.8, "st-light")       # the string course
    for k in range(10):                                                     # the giant order between the bays
        E.column(m, pitch * k if 0 < k < 9 else (.62 if k == 0 else E.L - .62), .1, S0 + 6.75, S0 + 17.6, .48)
    E.box(m, -.1, E.L + .1, -.1, .62, S0 + 17.55, S0 + 19.1, "st-light")      # the entablature
    E.box(m, -.15, E.L + .15, -.1, .7, S0 + 19.05, S0 + 19.45, "st-shade")
    for a, b in ((.2, 3 * pitch), (6 * pitch, E.L - .2)):
        E.box(m, a, b, -.6, .25, S0 + 19.4, S0 + 20.7, "st-light")              # the balustrades
        E.box(m, a - .05, b + .05, -.65, .3, S0 + 20.65, S0 + 20.9, "st-shade")
    E.box(m, 3 * pitch, 6 * pitch, -4.0, .3, S0 + 19.4, S0 + 24.3, "st")            # the central attic
    E.box(m, 3 * pitch - .1, 6 * pitch + .1, -4.1, .4, S0 + 24.25, S0 + 24.7, "st-light")
    for u in (3.5 * pitch, 5.5 * pitch):                                     # its wreathed oculi
        x, y = E.at(u, .32)
        m.beam((x, y, S0 + 22.0), (*E.at(u, .2), S0 + 22.0), 1.0, "st-shade", 8)
    for k in (0, 3, 6, 9):                                                   # statues on the accents
        x, y = E.at(pitch * k if 0 < k < 9 else (.62 if k == 0 else E.L - .62), 0)
        m.lathe(x, y, [(S0 + 20.85, .45), (S0 + 21.3, .45), (S0 + 21.3, .32), (S0 + 23.0, .3), (S0 + 23.4, .2), (S0 + 23.6, .05)], "sh-sculpt", 6)
    x, y = E.at(4.5 * pitch, -1.2)                                           # the crowning group: a mass
    rect(m, x, y, 2.4, 1.0, S0 + 24.65, S0 + 25.4, math.atan2(E.d[1], E.d[0]), "st-light")
    m.lathe(x, y, [(S0 + 25.35, 1.6), (S0 + 26.0, 1.4), (S0 + 26.7, .8), (S0 + 26.95, .2)], "sh-sculpt", 8)
    rows = [(S0 + 1.4, S0 + 4.6), (S0 + 7.4, S0 + 10.8), (S0 + 12.6, S0 + 15.0)]
    for F in edges(ring):
        if F is E or F.L < 5 or F.n[1] > .3 or (F.n[1] < -.7 and F.mid[1] < -90):
            continue
        for u, z0, z1, w in rows_for(site, F, rows, 1.25):
            F.window(m, u, z0, z1, w, head=z0 > S0 + 5)


def make(site):
    m = KitMesh()
    ring = river_range(site, m)
    pavilions(site, m, ring)
    terrace(site, m)
    strand_block(site, m)
    return m


if __name__ == "__main__":
    build(NAME, make, 22000, FINISH)
