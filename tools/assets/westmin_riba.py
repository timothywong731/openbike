"""RIBA, 66 Portland Place (George Grey Wornum, 1932-34; OSM way 110753809, "Royal Institute of British Architects"). Historic England
list entry 1227026, "The Royal Institute of British Architects", grade II* (listed 1970).

python tools/assets/build_assets.py westmin_riba

Survey (lm163_westmin_survey.json "riba", run with --route inner-circle, bearing 252.4: +y faces Portland Place, the front; +x is
north, so -x is the long side on Weymouth Street and +x the party wall with No 68). The front's outline edge runs at y 19.8-20.3 and
the Weymouth Street edge at x -15.4 to -16.1, so the walls stand at y 19.7 and x -15.3. The EA LiDAR DSM and DTM (m OD) on 2 and 4 m
grids, read in that frame:
- the ground 24.5-25.4 (ground_min 24.48), rising to 26-27.5 along the Weymouth Street edge;
- the front block, x -15..17 from y 8 to the front, and the range along Weymouth Street, 4 m deep, at 47.5-49;
- the set-back attic storey at 54.2: a band behind the front (y 8-14) and a spine along the Weymouth range (x -11..0) to the back,
  with a taller stair block at its south-east corner (54.5-56) and roof plant to 57.0 (the DSM top);
- the rear: a middle range x 0..5 at 43.6, and a low court roof x 5..17 at 32 (the halls' roofs behind the front).
Composition from the look-only Wikimedia Commons photographs "RIBA 66 Portland Place.jpg" (Oxyman, CC BY 2.5) and "Royal
Institute of British Architects, 66 Portland Place - geograph.org.uk - 606671.jpg" (CC BY-SA 2.0): a plain Portland stone block over a
rusticated ground storey, with a thin cornice and the attic set back behind it. On the front, the tall recessed window of bronze
glazing bars over the bronze entrance doors, between two slender free-standing columns carrying figures (James Woodford's; stylised
robed figures here) and a tall relief figure on the wall above; few, small, deep-set square windows in the flanks. Along Weymouth
Street, tall first-floor windows under a long iron balcony, relief figures between the second-floor windows, and a railing along the
attic. Storey heights, bay counts and every figure are stylised; the left flank's window columns and the rear walls are guesses.
No lettering, no inscriptions.

Lane rule: below 2.3 m everything stands inside the outline (the columns and steps stand in the entrance recess); the cornice
projects 0.35 m at 47 m.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _westmin import GLASS, door, feat, plinth, rect, run, window   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "riba"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"rb-stone": "ddd3be", "rb-shade": "c9bea7", "rb-rust": "d3c8b1", "rb-roof": "a7a2a4", "rb-iron": "5a524e",
          "rb-bronze": "5e4c3a"}
STONE, SHADE, RUST, ROOF, IRON, BRONZE = FINISH
E, N, W, S = 0.0, 1.5707963, 3.1415927, -1.5707963
F0 = 25.3                     # the floor: Portland Place's pavement
FY = 19.7                     # the front's face
WX = -15.3                    # the Weymouth Street face
RECESS = (-6.6, 2.6, 18.3)    # the entrance bay, set back from the face: x0, x1, its wall
WIN = (-4.4, .4, 17.7)        # the tall window's recess within it: x0, x1, its back wall
CX = -2.0                     # the entrance's axis
TOP = 47.8                    # the main block's top, under the cornice
RUSTIC = F0 + 4.8             # the rusticated ground storey's top


def figure(m, x, y, z, h):
    """A stylised standing robed figure: robe, shoulders, head."""
    lathe(m, x, y, [(z, .3 * h / 2), (z + .5 * h, .26 * h / 2), (z + .8 * h, .2 * h / 2), (z + .84 * h, .1 * h / 2)], STONE, 8)
    lathe(m, x, y, [(z + .83 * h, .07 * h / 2), (z + .9 * h, .11 * h / 2), (z + h, .06 * h / 2)], STONE, 6)   # the head


def relief(m, o, ang, z, h):
    """A tall low-relief figure on a wall: a robe tapering to the feet, the shoulders and a head, each standing proud."""
    feat(m, o, ang, [(-.18 * h, z), (.18 * h, z), (.2 * h, z + .62 * h), (.14 * h, z + .8 * h), (-.14 * h, z + .8 * h),
                     (-.2 * h, z + .62 * h)], -.05, .14, STONE)
    feat(m, o, ang, [(-.07 * h, z + .79 * h), (.07 * h, z + .79 * h), (.08 * h, z + .9 * h), (0, z + h), (-.08 * h, z + .9 * h)],
         -.05, .18, STONE)


def rustication(m, o, ang, a0, a1, face, k, holes=()):
    """The ground storey's horizontal joints: thin shade strips standing just proud of the rusticated face, broken round the
    ground windows (holes: their centres along the wall)."""
    cuts = [a0] + [c for h in sorted(holes) if a0 < h < a1 for c in (h - .9, h + .9)] + [a1]
    for j in range(1, 8):
        z = F0 + .6 * j + .01 * k
        for b0, b1 in zip(cuts[::2], cuts[1::2]):
            if b1 - b0 > .1:
                feat(m, o, ang, rect(b0, b1, z - .04, z + .04), face - .03, face + .025, SHADE)


def bay(m, rusticated, wall, ang, tall=True):
    """One column of the stone front's windows: a deep-set ground window in the rustication (on its face), then on the wall a
    tall first-floor window (or a short one), a second-floor window and a small top window."""
    win = dict(frame=SHADE, fw=.18, proud=.1, depth=.18)
    window(m, rusticated, ang, 1.3, F0 + 1.3, F0 + 3.7, "square", **win)
    if tall:
        window(m, wall, ang, 1.5, F0 + 6.0, F0 + 11.0, "square", lights=3, **win)
    else:
        window(m, wall, ang, 1.2, F0 + 6.6, F0 + 9.0, "square", **win)
    window(m, wall, ang, 1.3, F0 + 12.6, F0 + 15.0, "square", lights=2, **win)
    window(m, wall, ang, 1.0, F0 + 18.0, F0 + 19.5, "square", **win)


def railing(m, p0, p1, z, h=1.0, pitch=.5):
    """An iron railing from p0 to p1 (x, y) standing on z: a rail, a bottom bar and balusters."""
    (x0, y0), (x1, y1) = p0, p1
    m.beam((x0, y0, z + h), (x1, y1, z + h), .04, IRON, 4)
    m.beam((x0, y0, z + .12), (x1, y1, z + .12), .025, IRON, 4)
    n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 / pitch))
    for k in range(n + 1):
        t = k / n
        m.beam((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z + .01), (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z + h - .02), .018, IRON, 3)


def build(p):
    m = KitMesh()
    plinth(m, p["outline"], p["ground_min"] - .3, F0, SHADE)            # the base meets the lowest ground (24.48 m OD)
    z0 = F0 - .1
    rx0, rx1, ry = RECESS
    wx0, wx1, wy = WIN
    # ---- masses: x0, x1, y0, y1, top (bottoms staggered so no two share a plane) ----
    for k, (x0, x1, y0, y1, top) in enumerate((
            (WX, 17.1, 8.0, wy, TOP),                                  # the front block, behind the entrance
            (WX + .02, -11.1, -23.1, 8.1, TOP - .01),                  # the range along Weymouth Street
            (-11.2, 17.0, 8.2, 14.0, 54.2),                            # the attic band behind the front
            (-11.15, -.5, -14.5, 8.3, 54.15),                          # the attic spine
            (-11.1, -5.5, -23.05, -14.4, 55.0),                        # the stair block
            (-.6, 5.4, -15.5, 8.25, 43.8),                             # the middle range
            (-8.2, 4.6, -21.2, -14.3, 35.0),                           # the low rear range
            (5.3, 16.7, -16.3, 8.15, 32.2),                            # the halls' low roof
            (-6.2, -2.4, -13.0, 1.8, 57.0),                            # roof plant, the DSM top
            (6.0, 9.5, 10.5, 13.5, 56.5))):                            # the box on the attic band
        box(m, x0, x1, y0, y1, z0 - .02 * k, top, STONE if top > 36 else SHADE)
    # the front's two flanks and the stone over the recess, standing forward to the face
    box(m, WX + .04, rx0, ry - .05, FY, z0 - .3, TOP + .02, STONE)
    box(m, rx1, 17.08, ry - .05, FY, z0 - .32, TOP + .01, STONE)
    box(m, rx0 - .05, rx1 + .05, ry - .05, FY - .01, F0 + 14.9, TOP + .015, STONE)
    for k, (a, b) in enumerate(((rx0 - .03, wx0), (wx1, rx1 + .03))):       # the entrance bay's walls beside the window
        box(m, a, b, wy - .05, ry, z0 - .42 - .01 * k, TOP + .005 + .002 * k, STONE)
    box(m, wx0 - .05, wx1 + .05, wy - .05, ry + .02, F0 + 14.65, F0 + 14.95, STONE)   # the lintel over the window
    # the rusticated ground storey, standing 8 cm proud of both faces
    box(m, WX + .05, rx0 - .03, FY - .1, FY + .08, z0 - .34, RUSTIC, RUST)
    box(m, rx1 + .03, 17.05, FY - .1, FY + .08, z0 - .36, RUSTIC + .01, RUST)
    box(m, WX - .08, WX + .1, -23.0, FY + .04, z0 - .38, RUSTIC + .02, RUST)
    xs = (-10.0, 6.0, 10.6, 13.8)                                       # the front's window columns
    ys = [-19.5 + 3.0 * k for k in range(12)]                          # Weymouth Street's
    for k, (a0, a1) in enumerate(((-rx0 + .05, -WX - .1), (-17.0, -rx1 - .05))):
        rustication(m, (0, FY), N, a0, a1, .08, k, [-x for x in xs])
    rustication(m, (WX, 0), W, -FY + .02, 22.9, .08, 2, [-y for y in ys])
    # the cornice and its coping: one L-shaped slab over the front block and the Weymouth range
    ring = [(WX - .35, -23.0), (-11.0, -23.0), (-11.0, 8.4), (17.14, 8.4), (17.14, FY + .35), (WX - .35, FY + .35)]
    plinth(m, ring, TOP - .45, TOP + .1, SHADE)
    # ---- the front ----
    for x in xs:
        bay(m, (x, FY + .08), (x, FY), N, tall=x in (-10.0, 6.0))
    # the entrance: bronze doors up two steps, the tall window of bronze glazing bars over them
    for k, (y1, z1) in enumerate(((FY - .05, F0 + .15), (FY - .4, F0 + .3))):
        box(m, rx0 + .01 + .01 * k, rx1 - .01 - .01 * k, wy - .1 - .03 * k, y1, z0 - .45 - .01 * k, z1, SHADE)
    door(m, (CX, wy), N, 4.0, F0 + .3, F0 + 4.6, "square", SHADE, leaf=BRONZE)
    window(m, (CX, wy), N, 4.2, F0 + 5.4, F0 + 14.4, "square", SHADE, fw=.2, proud=.1, depth=.12, sill=False)
    for j in range(1, 8):                                              # mullions
        a = -2.1 + 4.2 * j / 8
        feat(m, (CX, wy), N, rect(a - .05, a + .05, F0 + 5.4, F0 + 14.4), -.02, .09, BRONZE)
    for j in range(1, 7):                                              # transoms
        z = F0 + 5.4 + 9.0 * j / 7
        feat(m, (CX, wy), N, rect(-2.1, 2.1, z - .04, z + .04), -.035, .07, BRONZE)
    box(m, wx0 + .02, wx1 - .02, wy - .2, wy + .3, F0 + 4.65, F0 + 5.35, SHADE)   # the band between doors and window
    # the two free-standing columns and their figures
    for x in ((rx0 + wx0) / 2, (wx1 + rx1) / 2):
        lathe(m, x, 18.85, [(F0 + .29, .42), (F0 + .6, .42), (F0 + .6, .34), (F0 + 8.6, .3), (F0 + 8.6, .4), (F0 + 8.9, .4)], STONE, 12)
        figure(m, x, 18.85, F0 + 8.88, 2.1)
    relief(m, (CX, FY), N, F0 + 15.6, 5.0)                            # the tall relief figure over the window
    # ---- Weymouth Street: rusticated ground storey, tall first-floor windows under a balcony, relief figures, small windows ----
    for y in ys:
        bay(m, (WX - .08, y), (WX, y), W)
    railing(m, (WX - .33, -21.0), (WX - .33, 6.2), F0 + 11.6)
    box(m, WX - .4, WX + .05, -21.1, 6.3, F0 + 11.3, F0 + 11.6, SHADE)   # the balcony slab
    for y in ys[1:-1:2]:
        relief(m, (WX, y + 1.5), W, F0 + 12.3, 3.0)
    # ---- the attic (plain to the front): windows on its Weymouth face, a railing along the cornice, copings ----
    for y in range(-13, 8, 3):
        window(m, (-11.15, y), W, 1.1, TOP + .8, TOP + 3.0, "square", SHADE, fw=.14, proud=.08, depth=.12)
    railing(m, (WX - .2, -22.6), (WX - .2, 7.6), TOP + .1)
    box(m, -11.35, 17.05, 7.9, 14.15, 54.1, 54.45, SHADE)               # the attic's coping
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
