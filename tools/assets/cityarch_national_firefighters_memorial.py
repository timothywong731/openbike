"""The National Firefighters Memorial, Sermon Lane, south of St Paul's (John W. Mills, after Cyril Demarne's idea; unveiled 1991,
moved here and raised on a taller plinth in 1998; OSM node 441950766, historic=memorial).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/cityarch_national_firefighters_memorial.py

Three bronze firefighters "in action at the height of the Blitz" (Wikipedia, "National Firefighters Memorial"): an officer standing,
pointing ahead with both arms, and two firemen braced together on a hose's branch pipe, on the rubble of a bombed street, all on a
many-sided drum clad in bronze panels of names (the 1998 move raised the plinth "by a little over one meter"). The names are not
lettered: the panels read as plain bronze plates.

OSM maps it as a node, so no chunk holds a footprint and nothing is replaced: heritage.json sites it on the node. Built in the survey
frame (lm164_cityarch_survey.json: x across, y along the bearing, toward St Paul's Churchyard, z metres OD); the figures face +y.
The ground is the DTM (15.2-15.3 m OD); the DSM over the node is flat paving and catches the drum about 2.5 m west of it (17.4 m OD,
2.2 m over the ground), so the drum's top is set at 2.45 m. The drum's 2.7 m width, the twelve sides and the figures' poses and
heights (about 2 m) are guessed from the look-only Wikimedia Commons photograph "National Firefighters Memorial, Cannon Street,
London.JPG". Stylised faceted figures.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cityarch_kit import box, guard, lathe, run   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "national-firefighters-memorial"
FINISH = {"ff-bronze": "59504e", "ff-panel": "4a4846", "ff-strap": "403e3c", "ff-granite": "a9a49a"}
BRONZE, PANEL, STRAP, GRANITE = FINISH
DRUM_R, DRUM_TOP = 1.32, 2.45


class Pose:
    """A figure's frame: at (x, y, z), looking along facing (radians); p(f, l, up) is a point forward, left and up of its feet."""

    def __init__(self, x, y, z, facing):
        self.x, self.y, self.z, self.c, self.s = x, y, z, math.cos(facing), math.sin(facing)

    def p(self, f, l, up):
        return (self.x + f * self.c - l * self.s, self.y + f * self.s + l * self.c, self.z + up)


def head(m, o, at, tilt=0.0):
    """A head and the round steel helmet with its brim, at shoulder point at (f, l, up)."""
    f, l, up = at
    x, y, z = o.p(f + tilt, l, up)
    lathe(m, x, y, [(z, .07), (z + .08, .1), (z + .2, .1), (z + .24, .07)], BRONZE, 6)
    lathe(m, x, y, [(z + .2, .17), (z + .23, .17), (z + .27, .12), (z + .34, .05)], BRONZE, 8)


def officer(m, o):
    """Standing, legs apart, the tunic to the knee, the right arm flung up ahead and the left pointing forward."""
    for side, fwd in ((1, .12), (-1, -.1)):
        m.beam(o.p(0, side * .1, .9), o.p(fwd, side * .2, .08), .095, BRONZE, 6, tip=.08)
        box(m, *sorted((o.p(fwd - .08, side * .2, 0)[0], o.p(fwd + .16, side * .2, 0)[0])),
            *sorted((o.p(fwd, side * .2 - .07, 0)[1], o.p(fwd, side * .2 + .07, 0)[1])), o.z - .02, o.z + .1, BRONZE)
    x, y, _ = o.p(0, 0, 0)
    lathe(m, x, y, [(o.z + .62, .25), (o.z + .95, .22), (o.z + 1.2, .2), (o.z + 1.48, .23), (o.z + 1.58, .2), (o.z + 1.64, .12)], BRONZE, 8)
    head(m, o, (.02, 0, 1.6))
    m.beam(o.p(0, -.22, 1.5), o.p(.35, -.36, 1.95), .07, BRONZE, 5)
    m.beam(o.p(.35, -.36, 1.95), o.p(.48, -.4, 2.1), .05, BRONZE, 5, tip=.03)
    m.beam(o.p(0, .22, 1.5), o.p(.62, .36, 1.62), .07, BRONZE, 5)
    m.beam(o.p(.62, .36, 1.62), o.p(.8, .4, 1.65), .05, BRONZE, 5, tip=.03)


def fireman(m, o, lunge):
    """Braced on the branch pipe: one leg forward bent, the other back, the body leaning in, both hands on the pipe at the hip.
    -> the pipe's back end (where the hose joins)."""
    hip = (0, 0, .78 - .1 * lunge)
    sh = (.22 + .1 * lunge, 0, 1.38 - .1 * lunge)
    m.beam(o.p(*hip), o.p(*sh), .2, BRONZE, 6, tip=.21)
    m.beam(o.p(hip[0] + .05, .11, hip[2]), o.p(.38 + .1 * lunge, .14, .44), .1, BRONZE, 6, tip=.09)     # the front leg
    m.beam(o.p(.38 + .1 * lunge, .14, .44), o.p(.42 + .1 * lunge, .15, .04), .085, BRONZE, 6, tip=.075)
    m.beam(o.p(hip[0] - .05, -.11, hip[2]), o.p(-.42 - .1 * lunge, -.15, .06), .1, BRONZE, 6, tip=.08)  # the back leg
    for side in (1, -1):
        m.beam(o.p(sh[0], side * .2, sh[2] - .05), o.p(.48, side * .08, .98), .065, BRONZE, 5, tip=.055)
    head(m, o, (sh[0] + .08, 0, sh[2] + .05))
    m.beam(o.p(.3, 0, .93), o.p(.95, .02, 1.08), .06, BRONZE, 6, tip=.035)                              # the branch pipe
    return o.p(.3, 0, .93)


def build(p):
    g = p["ground_min"]
    m = KitMesh()
    lathe(m, 0, 0, [(g - .3, 1.42), (g + .12, 1.42)], GRANITE, 12)
    lathe(m, 0, 0, [(g + .1, DRUM_R), (g + DRUM_TOP, DRUM_R)], PANEL, 12)
    for k in range(12):                                     # the straps at the panels' joints
        a, r = math.pi / 12 + math.tau * k / 12, DRUM_R
        m.beam((r * math.cos(a), r * math.sin(a), g + .12), (r * math.cos(a), r * math.sin(a), g + DRUM_TOP - .02), .025, STRAP, 4)
    lathe(m, 0, 0, [(g + 1.27, DRUM_R + .02), (g + 1.31, DRUM_R + .02)], STRAP, 12)
    lathe(m, 0, 0, [(g + DRUM_TOP - .02, DRUM_R + .06), (g + DRUM_TOP + .1, DRUM_R + .06)], BRONZE, 12)
    z = g + DRUM_TOP + .08
    for x, y, w, d, h in ((-.6, .3, .5, .4, .14), (.35, -.45, .6, .35, .18), (.75, .35, .35, .45, .12), (-.2, -.6, .4, .3, .1)):
        box(m, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z - .02, z + h, BRONZE)                  # the rubble
    officer(m, Pose(-.62, -.2, z, math.radians(80)))
    back = fireman(m, Pose(.05, .28, z, math.radians(100)), 1.0)
    fireman(m, Pose(.42, -.12, z, math.radians(96)), .4)
    m.beam(back, (-.25, .75, z + .45), .055, BRONZE, 6)                                                # the hose, down to the rubble
    m.beam((-.25, .75, z + .45), (-.7, .55, z + .05), .055, BRONZE, 6)
    guard(m, p, g)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
