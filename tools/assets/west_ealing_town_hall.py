"""Ealing Town Hall, New Broadway (Charles Jones, 1888; extended 1930; Historic England 1358791, Grade II). No lettering or arms.

python tools/assets/build_assets.py west_ealing_town_hall

From the list entry: neo-Gothic, asymmetrical, faced in ragstone under a slate roof; generally two storeys, with a three-storey
gabled entrance and a three-storey hipped centre bay; an off-centre tower with lancet windows, setting back and ending in a
spirelet; and a heavy octagonally towered entrance to the right, added in 1930. The palette matches christ-the-saviour-ealing,
the ragstone church a little west along the Broadway (_ealing_christ_the_saviour_ealing.py: its rag, Bath stone dressings and
slate).

Survey (lm163_west_survey.json "ealing-town-hall", OSM way 26748711, run with --route ealing-broadway-trafalgar-square). In the
frame used here (AZ) u runs east along the Broadway front and v north, away from it; the front is the outline's south edge,
v = -19. The EA LiDAR DSM on a 2.5 m grid, over the 29.4 m OD ground (the DTM rises about 2 m to the back), gives: the front range's
ridge at about 16.5 m; the tower at u -6.5, v -16 with its top at 31 m (60.4 m OD); a block behind the front near u 0 rising to
19 m (the hipped centre bay); a hall at the back left whose ridge runs east-west at 21 m; low single-storey ranges behind the
middle at about 8-9 m; and, to the right (u 20 to 33.6), the 1930 range with its ridge running back at 18.5 m. Window and gable
detail beyond the list entry is from general knowledge of the building: no photograph, Street View or 3D Tiles was used. Lane
rule: everything stands inside the outline, and only eaves and hood moulds (above 2.3 m) come forward of the walls, by 0.3 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _west_kit import hip, lancet, main   # noqa: E402

NAME = "ealing-town-hall"
AZ = 14.7
G = 29.37                                  # survey ground_min, m OD
RAG, BATH, SLATE, DOOR = "w-rag", "w-bath", "w-slate-dark", "c-door"
VF = -18.62                                # the front walls' face (0.3 m inside the outline's front edge)
U0, U1 = -35.45, 33.35                     # the outline's west and east ends, inside them
TOWER = (-8.8, -4.2, -18.75, -14.15)       # u0, u1, v0, v1


BASES = iter(G - .3 - .011 * k for k in range(20))   # each block's foot a little lower than the last: no shared bottom planes


def walls(m, u0, u1, v0, v1, z1, color=RAG):
    from city_landmarks import box
    box(m, u0, u1, v0, v1, next(BASES), z1, color)


def pitched_x(m, u0, u1, v0, v1, ze, zr, ov=.3):
    """A slate roof whose ridge runs along u over the walls u0..u1, v0..v1 (eaves at ze), its rag gable ends 2 cm inside the walls'
    ends; the roof is a 0.3 m chevron slab whose underside runs 5 cm under the gable's slopes."""
    from city_landmarks import slab_x
    vm, s = (v0 + v1) / 2, (zr - .15 - ze) / ((v1 - v0) / 2)
    slab_x(m, [(v0, ze - .02), (v1, ze - .02), (vm, zr - .15)], u0 + .02, u1 - .02, RAG)
    lo = ze - .05 - s * ov
    slab_x(m, [(v0 - ov, lo), (vm, zr - .2), (v1 + ov, lo), (v1 + ov, lo + .3), (vm, zr + .1), (v0 - ov, lo + .3)],
           u0 - .15, u1 + .15, SLATE)


def pitched_y(m, v0, v1, u0, u1, ze, zr, ov=.3, front_ov=.25):
    """The same with the ridge along v (a gable to the front at v0)."""
    from city_landmarks import slab_y
    um, s = (u0 + u1) / 2, (zr - .15 - ze) / ((u1 - u0) / 2)
    slab_y(m, [(u0, ze - .02), (u1, ze - .02), (um, zr - .15)], v0 + .02, v1 - .02, RAG)
    lo = ze - .05 - s * ov
    slab_y(m, [(u0 - ov, lo), (um, zr - .2), (u1 + ov, lo), (u1 + ov, lo + .3), (um, zr + .1), (u0 - ov, lo + .3)],
           v0 - front_ov, v1 + .1, SLATE)


