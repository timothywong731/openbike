"""Boadicea and Her Daughters, at the head of Westminster Bridge's abutment steps (Thomas Thornycroft, cast 1902 by J. W. Singer;
pedestal by Sir T. G. Jackson; Historic England 1237737, grade II, "Boadicea (Boudicca) statuary group"; OSM way 231879495, an
artwork area, not a chunk building: sited by heritage.json alone and replacing no footprint).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/memcentral_boudica_group.py

The list entry: three bronze figures in a two-horse chariot on a granite pedestal at the head of the abutment steps. Wikipedia
("Boadicea and Her Daughters"): Boudica stands with a spear in her right hand and her left hand raised; her two daughters crouch in
the chariot either side of her; the two horses rear; the chariot is a Roman one, a scythe blade on each wheel; no one holds the
reins. The group stands on the bridge's axis looking south over the bridge's approach toward Parliament (Wikipedia: "facing the
Houses of Parliament"); the chariot runs along the OSM area's long (north-south) side. The pedestal's three inscriptions are not
lettered.

Heights: the EA 1 m DTM puts the bridge's pavement at 8.0-8.3 m OD on the west and the Embankment's steps falling to 6.1 m OD on the
east; the DSM's top over the group is 12.81 m OD and over the pedestal 11.8-12.3. No published height: the pedestal is set at 2.4 m
over the bridge's pavement and the group, a third over life size, rises to Boudica's spear at 14.2 m OD, within 1.5 m of the DSM's
top (its 1 m cells miss the spear, the heads and the raised hand). The bronze figures are stylised faceted forms (controller ruling
R5, no image pipeline), proportioned from the list entry and Wikipedia's description, not from any photograph
(content/landmarks/SOURCES.md).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _memcentral_kit import guard, horse, person, plinth, put, run   # noqa: E402
from city_landmarks import box, lathe   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "boudica-group"
INSCRIPTIONS = {}
TOPS = {}
FINISH = {"bo-granite": "b2aba2", "bo-dark": "9c958c", "bo-bronze": "59504e"}
GRANITE, DARK, BRONZE = FINISH
STREET = 8.02              # Westminster Bridge's carriageway beside it (the graph's road height)
Z = 10.75                  # the group's bronze ground, on the pedestal
K = 1.35                   # the figures are a third over life size
SOUTH = -math.pi / 2       # +x of a figure's frame turned to face south


def chariot(m):
    """The Roman chariot (frame: u east, v north, z metres OD): its floor over the axle, the curved breastwork in front, low sides,
    the two wheels with their scythes, and the pole running forward between the horses."""
    floor = Z + .7
    box(m, -.62, .62, -.05, 1.35, floor - .1, floor, BRONZE)
    # the breastwork: a curved front rising to its rail, swept round the front of the floor as one solid
    sec = lambda a: [(r * math.cos(a), .25 - r * .68 * math.sin(a), z) for r, z in ((.55, floor - .02), (.62, floor - .02),
                                                                                    (.62, floor + 1.05), (.55, floor + 1.05))]
    m.profile([sec(math.pi * i / 6) for i in range(7)], BRONZE)
    for s in (-1, 1):
        box(m, s * .62 - .04, s * .62 + .04, .24, 1.3, floor - .05, floor + .55, BRONZE)              # the low sides
        hub = (s * .82, .75, Z + .72)
        m.beam((s * .7, hub[1], hub[2]), (s * .86, hub[1], hub[2]), .7, BRONZE, 14)                  # the wheel
        m.beam((s * .66, hub[1], hub[2]), (s * 1.0, hub[1], hub[2]), .12, BRONZE, 8)                 # its hub
        m.beam((s * .98, hub[1], hub[2]), (s * 1.62, hub[1] - .12, hub[2] - .1), .06, BRONZE, 4, tip=.012)   # the scythe
    m.beam((0, .3, floor - .05), (0, -2.0, Z + 1.75), .06, BRONZE, 6)                                  # the pole


def boudica_group(p):
    m = KitMesh()
    out = [tuple(q) for q in p["outline"]]
    # The pedestal: a base course over the whole OSM area down to the Embankment's steps, its moulded plinth, the die with sunk
    # panels on its four faces, the cornice and the cap the bronze stands on
    plinth(m, out, p["ground_min"] - .1, 8.62, DARK)
    box(m, -2.0, 2.0, -2.62, 2.62, 8.6, 8.95, GRANITE)
    box(m, -1.9, 1.9, -2.52, 2.52, 8.93, 10.2, GRANITE)
    for s in (-1, 1):
        box(m, -1.3, 1.3, *sorted((s * 2.54, s * 2.47)), 9.2, 9.95, DARK)              # the panels on the north and south faces
        box(m, *sorted((s * 1.92, s * 1.85)), -1.8, 1.8, 9.2, 9.95, DARK)               # and on the east and west
    box(m, -2.08, 2.08, -2.7, 2.7, 10.18, 10.46, GRANITE)
    box(m, -1.86, 1.86, -2.48, 2.48, 10.44, 10.6, GRANITE)
    box(m, -1.6, 1.6, -2.36, 2.24, 10.58, Z, BRONZE)                                    # the bronze ground under the group

    chariot(m)
    for u in (-.45, .45):                                                               # the two horses, rearing side by side
        put(m, horse(BRONZE, rear=math.radians(32)), SOUTH, u, -.15, Z - .02, K)
    # Boudica at the breastwork, the spear in her right hand (west, as she faces south), her left hand raised; her daughters
    # crouching either side of her
    floor = Z + .7
    put(m, person(BRONZE, 1.85, arms=((.12, -.22, .5), (.18, .3, 1.05))), SOUTH, 0, .5, floor - .02, K)
    m.beam((-.55, .2, floor - .05), (-.56, .2, 14.2), .035, BRONZE, 4, tip=.01)                      # the spear
    lathe(m, -.56, .2, [(13.55, .02), (13.62, .07), (13.95, .01)], BRONZE, 4)                          # its blade
    for s in (-1, 1):
        put(m, person(BRONZE, 1.05, arms=((.2, -.22, .5), (.2, .22, .5))), SOUTH + s * .5, s * .35, .95, floor - .035, K)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, boudica_group, FINISH)
