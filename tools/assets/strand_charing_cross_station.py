"""Charing Cross station, Strand and Villiers Street: Embankment Place over the platforms (Terry Farrell, 1990, not listed) and the
Charing Cross Hotel's Strand front (Historic England 1236707, grade II, "Charing Cross Hotel"; E. M. Barry, 1863-64). OSM way 27038418,
which holds the hotel at the Strand end, the concourse and Embankment Place at the river end.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/strand_charing_cross_station.py

The list entry: five storeys with arched ground-floor openings into the station, and two plain recessed brick attic storeys with
multi-paned sashes rebuilt c.1953; three-window pavilions flank a central range of twelve windows; yellow stock brick with artificial
stone dressings and terracotta (balustrades, cornice brackets, pilaster capitals); the hotel entrance in the east pavilion, the west
pavilion keeping its open arched entrance (the former cab exit); the ground floor arcaded under an altered balustraded canopy.
Embankment Place: a postmodern office block on a deck over the platforms, its great segmental barrel vault running along the tracks,
the vault's arched end elevations facing the river and the Strand, tower-like piers on its long sides, the trains running in under it.

Heights from the EA LiDAR 1 m DSM and DTM (lm162_strand_survey.json and probes across and along the tracks; "across" is u from the
Craven Street wall, "along" is v from the vault's river end, the OSM ring's long sides): Craven Street and Villiers Street 4.5-7 m OD,
the Embankment 5.2, the Strand 13.2. The main vault springs at 49.7 and its ridge is 60.7 (22 m half span, 11 m rise: a 27.5 m radius
fits the DSM within half a metre); the river end's lower vault is the same arc 8.5 m lower (41.2 to 52.2) from the river face to v = 5;
its corners stand to 45.5. The DSM top, 63.88, is the west tower-pier's top (63.4-63.8; the east one 63.2); the river-end corner piers
reach 55.0-55.3. A plant housing on the vault's west slope stands to 61.9. The platforms' river end under the vault is a flat roof at 27.0-
30.0, the Villiers Street range 28.5, the concourse roofs 23-27. The hotel: the Strand front's cornice about 35 (the DSM's edge falls
from 38 to 33 over the face), the recessed attic 41.2, the pavilions' attics 45.1, the Villiers Street wing 42.3-42.8, the canopy 18.5.
The towers and corner piers are the OSM ring's jogs (4.3-4.5 m proud on Craven Street). Storey heights, bay pitches, the arch rhythm of
the street arches, the vault's ribs, the tower caps and the canopy's balustrade are read from look-only CC photographs, not measured.
No lettering, no operator names or signs.

Frame: the survey's (x across, y along bearing 318.1 deg: +y toward the Strand). Every wall stands on or inside the OSM outline; nothing
stands more than 0.45 m proud of it, and nothing proud below 2.3 m over the ground but the street arches' fills (8 cm, inside the ring).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _strand_kit import Edge, KitMesh, bays, build, prism, solid  # noqa: F401

NAME = "charing-cross-station"
FINISH = {"ep-stone": "e2dacb", "ep-pier": "d4cab6", "ep-band": "cbc1ad", "ep-tower": "dcd3c1", "ep-roof": "a19a90", "ep-rib": "b3ada2",
          "ep-open": "857e72", "arch-deep": "6f685e", "stock": "eabe5e", "stock-attic": "d6b066", "via-brick": "c9a76c"}

# the tracks' axis: the OSM ring's Craven Street side, vertex (-25.9, -54.2) to (-32.6, -9.8) in the frame
O = (-25.9, -54.2)
_t = (-6.7, 44.4)
T = (_t[0] / math.hypot(*_t), _t[1] / math.hypot(*_t))
N = (T[1], -T[0])
S = 13.2                                   # the Strand (DTM in front of the hotel)
C, R, HALF = 27.0, 27.5, 22.0             # the vault: centre line, radius, half span (rise 11 m)
ALPHA = math.asin(HALF / R)


def A(u, v):
    return (O[0] + u * N[0] + v * T[0], O[1] + u * N[1] + v * T[1])


def box(m, u0, u1, v0, v1, z0, z1, color, sheen=False):
    prism(m, [A(u0, v0), A(u1, v0), A(u1, v1), A(u0, v1)], z0, z1, color, sheen)


def along(m, sec, v0, v1, color, sheen=False):
    """A section in (u, z) run along the tracks from v0 to v1."""
    solid(m, [[(*A(u, v), z) for u, z in sec] for v in (v0, v1)], color, sheen)


def F(side, c, s0, s1):
    """A face's Edge (w outward): W/E at u = c from v = s0 to s1, S/N at v = c from u = s0 to s1."""
    return {"W": lambda: Edge(A(c, s1), A(c, s0)), "E": lambda: Edge(A(c, s0), A(c, s1)),
            "S": lambda: Edge(A(s0, c), A(s1, c)), "N": lambda: Edge(A(s1, c), A(s0, c))}[side]()


