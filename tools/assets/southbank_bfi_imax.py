"""The BFI IMAX, Waterloo (Bryan Avery, 1999): the glass drum in the middle of the Waterloo roundabout. Not listed.

python tools/assets/build_assets.py southbank_bfi_imax

Survey (lm162_southbank_survey.json, OSM way 123444154): a circle 22.45 m in radius about the site (a 20-sided OSM ring, every vertex
within 3 cm of it). EA LiDAR DSM: the drum's edge at 29-31 m OD and its shallow domed roof rising to 33.6 at the centre; the DTM is
5.5-7.7 on the roundabout round it and 2.4 inside, where the drum sinks below the road into the subway ring. The look is the glass wrap
alone, stylised (content/landmarks/SOURCES.md): a tall glazed cylinder on a close grid of light mullions and transoms, a pale crown ring
and a low faceted roof. No artwork, film imagery, names or logos: the wrap's printed artwork is left out.

Lane rule: every part stays inside the OSM ring (the glass 0.32 m and the mullions 0.05 m inside the circle; the ring's chords are
0.28 m inside it), and the roundabout's carriageway runs 13 m and more outside.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import run, stack

NAME = "bfi-imax"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"imax-glass": "2f4152", "imax-mullion": "d8d5ce", "imax-crown": "e4e1da", "imax-soffit": "a9a59f", "imax-roof": "8f8b88",
           "imax-plinth": "8a857e"}
R = 22.45            # the OSM ring's circle (least squares, every vertex within 3 cm)
SIDES = 48           # facets round the drum: one mullion per facet, 2.9 m apart
EAVES, CROWN = 29.45, 30.65   # the glazing's head and the crown ring's top, m OD (DSM 29-31 at the edge)
APEX = 33.6          # the roof's centre (DSM 33.6)
TRANSOMS = (8.6, 11.8, 15.0, 18.2, 21.4, 24.6, 27.8)


def ring(r, z, sides=SIDES, phase=0.0):
    return [(r * math.cos(phase + math.tau * i / sides), r * math.sin(phase + math.tau * i / sides), z) for i in range(sides)]


def annulus(m, r0, r1, z0, z1, colour, sides=SIDES):
    """A closed ring band: outer wall r1, inner wall r0 (inner faces turned in), top and bottom."""
    base = len(m.verts)
    for r, z in ((r1, z0), (r1, z1), (r0, z0), (r0, z1)):
        m.verts.extend(ring(r, z, sides))
    o0, o1, i0, i1 = (base + k * sides for k in range(4))
    for i in range(sides):
        j = (i + 1) % sides
        m.faces += [(o0 + i, o0 + j, o1 + j, o1 + i), (i0 + j, i0 + i, i1 + i, i1 + j),
                    (o1 + i, o1 + j, i1 + j, i1 + i), (o0 + j, o0 + i, i0 + i, i0 + j)]
        m.finishes += [(colour, False)] * 4


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    g = ("imax-glass", True)
    # The glass drum: one closed solid from under the subway ring to the crown, a dark plinth course at its foot.
    stack(m, [ring(R - .32, foot), ring(R - .32, 3.4), ring(R - .32, EAVES + .4)], [("imax-plinth", False), g],
          ("imax-plinth", False), ("imax-soffit", False))
    # Mullions at the middle of each facet, standing 0.27 m proud of the glass.
    half = .11
    for i in range(SIDES):
        a = math.tau * (i + .5) / SIDES
        c, s = math.cos(a), math.sin(a)
        rf = (R - .32) * math.cos(math.pi / SIDES)   # the facet's distance from the centre
        pts = [(rr * c - t * s, rr * s + t * c) for rr, t in ((rf - .3, -half), (R - .05, -half), (R - .05, half), (rf - .3, half))]
        stack(m, [[(x, y, 3.2) for x, y in pts], [(x, y, EAVES + .2) for x, y in pts]], [("imax-mullion", False)],
              ("imax-mullion", False), ("imax-mullion", False))
    for z in TRANSOMS:
        annulus(m, R - .5, R - .14, z - .11, z + .11, "imax-mullion")
    annulus(m, R - .6, R - .03, 3.0, 3.42, "imax-mullion")          # the sill ring at the subway's ceiling
    annulus(m, R - .7, R - .02, EAVES, CROWN, "imax-crown")          # the crown ring
    # The low faceted roof inside the crown, up to the DSM's centre.
    stack(m, [ring(R - .66, CROWN - .25), ring(R * .72, 31.75), ring(R * .4, 33.0), ring(2.0, APEX)],
          [("imax-roof", False)] * 3, ("imax-soffit", False), ("imax-roof", False))
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE)