def front(m, u0, u1, z_rows, y=0.0, door=None):
    """Pairs of lancets along the front between u0 and u1, a string course over each storey, a doorway at u = door."""
    face(m, (u0, VF + y), (u1, VF + y), z_rows, None if door is None else door - (u0 + u1) / 2)


def face(m, a, b, z_rows, door=None):
    """The same along any wall a -> b (outside to its right), the doorway at x = door from the wall's middle."""
    from civic import wall
    with wall(m, a, b) as L:
        n = max(1, int((L - 1.6) // 3.3))
        for k in range(n):
            x = -L / 2 + .8 + (L - 1.6) * (k + .5) / n
            if door is not None and abs(x - door) < 1.6:
                continue
            for z, h in z_rows:
                for dx in (-.42, .42):
                    lancet(m, x + dx, z, .66, h, trim=BATH, reveal=.12)
        for z, h in z_rows:
            m.box(0, -.06, z + h + .25, L - .3, .14, .16, BATH)                 # string course over each storey
        if door is not None:
            lancet(m, door, G + .02, 2.0, 3.6, trim=BATH, reveal=.1)
            m.finishes[-1] = (DOOR, False)


def tower(m):
    from city_landmarks import box, solid
    u0, u1, v0, v1 = TOWER
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    box(m, u0, u1, v0, v1, G - .45, G + 12.0, RAG)
    for z0, z1, h in ((G + 11.9, G + 17.6, .3), (G + 17.5, G + 21.2, .55)):     # stages setting back
        box(m, u0 + h, u1 - h, v0 + h, v1 - h, z0, z1, RAG)
    box(m, u0 - .08, u1 + .08, v0 - .08, v1 + .08, G + 11.75, G + 12.1, BATH)    # string at the first set-back
    box(m, u0 + .15, u1 - .15, v0 + .15, v1 - .15, G + 17.4, G + 17.7, BATH)
    box(m, u0 + .35, u1 - .35, v0 + .35, v1 - .35, G + 21.1, G + 21.45, BATH)    # the belfry's cornice
    # the lancets: two tall ones to the belfry and one to the middle stage, on each face
    from civic import wall
    ring = [(u0 + .55, v0 + .55), (u1 - .55, v0 + .55), (u1 - .55, v1 - .55), (u0 + .55, v1 - .55)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        with wall(m, a, b):
            for dx in (-.65, .65):
                lancet(m, dx, G + 18.0, .6, 2.6, trim=BATH, reveal=.1)
    ring = [(u0 + .3, v0 + .3), (u1 - .3, v0 + .3), (u1 - .3, v1 - .3), (u0 + .3, v1 - .3)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        with wall(m, a, b):
            lancet(m, 0, G + 13.4, .7, 3.0, trim=BATH, reveal=.1)
    # the spirelet: a slate pyramid from a little over the belfry's cornice to the DSM top, and a finial
    w = (u1 - u0) / 2 - .45                    # inside the belfry's cornice
    solid(m, [[(cu - w, cv - w, G + 21.4), (cu + w, cv - w, G + 21.4), (cu + w, cv + w, G + 21.4), (cu - w, cv + w, G + 21.4)],
              [(cu - .12, cv - .12, G + 30.4), (cu + .12, cv - .12, G + 30.4), (cu + .12, cv + .12, G + 30.4),
               (cu - .12, cv + .12, G + 30.4)]], SLATE)
    m.beam((cu, cv, G + 30.3), (cu, cv, G + 31.05), .06, "c-iron", 4)


def build(m, p, ring):
    from city_landmarks import lathe
    ze = G + 11.5
    # the front range of 1888, two storeys, from the west end to the 1930 range
    walls(m, U0, 20.2, VF, -11.4, ze + .05)
    pitched_x(m, U0, 20.2, VF, -11.4, ze, G + 16.5, ov=.25)
    front(m, U0, -24.6, [(G + 1.3, 3.0), (G + 6.0, 3.6)])
    front(m, -16.4, TOWER[0] - .1, [(G + 1.3, 3.0), (G + 6.0, 3.6)])
    front(m, TOWER[1] + .1, -3.4, [(G + 1.3, 3.0), (G + 6.0, 3.6)])
    front(m, 4.4, 20.2, [(G + 1.3, 3.0), (G + 6.0, 3.6)])
    # the three-storey gabled entrance, its gable to the Broadway, standing 0.25 m forward of the range
    walls(m, -24.4, -16.6, VF - .2, -12.0, G + 14.05)
    pitched_y(m, VF - .2, -12.0, -24.4, -16.6, G + 14.0, G + 18.6, front_ov=.05)
    front(m, -24.4, -16.6, [(G + 5.4, 3.2), (G + 9.8, 3.0)], y=-.2, door=-20.5)
    # the three-storey hipped centre bay, running back to the block the DSM shows behind the front
    walls(m, -3.2, 4.2, VF - .2, -3.9, G + 14.55)
    hip(m, [(-3.4, VF - .28), (4.4, VF - .28), (4.4, -3.7), (-3.4, -3.7)], G + 14.5, G + 19.0, 2.6, SLATE)
    front(m, -3.2, 4.2, [(G + 1.3, 3.0), (G + 5.6, 3.2), (G + 10.0, 2.8)], y=-.2)
    tower(m)
    # behind: the link at the west, the hall at the back left, the low ranges behind the middle
    walls(m, U0 + .03, -11.9, -11.5, 2.2, G + 11.0)
    walls(m, U0 + .06, -11.85, 2.1, 15.35, G + 14.05)
    pitched_x(m, U0 + .06, -11.85, 2.1, 15.35, G + 14.0, G + 21.0, ov=.2)
    walls(m, -11.95, 20.3, -11.6, 20.45, G + 9.0)
    # the 1930 range to the right, its ridge running back, and its heavy octagonal entrance tower at the front corner
    walls(m, 20.1, U1, VF + .04, 20.4, G + 14.05)
    pitched_y(m, VF + .04, 20.4, 20.1, U1, G + 14.0, G + 18.5, ov=.15, front_ov=.2)
    front(m, 20.1, 27.6, [(G + 1.3, 3.0), (G + 6.0, 3.6)], y=.04)
    ap = 2.55 * math.cos(math.pi / 8)                                       # the octagon's apothem: its front flat stands 0.27 m
    face(m, (U1, VF + 1.0), (U1, 20.4), [(G + 1.6, 3.0), (G + 6.4, 3.6)])          # the 1930 range's long east side
    face(m, (U0, -11.4), (U0, VF), [(G + 1.3, 3.0), (G + 6.0, 3.6)])              # the west end of the front range
    face(m, (U0 + .06, 15.35), (U0 + .06, 2.1), [(G + 2.2, 3.4), (G + 7.2, 4.2)])  # and of the hall behind it
    face(m, (-11.85, 15.35), (U0 + .06, 15.35), [(G + 3.0, 3.0), (G + 7.6, 4.0)])  # the hall's back
    cu, cv = 30.6, -18.86 + ap                                               # forward of the range, on the outline's line
    lathe(m, cu, cv, [(G - .5, 2.55), (G + 16.2, 2.55)], RAG, 8)
    lathe(m, cu, cv, [(G + 16.1, 2.8), (G + 16.5, 2.8)], BATH, 8)
    for k in range(8):                                                       # its battlements
        a = math.pi / 8 + k * math.pi / 4
        from city_landmarks import obox
        obox(m, cu + 2.45 * math.cos(a), cv + 2.45 * math.sin(a), .5, .25, G + 16.45, G + 17.3, a + math.pi / 2, RAG)
    from civic import wall
    with wall(m, (cu - 1.05, cv - ap), (cu + 1.05, cv - ap)):
        lancet(m, 0, G + .02, 1.6, 3.4, trim=BATH, reveal=.04)
        m.finishes[-1] = (DOOR, False)
        for z in (G + 5.5, G + 10.0):
            lancet(m, 0, z, .7, 2.8, trim=BATH, reveal=.12)


if __name__ == "__main__":
    main(NAME, build, AZ)