def arc(r, zc, k=14, lo=-ALPHA, hi=ALPHA):
    return [(C + r * math.sin(lo + (hi - lo) * i / k), zc + r * math.cos(lo + (hi - lo) * i / k)) for i in range(k + 1)]


def ribbons(m, E, z0, n, h, pitch=3.1, s0=0.0, s1=None):
    """Embankment Place's grid: storey-high glazing ribbons between stone spandrels, stone piers standing proud over them."""
    s1 = E.L if s1 is None else s1
    for k in range(n + 1):
        z = z0 + k * h
        E.box(m, s0 + .05, s1 - .05, -.05, .12, z - .36 + .004 * k, z + .76, "ep-band")
        if k < n:
            E.box(m, s0 + .1, s1 - .1, -.2, .03, z + .75, z + h - .35, "glass", True)
    for u in bays(s1 - s0, pitch, 1.0):
        E.box(m, s0 + u - .4, s0 + u + .4, -.07, .28, z0 - .5, z0 + n * h + .9, "ep-pier")


def panes(m, E, rows, pitch, width, s0=0.0, s1=None, sill="st-light", margin=1.0):
    """Plain sash panes in rows, a continuous sill band under each row."""
    s1 = E.L if s1 is None else s1
    for z0, z1 in rows:
        E.box(m, s0 + .1, s1 - .1, -.08, .1, z0 - .2, z0 + .01, sill)
        for u in bays(s1 - s0, pitch, margin):
            E.box(m, s0 + u - width / 2, s0 + u + width / 2, -.2, .03, z0, z1, "glass", True)


def arches(m, site, E, pitch, width, rise, s0=0.0, s1=None, color="ep-open"):
    """Street arches (the viaduct's) on their own ground: fills 8 cm proud of the face."""
    s1 = E.L if s1 is None else s1
    for u in bays(s1 - s0, pitch, 1.5):
        g = site.grade(*E.at(s0 + u, 1.0))
        E.arched(m, s0 + u, g - .15, g + rise, width, -.2, .08, color)


def vault(m, zs, v0, v1, ribs, ends=()):
    """The barrel vault springing at zs from v0 to v1, its ribs, and glazed lunettes in the given end faces (v, outward sign)."""
    zc = zs + 11.0 - R
    along(m, [(C + HALF + .05, zs - .1), (C - HALF - .05, zs - .1)] + arc(R, zc), v0, v1, "ep-roof")
    for v in ribs:
        along(m, arc(R + .28, zc) + arc(R - .3, zc)[::-1], v - .18, v + .18, "ep-rib")
    for v, sg in ends:
        beta = math.acos((zs + .5 - zc) / (R - 1.3))
        lun = arc(R - 1.3, zc, 12, -beta, beta)
        along(m, lun, v - .2 * sg, v + .03 * sg, "glass", True)
        along(m, arc(R - .05, zc) + arc(R - 1.45, zc)[::-1], v - .1 * sg, v + .16 * sg, "st-light")
        a = (R - 1.3) * math.sin(beta)
        box(m, C - a, C + a, *sorted((v - .1 * sg, v + .14 * sg)), zs + .3, zs + .62, "st-light")
        for k in range(-6, 7):
            u = C + k * 3.1
            top = zc + math.sqrt((R - 1.35) ** 2 - (u - C) ** 2)
            box(m, u - .14, u + .14, *sorted((v - .05 * sg, v + .12 * sg)), zs + .55, top, "st-light")


