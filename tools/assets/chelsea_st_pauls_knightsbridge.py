"""St Paul's Knightsbridge, Wilton Place (Thomas Cundy II, 1840-43; Historic England 1066084, Grade II).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/chelsea_st_pauls_knightsbridge.py

A Gothic Revival (Perpendicular) church of grey-buff stone: a broad aisleless-looking body under a low-pitched slate roof, its long
sides divided by stepped buttresses into bays of tall four-light pointed windows, a lower chancel to the east with a low vestry
range to its north, and a slim west tower in the middle of the west front: angle buttresses, a pointed west doorway and window,
a clock stage, tall louvred belfry openings, and a battlemented parapet with corner pinnacles. From the list entry and the look-only
Wikimedia Commons photograph "St Paul's Church, Wilton Place.jpg"; the bay count and window sizes are stylised.

Survey (lm162_chelsea_survey.json "st-pauls-knightsbridge", OSM way 41211136; x east, y north): the church's axis runs along the
outline's long south edge (vertex 5 to 6, bearing 74 degrees); the code works in (u, n), u along that axis and n across it to the
north. The tower stands on the small western projection (vertices 1-4). Heights from the EA LiDAR: the ground at 10.2 m OD on the
west, the nave's eaves about 22 m and ridge 27.7 m OD, the chancel lower, the vestry about 14 m, the tower's top 42.0-42.4 m OD.
The walls stand 0.6 m inside the outline so the buttresses reach out to it and no further.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _chelsea_kit import lancet, main, oculus, section_slab

NAME = "st-pauls-knightsbridge"
G = 10.2                                  # the ground at the west front, m OD
U, N = (.963, .269), (-.269, .963)        # the church's axis and across it
RG, DR, SL = "c-ragstone", "c-ragstone-shade", "c-slate"


def uv(u, n):
    return (u * U[0] + n * N[0], u * U[1] + n * N[1])


def rect(u0, u1, n0, n1):
    return [uv(u0, n0), uv(u1, n0), uv(u1, n1), uv(u0, n1)]


def gable_roof(m, u0, u1, n0, n1, eaves, ridge, color=SL):
    """A pitched roof along u over the band n0..n1, its gable ends square to the axis."""
    from city_landmarks import solid
    nc = (n0 + n1) / 2
    solid(m, [[(*uv(u, n0), eaves), (*uv(u, n1), eaves), (*uv(u, nc), ridge)] for u in (u0, u1)], color)


def side(m, L, bays, z0, top, buttress_h):
    """A long side in civic.wall's frame: buttresses at the bay divisions reaching 0.55 m out to the outline, a tall window per bay."""
    pitch = L / bays
    for k in range(bays + 1):
        x = -L / 2 + k * pitch
        m.box(x, -.25, z0 - .5, .85, .62, buttress_h - z0 + .5, DR)
        m.box(x, -.12, buttress_h - .02, .7, .35, 1.6, DR)
        if k < bays:
            lancet(m, x + pitch / 2, G + 3.0, 2.5, top - G - 3.0, trim=DR, reveal=.18)
            for d in (-.55, 0, .55):                                            # the four lights' mullions
                m.box(x + pitch / 2 + d, -.06, G + 3.1, .09, .12, top - G - 3.0 - 2.0 + (.5 if d == 0 else 0), DR)


