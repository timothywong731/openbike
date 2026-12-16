"""The Port of London Authority building, 10 Trinity Square (Sir Edwin Cooper, 1912-22; OSM way 1020011, now a hotel). Historic
England list entry 1079138, "Port of London Authority Building", grade II.

python tools/assets/build_assets.py tower_port_of_london_authority

Survey (lm163_tower_survey.json "port-of-london-authority", bearing 190.3: +y faces Byward Street and the royal-exchange ride). The
OSM outline is a near square turned 18.7 degrees from the frame, so the model is built in that axis frame (u along the long fronts,
v across; +v is Trinity Square to the south, -u Seething Lane's side to the east) and turned back. Its south-east corner is canted:
a 31 m chamfer, the entrance front. EA LiDAR DSM on 4, 3 and 2 m grids (m OD; the streets round it 13-14):
- the fronts' cornice and attic at 40, the end pavilions' stone attics at 40-41 and the slated mansard behind at 45-50;
- the canted entrance front at 30-33 for its first 6 m (the portico's balustrade), 38-41 behind it;
- the tower behind the entrance, centred 13 m back on the chamfer's axis: 53-58 over a 14-16 m square, 66-67 over its middle 6-8 m
  (the DSM top 67.4, the stepped top's finial);
- the courtyard in the middle at 20-31 (roofed over at the mansard here: it is not seen from the street).
The list entry gives the composition: Portland stone, four storeys over a basement under a slated mansard, a stone attic on the end
pavilions and the entrance, pairs of Corinthian columns in antis on the pavilions under a deep entablature, the entrance a
tetrastyle portico in antis with a balustrade over its entablature in front of the attic, and a broad tower with Corinthian
pilasters and piers, an arched niche with colossal figure sculpture (Father Thames, after its general descriptions) and a stepped
upper part. Here the tower's stages are: the niche stage with paired pilasters and figure groups at its corners, a colonnaded
stage, and four stepped tiers with a finial. Storey heights, bay pitch, the sculpture and the colonnade are stylised; Father Thames
is a robed standing figure with his right arm outstretched and an oar. No lettering.

Lane rule: every wall stands on the outline, with cornices and the pavilions' engaged columns at most 0.5 m proud and 20 m up; the
portico and its steps stand in a recess inside the chamfer.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _tower import (GLASS, cross, door, feat, giant, grow, loft, place, plinth, rect, run, section, to_uv, turn,   # noqa: E402,F401
                    window)
from city_landmarks import box, lathe, pointed   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "port-of-london-authority"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"pla-stone": "d6cbb3", "pla-shade": "c2b59c", "pla-slate": "897f80", "pla-step": "cfc3ab", "pla-lead": "a9a6ae"}
STONE, SHADE, SLATE, STEP, LEAD = FINISH
TH = math.radians(18.7)          # the outline's long fronts, anticlockwise of the survey frame's x
F0 = 14.3                        # the base course's top: the street is at 13.5-14
CORNICE = 38.3                   # the walls' top, under the cornice
ATTIC = 40.0                     # the attic's top, round the mansard's foot
RECESS = (8.0, 3.5)              # the portico's recess in the chamfer: half width, depth
TC, TW = -13.0, 8.0              # the tower's centre behind the chamfer face, and its half width
# the end pavilions and the two projecting bays beside the entrance, in the axis frame (stone attics over the cornice)
PAVILIONS = (((-39.4, -24.1), (-39.8, -35.6), (-28.2, -36.0), (-28.2, -24.1)),
             ((24.7, -37.2), (35.8, -37.3), (36.1, -26.8), (24.7, -26.8)),
             ((26.8, 27.8), (37.2, 27.8), (37.5, 37.7), (26.9, 38.1)),
             ((-12.3, 34.0), (-0.7, 34.0), (-0.7, 39.6), (-12.3, 40.0)),
             ((-38.7, 3.2), (-34.0, 3.2), (-34.0, 14.9), (-38.4, 14.9)))


def edges(ring):
    """(start, unit direction, outward normal angle, length) for each edge of a CCW ring."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        yield a, d, math.atan2(-d[0], d[1]), L


def range_front(m, a, d, ang, L):
    """A long front: bays of a round-headed ground-floor window and three square windows over it."""
    nb = max(1, round((L - 3) / 3.9))
    for j in range(nb):
        k = 1.5 + (j + .5) * (L - 3) / nb
        o = (a[0] + d[0] * k, a[1] + d[1] * k)
        window(m, o, ang, 1.5, 15.3, 19.0, "round", SHADE, fw=.18, proud=.14, depth=.12, n=2, sill=False)
        window(m, o, ang, 1.6, 21.2, 24.6, "square", SHADE, fw=.18, proud=.12, depth=.12, sill=False)
        window(m, o, ang, 1.6, 26.0, 29.0, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)
        window(m, o, ang, 1.5, 30.4, 33.0, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)