def tower(m, base, u0, u1, v0, v1, top, faces):
    """A tower-like pier: stone shaft, a projecting band, a set-back top stage and a thin cap; slit windows on the outward faces."""
    box(m, u0, u1, v0, v1, base, top - 3.9, "ep-tower")
    box(m, u0 - .15, u1 + .15, v0 - .15, v1 + .15, top - 4.2, top - 3.6, "ep-band")
    box(m, u0 + .5, u1 - .5, v0 + .5, v1 - .5, top - 3.62, top - .45, "ep-tower")
    box(m, u0 - .1, u1 + .1, v0 - .1, v1 + .1, top - .46, top, "st-light")
    for side in faces:
        E = {"W": F("W", u0, v0, v1), "E": F("E", u1, v0, v1), "S": F("S", v0, u0, u1), "N": F("N", v1, u0, u1)}[side]
        for u in (E.L / 2 - 1.8, E.L / 2 + 1.8):
            E.box(m, u - .45, u + .45, -.2, .03, 30.0, top - 5.0, "glass", True)
        E.box(m, E.L / 2 - .32, E.L / 2 + .32, -.05, .22, 29.4, top - 4.3, "ep-pier")


def embankment_place(site, m, base):
    # the platforms' river end, the trains running in under it
    box(m, 1.6, 66.5, -39.9, -24.3, base - .04, 27.2, "ep-stone")
    E = F("S", -39.9, 1.6, 66.5)
    E.box(m, 6.4, 47.6, -.3, .04, 13.0, 20.6, "arch-deep")
    for k in range(1, 5):                                               # the deck's piers between the tracks
        E.box(m, 6.4 + 8.24 * k - .45, 6.4 + 8.24 * k + .45, -.1, .12, 12.95, 20.65, "ep-stone")
    arches(m, site, E, 6.6, 4.2, 4.4)
    panes(m, E, [(21.6, 25.4)], 3.0, 1.9)
    E.box(m, .05, E.L - .05, -.05, .2, 26.5, 27.55, "ep-band")
    E = F("E", 66.5, -39.9, -24.3)
    arches(m, site, E, 6.6, 4.2, 4.4)
    panes(m, E, [(15.6, 19.4), (21.6, 25.4)], 3.0, 1.9)
    # the Villiers Street range: brick viaduct arches, offices over them
    box(m, 52.8, 67.4, -4.7, 72.0, base - .06, 12.6, "via-brick")
    box(m, 52.85, 67.3, -4.65, 71.95, 12.5, 28.5, "ep-stone")
    arches(m, site, F("E", 67.4, -4.7, 72.0), 7.0, 4.4, 4.6)
    E = F("E", 67.3, -4.65, 71.95)
    panes(m, E, [(15.6, 19.4), (21.4, 25.2)], 3.6, 2.0)
    E.box(m, .05, E.L - .05, -.05, .2, 27.9, 28.9, "ep-band")
    # the river end under the low vault and the main body under the high one
    box(m, .35, 52.95, -24.5, 5.6, base - .08, 41.2, "ep-stone")
    box(m, .3, 53.0, 5.5, 71.0, base - .1, 49.7, "ep-stone")
    for u0, u1 in ((.4, 5.0), (48.5, 52.9)):
        box(m, u0, u1, -24.45, 5.55, 41.0, 45.5, "ep-stone")
    vault(m, 41.2, -24.4, 5.8, (-22.6, -15.0, -7.4, .2), ((-24.4, -1),))
    vault(m, 49.7, 6.0, 70.8, (8.0, 15.4, 22.8, 30.2, 37.6, 45.0, 52.4, 59.8, 67.2), ((6.0, -1), (70.8, 1)))
    box(m, 9.0, 12.2, 14.0, 35.0, 52.5, 61.9, "lead")                   # the plant housing on the vault's west slope
    # the grids: river face, long sides between the towers
    ribbons(m, F("S", -24.5, .35, 52.95), 28.2, 3, 4.0)
    ribbons(m, F("W", .35, -24.5, 5.6), 28.2, 3, 4.0, s0=18.6, s1=29.85)          # clear of the corner piers
    ribbons(m, F("E", 52.95, -24.5, 5.6), 28.2, 3, 4.0, s0=.25, s1=12.1)
    W = F("W", .3, 5.5, 71.0)
    ribbons(m, W, 29.6, 5, 4.0, s1=12.7)
    ribbons(m, W, 29.6, 5, 4.0, s0=25.6)
    E = F("E", 53.0, 5.5, 71.0)
    ribbons(m, E, 29.6, 5, 4.0, s1=40.7)
    ribbons(m, E, 29.6, 5, 4.0, s0=53.7)
    ribbons(m, F("N", 71.0, .3, 53.0), 29.6, 5, 4.0, s0=.3, s1=52.4)                 # over the concourse, seen from the Strand
    # Craven Street: the viaduct's arches and the platform level's tall windows
    for s0, s1 in ((0.0, 12.6), (25.6, W.L)):
        arches(m, site, W, 7.0, 4.2, 4.4, s0, s1)
        panes(m, W, [(16.5, 24.5)], 6.0, 2.6, s0, s1, "ep-band")
    # the tower-like piers: two on the long sides, two at the river end's corners
    tower(m, base - .12, -4.0, 4.6, 45.2, 58.5, 63.8, "WNS")
    tower(m, base - .14, 48.6, 58.4, 46.0, 59.4, 63.2, "ENS")
    tower(m, base - .16, -4.2, 4.4, -13.2, -.2, 55.0, "WS")
    tower(m, base - .18, 50.4, 58.4, -12.6, 1.2, 55.3, "ES")


