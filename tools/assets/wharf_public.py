"""Public spaces on the upper level of the Wharf. Blender 5.3, BNG and metres OD.
The dock water and lower streets continue below the elevated footways. See content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_landmarks import export, lathe, obox, prism, rod, solid
from urban import COLORS, MATERIALS, KitMesh, linear, make_material
from wharf import PAINT

SIGNS = (-1, 1)


def planter(m, x, y, h, far):
    m.box(x, y, h-.24, 2.7, 3.95, .88, "granite", .24)
    m.box(x, y, h+.56, 2.92, 4.15, .18, "pearl", .28)
    m.box(x, y, h+.71, 2.53, 3.8, .65, "hedge", .46)
    lathe(m, x, y, [(h+1.2, .2), (h+4.64, .12)], "bronze", 6)
    lathe(m, x, y, [(h+3.05, .94), (h+4.18, 2.12), (h+5.77, 1.77), (h+6.41, .76)], "leaves", 7)
    if far:
        return
    for sign in SIGNS:
        lathe(m, x+.44*sign, y+1.15*sign, [(h+3.29, .57), (h+4.36, 1.33), (h+5.52, .86)], "lime", 6)
        for i in range(3):
            m.box(x+sign*(1.41+.135*i), y, h+.45, .106, 3.1, .093, "wood")
        for d in SIGNS:
            m.box(x+sign*1.51, y+d*1.23, h+.29, .54, .13, .18, "graphite")


def plaza(far):
    """Twin reflecting channels each side of the passage to the Elizabeth line."""
    m = KitMesh()
    m.box(0, 0, 3.01, 54, 57.4, 6.53, "granite", 1.1)
    m.box(0, 0, 9.51, 54.15, 57.55, .14, "paving", 1.2)
    for side in SIGNS:
        x = side*15.9
        m.box(x, 0, 9.61, 5.4, 53.5, .43, "graphite", .37)
        m.box(x, 0, 10, 4.94, 53.1, .12, "lagoon", .3, True)
        for d in SIGNS:
            m.box(x+d*2.64, 0, 10.01, .28, 53.23, .21, "pearl")
        for y in (-21, -7, 7, 21):
            planter(m, side*21.9, y, 9.65, far)
            if not far:
                for i in range(-2, 3):
                    lathe(m, x, y+i*1.71, [(10.06, .22), (10.55, .15), (11.53-abs(i)*.28, .05)], "frit", 6)
        for y in (-24, -12, 0, 12, 24):
            m.box(side*7.25, y, 9.58, .65, .84, 4.54, "silver")
            rod(m, (side*7.25, y, 11.73), (side*4.5, y, 14.35), .25, "pearl")
    # A faceted footbridge with a repeating diagonal steel shell and coloured reveals.
    m.box(0, 9, 13.78, 14.9, 70.46, .77, "graphite", .45)
    profile = [(-5, 14.34), (-6.2, 15.65), (-5.8, 18.3), (-3.4, 20), (3.4, 20), (5.8, 18.3), (6.2, 15.65), (5, 14.34)]
    solid(m, [[(x, y, z) for x, z in profile] for y in (-25, 44)], "teal", True)
    bays = 8 if far else 23
    for i in range(bays+1):
        y = -25+69*i/bays
        for a, b in zip(profile, profile[1:]):
            rod(m, (a[0], y, a[1]), (b[0], y, b[1]), .16, "pearl", 5)
            if not far and i < bays:
                rod(m, (a[0], y, a[1]), (b[0], y+3, b[1]), .14, ("coral", "brass", "silver", "teal")[i%4], 5)
    return m


def clocks(far):
    """Station clock row on the plaza west of the station mouth. Twelve single-index dials."""
    m = KitMesh()
    m.box(0, 0, 5.14, 5.6, 31, 1.5, "granite", .65)
    for sign in SIGNS:
        for i in range(6):
            x, y = sign*2, i*5-12.5
            lathe(m, x, y, [(6.42, .31), (6.93, .29), (7.04, .12), (10.1, .12)], "graphite", 8)
            rod(m, (x-.2, y, 10.36), (x+.2, y, 10.36), .84, "graphite", 16)
            rod(m, (x-.23, y, 10.36), (x+.23, y, 10.36), .735, "pearl", 16)
            if not far:
                a = math.pi*(i+(.5+.5*sign)*6)/6
                rod(m, (x-.25, y+.56*math.sin(a), 10.36+.56*math.cos(a)),
                    (x+.25, y+.56*math.sin(a), 10.36+.56*math.cos(a)), .078, "graphite")
                for d in SIGNS:
                    for dy, dz in [(-.35, .21), (.35, .39)]:
                        rod(m, (x+d*.24, y, 10.36), (x+d*.24, y+dy, 10.36+dz), .047, "graphite", 5)
    return m


def quay(far, bank=True):
    """The flat Bank Street crossing and the rising eastern approach to South Colonnade.
    Section heights come from the final 2 m road samples. Keep a small reveal under the asphalt.
    """
    m = KitMesh()
    stations = ([(-64, 5.66), (-23, 5.66), (0, 5.51), (22, 5.52), (52, 5.83)] if bank else
                [(-32, 10.44), (-22, 10.24), (-14, 10.08), (-6, 9.42), (10, 7.5), (21, 6.36), (29, 6.19)])
    half = 12 if bank else 14
    solid(m, [[(x, -half, h-1.45), (x, half, h-1.45), (x, half, h), (x, -half, h)] for x, h in stations], "paving")
    for side in SIGNS:
        y = side*(9.83 if bank else half-.61)
        # The north side of Bank Street opens directly into the retail arcade.
        if bank and side == 1:
            continue
        rim = [(stations[0][0]-.12, stations[0][1]), *stations[1:-1], (stations[-1][0]+.12, stations[-1][1])]
        solid(m, [[(x, y-.52, h-1.56), (x, y+.52, h-1.56), (x, y+.52, h+.27),
                   (x, y-.52, h+.27)] for x, h in rim], "granite")
        for (x0, h0), (x1, h1) in zip(stations, stations[1:]):
            for dz in ([1.45] if far else [.47, .78, 1.1, 1.45]):
                rod(m, (x0-.035, y, h0+dz), (x1+.035, y, h1+dz), .082, "silver", 5)
            count = math.ceil((x1-x0)/(5 if far else 2.4))
            for i in range(count):
                x, h = x0+(x1-x0)*i/count, h0+(h1-h0)*i/count
                m.box(x, y, h+.11, .14, .17, 1.39, "graphite")
            x, h = (x0+x1)/2, (h0+h1)/2
            lathe(m, x, y, [(h-4, .84), (h-1.82, .84), (h-.76, 1.31)], "granite", 6 if far else 8)
    if bank:
        for x in (-58, -39, -20):
            planter(m, x, -7.2, 5.69, far)
    return m


def fountain(far):
    m = KitMesh()
    lathe(m, 0, 0, [(8, 10.1), (12.6, 10.1), (12.91, 9.6)], "granite", 32)
    lathe(m, 0, 0, [(12.88, 8.45), (13.04, 8.45)], "lagoon", 32, True)
    lathe(m, 0, 0, [(12.95, 2.1), (14, 1.75), (14.87, 3.85), (15.08, 3.86)], "graphite", 16)
    lathe(m, 0, 0, [(15, .76), (16.1, .58), (17.61, .15)], "frit", 8)
    if not far:
        for i in range(24):
            a = math.tau*i/24
            points = [(math.sin(a)*r, math.cos(a)*r, h) for r, h in [(3.72, 15), (4.41, 15.23), (5.16, 14.74), (5.87, 13)]]
            for p, q in zip(points, points[1:]):
                rod(m, p, q, .085, "frit", 5)
    return m


MODELS = {
    "adams-plaza": (8.3, plaza),
    "station-clocks": (8.3, clocks),
    "bank-street-quay": (8.3, quay),
    "churchill-quay": (0, lambda far: quay(far, False)),
    "cabot-fountain": (0, fountain),
}


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("Quayside", .74, .04)
    MATERIALS[True] = make_material("Reflecting Pool", .24, .18)
    colors = dict(granite="898884", paving="b8aea2", lagoon="4da7af", hedge="43613b", leaves="528946",
                  lime="86b94e", wood="92593a", coral="d35b43")
    for key, value in (PAINT | colors).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    for name, (angle, make) in MODELS.items():
        export(name, make(False), 15000, angle)
        export(name+"-lod1", make(True), 4000, angle)