def pavilion_front(m, a, d, ang, L):
    """A pavilion's front: a pair of giant Corinthian columns in antis between pilasters, windows in its three bays."""
    c = (a[0] + d[0] * L / 2, a[1] + d[1] * L / 2)
    nx, ny = math.cos(ang), math.sin(ang)
    half = L / 2 - .9
    for s in (-half, half):
        feat(m, (c[0] + d[0] * s, c[1] + d[1] * s), ang, rect(-.5, .5, 20.3, 34.6), -.1, .22, SHADE)
    for s in (-1.7, 1.7):
        giant(m, c[0] + d[0] * s - nx * .12, c[1] + d[1] * s - ny * .12, 20.3, 34.6, .5, STONE, SHADE)
    for s in (-(half + 1.7) / 2, 0, (half + 1.7) / 2):
        o = (c[0] + d[0] * s, c[1] + d[1] * s)
        window(m, o, ang, 1.4, 15.3, 19.0, "round", SHADE, fw=.18, proud=.14, depth=.12, n=2, sill=False)
        window(m, o, ang, 1.5, 21.4, 25.6, "round" if s == 0 else "square", SHADE, fw=.18, proud=.12, depth=.12, n=2)
        if s == 0:
            window(m, o, ang, 1.4, 27.4, 30.4, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)
    feat(m, c, ang, rect(-half - .6, half + .6, 34.55, 35.1), -.1, .3, SHADE)          # the deep entablature's architrave


def portico(p):
    """The entrance in the chamfer's local frame (x along the chamfer, y out of it, 0 at its face): a tetrastyle portico in antis
    up three steps, its entablature and balustrade, the doorway and windows on the recess's back wall."""
    m = KitMesh()
    w, dep = RECESS
    G = p["ground_min"]
    for k, (t1, z0, z1) in enumerate(((-.05, G - .3, 14.45), (-.35, 14.35, 14.9), (-.65, 14.8, 15.35))):
        box(m, -w - .05 - .01 * k, w + .05 + .01 * k, -dep - .1 - .01 * k, t1, z0, z1, STEP)
    for s in (-4.8, -1.6, 1.6, 4.8):
        giant(m, s, -1.6, 15.32, 29.6, .55, STONE, SHADE, sides=10)
    box(m, -w - .15, w + .15, -dep - .1, -.06, 29.55, 31.7, STONE)                     # architrave and frieze
    box(m, -w - .16, w + .16, -dep - .12, .15, 31.62, 32.02, SHADE)                    # cornice
    box(m, -w + .05, w - .05, -.95, -.12, 31.98, 32.22, SHADE)                         # the balustrade's plinth, dies and rail
    for k in range(int((2 * w - .6) / .6) + 1):
        s = -w + .3 + k * .6
        box(m, s - .08, s + .08, -.65, -.42, 32.2, 32.95, SHADE)
    box(m, -w + .05, w - .05, -.95, -.12, 32.93, 33.15, SHADE)
    door(m, (0, -dep), math.pi / 2, 2.8, 15.35, 21.6, "round", SHADE)
    window(m, (0, -dep), math.pi / 2, 2.4, 23.4, 27.8, "round", SHADE, fw=.2, proud=.12, depth=.12)
    for s in (-3.2, 3.2):
        window(m, (s, -dep), math.pi / 2, 1.2, 16.0, 19.6, "round", SHADE, fw=.16, proud=.1, depth=.1, sill=False)
        window(m, (s, -dep), math.pi / 2, 1.3, 23.4, 26.6, "square", SHADE, fw=.18, proud=.1, depth=.1)
    return m


def thames(m, x, y, z):
    """Father Thames, stylised: a robed standing figure, his right arm thrown out toward the river, an oar in his left hand."""
    lathe(m, x, y, [(z - .02, .95), (z + .7, .9), (z + 2.1, .78), (z + 3.5, .72), (z + 4.1, .8), (z + 4.6, .62), (z + 4.75, .3)],
          STONE, sides=8)
    lathe(m, x, y + .05, [(z + 4.7, .22), (z + 4.85, .33), (z + 5.25, .36), (z + 5.6, .3), (z + 5.85, .12)], STONE, sides=6)
    m.beam((x + .5, y, z + 4.25), (x + 1.75, y + 1.0, z + 4.55), .17, STONE, 4, tip=.13)
    m.beam((x - .55, y, z + 4.2), (x - .95, y + .45, z + 2.7), .16, STONE, 4, tip=.13)
    m.beam((x - 1.0, y + .5, z + .1), (x - 1.0, y + .4, z + 4.7), .08, SHADE, 4)


