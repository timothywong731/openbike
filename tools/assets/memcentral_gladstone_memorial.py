"""The Gladstone Memorial, Strand (Hamo Thornycroft, 1899-1905, unveiled 1906; Historic England 1237098, grade II; OSM node
1928917133), on the island where the Strand meets Aldwych by St Clement Danes. A node, not a chunk building: sited by heritage.json
alone, replacing no footprint.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_gladstone_memorial.py

The list entry: a bronze statue of Gladstone in Chancellor's robes on a circular Portland stone pedestal on a plinth, with bronze
allegorical figures grouped round it. Wikipedia ("Gladstone Memorial, London"): the statue 3.35 m high; the figures round the base
female allegories, many with children, of four Virtues (Courage, Brotherhood, Education and Aspiration); "GLADSTONE 1809-1898" on
the plinth's front. Here: the stepped plinth (a 3.5 m octagon about the node, the LiDAR DSM's low platform being about 7 m
across), the circular pedestal with its base mould and cornice, the four groups on the plinth at the diagonals, each a robed woman
with a child, and the robed statue on top. All the figures are stylised faceted forms (controller ruling R5, no image pipeline);
which Virtue stands where is not known, so the four groups are alike. No lettering.

Heights from the EA 1 m LiDAR: the island at 14.2-14.4 m OD (DTM); the DSM's top over the plan 20.2 m OD (its 1 m cells catch
part of the statue). The pedestal's height is not published: it is set so the statue's head, 3.35 m above it, stands at 21.6 m
OD, within 1.5 m of the DSM's top. Facing west along the Strand (bearing 248 degrees): a guess, as neither source gives it. The
lane rule: Aldwych's centreline runs 13.4 m away.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import guard, person, plinth, put, run   # noqa: E402
from city_landmarks import lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "gladstone-memorial"
INSCRIPTIONS = {}
TOPS = {}
G = 14.35                  # the island (DTM median)
FINISH = {"gm-portland": "e3d6be", "gm-shade": "cdc0a8", "gm-bronze": "5a524e"}
STONE, SHADE, BRONZE = FINISH
STREET = 13.9              # the Strand and Aldwych beside it (the graph's road heights)
FACE = math.radians(90 - 248)
PED = G + 3.9              # the pedestal's top


def group():
    """A Virtue: a robed woman, facing +x, one hand on the shoulder of a child beside her."""
    t = person(BRONZE, 2.1, arms=((.12, -.16, .42), (.08, .24, .55)))
    put(t, person(BRONZE, 1.15, arms=((.05, -.25, .5), (.05, .25, .5))), 0, .25, -.62, 0)
    return t


def gladstone(p):
    m = KitMesh()
    plinth(m, p["outline"], p["ground_min"] - .1, G + .3, SHADE)                        # the lowest step, on the plan
    lathe(m, 0, 0, [(G + .28, 3.0), (G + .62, 3.0)], STONE)                              # the plinth
    lathe(m, 0, 0, [(G + .6, 1.5), (G + .85, 1.5), (G + 1.05, 1.36)], SHADE, 16)        # the pedestal's base mould
    lathe(m, 0, 0, [(G + 1.03, 1.25), (PED - .55, 1.25)], STONE, 16)                    # the drum
    lathe(m, 0, 0, [(PED - .57, 1.3), (PED - .35, 1.45), (PED - .2, 1.45)], SHADE, 16)  # the cornice
    lathe(m, 0, 0, [(PED - .22, 1.15), (PED, 1.15)], STONE, 16)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        put(m, group(), a, 2.05 * math.cos(a), 2.05 * math.sin(a), G + .6)               # facing out from the pedestal
    statue = person(BRONZE, 3.35, arms=((.16, -.14, .5), (.04, .27, .48)))
    statue.lathe(-.05, 0, [(-.01, .62), (.9, .5), (1.8, .42)], BRONZE, 8)                    # the Chancellor's robe, falling wide
    put(m, statue, FACE, 0, 0, PED - .02)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, gladstone, FINISH)