def build(m, p):
    from city_landmarks import lathe, prism
    from civic import wall
    from _chelsea_kit import ring_solid, simplify
    base = p["ground_min"] - .3
    # the low ring: the vestry and the foot of everything, 0.6 m inside the outline
    ring_solid(m, simplify(p["outline"], .8), base, G + .4, DR, -.3)
    vestry = [uv(u, n) for u, n in ((10.8, 3.5), (21.9, 3.5), (21.9, 13.7), (15.3, 13.6), (15.4, 11.4), (10.8, 11.4))]
    prism(m, vestry, base - .02, G + 3.9, RG)
    ring_solid(m, vestry, G + 3.85, G + 4.2, DR, .1)
    # nave and chancel
    nave_n = (-9.78, 8.82)
    prism(m, rect(-22.55, 14.0, *nave_n), base - .04, G + 12.0, RG)
    prism(m, rect(13.9, 22.0, -9.78, 3.64), base - .06, G + 10.6, RG)
    prism(m, rect(-22.7, 14.15, nave_n[0] - .15, nave_n[1] + .15), G + 11.6, G + 12.1, DR)          # the parapet's cornice
    prism(m, rect(13.8, 22.15, -9.93, 3.79), G + 10.25, G + 10.7, DR)
    gable_roof(m, -22.4, 13.95, nave_n[0] - .3, nave_n[1] + .3, G + 12.05, G + 17.5)
    gable_roof(m, 14.0, 21.9, -10.08, 3.94, G + 10.65, G + 14.6)
    from city_landmarks import solid
    for u, (n0, n1), e, r in ((-22.62, nave_n, G + 12.0, G + 17.75), (14.02, nave_n, G + 12.0, G + 17.75),
                              (21.97, (-9.78, 3.64), G + 10.6, G + 14.85)):          # stone gable copings
        solid(m, [[(*uv(uu, n0 - .2), e), (*uv(uu, n1 + .2), e), (*uv(uu, (n0 + n1) / 2), r)] for uu in (u - .25, u + .25)], DR)
    # the long sides
    with wall(m, uv(-22.55, nave_n[0]), uv(13.9, nave_n[0])) as L:
        side(m, L, 5, G, G + 10.6, G + 9.0)
    with wall(m, uv(13.9, nave_n[1]), uv(-22.55, nave_n[1])) as L:
        side(m, L, 5, G, G + 10.6, G + 9.0)
    with wall(m, uv(13.9, -9.78), uv(22.0, -9.78)) as L:
        lancet(m, 0, G + 3.2, 2.2, 6.2, trim=DR, reveal=.16)
    with wall(m, uv(22.0, -9.78), uv(22.0, 3.64)) as L:                                   # the east window
        lancet(m, 0, G + 2.5, 4.2, 7.6, trim=DR, reveal=.2)
    with wall(m, uv(-22.55, nave_n[1]), uv(-22.55, nave_n[0])) as L:                       # the west front either side of the tower
        for x in (-L / 2 + 3.3, L / 2 - 3.3):
            lancet(m, x, G + 2.2, 2.4, 8.4, trim=DR, reveal=.18)
            m.box(x - 2.6 * (1 if x < 0 else -1), -.25, G - .4, .85, .62, 9.6, DR)
    # the west tower
    t = (-27.4, -22.0, -2.45, 1.85)
    prism(m, rect(*t), base - .08, G + 28.0, RG)
    for k, (u, n) in enumerate(((t[0], t[2]), (t[0], t[3]), (t[1], t[2]), (t[1], t[3]))):   # angle buttresses
        du, dn = (-.45 if u == t[0] else .45), (-.45 if n == t[2] else .45)
        for j, (z0, z1, s) in enumerate(((base - .1 - .01 * k, G + 9.0, .5), (G + 8.95, G + 19.0, .42), (G + 18.95, G + 27.2, .34))):
            prism(m, rect(u + du - s, u + du + s, n + dn - s * .4 - .25, n + dn + s * .4 + .25) if j % 2 == 0 else
                  rect(u + du - s * .4 - .25, u + du + s * .4 + .25, n + dn - s, n + dn + s), z0, z1, DR)
    faces = [(uv(t[0], t[3]), uv(t[0], t[2])), (uv(t[0], t[2]), uv(t[1], t[2])), (uv(t[1], t[3]), uv(t[0], t[3]))]   # west, south, north
    for i, (a, b) in enumerate(faces):
        with wall(m, a, b) as L:
            if i == 0:
                lancet(m, 0, G - .1, 1.9, 4.4, trim=DR, reveal=.2)          # the west doorway
                lancet(m, 0, G + 6.0, 1.6, 5.0, trim=DR, reveal=.16)
            oculus(m, 0, G + 16.0, 1.6, 1.6, trim=DR)                       # the clock
            lancet(m, 0, G + 19.8, 1.5, 6.4, trim=DR, reveal=.22)          # the belfry opening
    with wall(m, uv(t[1], t[2]), uv(t[1], t[3])) as L:                      # the east face over the nave roof
        lancet(m, 0, G + 19.8, 1.5, 6.4, trim=DR, reveal=.22)
    prism(m, rect(t[0] - .55, t[1] + .55, t[2] - .55, t[3] + .55), G + 27.9, G + 28.45, DR)   # string course
    prism(m, rect(t[0] - .4, t[1] + .4, t[2] - .4, t[3] + .4), G + 28.4, G + 30.6, RG)        # parapet
    for u0, u1, n0, n1, along in ((t[0] - .4, t[1] + .4, t[2] - .4, t[2] + .1, True), (t[0] - .4, t[1] + .4, t[3] - .1, t[3] + .4, True),
                                  (t[0] - .4, t[0] + .1, t[2] + .15, t[3] - .15, False), (t[1] - .1, t[1] + .4, t[2] + .15, t[3] - .15, False)):
        span = (u1 - u0) if along else (n1 - n0)
        k = int(span / 1.1)
        for j in range(1, k, 2):                                              # merlons
            a0 = (u0 if along else n0) + span * j / k
            a1 = a0 + span / k
            prism(m, rect(a0, a1, n0 + .02, n1 - .02) if along else rect(u0 + .02, u1 - .02, a0, a1), G + 30.55, G + 31.6, RG)
    for u in (t[0] - .15, t[1] + .15):                                          # corner pinnacles
        for n in (t[2] - .15, t[3] + .15):
            lathe(m, *uv(u, n), [(G + 30.5, .42), (G + 31.9, .42), (G + 31.95, .3), (G + 32.2, .04)], DR, 4)


if __name__ == "__main__":
    main(NAME, build)
