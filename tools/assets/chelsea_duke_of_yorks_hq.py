"""The Duke of York's Headquarters, King's Road, Chelsea: the former Royal Military Asylum (John Sanders, 1801; Historic England
1266717, Grade II*), now an art gallery. No gallery or regimental name is lettered.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/chelsea_duke_of_yorks_hq.py

From the list entry: yellow brick, three storeys, thirteen windows wide with the wing ends three windows wide; a stone pedimented
portico of four Roman Doric columns; a stone cornice and blocking course; a balustrade band at first-floor level; arched recessed
ground-floor windows and gauged flat arches over the upper ones. The look-only Wikimedia Commons photographs "Duke of York's
Headquarters, Chelsea - geograph.org.uk - 8274815.jpg", "SaatchiGallery.jpg" and "West Face of the Duke of York's Headquarters,
Chelsea (01).jpg" show the giant columns rising the full three storeys to an entablature and pediment that stand over the
cornice, the pale band with balustrade panels under the first-floor windows, the hipped slate roof and its brick chimney stacks.

Survey (lm162_chelsea_survey.json "duke-of-yorks-hq", OSM way 5317958, the survey frame x east, y north): the long front faces
south-west over the lawn (the outline's edges 0, 2 and 4); the 6.2 m projection on edge 2 is the portico, built open with its
columns, so the main range's wall runs straight behind it. The rear range to the north-east (outline vertices 7 to 18) is lower.
Heights from the EA LiDAR: the lawn at 6.8 m OD, the blocking course about 16 m over it, the rear range's eaves about 20 m OD; the
DSM top (26.7 m OD) is the pediment's apex. Storey heights and the bay rhythm are scaled from the photographs.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _chelsea_kit import balustrade, edges, hip, main, ring_solid, row, section_slab, window

NAME = "duke-of-yorks-hq"
G = 6.8                                  # the lawn in front, m OD
BK, ST, SH = "c-stock", "c-portland", "c-portland-shade"
TOP = G + 15.75                          # the blocking course's top


def storeys(m, L, ground=True, pitch=3.5):
    """The three storeys of an elevation in civic.wall's frame (negative y outward): arched ground windows set in the brick, a
    balustrade panel under each first-floor sash, shorter sashes over it."""
    for c in row(L, pitch, 1.3):
        if ground:
            window(m, c, G + .9, 1.35, 3.1, arch=6, trim="c-stock-dark", reveal=.1, y=.2)
        balustrade(m, c - .8, c + .8, G + 5.42, .8, ST, y=-.06, depth=.16, pitch=.27)
        window(m, c, G + 6.35, 1.3, 2.9, reveal=.12)
        m.box(c, -.06, G + 9.27, 1.7, .2, .3, "c-stock-dark")        # the gauged flat arch
        window(m, c, G + 10.7, 1.2, 2.1, reveal=.12)
        m.box(c, -.06, G + 12.82, 1.6, .2, .28, "c-stock-dark")


def portico(m, L, depth):
    """Four giant Roman Doric columns on a stepped podium under an entablature and pediment, in the frame of the portico's front edge
    (x along it, y inward to the main wall `depth` behind)."""
    from city_landmarks import lathe
    h = L / 2
    for k, (top, s) in enumerate(((G + .22, 0), (G + .42, .45), (G + .62, .9))):     # two steps up to the podium
        m.box(0, (depth + s) / 2 + .02 + .03 * k, G - .5 - .02 * k, L - .4 - .02 * k, depth - s, top - G + .5 + .02 * k, ST)
    for x in (-h + 1.6, -h + 1.6 + (L - 3.2) / 3, h - 1.6 - (L - 3.2) / 3, h - 1.6):
        m.box(x, 1.6, G + .6, 1.75, 1.75, .45, ST)                                   # plinth
        lathe(m, x, 1.6, [(G + 1.0, .74), (G + 1.3, .72), (G + 13.4, .6), (G + 13.55, .7), (G + 13.75, .78)], ST, 14)
        m.box(x, 1.6, G + 13.74, 1.8, 1.8, .38, ST)                                  # abacus
    m.box(0, depth / 2 + .1, G + 14.1, L - .2, depth + .4, 1.0, ST)                  # architrave and frieze
    m.box(0, depth / 2 + .05, G + 15.08, L + .1, depth + .7, .45, SH)               # cornice
    section_slab(m, [(-h - .05, G + 15.5), (h + .05, G + 15.5), (0, G + 19.6)], -.3, depth + 1.5, ST)
    section_slab(m, [(-h - .1, G + 15.6), (h + .1, G + 15.6), (0, G + 19.72)], .3, depth + 1.4, "c-slate")   # its roof behind the raking cornice
    section_slab(m, [(-h + 1.0, G + 15.75), (h - 1.0, G + 15.75), (0, G + 19.0)], -.36, -.29, SH)   # the tympanum
    section_slab(m, [(-1.1, G + 15.9), (1.1, G + 15.9), (1.3, G + 16.9), (0, G + 17.9), (-1.3, G + 16.9)], -.42, -.35, ST)   # the arms, uncarved


def build(m, p):
    from civic import wall
    o = [tuple(v) for v in p["outline"]]
    assert len(o) == 22, len(o)
    base = p["ground_min"] - .3
    main_ring = [o[i] for i in (0, 1, 4, 5, 6, 7, 18, 19, 20, 21)]   # the portico (vertices 2, 3) stands open in front of it
    # the rear range: its two vertices on the main range's back wall pulled 0.4 m into it, so the two masses share no vertex
    back = (.77, .64)
    rear = [o[7]] + o[8:18] + [o[18]]
    rear[0] = (rear[0][0] - .4 * back[0], rear[0][1] - .4 * back[1])
    rear[-1] = (rear[-1][0] - .4 * back[0], rear[-1][1] - .4 * back[1])

    ring_solid(m, main_ring, base, G + 5.0, BK, -.2)                    # the ground storey, 0.2 m inside the outline
    ring_solid(m, main_ring, G + 4.9, TOP - .05, BK)
    ring_solid(m, main_ring, base - .05, G + .3, "c-stock-dark", -.12)  # plinth
    ring_solid(m, main_ring, G + 4.6, G + 5.42, ST, .1)                 # the pale band at first-floor level
    ring_solid(m, main_ring, G + 14.45, G + 15.05, ST, .32)             # cornice
    ring_solid(m, main_ring, G + 15.04, TOP, ST, .06)                   # blocking course
    hip(m, main_ring, TOP - .03, 25.6, 9.6, "c-slate")
    ring_solid(m, rear, base - .02, 19.8, BK)
    ring_solid(m, rear, 19.4, 19.85, ST, .2)
    hip(m, o[11:15], 19.79, 22.4, 5.5, "c-slate")             # over the rear block itself, not its narrow neck

    for i, a, b in edges(main_ring):
        with wall(m, a, b) as L:
            if i == 1:          # behind the portico: the doorway and its windows
                window(m, 0, G + .6, 2.2, 3.8, arch=6, trim=ST, reveal=.1, y=.2)
                for c in (-4.6, -2.3, 2.3, 4.6):
                    window(m, c, G + .9, 1.35, 3.1, arch=6, trim="c-stock-dark", reveal=.1, y=.2)
                storeys(m, L, ground=False, pitch=2.3)
            elif L > 9:
                storeys(m, L)
    for i, a, b in edges(rear):
        if i in (0, len(rear) - 1):
            continue
        with wall(m, a, b) as L:
            for c in row(L, 3.4, 1.2):
                window(m, c, p["ground"] - 1.0, 1.2, 2.6, arch=6, trim="c-stock-dark", reveal=.12)
                window(m, c, p["ground"] + 3.6, 1.2, 2.6, reveal=.12)
                window(m, c, p["ground"] + 7.6, 1.1, 2.0, reveal=.12)
    a, b = o[2], o[3]
    depth = .74 * (a[0] - o[1][0]) * -1 + .67 * (a[1] - o[1][1]) * -1        # the portico's front from the main wall, along its normal
    with wall(m, a, b) as L:
        portico(m, L, depth)
    # brick chimney stacks along the main range's ridge
    ends = [((o[21][0] + o[0][0]) / 2, (o[21][1] + o[0][1]) / 2), ((o[5][0] + o[6][0]) / 2, (o[5][1] + o[6][1]) / 2)]
    ang = math.atan2(ends[1][1] - ends[0][1], ends[1][0] - ends[0][0])
    from city_landmarks import obox
    for t in (.12, .3, .7, .88):
        x, y = ends[0][0] + (ends[1][0] - ends[0][0]) * t, ends[0][1] + (ends[1][1] - ends[0][1]) * t
        obox(m, x, y, 1.3, .55, 24.4, 26.5, ang, "c-red-brick-dark")
        obox(m, x, y, 1.4, .65, 26.5, 26.72, ang, ST)


if __name__ == "__main__":
    main(NAME, build)
