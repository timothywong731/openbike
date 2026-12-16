"""Temple Bar, Paternoster Square (1670-72, attributed to Joshua Marshall and Thomas Knight with Wren; statues by John Bushnell;
re-erected here 2004; Historic England 1393844, grade I; OSM way 100684524).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityarch_temple_bar.py

The City's last gateway, in Portland stone, between St Paul's Churchyard and Paternoster Square. The list entry (read through
britishlistedbuildings.co.uk, which mirrors it): two identical facades, each in two orders. The lower storey is rusticated, with
Tuscan pilasters and no entablature, round the central segmental carriage arch (scroll keystone) and the two semicircular pedestrian
arches (plain keystones). The upper storey, over the carriage arch only, has three bays between Corinthian pilasters: a round-headed
window in a lugged surround with a cartouche in the middle (the royal arms to the south, St George's cross to the north), and a
statue in a niche over a plain panel each side (Charles I and Charles II to the south, James I and Anne of Denmark to the north).
Over it a dentil cornice and a segmental pediment with a plain tablet and cornucopiae. Big volutes over the pedestrian arches frame
the upper storey; beasts flank them on the parapet (griffins to the north, the lion and the unicorn to the south). The ends have an
oculus each.

Built in the gate's own frame: u along the OSM outline's long axis, v across it (+v grid north when north_v is 1), z metres OD,
then turned into the survey frame (lm164_cityarch_survey.json; the outline is the OSM way's, which a footway runs through, so no chunk
holds it and nothing is replaced: heritage.json sites it as the cenotaph). Heights: the ground 16.4-16.8 m OD (DTM), the gate's
body 13-14 m over it in the EA 1 m DSM (the DSM is patchy over the gate, and its survey top, 31.7 m OD, is Juxon House's parapet
next door), so the pediment's lead apex is set at 13.9 m (30.3 m OD). Storey heights, the arches' spans and the bay widths are
guessed from look-only Wikimedia Commons photographs ("1393844 I TEMPLE BAR, ST PAUL'S CHURCHYARD London 20250615 0001.jpg" and
"... 0002.jpg"). The statues and beasts are stylised forms. No lettering.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityarch_kit import arc, arcaded, axis, band_arch, box, circle, figure, lathe, north_v, run, slab_v, solid, to_uv, turn   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "temple-bar"
FINISH = {"tb-stone": "d6cab2", "tb-shade": "c2b59c", "tb-niche": "a89b84", "tb-lead": "9a98a2", "tb-cut": "cdc0a7",
          "tb-glass": "3a4651"}
STONE, SHADE, NICHE, LEAD, CUT, GLASS = FINISH
TOP_H = 13.9   # the pediment's lead apex over the lowest ground (the DSM's 13-14 m over the body)


def rings(m, levels, color):
    """A box-like solid through (z, half-u, half-v) levels."""
    solid(m, [[(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)] for z, a, b in levels], color)


def beast(m, x, y, z, facing, kind):
    """A beast sitting up on its haunches, looking out (facing, radians): a griffin, a lion or a unicorn, stylised."""
    c, s = math.cos(facing), math.sin(facing)
    at = lambda f, l, dz=0.0: (x + f * c - l * s, y + f * s + l * c, z + dz)
    from city_landmarks import obox
    obox(m, *at(-.12, 0)[:2], .3, .27, z, z + .42, facing, STONE)                       # the haunches
    m.beam(at(-.12, 0, .3), at(.12, 0, .95), .21, STONE, 6, tip=.17)                   # the chest, upright
    for side in (1, -1):
        m.beam(at(.16, side * .12, .7), at(.26, side * .12, .02), .06, STONE, 5)        # the forelegs
    obox(m, *at(.22, 0)[:2], .17, .13, z + .92, z + 1.2, facing, STONE)                 # the head
    obox(m, *at(.41, 0)[:2], .07, .08, z + .96, z + 1.1, facing, STONE)                 # the muzzle or beak
    if kind == "griffin":
        for side in (1, -1):
            solid(m, [[at(-.3, side * .1, .55), at(.05, side * .1, .8), at(-.25, side * .1, 1.45)],
                      [at(-.3, side * .16, .55), at(.05, side * .16, .8), at(-.25, side * .16, 1.45)]], STONE)
    elif kind == "lion":
        lathe(m, *at(.15, 0)[:2], [(z + .82, .2), (z + 1.05, .26), (z + 1.25, .17)], STONE, 8)    # the mane
    else:
        m.beam(at(.3, 0, 1.15), at(.55, 0, 1.45), .035, STONE, 4, tip=.01)             # the horn


def volute(g):
    """The scroll over a pedestrian arch, in (u, z) on the +u side: a roll at its foot, a concave sweep up the upper storey's side
    and a small scroll at its head."""
    pts = [(4.0, g + 6.72), (5.85, g + 6.72)]
    pts += [(5.3 + .58 * math.cos(math.radians(a)), g + 7.32 + .58 * math.sin(math.radians(a))) for a in range(-40, 126, 15)]
    p0, p1, p2 = pts[-1], (4.75, g + 9.0), (4.4, g + 10.45)
    pts += [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1])
            for t in (.2, .4, .6, .8)]
    pts += [(4.33 + .26 * math.cos(math.radians(a)), g + 10.7 + .26 * math.sin(math.radians(a))) for a in range(-75, 181, 32)]
    return pts + [(4.0, g + 10.7)]


def build(p):
    th = axis(p)
    uv = to_uv([tuple(q) for q in p["outline"]], th)
    cu, cv = sum(q[0] for q in uv) / len(uv), sum(q[1] for q in uv) / len(uv)
    HL = max(abs(q[0] - cu) for q in uv) - .15
    HD = max(abs(q[1] - cv) for q in uv) - .15
    nv, g = north_v(p, th), p["ground_min"]
    m = KitMesh()
    z0 = g - .3
    # ---- the lower storey: the three arches through the rusticated mass, its channelled courses, arch rings and pilasters ----
    side_a, side_zs, side_za = (4.0, 5.45), g + 2.45, g + 3.175
    arches = [(-5.45, -4.0, side_zs, side_za), (-2.3, 2.3, g + 3.6, g + 5.0), (4.0, 5.45, side_zs, side_za)]
    slab_v(m, arcaded(-HL, HL, z0, g + 6.32, arches, 10), -HD, HD, STONE)
    for s in (1, -1):
        for k in range(10):
            za, zb = g + .35 + .56 * k, g + .35 + .56 * k + .5
            cuts = sorted((a - .5, b + .5) for a, b, zs, cr in arches if za < cr + .5)
            u = -HL + .04
            for a, b in cuts + [(HL - .04, HL)]:
                if a - u > .05:
                    box(m, u, a, *sorted((s * (HD - .02), s * (HD + .035))), za, zb, STONE)
                u = max(u, b)
            for e in (1, -1) if s > 0 else ():   # the ends' courses
                box(m, *sorted((e * (HL - .03), e * (HL + .035))), -HD + .05, HD - .05, za, zb, STONE)
        for a, b, zs, cr in arches:
            slab_v(m, band_arch(a - .02, b + .02, zs, cr + .02, .45, 10), s * (HD - .035), s * (HD + .07), CUT)
            w, hi = (.32, .85) if b - a > 3 else (.17, .55)
            box(m, -w + (a + b) / 2, w + (a + b) / 2, *sorted((s * (HD - .045), s * (HD + (.2 if w > .2 else .13)))), cr - .12, cr + hi, CUT)
        for c in (-3.15, 3.15, -(HL - .32), HL - .32):
            box(m, c - .3, c + .3, *sorted((s * (HD - .05), s * (HD + .12))), z0 + .25, g + 6.0, STONE)
            box(m, c - .35, c + .35, *sorted((s * (HD - .06), s * (HD + .14))), z0 + .22, g + .4, CUT)
            box(m, c - .37, c + .37, *sorted((s * (HD - .07), s * (HD + .19))), g + 5.98, g + 6.33, CUT)
    rings(m, [(g + 6.3, HL + .02, HD + .02), (g + 6.5, HL + .12, HD + .12), (g + 6.75, HL + .12, HD + .12)], CUT)
    # ---- the upper storey: its base, the core, a facade slab each side with the window and the two niches, the pilasters ----
    box(m, -4.1, 4.1, -2.36, 2.36, g + 6.72, g + 7.8, STONE)
    box(m, -4.06, 4.06, -1.99, 1.99, g + 7.78, g + 11.38, STONE)
    niches = [(-3.27, -2.13, g + 9.75, g + 10.32), (2.13, 3.27, g + 9.75, g + 10.32)]
    window = (-.8, .8, g + 9.8, g + 10.6)
    for s in (1, -1):
        north = s == nv
        slab_v(m, arcaded(-4.09, 4.09, g + 7.79, g + 11.4, niches + [window], 8), s * 1.95, s * 2.34, STONE)
        a, b, zs, cr = window
        slab_v(m, [(a + .01, g + 7.81)] + arc(a + .01, b - .01, zs, cr - .01, 8) + [(b - .01, g + 7.81)], s * 1.985, s * 2.003, GLASS, True)
        slab_v(m, band_arch(a - .02, b + .02, zs, cr + .02, .22, 8, foot=zs - g - 7.83), s * 2.3, s * 2.42, CUT)
        box(m, -.2, .2, *sorted((s * 2.28, s * 2.48)), cr - .05, cr + .55, CUT)                      # the keystone
        # the cartouche over the window's foot: the royal arms (a crowned shield) to the south, St George's cross to the north
        box(m, -.42, .42, *sorted((s * 2.3, s * 2.56)), g + 7.85, g + 8.95, CUT)
        if north:
            box(m, -.07, .07, *sorted((s * 2.5, s * 2.6)), g + 8.0, g + 8.8, STONE)
            box(m, -.34, .34, *sorted((s * 2.5, s * 2.59)), g + 8.33, g + 8.47, STONE)
        else:
            lathe(m, 0, s * 2.43, [(g + 8.93, .2), (g + 9.08, .25), (g + 9.3, .12)], CUT, 6)
        for k, (a, b, zs, cr) in enumerate(niches):
            c = (a + b) / 2
            slab_v(m, [(a + .01, g + 7.81)] + arc(a + .01, b - .01, zs, cr - .01, 8) + [(b - .01, g + 7.81)], s * 1.985, s * 2.0, NICHE)
            slab_v(m, band_arch(a - .02, b + .02, zs, cr + .02, .14, 8), s * 2.3, s * 2.4, CUT)
            box(m, c - .5, c + .5, *sorted((s * 2.34, s * 2.42)), g + 6.95, g + 7.6, CUT)                   # the panel under it
            box(m, c - .62, c + .62, *sorted((s * 2.3, s * 2.5)), g + 7.66, g + 7.86, CUT)                  # its sill
            figure(m, c, s * 2.13, g + 7.85, 1.85, STONE, s * math.pi / 2, crown=CUT, staff=(k == 0) != north)
        for c in (-3.84, -1.35, 1.35, 3.84):
            box(m, c - .29, c + .29, *sorted((s * 2.3, s * 2.47)), g + 7.78, g + 8.0, CUT)
            box(m, c - .23, c + .23, *sorted((s * 2.3, s * 2.44)), g + 7.99, g + 10.86, STONE)
            box(m, c - .27, c + .27, *sorted((s * 2.3, s * 2.49)), g + 10.85, g + 11.06, CUT)
            box(m, c - .31, c + .31, *sorted((s * 2.3, s * 2.53)), g + 11.05, g + 11.31, CUT)
    for e in (1, -1):   # the ends' oculi
        slab = lambda pts, u0, u1, col, sh=False: solid(m, [[(u0, v, z) for v, z in pts], [(u1, v, z) for v, z in pts]], col, sh)
        slab(circle(0, g + 9.5, .62, 12), e * 4.04, e * 4.1, CUT)
        slab(circle(0, g + 9.5, .45, 12), e * 4.05, e * 4.112, GLASS, True)
    # ---- the entablature, the dentil cornice and the segmental pediment with its lead cap; the tablet and cornucopiae ----
    rings(m, [(g + 11.3, 4.16, 2.4), (g + 11.7, 4.16, 2.4)], STONE)
    rings(m, [(g + 11.68, 4.18, 2.42), (g + 11.9, 4.36, 2.6), (g + 12.05, 4.36, 2.6)], CUT)
    apex = g + TOP_H - .28
    slab_v(m, arc(-4.25, 4.25, g + 12.0, apex - .03, 14), -2.38, 2.38, STONE)
    slab_v(m, band_arch(-4.22, 4.22, g + 12.0, apex - .06, .25, 14), -2.6, 2.6, CUT)
    slab_v(m, band_arch(-4.4, 4.4, g + 12.04, apex + .15, .1, 14), -2.56, 2.56, LEAD)
    for s in (1, -1):
        box(m, -.95, .95, *sorted((s * 2.36, s * 2.44)), g + 12.25, g + 13.0, CUT)
        for e in (1, -1):
            m.beam((e * 1.05, s * 2.42, g + 12.32), (e * 2.65, s * 2.42, g + 12.72), .16, CUT, 6, tip=.05)
    # ---- the volutes over the pedestrian arches, and the beasts on the parapet beside them ----
    for e in (1, -1):
        prof = [(e * u, z) for u, z in volute(g)]
        for s in (1, -1):
            slab_v(m, prof, s * 1.75, s * 2.28, STONE)
            box(m, e * 6.15 - .36, e * 6.15 + .36, *sorted((s * 1.4, s * 2.12)), g + 6.73, g + 7.15, CUT)
            kind = "griffin" if s == nv else ("lion" if e > 0 else "unicorn")
            beast(m, e * 6.15, s * 1.76, g + 7.14, s * math.pi / 2, kind)
    turn(m, th)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
