"""King's College London's King's Building, Strand (Sir Robert Smirke, 1829-31; OSM way 115809009).

blender -b --factory-startup --python-exit-code 1 --python tools/assets/holborn_kings_building.py

Smirke's stone range east of Somerset House, its long front on the college's Strand quad and its back on Surrey Street: a rusticated
ground storey of arched windows over basements that drop to the river's level, three storeys of windows above, the main cornice and
balustrade, and a central pavilion carried up a storey with a giant order of columns across its front. The 1970s Strand Building in
front of it (on the Strand) and Somerset House beside it are other models.

Built in the building's axis frame (u across the range towards the quad, v along it towards the river; z metres OD), then turned into
the survey frame (lm163_holborn_survey.json, --route palace-limehouse). Measured from OSM and the EA 1 m LiDAR (DSM probes in this
frame): the plan and the pavilion's 20 m front are the way's; the quad at 14.3 m OD, Surrey Street falling from 11.4 to 5 m OD; the
balustrade's top about 35, the pavilion and the range behind it about 39, the attic storey towards the river 41 m OD (the DSM blocks).
The storey heights, the window rhythm and the columns' number are estimated from the look-only Wikimedia Commons photograph "KCL King's
Building.jpg". No lettering or arms.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _borough_kit import plinth, to_uv, turn, window   # noqa: E402
from _chelsea_kit import offset   # noqa: E402
from _fleet_kit import guard   # noqa: E402
from _holborn_kit import blocks, column, mass, run   # noqa: E402
from _stjames_kit import normal, spots   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "kings-building"
INSCRIPTIONS = {}
FINISH = {"kb-stone": "d8ceb8", "kb-trim": "e2d8c3", "kb-roof": "8e8a88"}
STONE, TRIM, ROOF = FINISH
TH = math.radians(5.9)
STREET = 14.3                 # the quad, level with the Strand
RUST = 19.6                   # the rusticated ground storey's top
CORNICE = 34.45


def build(p):
    m = KitMesh()
    fp = to_uv(p["outline"], TH)
    mass(m, blocks(NAME), STONE, ROOF)
    plinth(m, offset(fp, -.24), RUST - .02, RUST + .5, TRIM)                 # the ground storey's string course
    plinth(m, offset(fp, -.45), CORNICE - .7, CORNICE, TRIM)                 # the main cornice
    plinth(m, offset(fp, .25), CORNICE - .03, 35.55, STONE)                  # the balustrade (a solid parapet)
    rows = [(20.8, 24.6), (26.0, 29.2), (30.4, 32.8)]
    for p0, p1 in zip(fp, fp[1:] + fp[:1]):
        L = math.dist(p0, p1)
        if L < 6:
            continue
        ang = normal(p0, p1)
        c, s = math.cos(ang), math.sin(ang)
        low = (p0[1] + p1[1]) / 2 > -14                                     # the ground falls away to the river from here
        pavilion = L > 15 and min(p0[0], p1[0]) > 16.5
        pitch = 3.3 if pavilion else 4.0
        for o in spots(p0, p1, pitch, 2.0):
            window(m, o, ang, 1.7, 14.9, 19.0, "round", TRIM, fw=.16, proud=.018, depth=.14, sill=False)   # 2 cm proud at most
            if low:                                                          # the upper basement
                window(m, o, ang, 1.3, 10.4, 12.8, "square", TRIM, fw=.12, proud=.018, depth=.1, sill=False)
            for z0, z1 in rows:
                window(m, o, ang, 1.4, z0, z1, "square", TRIM, fw=.14, proud=.08, depth=.12, sill=False)
        if pavilion:                                                         # the giant order between the pavilion's bays
            bays = spots(p0, p1, pitch, 2.0)
            for q0, q1 in zip(bays, bays[1:]):
                column(m, (q0[0] + q1[0]) / 2 + .62 * c, (q0[1] + q1[1]) / 2 + .62 * s, RUST + .48, CORNICE - .72, .55, STONE,
                       ang=ang + math.pi / 2)
    turn(m, TH)
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH)
