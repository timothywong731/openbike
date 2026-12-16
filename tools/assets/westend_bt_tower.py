"""The BT Tower, Cleveland Street (Ministry of Public Building and Works, Eric Bedford and G. R. Yeats, 1961-65; Grade II, Historic
England list entry 1350342, "BT Communication Tower"): OSM way 5022282, from lm162_westend_survey.json and the list entry. Original
geometry; sources in content/landmarks/SOURCES.md.

The list entry gives the composition: a reinforced concrete cylinder 582 ft (177.4 m) high with a 40 ft (12.2 m) mast; the lower
storeys of equipment rooms in a curtain wall of stainless steel and tinted glass; the aerials and dishes on circular galleries from
365 to 475 ft (111-145 m); six hospitality levels over them (observation floors, the 65 ft, 19.8 m, revolving restaurant floor and
the kitchen) and three storeys of plant at the top. The 59 m round LED band of 2009 over floors 36-37, about 167 m up, is Wikipedia's
"BT Tower" article; it is drawn dark, unlit, with nothing on it. The DSM top (204.7 m OD) is the top drum; the mast is the list
entry's 40 ft above it. The equipment shaft's radius is the OSM outline's (6.5 m); the galleries' radii, the number of gallery decks
(five) and the floor-band spacing are stylised from look-only photographs (Wikimedia Commons), not measured.

The tower stands in its podium's roof, clear of every road by more than 15 m: nothing reaches the lane rule's corridors.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westend import KitMesh, lathe, obox, prism, run, stack  # noqa: E402

FINISH = {"bt-concrete": "d2cdc4", "bt-deck": "e4e1da", "bt-core": "8e8c88", "bt-glass": "3e5560", "bt-steel": "b9bcbf",
          "bt-screen": "4b4f55", "bt-dish": "e9e8e4", "bt-mast": "a9abad", "bt-red": "b0473c"}
GLASS = {"bt-glass"}
INSCRIPTIONS = {}   # no lettering: the LED band carries text only when lit; it is drawn blank
TOPS = {"bt-tower": (215.81, "list entry 1350342: 582 ft and a 40 ft mast (189.6 m) over the survey ground, 26.22 m OD")}
SIDES = 32


def bt_tower(p):
    m = KitMesh()
    g, foot, top = p["ground"], p["ground_min"] - .3, p["top"]   # 26.22, 25.69, 204.72 m OD
    k = (top - g) / 177.4                                       # list heights scaled to the DSM top (1.006)

    def z(h):
        return g + h * k

    # the podium roof's concrete collar, then the equipment floors: tinted glass between stainless floor bands
    prism(m, [tuple(v) for v in p["outline"]], foot, z(4.0), "bt-concrete")   # the collar on the OSM outline itself
    levels = [(z(3.6), 6.3, "bt-steel")]
    floor = (z(108) - z(5)) / 16
    for i in range(16):
        b = z(5) + i * floor
        levels += [(b - .6, 6.45, "bt-steel"), (b, 6.2, "bt-glass"), (b + floor - 1.0, 6.2, "bt-steel")]
    levels += [(z(108), 6.45, "bt-concrete"), (z(110), 5.8, "bt-core")]
    lathe(m, 0, 0, levels + [(z(147), 5.8, "bt-core")], SIDES, GLASS)
    # five open aerial galleries, 111-145 m: deep round decks with an upturned rim, the core showing between them; dishes on
    # the decks, each facing out on a different bearing
    for i, h in enumerate((111, 119.5, 128, 136.5, 145)):
        lathe(m, 0, 0, [(z(h) - .9, 6.0, "bt-deck"), (z(h) - .5, 9.3, "bt-deck"), (z(h) + .4, 9.6, "bt-deck"), (z(h) + .9, 9.4, "bt-deck")],
              SIDES)
        if i < 4:
            for j in range(3):
                a = math.radians(40 + 120 * j + 47 * i)
                c, s = math.cos(a), math.sin(a)
                lathe_axis(m, (5.5 * c, 5.5 * s), (c, s), z(h) + 3.4, [(0, 1.5), (.8, 1.5), (1.2, .4)])
    # the hospitality levels: observation floors and the revolving restaurant in a glazed drum, a slab at each floor
    levels = [(z(146.6), 6.6, "bt-concrete"), (z(149), 9.9, "bt-concrete")]
    for i in range(4):
        b = z(149.5) + i * 3.6
        levels += [(b, 10.1, "bt-concrete"), (b + .6, 9.6, "bt-glass"), (b + 3.6 - .05, 9.6, "bt-concrete")]
    # the LED band over floors 36-37 (59 m round), the top aerial gallery, the plant storeys' drum
    levels += [(z(164), 10.1, "bt-concrete"), (z(164.5), 9.4, "bt-screen"), (z(170.5), 9.4, "bt-concrete"),
               (z(171), 6.0, "bt-core"), (z(172.5), 6.0, "bt-deck"), (z(172.5) + .01, 8.6, "bt-deck"), (z(173.3), 8.6, "bt-deck"),
               (z(173.3) + .01, 6.6, "bt-concrete"), (top - .5, 6.6, "bt-concrete"), (top, 6.2, "bt-concrete")]
    lathe(m, 0, 0, levels, SIDES, GLASS)
    # the steel lattice mast: four legs tapering to a pole, with the aircraft warning lights
    mast = TOPS["bt-tower"][0]
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        m.beam((1.6 * sx, 1.6 * sy, top - .2), (.35 * sx, .35 * sy, mast - 3.5), .12, "bt-mast", 4)
    for h in (top + 3, top + 6.5):
        f = (h - top) / (mast - 3.5 - top)
        r = 1.6 + (.35 - 1.6) * f + .1
        obox(m, 0, 0, r, r, h, h + .25, 0, "bt-mast")
    lathe(m, 0, 0, [(mast - 3.7, .55, "bt-mast"), (mast - 3.2, .3, "bt-mast"), (mast - .6, .12, "bt-red"), (mast - .4, .2, "bt-red"), (mast, .05, "bt-red")], 6)
    return m


def lathe_axis(m, base, d, zc, profile):
    """A dish facing out along the unit plan direction d from base at height zc: (distance out, radius) levels, 10 sides."""
    rings = []
    for t, r in profile:
        cx, cy = base[0] + d[0] * t, base[1] + d[1] * t
        rings.append([(cx - d[1] * r * math.cos(a * math.tau / 10), cy + d[0] * r * math.cos(a * math.tau / 10), zc + r * math.sin(a * math.tau / 10))
                      for a in range(10)])
    stack(m, rings, ["bt-dish"] * (len(rings) - 1))


MODELS = {"bt-tower": bt_tower}

if __name__ == "__main__":
    run(MODELS, FINISH)