def hotel(site, m, base):
    # the concourse between the hotel and Embankment Place
    box(m, 1.4, 67.3, 70.9, 123.8, base - .2, 25.5, "ep-stone")
    for u0, u1 in ((6.0, 24.0), (29.0, 47.0)):
        box(m, u0, u1, 76.0, 119.0, 25.3, 26.6, "glass", True)
    W = F("W", 1.4, 70.9, 116.0)
    arches(m, site, W, 7.0, 4.2, 4.4)
    panes(m, W, [(16.5, 22.5)], 6.0, 2.6, sill="ep-band")
    W.box(m, .05, W.L - .05, -.05, .2, 24.9, 25.9, "ep-band")
    # the hotel: central range, pavilions, the Villiers Street wing; the 1950s attic storeys recessed
    box(m, 13.2, 56.5, 123.5, 137.0, base - .22, 35.0, "stock")
    box(m, .3, 13.4, 116.0, 137.5, base - .24, 35.4, "stock")
    box(m, 56.3, 69.4, 123.0, 137.5, base - .26, 35.4, "stock")
    box(m, 52.0, 69.1, 78.0, 124.2, base - .28, 42.6, "stock")
    box(m, 13.25, 56.45, 123.6, 135.0, 34.9, 41.2, "stock-attic")
    box(m, .9, 12.9, 116.6, 136.3, 35.3, 45.1, "stock-attic")
    box(m, 56.8, 68.9, 123.5, 136.3, 35.3, 45.1, "stock-attic")
    storeys = (18.4, 22.55, 26.7, 30.85)
    for (u0, u1, v, cz, big) in ((.3, 13.4, 137.5, 35.4, True), (13.2, 56.5, 137.0, 35.0, False), (56.3, 69.4, 137.5, 35.4, False)):
        E = F("N", v, u0, u1)
        pitch = 3.6 if E.L < 20 else 3.5
        us = bays(E.L, pitch, .6 if E.L > 20 else .9)
        for u in us:
            if not big:
                E.arched(m, u, S - .15, S + 3.6, 2.5, -.25, .08, "ep-open")
            for k, z in enumerate(storeys):
                E.window(m, u, z + 1.0, z + (3.5 if k == 0 else 3.3), 1.45, frame="st-light")
        if big:                                                        # the west pavilion's open arch, the former cab exit
            E.arched(m, E.L / 2, S - .15, S + 3.3, 6.0, -.3, .08, "arch-deep")
            E.ring_arch(m, E.L / 2, S + 3.3, 3.0, 3.75, -.06, .18, "st-light", 8)
        for b in [us[0] - pitch / 2] + [u + pitch / 2 for u in us]:  # pilasters between the bays
            E.box(m, b - .25, b + .25, -.07, .2, 18.5, cz - .3, "st-light")
        for k, z in enumerate(storeys):                                # string courses
            E.box(m, .03, E.L - .03, -.05, .13, z - .12 + .01 * k, z + .13, "st-light")
        E.box(m, .02, E.L - .02, -.05, .45, cz - .4, cz + .3, "st-light")          # cornice
        E.box(m, .04, E.L - .04, -.06, .25, cz + .28, cz + 1.25, "st-shade")       # balustraded parapet
        A_ = F("N", v - (2.0 if not big and E.L > 20 else 1.2), u0 + .6, u1 - .6)
        panes(m, A_, [(cz + 1.6, cz + 3.1), (cz + 4.0, cz + 5.5)] + ([(cz + 6.6, cz + 8.1)] if cz > 35.2 else []), pitch, 1.3,
              sill="stock-attic", margin=.5)
    # the canopy over the central range's arcade, its balustrade of piers and pierced panels
    box(m, 13.6, 56.2, 136.9, 139.25, 18.15, 18.75, "st-light")
    box(m, 13.65, 56.15, 138.95, 139.12, 18.74, 19.46, "st-shade")
    box(m, 13.6, 56.2, 138.9, 139.25, 19.45, 19.7, "st-light")
    for u in bays(42.6, 3.5, .3):
        box(m, 13.6 + u - .18, 13.6 + u + .18, 138.9, 139.22, 18.73, 19.47, "st-light")
    # the side elevations: Craven Street (west pavilion) and Villiers Street (the wing and the east pavilion)
    rows = [(z + 1.0, z + 3.3) for z in (14.25,) + storeys]
    W = F("W", .3, 116.0, 137.5)
    for u in bays(W.L, 3.6, .9):
        for z0, z1 in rows[1:]:
            W.window(m, u, z0, z1, 1.45, frame="st-light")
    panes(m, F("W", .9, 116.6, 136.3), [(36.9, 38.4), (39.3, 40.8), (42.0, 43.5)], 3.6, 1.3, sill="stock-attic", margin=.5)
    E = F("E", 69.1, 78.0, 124.2)
    panes(m, E, [(9.8, 12.2)] + rows + [(36.4, 38.0), (39.0, 40.6)], 3.6, 1.4)
    E = F("E", 69.4, 123.0, 137.5)
    panes(m, E, rows, 3.6, 1.4)


def make(site):
    m = KitMesh()
    base = site.lowest(site.footprint(27038418)) - .3
    embankment_place(site, m, base)
    hotel(site, m, base)
    return m


if __name__ == "__main__":
    build(NAME, make, 15000, FINISH)
