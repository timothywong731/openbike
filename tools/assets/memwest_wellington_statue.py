"""The Wellington Monument, Hyde Park Corner (Joseph Edgar Boehm, unveiled 1888; Historic England list entry 1231514, grade II):
the bronze equestrian statue of the Duke of Wellington on his horse Copenhagen, all four hooves down, a telescope in his right hand,
on a pedestal of pink Peterhead granite over a grey Aberdeen granite dais, with bronze soldiers at the four corners (a Grenadier
Guard, a Highlander, an Inniskilling Dragoon and a Welsh Fusilier). It faces north-north-west across the island to Apsley House.
OSM way 559265033 (building=yes, statue=equestrian), which the game drew as a 10 m block, is the dais.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memwest_wellington_statue.py

Built in the dais's own frame (u across, v along its long axis toward Apsley House, the OSM outline's long edges; z metres OD),
turned into the survey frame. Proportions from the list entry, Wikipedia ("Equestrian statue of the Duke of Wellington, Hyde Park
Corner": the granites, the soldiers, the facing and the raised bronze WELLINGTON) and the EA 1 m LiDAR (the DSM peaks at 22.1 m OD
over the bronze, 6.1 m over the island; the 1 m cells only graze the rider, so the group is proportioned to the pedestal: a horse a
third over life size on a 3.8 m pedestal). The figures are simple faceted massing (no image pipeline). Sources:
content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
NAME = "wellington-statue"
INSCRIPTIONS = {"wellington-statue": [
    ("WELLINGTON", "Wikipedia, Equestrian statue of the Duke of Wellington, Hyde Park Corner: raised bronze characters read "
                   "WELLINGTON on one side of the plinth (here the front, toward Apsley House)"),
]}
TOPS = {}
BUDGET = 15000
FINISH = {"wl-grey": "a7a49c", "wl-grey-shade": "96938c", "wl-pink": "b48a7e", "wl-pink-shade": "a37b70", "wl-bronze": "4a4440"}
GREY, GREY_S, PINK, PINK_S, BRONZE = "wl-grey", "wl-grey-shade", "wl-pink", "wl-pink-shade", "wl-bronze"


def build(p):
    from _lettering import inscription
    from _memwest_kit import KitMesh, figure, grade, horse, prism, put, rider, solid

    out = [tuple(q) for q in p["outline"]]
    (ax, ay), (bx, by) = out[1], out[2]                      # a long edge, run toward Apsley House
    ang = math.atan2(by - ay, bx - ax) - math.pi / 2         # the frame's +v along it
    cx, cy = sum(q[0] for q in out) / 4, sum(q[1] for q in out) / 4
    c, s = math.cos(-ang), math.sin(-ang)
    loc = [((x - cx) * c - (y - cy) * s, (x - cx) * s + (y - cy) * c) for x, y in out]
    hu = max(abs(u) for u, _ in loc) - .05
    hv = max(abs(v) for _, v in loc) - .05
    base = p["ground_min"] - .1
    G = max(grade(p, x, y) for x, y in out)                  # the dais's foot, level, on the island's paving
    m = KitMesh()

    def rect(a, b):
        return [(-a, -b), (a, -b), (a, b), (-a, b)]

    def bevel_block(a, b, z0, z1, d, color):
        """A block with a chamfered top edge d wide."""
        solid(m, [[(x, y, z) for x, y in rect(a, b)] for z in (z0, z1 - d)] + [[(x, y, z1) for x, y in rect(a - d, b - d)]], color)

    # The grey Aberdeen granite dais: two steps on the OSM outline
    prism(m, rect(hu, hv), base, G + .3, GREY)
    bevel_block(hu - .32, hv - .32, G + .28, G + .6, .04, GREY_S)
    # The pink Peterhead granite pedestal: a moulded base, the die, a chamfered cornice and the top slab
    PU, PV = 1.12, 1.95
    solid(m, [[(x, y, z) for x, y in rect(PU + .3, PV + .3)] for z in (G + .58, G + .82)]
          + [[(x, y, G + 1.02) for x, y in rect(PU + .05, PV + .05)]], PINK_S)
    prism(m, rect(PU, PV), G + 1.0, G + 3.32, PINK)
    solid(m, [[(x, y, G + 3.3) for x, y in rect(PU + .02, PV + .02)], [(x, y, G + 3.42) for x, y in rect(PU + .2, PV + .2)],
              [(x, y, G + 3.58) for x, y in rect(PU + .22, PV + .22)]], PINK_S)
    prism(m, rect(PU + .05, PV + .05), G + 3.56, G + 3.78, PINK)
    for su in (-1, 1):                                       # sunk panels on the long faces, the die's corners standing proud
        prism(m, [(su * (PU - .02), -PV + .45), (su * (PU + .03), -PV + .45), (su * (PU + .03), PV - .45),
                  (su * (PU - .02), PV - .45)][::su], G + 1.35, G + 3.0, PINK_S)

    # WELLINGTON in raised bronze on the front face
    t = KitMesh()
    inscription(t, "WELLINGTON", 1.9, 0, G + 2.55, BRONZE, cap=.26)
    put(m, t, math.pi, 0, PV)

    # The four soldiers on the dais's corners, each on a low granite block, facing out along the diagonal
    for (su, sv), kind in (((1, 1), "grenadier"), ((-1, 1), "highlander"), ((1, -1), "dragoon"), ((-1, -1), "fusilier")):
        x, y = su * (hu - .62), sv * (hv - .62)
        prism(m, [(x - .4, y - .4), (x + .4, y - .4), (x + .4, y + .4), (x - .4, y + .4)], G + .55, G + .82, GREY)
        rifle = [(.25, 0, 1.42), (.3, .04, 1.1), (.27, .1, .9)]
        guard = [(.25, 0, 1.42), (.32, .06, 1.12), (.12, .22, 1.08)]
        hat = {"grenadier": "bearskin", "highlander": "bonnet", "dragoon": "helmet", "fusilier": "cap"}[kind]
        f = figure(BRONZE, hat=hat, kilt=kind == "highlander", coat=.55 if kind == "dragoon" else .66, arms=[rifle, guard])
        if kind == "dragoon":
            f.beam((.3, .12, .9), (.34, .18, .05), .025, BRONZE, 4)                       # the sword, point down
        else:
            f.beam((.31, .14, .05), (.31, .16, 1.55), .03, BRONZE, 4)                     # the rifle at the order
        put(m, f, math.atan2(sv, su) - math.pi / 2, x, y, G + .82, 1.22)

    # Wellington on Copenhagen, facing Apsley House, the telescope in his right hand
    g = horse(BRONZE)
    rider(g, BRONZE, hat="bicorne", cloak=True,
          right=[(.24, -.05, 2.05), (.32, .05, 1.78), (.3, .22, 1.62)],
          left=[(.24, -.05, 2.05), (.26, .15, 1.8), (.1, .42, 1.72)])
    g.beam((.3, .2, 1.6), (.32, .5, 1.62), .035, BRONZE, 5)                                   # the telescope
    g.box(0, -.05, -.04, .62, 2.0, .08, BRONZE)                                               # the bronze ground under the hooves
    put(m, g, 0, 0, .1, G + 3.72, 1.32)

    c, s = math.cos(ang), math.sin(ang)
    m.verts = [(cx + u * c - v * s, cy + u * s + v * c, z) for u, v, z in m.verts]
    return m


if __name__ == "__main__":
    import _memwest_kit
    _memwest_kit.run(NAME, build, FINISH, BUDGET)
