"""Little Ben, the cast-iron clock tower on the island at the corner of Vauxhall Bridge Road and Victoria Street (Gillett and Johnston,
1892; restored and put back in 1981; removed for the Victoria station works in 2012 and re-erected; OSM node 294898184; Grade II,
Historic England list entry 1066147).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityarch_little_ben.py

The list entry (read through its britishlistedbuildings.co.uk copy): "Square in section, 4 main stages of decorated cast iron, clock
stage widest, pinnacled and crowned by narrow octagonal stage with ogee dome and weathervane." Its height, about 26 ft (8 m), is from
Britain Express. The paint (black with gilt bands, red spandrels round white dials), the stepped base, the corner pinnacles and the
gilt weathervane are from the look-only Wikimedia Commons photographs "Little Ben 2020.jpg" and "Little Ben 2024-03-15.jpg".

OSM maps it as a node, so nothing is replaced: heritage.json sites it on the node. Built in the axis frame of its survey outline (a
1.56 m square about the node, set square to the grid), then turned into the survey frame (lm164_cityarch_survey.json). The LiDAR
predates its return, so the ground (4.8 m OD) is the DTM and the 7.9 m height is Britain Express's; the stages' heights and widths
and the faces' orientation are estimated. Below 2.3 m everything stands inside the 1.56 m square (the lane guard); the nearest
rideable road's centreline, Victoria Street, is 13 m away. The dials carry hour batons and hands, no numerals; no lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityarch_kit import axis, box, guard, lathe, run, solid, to_uv, turn   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "little-ben"
FINISH = {"lb-iron": "1c1b20", "lb-gilt": "d9a52a", "lb-red": "9c3a30", "lb-dial": "e9e5da", "lb-granite": "77736d"}
IRON, GILT, RED, DIAL, GRANITE = FINISH
R2 = math.sqrt(2)


def sq(m, levels, color):
    """A square-sectioned stack, square to the axis frame: (z, half-width) levels."""
    lathe(m, 0, 0, [(z, h * R2) for z, h in levels], color, 4)


def build(p):
    g = p["ground_min"]
    th = axis(p)
    uv = to_uv([tuple(q) for q in p["outline"]], th)
    cu, cv = sum(q[0] for q in uv) / 4, sum(q[1] for q in uv) / 4
    m = KitMesh()
    # ---- the granite step, the iron plinth and the first stage (a panelled pedestal), a gilt band at its head ----
    sq(m, [(g - .3, .74), (g + .2, .74)], GRANITE)
    sq(m, [(g + .18, .66), (g + .42, .66), (g + .5, .58), (g + .58, .55), (g + 1.75, .55), (g + 1.83, .6), (g + 1.95, .6)], IRON)
    for k in range(4):                                     # the raised panels on the pedestal's faces
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        f = lambda a, w, z: (c * w - s * a, s * w + c * a, z)
        solid(m, [[f(a, w, g + z) for a, z in ((-.36, .72), (.36, .72), (.36, 1.62), (-.36, 1.62))] for w in (.54, .58)], IRON)
        solid(m, [[f(a, w, g + z) for a, z in ((-.25, 1.0), (.25, 1.0), (.25, 1.4), (-.25, 1.4))] for w in (.57, .59)], GILT)
    sq(m, [(g + 1.94, .62), (g + 2.02, .62)], GILT)
    # ---- the second stage: a slimmer shaft with colonnettes at its corners and gilt rings ----
    sq(m, [(g + 2.0, .5), (g + 2.12, .45), (g + 3.5, .45), (g + 3.6, .52)], IRON)
    for su in (1, -1):
        for sv in (1, -1):
            lathe(m, su * .45, sv * .45, [(g + 2.1, .07), (g + 3.52, .07)], IRON, 6)
            lathe(m, su * .45, sv * .45, [(g + 2.7, .085), (g + 2.78, .085)], GILT, 6)
    sq(m, [(g + 3.58, .55), (g + 3.68, .55)], GILT)
    # ---- the clock stage, the widest: a dial on each face in red spandrels, under a cornice with pinnacles at the corners ----
    sq(m, [(g + 3.66, .6), (g + 3.74, .64), (g + 4.98, .64), (g + 5.08, .7), (g + 5.18, .7)], IRON)
    zc = g + 4.36
    for k in range(4):
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        f = lambda a, w, z: (c * w - s * a, s * w + c * a, z)
        solid(m, [[f(a, w, z) for a, z in ((-.56, zc - .56), (.56, zc - .56), (.56, zc + .56), (-.56, zc + .56))]
                  for w in (.62, .655)], RED)
        ring = lambda r, n=16: [(r * math.cos(t * math.tau / n), r * math.sin(t * math.tau / n)) for t in range(n)]
        solid(m, [[f(a, w, zc + z) for a, z in ring(.5)] for w in (.64, .675)], GILT)
        solid(m, [[f(a, w, zc + z) for a, z in ring(.45)] for w in (.66, .69)], DIAL)
        for h in range(12):                                # the hour batons
            t = h * math.tau / 12
            m.beam(f(.36 * math.cos(t), .695, zc + .36 * math.sin(t)), f(.42 * math.cos(t), .695, zc + .42 * math.sin(t)), .012,
                   IRON, 4)
        m.beam(f(0, .697, zc), f(.1, .697, zc + .22), .012, IRON, 4)          # the hands at ten past ten
        m.beam(f(0, .724, zc), f(-.3, .724, zc + .18), .01, IRON, 4)
        lathe(m, *f(0, .71, 0)[:2], [(zc - .03, .035), (zc + .03, .035)], GILT, 6)
    for su in (1, -1):
        for sv in (1, -1):
            x, y = su * .64, sv * .64
            lathe(m, x, y, [(g + 5.16, .1), (g + 5.3, .1), (g + 5.34, .06), (g + 5.62, .03), (g + 5.7, .006)], IRON, 4)
            lathe(m, x, y, [(g + 5.56, .05), (g + 5.64, .05)], GILT, 6)
    # ---- the fourth stage, its arched panels; the narrow octagonal lantern, the ogee dome and the weathervane ----
    sq(m, [(g + 5.16, .48), (g + 5.9, .48), (g + 5.98, .52), (g + 6.06, .52)], IRON)
    for k in range(4):
        c, s = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        f = lambda a, w, z: (c * w - s * a, s * w + c * a, z)
        arch = [(-.22, 5.3), (.22, 5.3), (.22, 5.6)] + [(.22 * math.cos(t * math.pi / 6), 5.6 + .22 * math.sin(t * math.pi / 6))
                                                         for t in range(1, 6)] + [(-.22, 5.6)]
        solid(m, [[f(a, w, g + z) for a, z in arch] for w in (.46, .5)], GILT)
        solid(m, [[f(a * .78, w, g + 5.34 + (z - 5.3) * .86) for a, z in arch] for w in (.49, .51)], IRON)
    lathe(m, 0, 0, [(g + 6.04, .3), (g + 6.62, .3), (g + 6.7, .36), (g + 6.76, .36)], IRON, 8)
    lathe(m, 0, 0, [(g + 6.3, .315), (g + 6.36, .315)], GILT, 8)
    lathe(m, 0, 0, [(g + 6.74, .33), (g + 6.9, .32), (g + 7.05, .25), (g + 7.15, .14), (g + 7.24, .08), (g + 7.32, .05)], IRON, 8)
    lathe(m, 0, 0, [(g + 7.3, .05), (g + 7.36, .07), (g + 7.44, .04)], GILT, 6)
    m.beam((0, 0, g + 7.42), (0, 0, g + 7.9), .018, GILT, 4)
    m.beam((-.26, 0, g + 7.66), (.26, 0, g + 7.66), .015, GILT, 4)           # the vane's arrow and its banner
    solid(m, [[(u, w, g + z) for u, z in ((-.24, 7.62), (-.08, 7.62), (-.08, 7.76), (-.24, 7.73))] for w in (-.006, .006)], GILT)
    solid(m, [[(u, w, g + z) for u, z in ((.2, 7.63), (.31, 7.66), (.2, 7.69))] for w in (-.008, .008)], GILT)
    m.verts = [(u + cu, v + cv, z) for u, v, z in m.verts]
    turn(m, th)
    guard(m, p, g)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
