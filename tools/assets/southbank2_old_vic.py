"""The Old Vic, The Cut and Waterloo Road (Rudolph Cabanel, 1816-18; rebuilt by J. T. Robinson 1871, front remodelled 1880 and 1983;
Grade II*, NHLE 1068710): a cream stucco front under an open pediment over a colonnade, and long brick flanks of giant arcading.

python tools/assets/build_assets.py southbank2_old_vic

Survey (lm164_southbank2_survey.json, OSM way 23486376). The plan is built in a frame turned -52 degrees (u along the Waterloo Road
flank towards the stage end, south-east; v towards Webber Street), the bearing of the outline's long south-west side. The front faces
north-west onto the junction of The Cut and Waterloo Road (the roads in the chunks: The Cut passes 5 m off the colonnade, Waterloo
Road 10 m off the south-west flank, Webber Street 5 m off the north-east one). EA LiDAR DSM on a 1.5 m grid in that frame (the ground
is 3.0-3.5 m OD): the colonnade's canopy over the outline's front lobe at 8.4-9; the stucco front and the auditorium behind it at
17-20, the pediment's crown at 21.6; the fly tower (u -3..14, v -9.5..7) at 22.8-23.8 with roof vents to 24.8, the DSM top; the stage
end behind it at 20-22. Storey heights, bay counts (the list entry's eleven bays to Waterloo Road), the arcading's proportions and
the colours are stylised from the list entry's text and Commons photographs. The light well and the yard strip the DSM shows inside
the north-east side are roofed over. No lettering: the theatre's name on the frieze, the canopy's show board and the royal arms'
detail are left out (the arms are a plain block on the pediment).

Lane rule: everything stands on or inside the OSM outline (the colonnade on the outline's front lobe); only the cornices (0.12-0.25 m
from 17 m OD), the roundels (0.05 m) and the blank frieze panel (0.06 m) stand proud, all far above the roads.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _southbank import at, offset, run, stack, turn

NAME = "old-vic"
INSCRIPTIONS = {}
TOPS = {}
PALETTE = {"ov-stucco": "dccfb6", "ov-trim": "e6dac4", "ov-panel": "ebe1cf", "ov-brick": "7a5243", "ov-pilaster": "8c5e4b",
           "ov-cornice": "9a6a55", "ov-tower": "734c3e", "ov-band": "d6c8ae", "ov-plinth": "6e4a3c", "ov-roof": "8c8380",
           "ov-arms": "c29a4a", "ov-glass": "33414e"}
SURVEY = json.loads((Path(__file__).resolve().parent / "lm164_southbank2_survey.json").read_text(encoding="utf-8"))
UV = turn(-52)
F = lambda c: (c, False)
GLASS = ("ov-glass", True)
ROOF = F("ov-roof")
FRONT_DEPTH = 4.4   # the stucco front block's return along each flank


def edge(a, b):
    """A wall from a to b (survey frame, a CCW ring's order): its length and (s along, w inward) -> (x, y)."""
    length = math.dist(a, b)
    d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    return length, lambda s, w: (a[0] + d[0] * s - d[1] * w, a[1] + d[1] * s + d[0] * w)


def block(m, P, s0, s1, w0, w1, z0, z1, fin, top=None):
    ring = [P(s0, w0), P(s1, w0), P(s1, w1), P(s0, w1)]
    stack(m, [at(ring, z0), at(ring, z1)], [fin], fin, top or fin)


def plate(m, P, poly, w0, w1, color, glass=False):
    """A polygon in the wall's (s, z) plane, w0..w1 deep."""
    from city_landmarks import solid
    solid(m, [[(*P(s, w), z) for s, z in poly] for w in (w0, w1)], color, glass)


def arc(s0, s1, zs, n, up=True):
    """The semicircle over s0..s1 springing at zs, from s0 to s1 (up=False: from s1 to s0)."""
    r, c = (s1 - s0) / 2, (s0 + s1) / 2
    pts = [(c - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return pts if up else pts[::-1]


def spandrel(m, P, s0, s1, zs, zt, w0, w1, color, n=8):
    """The wall over a round-headed opening: s0..s1 wide, springing at zs, up to zt."""
    plate(m, P, [(s0, zt)] + arc(s0, s1, zs, n) + [(s1, zt)], w0, w1, color)


def pane(m, P, s0, s1, z0, zs, w0, w1, n=6):
    """A round-headed pane: z0 up to the springing zs, then a semicircle."""
    plate(m, P, [(s0, z0), (s1, z0)] + arc(s0, s1, zs, n, up=False), w0, w1, "ov-glass", True)


def flank(m, P, s0, s1, bays, dz=0.0):
    """Brick giant arcading: pilasters on the outline, round arches springing at 12.9 m OD over a recess 0.35 m deep with a
    round-headed window low and high in each bay, rendered roundels over the pilasters."""
    pw = .9
    pitch = (s1 - s0 - pw) / bays
    for k in range(bays + 1):
        a = s0 + k * pitch
        block(m, P, a, a + pw, 0, .38, 2.41 + dz, 17.02 + dz, F("ov-pilaster"))
        disc = [(a + pw / 2 + .45 * math.cos(math.tau * (j + .5) / 8), 15.75 + .45 * math.sin(math.tau * (j + .5) / 8)) for j in range(8)]
        plate(m, P, disc, -.05, .06, "ov-band")
        if k == bays:
            break
        l, r = a + pw - .01, a + pitch + .01
        spandrel(m, P, l, r, 12.9, 17.01, .04, .372, "ov-brick")
        c = (l + r) / 2
        pane(m, P, c - .7, c + .7, 4.3, 6.2, .31, .37)
        pane(m, P, c - .8, c + .8, 9.1, 11.5, .31, .37)


def stucco(m, P, s0, s1, centres, dz=0.0, w_ground=1.4, w_first=1.6, w_attic=1.0):
    """The front's stucco orders: piers between the ground-floor openings, the tall first-floor windows and the round-headed attic
    windows, with the panes 0.3 m behind the piers' faces."""
    def piers(width, z0, z1):
        edges = [s0] + [x for c in centres for x in (c - width / 2, c + width / 2)] + [s1]
        for a, b in zip(edges[::2], edges[1::2]):
            block(m, P, a, b, 0, .38, z0 + dz, z1 + dz, F("ov-stucco"))
    piers(w_ground, 3.95, 7.52)
    piers(w_first, 8.38, 13.12)
    piers(w_attic, 14.73, 17.035)
    for c in centres:
        block(m, P, c - w_ground / 2 - .02, c + w_ground / 2 + .02, .29, .345, 3.9, 6.9, GLASS)
        block(m, P, c - w_first / 2 - .02, c + w_first / 2 + .02, .29, .345, 8.6, 12.9, GLASS)
        block(m, P, c - w_first / 2 - .1, c + w_first / 2 + .1, -.04, .2, 8.36, 8.6, F("ov-trim"))   # the sill
        spandrel(m, P, c - w_attic / 2 - .01, c + w_attic / 2 + .01, 16.0, 17.01, .04, .372, "ov-stucco", n=6)
        block(m, P, c - w_attic / 2 - .02, c + w_attic / 2 + .02, .29, .345, 14.95, 16.6, GLASS)


def pediment(m, P, length):
    """The open pediment over the front: each rake broken by a round notch, the flat crown carrying the arms."""
    mid, base, slope, r = length / 2, 17.88, .41, .8
    rake = lambda s: base + slope * min(s, length - s)

    def notch(c):   # walked from c + r to c - r, dipping into the tympanum
        z = rake(c)
        return [(c + r, rake(c + r))] + [(c + r * math.cos(math.pi * k / 6), z - r * math.sin(math.pi * k / 6))
                                         for k in range(7)] + [(c - r, rake(c - r))]
    poly = [(0.0, base), (length, base)] + notch(length - 3.65)
    poly += [(mid + .95, rake(mid + .95)), (mid - .95, rake(mid - .95))] + notch(3.65)
    plate(m, P, poly, -.12, .9, "ov-trim")
    crown = rake(mid - .95)
    block(m, P, mid - .7, mid + .7, .1, .75, crown - .05, crown + 1.05, F("ov-arms"))


def build(p):
    from urban import KitMesh
    m = KitMesh()
    foot = p["ground_min"] - .3
    q = [UV(u, v) for u, v in [(-28.61, -11.09), (28.81, -11.1), (23.03, 16.41), (-27.69, 5.98)]]   # the outline less the front lobe
    sw, back, ne, front = (edge(q[i], q[(i + 1) % 4]) for i in range(4))
    psw, pne = sw[1](FRONT_DEPTH, 0), ne[1](ne[0] - FRONT_DEPTH, 0)
    ring_f = [q[0], psw, pne, q[3]]           # the stucco front block
    ring_b = [psw, q[1], q[2], pne]           # the brick body behind it
    # The cores, the plinth, the bands, the cornices and the parapets: rings over the outline.
    stack(m, [at(offset(q, .35), foot), at(offset(q, .35), 18.28)], [F("ov-brick")], F("ov-plinth"), ROOF)
    stack(m, [at(offset(ring_f, .33), foot - .01), at(offset(ring_f, .33), 18.3)], [F("ov-stucco")], F("ov-plinth"), ROOF)
    stack(m, [at(offset(q, .02), foot - .02), at(offset(q, .02), 4.0)], [F("ov-plinth")], F("ov-plinth"), F("ov-plinth"))
    stack(m, [at(offset(ring_b, .03), 7.9), at(offset(ring_b, .03), 8.35)], [F("ov-band")], F("ov-band"), F("ov-band"))
    stack(m, [at(offset(ring_f, .005), 7.5), at(offset(ring_f, .005), 8.39)], [F("ov-trim")], F("ov-trim"), F("ov-trim"))
    stack(m, [at(offset(ring_f, .012), 13.1), at(offset(ring_f, .012), 14.75)], [F("ov-stucco")], F("ov-stucco"), F("ov-stucco"))
    stack(m, [at(offset(ring_b, -.14), 16.98), at(offset(ring_b, -.14), 17.55)], [F("ov-cornice")], F("ov-cornice"), F("ov-cornice"))
    stack(m, [at(offset(ring_b, .012), 17.53), at(offset(ring_b, .012), 18.62)], [F("ov-brick")], F("ov-brick"), ROOF)
    stack(m, [at(offset(ring_f, -.25), 17.0), at(offset(ring_f, -.12), 17.35), at(offset(ring_f, -.12), 17.62)],
          [F("ov-trim"), F("ov-trim")], F("ov-stucco"), F("ov-trim"))
    stack(m, [at(offset(ring_f, .05), 17.58), at(offset(ring_f, .05), 18.32)], [F("ov-stucco")], F("ov-stucco"), ROOF)
    # The fronts: stucco on the front and its returns, brick arcading on the flanks and the stage end.
    flank(m, sw[1], FRONT_DEPTH + .01, sw[0] - .011, 11)
    flank(m, ne[1], .011, ne[0] - FRONT_DEPTH - .01, 10)
    flank(m, back[1], .011, back[0] - .011, 6, dz=.004)
    stucco(m, sw[1], .011, FRONT_DEPTH + .02, [2.2], dz=.005)
    stucco(m, ne[1], ne[0] - FRONT_DEPTH - .02, ne[0] - .011, [ne[0] - 2.2], dz=.005)
    fl, fp = front
    centres = [fl / 2 + (k - 2) * 3.2 for k in range(5)]
    stucco(m, fp, .011, fl - .011, centres)
    block(m, fp, 1.6, fl - 1.6, -.06, .05, 13.35, 14.5, F("ov-panel"))   # the frieze, its name left out
    pediment(m, fp, fl)
    # The colonnade on the outline's front lobe: a canopy on six columns, and the corner bay with its niche on the south-west.
    lobe = [UV(u, v) for u, v in [(-27.9, 3.08), (-31.47, 3.25), (-32.18, -8.13), (-27.9, -8.24)]]
    stack(m, [at(lobe, 7.4), at(lobe, 8.0), at(offset(lobe, .1), 8.0), at(offset(lobe, .1), 8.63)],
          [F("ov-trim"), F("ov-stucco"), F("ov-trim")], F("ov-stucco"), ROOF)
    cl, cp = edge(UV(-31.47, 3.25), UV(-32.18, -8.13))
    for k in range(6):
        x, y = cp(.5 + k * (cl - 1.0) / 5, .45)
        m.lathe(x, y, [(foot, .3), (3.9, .3), (3.9, .22), (7.1, .2), (7.1, .3), (7.42, .3)], "ov-trim", sides=8)
    bay = [UV(u, v) for u, v in [(-27.9, -11.06), (-27.9, -8.3), (-29.45, -8.3), (-29.5, -10.18), (-28.61, -11.06)]]
    stack(m, [at(bay, foot - .015), at(bay, 8.0), at(offset(bay, -.08), 8.0), at(offset(bay, -.08), 8.72)],
          [F("ov-stucco"), F("ov-trim"), F("ov-trim")], F("ov-plinth"), F("ov-trim"))
    nl, nichep = edge(UV(-29.45, -8.3), UV(-29.5, -10.18))
    block(m, nichep, .35, nl - .35, -.04, .1, 4.6, 7.6, F("ov-panel"))
    # The stage end over the roof, the fly tower and its roof vents.
    stage = [UV(u, v) for u, v in [(14.0, -11.1), (28.81, -11.1), (23.03, 16.41), (14.0, 14.55)]]
    stack(m, [at(offset(stage, .1), 18.5), at(offset(stage, .1), 21.2)], [F("ov-brick")], F("ov-brick"), ROOF)
    fly = [UV(u, v) for u, v in [(-3.0, -9.5), (14.3, -9.5), (14.3, 7.2), (-3.0, 7.2)]]
    stack(m, [at(fly, 18.45), at(fly, 21.4), at(offset(fly, -.08), 21.4), at(offset(fly, -.08), 21.8), at(fly, 21.8),
              at(fly, 23.25)], [F("ov-tower"), F("ov-cornice"), F("ov-cornice"), F("ov-cornice"), F("ov-tower")],
          F("ov-tower"), ROOF)
    stack(m, [at(offset(fly, -.12), 23.2), at(offset(fly, -.12), 23.9)], [F("ov-cornice")], F("ov-cornice"), ROOF)
    for u, v in ((-1.0, -2.0), (12.0, -6.5)):
        vent = [UV(u + a, v + b) for a, b in ((-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8))]
        stack(m, [at(vent, 23.8), at(vent, 24.7)], [F("ov-tower")], F("ov-tower"), ROOF)
    return m


if __name__ == "__main__":
    run(NAME, build, palette=PALETTE, survey=SURVEY)
