"""The equestrian statue of Charles I, Charing Cross (Hubert Le Sueur, cast 1633, set up here 1675 on Joshua Marshall's pedestal;
Historic England 1357291, grade I; OSM node 12877095809, height 7, on the pedestal's way 267214563, building, stone, height 4).
The pedestal is not a chunk building (the world build leaves the island out), so it is sited by heritage.json alone.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_charles_i_statue.py

The list entry: a bronze equestrian statue, the king in half armour without a helmet, a baton in his right hand, on a Portland stone
pedestal carved with the royal arms; it faces down Whitehall. Here: the pedestal on the OSM outline (its step, base mould, die,
cornice and top block), a carved cartouche of arms on each long face and a panel on each end, and the bronze horse walking with its
near foreleg raised, the king seated, his baton held out. Horse and rider are stylised faceted forms (controller ruling R5, no image
pipeline), proportioned from the list entry and OSM's heights, not from any photograph. No lettering.

Heights: the island at 7.8 m OD (EA 1 m LiDAR DTM; the DSM's 1 m cells miss the statue); OSM gives the pedestal 4 m and the whole
statue 7 m, so the top is cited (TOPS): 7.78 m OD plus 7 m. Built in the pedestal's frame (u along its long axis toward the front,
bearing 161.6 degrees, down Whitehall; v across), then turned into the survey frame. The lane rule: the nearest rideable road runs
20.6 m away; everything below 2.3 m stands inside the OSM outline (guard).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import feat, guard, horse, plinth, put, run, to_uv, turn   # noqa: E402
from city_landmarks import box   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "charles-i-statue"
INSCRIPTIONS = {}
G = 7.78                   # the island (DTM median)
TOPS = {"charles-i-statue": (14.78, "OSM node 12877095809 height=7 (the statue and pedestal; the pedestal's way 267214563 "
                                    "height=4); the island at 7.78 m OD (EA LiDAR DTM); the DSM misses the statue")}
FINISH = {"c1-portland": "e3d6be", "c1-shade": "cdc0a8", "c1-bronze": "5b5450"}
STONE, SHADE, BRONZE = FINISH
STREET = 7.6               # the roads round the island
TH = math.radians(90 - 161.6)
TOP = G + 4.0
K = 1.2


def rider():
    """The king seated in half armour, bareheaded, facing +x, the saddle at z 0; his baton held out in his right (-y) hand."""
    t = KitMesh()
    t.rectangular(0, 0, [(-.02, .34, .26), (.18, .36, .24), (.56, .42, .25), (.71, .38, .22)], BRONZE)          # the cuirass
    t.lathe(.02, 0, [(.69, .055), (.77, .06), (.81, .1), (.94, .1), (1.02, .07), (1.06, .02)], BRONZE, 6)    # the head
    t.lathe(-.02, 0, [(.84, .11), (.95, .12), (.99, .04)], BRONZE, 6)                                          # the hair
    for s in (-1, 1):
        t.beam((.05, s * .13, .06), (.33, s * .32, -.2), .085, BRONZE, 6, tip=.065)                         # thigh
        t.beam((.33, s * .32, -.18), (.24, s * .31, -.66), .06, BRONZE, 5)                                  # boot
        t.beam((.2, s * .31, -.66), (.38, s * .31, -.7), .05, BRONZE, 4)                                    # foot
    t.beam((0, -.2, .66), (.12, -.34, .42), .055, BRONZE, 5)                                                 # right arm
    t.beam((.12, -.34, .42), (.38, -.4, .52), .05, BRONZE, 5, tip=.04)
    t.beam((.33, -.4, .48), (.62, -.45, .72), .025, BRONZE, 4)                                               # the baton
    t.beam((0, .2, .66), (.14, .3, .42), .055, BRONZE, 5)                                                    # left arm, to the reins
    t.beam((.14, .3, .42), (.4, .12, .3), .05, BRONZE, 5, tip=.04)
    return t


def charles(p):
    m = KitMesh()
    out = to_uv(p["outline"], TH)
    us, vs = [u for u, _ in out], [v for _, v in out]
    cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    hu, hv = (max(us) - min(us)) / 2 - .08, (max(vs) - min(vs)) / 2 - .08
    plinth(m, out, p["ground_min"] - .1, G + .3, SHADE)                                  # the step, on the OSM outline
    box(m, cu - hu, cu + hu, cv - hv, cv + hv, G + .28, G + .75, STONE)                    # the base mould
    box(m, cu - hu + .15, cu + hu - .15, cv - hv + .15, cv + hv - .15, G + .73, G + 3.3, STONE)   # the die
    box(m, cu - hu + .02, cu + hu - .02, cv - hv + .02, cv + hv - .02, G + 3.28, G + 3.68, SHADE)  # the cornice
    box(m, cu - hu + .12, cu + hu - .12, cv - hv + .12, cv + hv - .12, G + 3.66, TOP, STONE)        # the top block
    # the arms: a cartouche on each long face, a sunk-edged panel on each end
    for s in (-1, 1):
        o = (cu, cv + s * (hv - .15))
        ang = s * math.pi / 2
        feat(m, o, ang, [(-.75, G + 1.2), (.75, G + 1.2), (.75, G + 2.9), (-.75, G + 2.9)], -.01, .03, SHADE)
        feat(m, o, ang, [(0, G + 1.4), (.42, G + 1.7), (.5, G + 2.15), (.42, G + 2.6), (0, G + 2.78), (-.42, G + 2.6),
                         (-.5, G + 2.15), (-.42, G + 1.7)], .02, .1, STONE)
        feat(m, (cu + s * (hu - .15), cv), 0 if s > 0 else math.pi,
             [(-.38, G + 1.2), (.38, G + 1.2), (.38, G + 2.9), (-.38, G + 2.9)], -.01, .03, SHADE)
    # the king on his horse, walking, the near foreleg raised
    group = horse(BRONZE, step=True)
    put(group, rider(), 0, .58, 0, 1.42)
    put(m, group, 0, cu - .7, cv, TOP - .02, K)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, charles, FINISH)