def tower(m):
    """The tower in the chamfer's local frame, standing on the roof behind the portico (front face at y = TC + TW)."""
    f, b = TC + TW, TC - TW                                         # front and back faces
    nf = f - 2.5                                                    # the niche's back
    box(m, -TW, TW, b, nf + .1, 37.9, 52.0, STONE)                  # the shaft behind the niche
    for s0, s1 in ((-TW, -3.4), (3.4, TW)):
        box(m, s0, s1, nf, f, 37.85, 51.95, STONE)                 # the piers either side of it
    box(m, -3.42, 3.42, nf - .05, f + .05, 37.8, 41.2, STONE)       # the niche's sill
    section(m, [(3.42, 46.9), (3.42, 51.9), (-3.42, 51.9), (-3.42, 46.9)] + pointed(-3.42, 3.42, 46.9, 50.32, 5),
            nf - .02, f, lambda a, z, n: (a, n, z), STONE)          # the arch over it
    box(m, -3.38, 3.38, nf - .12, nf + .08, 41.1, 50.2, SHADE)      # the niche's lining
    box(m, -1.6, 1.6, nf - .05, f - 1.9, 41.15, 41.9, SHADE)        # the statue's pedestal
    thames(m, 0, nf + 1.0, 41.88)
    # paired Corinthian pilasters on the front and the sides, their capitals, and a tall window in each side
    for s0 in (-7.6, -5.0, 4.0, 6.6):
        box(m, s0, s0 + 1.0, f - .05, f + .22, 38.4, 50.3, SHADE)
        box(m, s0 - .1, s0 + 1.1, f - .06, f + .32, 50.25, 50.9, SHADE)
    for sx, ang in ((-TW, math.pi), (TW, 0.0)):
        x0, x1 = sorted((sx - math.copysign(.05, sx), sx + math.copysign(.22, sx)))
        for t0 in (f - 1.6, f - 4.0, b + 3.0, b + .6):
            box(m, x0, x1, t0 - 1.0, t0, 38.4, 50.3, SHADE)
        window(m, (sx, TC), ang, 2.2, 42.5, 49.6, "round", SHADE, fw=.22, proud=.14, depth=.14)
    box(m, -TW - .5, TW + .5, b - .5, f + .5, 51.4, 52.4, SHADE)    # the cornice
    for s in (-TW + .8, TW - .8):                                   # the figure groups at its corners
        for t in (f - .8, b + .8):
            box(m, s - .8, s + .8, t - .8, t + .8, 52.35, 53.4, STONE)
            lathe(m, s, t, [(53.38, .7), (54.4, .62), (55.4, .45), (55.9, .3), (56.2, .1)], STONE, sides=6)
    # the colonnaded stage: a shaded core, corner piers and two columns on each face
    box(m, -4.5, 4.5, TC - 4.5, TC + 4.5, 52.3, 59.7, SHADE)
    for s in (-1, 1):
        for t in (-1, 1):
            box(m, min(s * 4.4, s * 6.0), max(s * 4.4, s * 6.0), TC + min(t * 4.4, t * 6.0), TC + max(t * 4.4, t * 6.0), 52.32,
                59.68, STONE)
    for k in (-1.6, 1.6):
        for x, y in ((k, TC + 5.25), (k, TC - 5.25), (5.25, TC + k), (-5.25, TC + k)):
            giant(m, x, y, 52.38, 59.62, .42, STONE, STONE)
    box(m, -6.2, 6.2, TC - 6.2, TC + 6.2, 59.6, 60.8, STONE)
    box(m, -6.5, 6.5, TC - 6.5, TC + 6.5, 60.75, 61.2, SHADE)
    # the stepped top and its finial (the DSM top, 67.4 m OD)
    for h, z0, z1 in ((5.2, 61.15, 62.4), (4.1, 62.35, 63.6), (3.0, 63.55, 64.8), (1.8, 64.75, 66.0)):
        box(m, -h, h, TC - h, TC + h, z0, z1, STONE)
    lathe(m, 0, TC, [(65.95, .9), (66.3, .9), (66.4, .55), (66.9, .7), (67.15, .4), (67.4, .05)], STONE, sides=8)


