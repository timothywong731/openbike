"""The Royal Court Theatre, east side of Sloane Square (Walter Emden with Bertie Crewe, 1888; Historic England 1226628, Grade II).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/chelsea_royal_court_theatre.py

From the list entry: red brick with stone dressings and a painted ground floor, four storeys in three main bays; a pedimented centre
with applied Corinthian columns to the upper floor; richly carved cambered (segmental) pediments over the outer bays; round-headed
windows on the first and top floors; a balustraded parapet. Look-only Wikimedia Commons photographs ("1226628 II Royal Court Theatre,
Sloane Square Kensington and Chelsea London 20250611 0001.jpg", "Royal Court Theatre 2025-08-21.jpg") fix the bay rhythm: the cream
ground floor with its central doors, two arched windows in stone frames in each outer bay and three in the centre on the first floor,
pairs of square-headed windows on the second, a carved frieze, oval oculi over the outer pediments and three arched lights between
columns in the centre under the pediment; a slate mansard behind. The pediment's carved name is a theatre name, so it is left plain.

Survey (lm162_chelsea_survey.json "royal-court-theatre", OSM way 147249460): the front is the outline's first edge, on the square
(its ground at 6.2 m OD, the DTM in front); the DSM puts the parapet about 16.5 m over it and the roofs at 24.5-25 m OD. The ground
falls to 3.1 m OD at the back, so the walls start there. The storey heights are scaled from the photographs to those heights.
Everything stands on the outline; bands and the front's dressings stand at most 0.35 m proud, all of it above 4 m.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _chelsea_kit import arc, balustrade, edges, hip, main, oculus, ring_solid, row, section_slab, simplify, window

NAME = "royal-court-theatre"
G = 6.2                       # the square in front, m OD
TOP = G + 16.5                # the parapet's top
BR, ST, SH, PT = "c-red-brick", "c-portland", "c-portland-shade", "c-stucco"


def front(m, L):
    """The Sloane Square front in civic.wall's frame: x from the north end (-L/2) to the south (+L/2), negative y out to the square."""
    h = L / 2
    # Painted ground floor: a stucco skin, pilasters, the doors in the centre and a window pair in each outer bay
    # (below 2.3 m nothing stands outside the outline: the ground storey's face is 0.12 m behind it, its dressings reach it)
    m.box(0, .17, G - 1.0, L - .44, .1, 5.12, PT)
    for x in (-h + .45, -2.75, 2.75, h - .45, -5.45, 5.45):
        m.box(x, .07, G - .3, .5, .14, 4.4, PT)
    for c in (-6.75, -4.15, 4.15, 6.75):
        window(m, c, G + .9, 1.3, 2.7, trim=PT, reveal=.1, y=.12)
    window(m, 0, G + .25, 3.6, 3.3, trim=PT, reveal=.1, y=.12)      # the glazed doors
    # First floor: arched windows in stone frames, three in the centre, two in each outer bay
    for c in (-6.4, -4.4, 4.4, 6.4, -1.55, 0, 1.55):
        window(m, c, G + 5.3, 1.25, 2.9, arch=6, reveal=.18)
    for x in (-2.65, 2.65):                                   # stone piers between the bays
        m.box(x, -.05, G + 4.6, .45, .2, 4.0, ST)
    # Second floor: pairs of square-headed windows with stone heads
    for c in (-6.2, -4.6, 4.6, 6.2, -1.5, 0, 1.5):
        window(m, c, G + 9.35, 1.0, 1.7, reveal=.15)
        m.box(c, -.1, G + 11.07, 1.4, .24, .2, ST)
    m.box(0, -.12, G + 11.7, L - .1, .28, .7, SH)             # the carved frieze
    # Outer bays: carved cambered pediments on the cornice, oval oculi in the brick attic above
    for c in (-5.45, 5.45):
        section_slab(m, [(c - 2.55, G + 12.7), (c + 2.55, G + 12.7)] + arc(c, G + 10.2, 3.6, 0.785, 2.356, 8)[1:-1], -.3, .1, ST)
        section_slab(m, [(c - 2.15, G + 12.85)] + [(c + 2.15, G + 12.85)] + arc(c, G + 10.2, 3.2, 0.9, 2.24, 6)[1:-1], -.34, -.29, SH)
        oculus(m, c, G + 14.85, 1.7, 1.05)
    # Centre: three arched lights between four Corinthian columns over a balustrade, then the entablature and the pediment
    balustrade(m, -2.6, 2.6, G + 12.5, .75, ST, y=-.28, depth=.2)
    for c in (-1.6, 0, 1.6):
        window(m, c, G + 13.3, 1.0, 2.2, arch=6, reveal=.12)
    from city_landmarks import lathe
    for x in (-2.4, -.8, .8, 2.4):
        lathe(m, x, -.3, [(G + 12.53, .22), (G + 12.75, .22), (G + 12.8, .17), (G + 15.35, .15), (G + 15.4, .21), (G + 15.7, .23)], ST, 8)
    m.box(0, -.22, G + 15.7, 5.6, .55, .75, ST)
    section_slab(m, [(-2.95, G + 16.45), (2.95, G + 16.45), (0, G + 18.3)], -.32, .3, ST)
    section_slab(m, [(-2.5, G + 16.6), (2.5, G + 16.6), (0, G + 17.95)], -.36, -.31, SH)
    # Balustraded parapet over the outer bays, with end and bay piers capped in stone
    for x0, x1 in ((-h + .55, -2.95), (2.95, h - .55)):
        balustrade(m, x0, x1, TOP - .85, .85, ST, y=-.1)
    for x in (-h + .3, -2.85, 2.85, h - .3):
        m.box(x, -.08, TOP - 1.0, .55, .4, 1.25, BR)
        m.box(x, -.08, TOP + .25, .7, .52, .22, ST)


def side(m, L, storeys):
    """A plain brick return: square-headed windows in stone surrounds, a storey per (sill height over G, height)."""
    for c in row(L, 3.2, 1.2):
        for z, hgt in storeys:
            window(m, c, G + z, 1.1, hgt, reveal=.12)


def build(m, p):
    from civic import wall
    ring = simplify(p["outline"], .6)
    base = p["ground_min"] - .3
    ring_solid(m, ring, base, G + 4.0, BR, -.2)                  # the ground storey, 0.2 m inside the outline (the lane rule)
    ring_solid(m, ring, G + 3.9, TOP - .9, BR)                   # the brick body over it
    ring_solid(m, ring, base - .05, G + .4, ST, -.14)                  # plinth
    ring_solid(m, ring, G + 4.15, G + 4.55, ST, .25)             # ground-floor cornice
    ring_solid(m, ring, G + 8.62, G + 8.92, ST, .14)             # first-floor band
    ring_solid(m, ring, G + 12.4, G + 12.72, ST, .3)             # main cornice over the frieze
    ring_solid(m, ring, TOP - .95, TOP - .83, ST, .16)           # parapet string
    hip(m, simplify(ring, 1.2), TOP - .93, 24.6, 1.4, "c-slate")  # the slate mansard behind the parapet
    for i, a, b in edges(ring):
        with wall(m, a, b) as L:
            if i == 0:
                front(m, L)
            elif i == 1 and L > 6:                               # the south return, seen from the square
                side(m, L, [(5.3, 2.6), (9.35, 1.7), (13.3, 1.9)])
            elif L > 8:
                side(m, L, [(5.3, 2.4), (9.35, 1.7)])


if __name__ == "__main__":
    main(NAME, build)
