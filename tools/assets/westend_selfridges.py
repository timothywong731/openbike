"""Selfridges, Oxford Street (Daniel Burnham's design with Francis Swales and R. Frank Atkinson, 1907-09, extended along the
whole block to 1928; Grade II*, Historic England list entry 1357436): OSM way 39814415, from lm162_westend_survey.json and look-only
photographs (Wikimedia Commons). Original geometry; sources in content/landmarks/SOURCES.md.

The composition (list entry and photographs): a Portland stone block whose Oxford Street, Orchard Street and Duke Street fronts carry
a giant Ionic colonnade through the first to third floors, the bays between the columns filled with bronze-framed windows and bronze
spandrels; under it the ground floor's tall display windows between stone piers, with a continuous canopy over them; over it a full
entablature, an attic storey with small windows and a balustraded parapet; the roof storeys set back. The back (Somerset Street) is
plainer: stone piers and the same bronze spandrels. Corner piers close each front. No lettering and no clock figure: the Queen of Time
over the main entrance is left out.

Heights: the storeys stand on a datum G at the middle of the Oxford Street front (24.0 m OD; the street falls from 25.1 m OD at
Orchard Street to 22.3 at Duke Street, so the display windows' stall riser grows to the east). The DSM over the main roof is 28-33 m
above the survey ground and the roof storeys are set back; the DSM top (59.9 m OD, a single 1 m cell) is drawn as a lift motor room
at that cell. Storey heights, the column pitch (6.4 m) and the attic's bays are stylised from photographs, not measured.

Every wall stands on the OSM outline; the cornice stands 0.8 m proud and the canopy 0.45 m proud, both over 5.5 m up, and the
carriageways' lanes are more than 8 m away.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westend import KitMesh, along_edges, corners, edges, lathe, obox, offset, prism, ring_band, run, simplify  # noqa: E402

FINISH = {"sf-stone": "d6c9b1", "sf-shade": "bfb29a", "sf-granite": "8f8a85", "sf-bronze": "565e4a", "sf-glass": "33414e",
          "sf-roof": "a9a7ae", "sf-plant": "b3aea5"}
GLASS = {"sf-glass"}
INSCRIPTIONS = {}   # no lettering: the store's name on the canopy is a brand
G = 24.0            # the storeys' datum, m OD
SHOP, FASCIA, CAP, ARCH, FRIEZE, CORNICE, ATTIC, PARAPET = 6.0, 7.4, 22.4, 23.4, 24.3, 25.1, 28.6, 29.7
PITCH = 6.4         # the giant order's column spacing
LIFT = (4.7, 20.0)  # the DSM top's cell, in the survey frame


def front(n):
    """An edge facing a street (Oxford, Orchard or Duke Street), not the back (Somerset Street, facing about 342 degrees)."""
    bearing = math.degrees(math.atan2(n[0], n[1])) % 360
    return not (300 < bearing or bearing < 30)


def column(m, x, y):
    """A giant Ionic column: square plinth, base mouldings, tapering shaft, capital and the abacus over its volutes."""
    obox(m, x, y, .95, .95, G + FASCIA - .02, G + FASCIA + .45, 0, "sf-stone")
    lathe(m, x, y, [(G + FASCIA + .4, .92, "sf-stone"), (G + FASCIA + .75, .85, "sf-stone"), (G + CAP - 1.4, .74, "sf-stone"),
                    (G + CAP - .9, .74, "sf-shade"), (G + CAP - .5, .98, "sf-stone"), (G + CAP - .25, .98, "sf-stone")], 10)
    obox(m, x, y, 1.05, 1.05, G + CAP - .3, G + CAP + .05, 0, "sf-stone")


def selfridges(p):
    m = KitMesh()
    raw = [tuple(v) for v in p["outline"]]
    ring = simplify(raw, .6)
    foot = p["ground_min"] - .3
    # the granite stall riser on the OSM outline itself, then the glass behind every opening
    prism(m, offset(raw, .05), foot, G + 1.2, "sf-granite")
    ring_band(m, ring, foot + .05, G + ATTIC + .2, -.6, "sf-glass", {"sf-glass"})
    # the ground floor: stone piers at the columns' spacing, a bronze transom, the canopy on the street fronts
    along_edges(m, ring, 3.2, .7, .7, 0, G + 1.15, G + SHOP + .02, "sf-stone", margin=3.2, keep=lambda c, n: not front(n))
    corners(m, ring, G + 1.15, G + SHOP + .02, 3.0, .7, "sf-stone")
    ring_band(m, ring, G + 4.4, G + 4.7, -.5, "sf-bronze")
    for a, b, L, d, n in edges(ring):
        if front(n) and L > 10:
            c = ((a[0] + b[0]) / 2 + n[0] * .075, (a[1] + b[1]) / 2 + n[1] * .075)
            obox(m, c[0], c[1], L / 2 - .5, .375, G + SHOP - .55, G + SHOP - .2, math.atan2(d[1], d[0]), "sf-bronze")
    ring_band(m, ring, G + SHOP, G + FASCIA, 0.02, "sf-stone")
    # the giant order on the fronts, plain piers at the back; bronze spandrels at the second and third floors
    count = 0
    for a, b, L, d, n in edges(ring):
        if not front(n) or L < 10:
            continue
        k = max(1, round((L - 8.0) / PITCH))
        for j in range(k + 1):
            u = 4.0 + (L - 8.0) * j / k
            column(m, a[0] + d[0] * u - n[0] * .62, a[1] + d[1] * u - n[1] * .62)
            obox(m, a[0] + d[0] * u - n[0] * .35, a[1] + d[1] * u - n[1] * .35, .8, .35, G + 1.15, G + SHOP + .02,
                 math.atan2(d[1], d[0]), "sf-stone")   # the display windows' pier under it
            count += 1
    along_edges(m, ring, 3.2, .7, .7, 0, G + FASCIA - .02, G + CAP + .02, "sf-stone", margin=3.2, keep=lambda c, n: not front(n))
    corners(m, ring, G + FASCIA - .02, G + CAP + .02, 3.0, .7, "sf-stone", .03)
    for z in (11.8, 17.1):
        ring_band(m, ring, G + z, G + z + 1.3, -.45, "sf-bronze")
    # the entablature
    ring_band(m, ring, G + CAP, G + ARCH, .45, "sf-stone")
    ring_band(m, ring, G + ARCH, G + FRIEZE, .35, "sf-shade")
    ring_band(m, ring, G + FRIEZE, G + FRIEZE + .3, .55, "sf-stone")
    ring_band(m, ring, G + FRIEZE + .3, G + CORNICE, .8, "sf-stone")
    # the attic storey: small windows between piers, then the balustraded parapet
    ring_band(m, ring, G + CORNICE, G + 26.1, .05, "sf-stone")
    along_edges(m, ring, 3.2, .75, .7, .02, G + 26.08, G + 27.82, "sf-stone", margin=2.0)
    corners(m, ring, G + 26.08, G + 27.82, 1.8, .7, "sf-stone", .02)
    ring_band(m, ring, G + 27.8, G + ATTIC, .05, "sf-stone")
    ring_band(m, ring, G + ATTIC, G + ATTIC + .25, .15, "sf-shade")
    ring_band(m, ring, G + ATTIC + .25, G + PARAPET - .2, .0, "sf-stone")
    ring_band(m, ring, G + PARAPET - .2, G + PARAPET, .12, "sf-stone")
    # the roof: a lead flat, the set-back roof storeys, the lift motor room at the DSM top
    ring_band(m, ring, G + ATTIC + .1, G + ATTIC + .4, -.4, "sf-roof")
    prism(m, offset(ring, -7.0), G + ATTIC + .3, G + 30.0, "sf-plant")
    ring_band(m, offset(ring, -7.0), G + 29.98, G + 31.02, -.3, "sf-glass", {"sf-glass"})
    prism(m, offset(ring, -7.0), G + 31.0, G + 32.2, "sf-plant")
    prism(m, offset(ring, -7.4), G + 32.1, G + 32.5, "sf-roof")
    obox(m, LIFT[0], LIFT[1], 2.6, 2.6, G + 32.4, p["top"], 0, "sf-plant")
    print(f"selfridges: {count} columns")
    return m


MODELS = {"selfridges": selfridges}

if __name__ == "__main__":
    run(MODELS, FINISH)
