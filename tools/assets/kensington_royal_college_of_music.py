"""The Royal College of Music, Prince Consort Road (Sir Arthur Blomfield, 1890-94; Historic England list entry 1265501, grade II).
OSM way 27765400.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/kensington_royal_college_of_music.py

The model, in the building's frame (x along AZ 8.0 degrees, the outline's edges; y north, to Prince Consort Road; z metres OD): the
Flemish Mannerist front of red brick with buff stone bands and dressings: the projecting centre bay with its arched entrance and a
tall curvilinear gable, the recessed ranges either side with smaller shaped gables, the two octagonal corner turrets with open
belvederes and lead ogee spirelets, the slate roof; the end wings' tall back parts and the low areas before them.

Heights from the EA 1 m LiDAR (lm162_kensington_survey.json and the DSM over the plan): Prince Consort Road at 12-12.6 m OD, the
back at 8.6-9; the front's eaves about 35.6 and the roof's ridge 39.6; the centre gable about 40-41; the end wings' back parts
35-38 and the east wing's south annex 25; the turrets' spirelets to 47.8 (the survey's top). The DSM shows the outline's end wings
standing only in their back halves, with the ground in front of them; the model follows it. The window rhythm, the gables'
profiles, the bands, the belvederes and the spirelets are stylised from the building's well-known composition, not measured or
traced from any photograph. No lettering. Sources: content/landmarks/SOURCES.md.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _kensington import gable, hip, run, window  # noqa: E402

NAME = "royal-college-of-music"
AZ = 8.0
INSCRIPTIONS = []
PALETTE = {"rcm-brick": "b56048", "rcm-buff": "dcc79c", "rcm-slate": "8a8690", "rcm-lead": "9aa0a8", "rcm-door": "7a5a40",
           "rcm-gilt": "d8a830"}
BR, BF, SL, LD = "rcm-brick", "rcm-buff", "rcm-slate", "rcm-lead"
EAVE, RIDGE, LOW = 35.6, 39.6, 12.6
STOREYS = ((13.4, 3.0), (17.6, 3.3), (22.2, 3.0), (26.4, 2.7), (30.3, 2.6))
BANDS = (16.9, 21.6, 25.8, 29.7)
# the main range's plan, with the front from the OSM way: the recessed ranges and the projecting centre bay
MAIN = [(-22.39, -7.07), (18.8, -7.12), (18.8, 5.91), (2.51, 5.97), (2.51, 7.38), (-2.63, 7.49), (-7.94, 7.43), (-7.95, 5.89),
        (-22.39, 5.99)]
WEST = [(-31.91, 8.24), (-32.02, -7.07), (-22.34, -7.07), (-22.34, 8.17)]
EAST = [(18.75, -7.13), (24.82, -7.13), (24.83, -9.34), (30.47, -9.3), (30.43, 9.06), (18.75, 9.09)]
TURRETS = ((-22.39, 5.99), (18.8, 5.91))
FLEMISH = [(-1, 0), (-1, .30), (-.82, .36), (-.70, .48), (-.62, .62), (-.50, .64), (-.50, .78), (-.36, .84), (-.28, .92), (-.24, 1.0)]


def flemish(m, a, b, z0, z1, y=-.03):
    """A shaped gable standing on the face from a to b (outside on the right), from z0 to its top at z1, with obelisk finials."""
    from city_landmarks import box, lathe
    from civic import wall
    with wall(m, a, b) as w:
        h = w / 2
        prof = FLEMISH + [(-u, v) for u, v in reversed(FLEMISH)]
        sec = [(u * h, z0 + v * (z1 - z0)) for u, v in prof]
        from city_landmarks import solid
        solid(m, [[(x, y, z) for x, z in sec], [(x, .6, z) for x, z in sec]], BR)
        box(m, -.24 * h - .12, .24 * h + .12, -.1, .65, z1 - .02, z1 + .25, BF)                  # the coping at the top
        for u, v in ((-1, .30), (1, .30), (-.5, .78), (.5, .78)):
            lathe(m, u * h * (.93 if abs(u) == 1 else 1.0), .25, [(z0 + v * (z1 - z0) - .05, .22), (z0 + v * (z1 - z0) + 1.0, .03)], BF, 4)
        lathe(m, 0, .25, [(z1 + .2, .25), (z1 + 1.4, .03)], BF, 4)
        window(m, 0, y - .01, z0 + .25 * (z1 - z0), 1.4, .38 * (z1 - z0), BF, arch=4, reveal=.12)


def face(m, a, b, g=12.3, eave=EAVE):
    """Windows in five storeys above g, buff bands and the cornice on the face from a to b (outside on the right)."""
    from city_landmarks import box
    from civic import wall
    with wall(m, a, b) as w:
        n = max(1, int(w // 2.9))
        for j in range(n):
            x = -w / 2 + (j + .5) * w / n
            for z, h in STOREYS:
                if z > g:
                    window(m, x, -.01, z, 1.5, h, BF, arch=4 if z > 30 else 0, reveal=.14)
        for z in BANDS:
            box(m, -w / 2 + .02, w / 2 - .02, -.08, .1, z, z + .3, BF)
        box(m, -w / 2 - .02, w / 2 + .02, -.25, .2, eave - .4, eave + .05, BF)                    # the cornice


def on(a, b, x):
    """The point on the face from a to b at x."""
    return (x, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))


def build(p):
    from city_landmarks import box, lathe, prism
    from civic import opening, wall
    from urban import KitMesh

    m = KitMesh()
    g0 = p["ground_min"] - .3
    prism(m, MAIN, g0, EAVE, BR)
    prism(m, WEST, g0 + .05, LOW, BR)
    prism(m, EAST, g0 + .05, LOW, BR)
    # the end wings' tall back parts and the east wing's south annex
    box(m, -31.85, -22.39, -7.0, -1.5, LOW - .1, 35.0, BR)
    hip(m, -31.55, -22.6, -6.7, -1.8, 34.9, 38.0, SL)
    box(m, 18.8, 30.4, -7.1, 2.0, LOW - .1, EAVE - .02, BR)
    hip(m, 19.1, 30.1, -6.8, 1.7, EAVE - .1, 38.5, SL)
    box(m, 24.86, 30.38, -9.28, -7.08, LOW - .1, 25.0, BR)
    box(m, -31.8, -22.36, -1.6, 8.1, LOW - .02, LOW + .9, BF)                                   # the areas' railings plinth
    box(m, 18.77, 30.35, 1.9, 8.98, LOW - .02, LOW + .9, BF)

    # the roofs: the main range, the centre bay's cross roof
    gable(m, -22.29, 18.7, -7.0, 5.85, EAVE - .1, RIDGE, SL, along="x")
    gable(m, -7.9, 2.47, 0.0, 7.2, EAVE - .12, RIDGE + .6, SL, along="y")

    # the front and the other faces
    for a, b in ((MAIN[7], MAIN[8]), (MAIN[2], MAIN[3]), (MAIN[0], MAIN[1])):
        face(m, a, b)
    face(m, (-22.39, -1.5), (-31.85, -1.5), 13.6, 35.0)
    face(m, (30.4, 2.0), (18.8, 2.0), 13.6, EAVE - .02)
    face(m, (-31.85, -1.5), (-31.85, -7.0), 12.3, 35.0)
    face(m, (30.4, -7.1), (30.4, 2.0), 12.3, EAVE - .02)
    with wall(m, MAIN[4], MAIN[6]) as w:              # the centre bay: its face bows out up to 9 cm from this line
        opening(m, 0, -.1, 12.4, 3.2, 4.6, "rcm-door", 6, BF, .35)
        for x in (-3.6, 3.6):
            window(m, x, -.1, 13.4, 1.3, 3.0, BF, reveal=.14)
        for z, h in STOREYS[1:]:
            window(m, 0, -.1, z, 3.6, h, BF, arch=6 if z > 30 else 0, reveal=.16)
            for x in (-3.6, 3.6):
                window(m, x, -.1, z, 1.3, h, BF, reveal=.14)
        for z in BANDS:
            box(m, -w / 2 + .02, w / 2 - .02, -.18, .1, z, z + .3, BF)
        box(m, -w / 2 - .02, w / 2 + .02, -.3, .2, EAVE - .4, EAVE + .05, BF)
    # the shaped gables: the centre bay's and two on each recessed range
    flemish(m, MAIN[4], MAIN[6], EAVE - .05, 41.0, -.12)
    for x0, x1, (a, b) in ((-20.2, -14.2, (MAIN[7], MAIN[8])), (-13.8, -8.8, (MAIN[7], MAIN[8])),
                           (3.4, 9.4, (MAIN[2], MAIN[3])), (9.8, 15.8, (MAIN[2], MAIN[3]))):
        flemish(m, on(a, b, x1), on(a, b, x0), EAVE + .02, 39.0)

    # the octagonal corner turrets with open belvederes and lead ogee spirelets
    for tx, ty in TURRETS:
        lathe(m, tx, ty, [(g0 + .1, 1.9), (36.6, 1.9)], BR, 8)
        for z in BANDS + (36.3,):
            lathe(m, tx, ty, [(z + .04, 2.02), (z + .34, 2.02)], BF, 8)
        lathe(m, tx, ty, [(36.55, 1.8), (39.4, 1.8)], BF, 8)
        corner = [(tx + 1.8 * math.cos(math.pi / 8 + k * math.pi / 4), ty + 1.8 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
        for k in range(8):
            with wall(m, corner[k], corner[(k + 1) % 8]):
                opening(m, 0, -.01, 37.0, .8, 2.0, "rcm-door", 4, BF, .1)
        lathe(m, tx, ty, [(39.35, 2.05), (39.7, 2.05), (40.5, 1.75), (41.3, 1.0), (41.7, .55)], LD, 8)
        lathe(m, tx, ty, [(41.65, .5), (47.1, .07)], LD, 8)
        lathe(m, tx, ty, [(47.05, .09), (47.3, .16), (47.8, .02)], "rcm-gilt", 6)
    return m


if __name__ == "__main__":
    run(sys.modules[__name__])
