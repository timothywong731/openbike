"""The Cabmen's Shelter on Chelsea Embankment, at the north end of Albert Bridge (Grade II, Historic England list entry 1474999;
OSM osm-1182683505).

The Cabmen's Shelter Fund's standard design (c.1880s-1890s): a small dark-green timber hut, panelled walls, a band of small windows
under the eaves, a shallow pitched roof with a central ventilator lantern, a door at one end. Proportions from the list entry and
look-only open photographs of the surviving shelters (Geograph / Wikimedia Commons); not traced or measured. Street View consulted
for comparison only.
Heights: ground 6.0 (EA DTM). The survey's eaves 9.21 and top 9.66 are the plane trees over the shelter (LiDAR canopy), so TOP is
set to the shelter's own ridge-lantern top, about 3.5 m above ground (OSM says 2.82 m; photographs of the lantern show 3-3.6 m).
The shelters carry no cited historic inscription, so there is no lettering.
"""
import math

NAME = "cabmens-shelter-chelsea"
INSCRIPTIONS = []
TOP = (9.5, "the survey's LiDAR eaves/top (9.21 / 9.66) are the tree canopy over the shelter; the lantern top is about 3.5 m above the 6.0 ground")
PALETTE = {"cabmens-green": "2c4a3a", "cabmens-panel": "3a5e48", "cabmens-roof": "4b5058"}


def build(p):
    from city_landmarks import prism, solid
    from urban import KitMesh

    m = KitMesh()
    g, base = p["ground"], p["ground_min"] - .25
    V = [tuple(q) for q in p["outline"]]
    cx, cy = sum(q[0] for q in V) / 4, sum(q[1] for q in V) / 4
    du, dv = (V[1][0] - V[0][0], V[1][1] - V[0][1]), (V[2][0] - V[1][0], V[2][1] - V[1][1])
    hu, hv = math.hypot(*du) / 2, math.hypot(*dv) / 2
    eu, ev = (du[0] / (2 * hu), du[1] / (2 * hu)), (dv[0] / (2 * hv), dv[1] / (2 * hv))
    R = lambda u, v: (cx + u * eu[0] + v * ev[0], cy + u * eu[1] + v * ev[1])
    P = lambda u, v, z: (*R(u, v), z)

    def rect(u0, u1, v0, v1, z0, z1, color):
        prism(m, [R(u0, v0), R(u1, v0), R(u1, v1), R(u0, v1)], z0, z1, color)

    EAVE, RIDGE = 2.5, 3.0
    rect(-hu, hu, -hv, hv, base, g + .3, "soot")                       # the plinth, down to the lowest ground
    rect(-hu + .02, hu - .02, -hv + .02, hv - .02, g + .25, g + EAVE, "cabmens-green")         # the timber walls
    rect(-hu - .12, hu + .12, -hv - .12, hv + .12, g + EAVE - .02, g + EAVE + .12, "cabmens-green")   # the eaves board
    # The roof: a shallow pitched section along the long axis
    ring = lambda v: [P(-hu - .15, v, g + EAVE + .1), P(hu + .15, v, g + EAVE + .1), P(0, v, g + RIDGE)]
    solid(m, [ring(-hv - .15), ring(hv + .15)], "cabmens-roof")
    # The ventilator lantern on the ridge: a small louvred box under its own little gable
    rect(-.45, .45, -.8, .8, g + RIDGE - .05, g + 3.34, "cabmens-panel")
    for v0, v1 in ((-.84, -.78), (.78, .84)):                        # louvres on the lantern's ends
        for c in (-.28, 0, .28):
            rect(c - .07, c + .07, v0, v1, g + 3.08, g + 3.25, "black")
    lr = lambda v: [P(-.55, v, g + 3.3), P(.55, v, g + 3.3), P(0, v, g + 3.5)]
    solid(m, [lr(-.9), lr(.9)], "cabmens-roof")
    # Panelled walls: raised panels under a band of small windows, on the long sides and the ends
    def face(side, v0, v1, z0, z1, color, d=.04):
        """A thin raised panel on the long side (side +-1), across v0..v1."""
        rect(*((hu - .05, hu + d) if side > 0 else (-hu - d, -hu + .05)), v0, v1, z0, z1, color)

    n, w = 4, (2 * hv - .5) / 4
    for side in (-1, 1):
        for k in range(n):
            v0 = -hv + .25 + k * w
            face(side, v0 + .08, v0 + w - .08, g + .45, g + 1.5, "cabmens-panel")
            face(side, v0 + .2, v0 + w - .2, g + 1.8, g + 2.25, "glass", .03)   # the small windows under the eaves
    for side, ends in ((1, (hv - .05, hv + .04)), (-1, (-hv - .04, -hv + .05))):   # the end walls: a window each side of centre
        for u0, u1 in ((-hu + .3, -.45), (.45, hu - .3)):
            rect(u0, u1, *ends, g + 1.8, g + 2.25, "glass")
    # The door at the near end (-v), panelled, with a pale step
    rect(-.4, .4, -hv - .04, -hv + .05, g + .3, g + 1.7, "cabmens-panel")
    rect(-.5, .5, -hv - .22, -hv, base, g + .3, "cream")
    return m