def build(p):
    m = KitMesh()
    G = p["ground_min"]
    ring = to_uv(p["outline"], TH)
    # the chamfer: the outline's one long diagonal edge
    i = next(k for k in range(len(ring)) if min(abs(ring[(k + 1) % len(ring)][j] - ring[k][j]) for j in (0, 1)) > 15)
    e1, e2 = ring[i], ring[(i + 1) % len(ring)]
    L = math.dist(e1, e2)
    sd = ((e1[0] - e2[0]) / L, (e1[1] - e2[1]) / L)                # along the chamfer, toward Trinity Square's front
    nd = (-sd[1], sd[0])                                            # out of it
    mid = ((e1[0] + e2[0]) / 2, (e1[1] + e2[1]) / 2)
    loc = lambda s, t: (mid[0] + sd[0] * s + nd[0] * t, mid[1] + sd[1] * s + nd[1] * t)
    w, dep = RECESS
    walls = ring[:i + 1] + [loc(w, 0), loc(w, -dep), loc(-w, -dep), loc(-w, 0)] + ring[i + 1:]

    plinth(m, walls, G - .3, CORNICE, STONE)                        # the base meets the lowest ground (9.2 m OD, the courtyard)
    plinth(m, grow(walls, .16), 13.4, F0, SHADE)                    # the base course
    for k in range(3):                                              # the rusticated ground floor
        plinth(m, grow(walls, .05), 15.0 + k * 1.4, 16.2 + k * 1.4, STONE)
    plinth(m, grow(walls, .14), 20.0, 20.4, SHADE)                  # the first floor's string course
    plinth(m, grow(walls, .1), 34.5, 34.95, SHADE)                  # the entablature's architrave
    plinth(m, grow(walls, .4), 37.3, 38.45, SHADE)                  # the cornice
    plinth(m, grow(walls, -.25), 38.2, ATTIC, STONE)                # the attic
    plinth(m, grow(walls, -.15), 39.9, 40.15, SHADE)                # its coping
    for pav in PAVILIONS:                                           # the pavilions' stone attics
        plinth(m, grow(list(pav), -.12), 38.25, 41.6, STONE)
        plinth(m, grow(list(pav), .1), 41.55, 41.95, SHADE)
    # the slated mansard round the courtyard, notched round the tower (the DSM's 45-50)
    a_far, b_far = (35.2, 36.4), (-37.6, -34.5)
    xa = cross(a_far, (e1[0] - a_far[0], e1[1] - a_far[1]), loc(0, -4.2), sd)
    xb = cross(b_far, (e2[0] - b_far[0], e2[1] - b_far[1]), loc(0, -4.2), sd)
    n = TW + .6
    s_ring = [b_far, (33.9, -34.5), a_far, xa, loc(n, -4.2), loc(n, TC - TW - .6), loc(-n, TC - TW - .6), loc(-n, -4.2), xb]
    loft(m, [[(x, y, ATTIC - .08) for x, y in grow(s_ring, -.6)], [(x, y, 46.6) for x, y in grow(s_ring, -3.0)]], SLATE, LEAD)
    # the fronts
    for a, d, ang, length in edges(ring):
        if length > 20:
            if abs(d[0]) > .5 and abs(d[1]) > .5:
                continue                                            # the chamfer: the portico's
            range_front(m, a, d, ang, length)
        elif 8 < length < 13:
            pavilion_front(m, a, d, ang, length)
    # the chamfer's piers either side of the portico: windows and pilasters
    for s in (-1, 1):
        for x in (w + .9, L / 2 - .9):
            feat(m, loc(s * x, 0), math.atan2(nd[1], nd[0]), rect(-.45, .45, 20.3, 34.6), -.1, .22, SHADE)
        o = loc(s * (w + L / 2) / 2, 0)
        ang = math.atan2(nd[1], nd[0])
        window(m, o, ang, 1.5, 15.3, 19.0, "round", SHADE, fw=.18, proud=.14, depth=.12, n=2, sill=False)
        window(m, o, ang, 1.6, 21.2, 25.4, "round", SHADE, fw=.18, proud=.12, depth=.12, n=2)
        window(m, o, ang, 1.6, 27.0, 30.0, "square", SHADE, fw=.16, proud=.1, depth=.1, sill=False)
    th = math.atan2(sd[1], sd[0])
    sub = portico(p)
    tower(sub)
    place(m, sub, th, *mid)
    turn(m, TH)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
