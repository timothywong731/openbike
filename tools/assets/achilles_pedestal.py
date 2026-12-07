"""Build the granite pedestal of the Achilles statue (the Wellington Monument, Hyde Park; Westmacott 1822; NHLE 1231514).

Historic England: a three-staged base of grey Dartmoor and pink Peterhead granite, its inscribed front to the south. The LiDAR DSM puts
the pedestal's top 3.7 m above the grass round its low mound (24.5 m), centred at E 528307.0, N 180014.0, square to the OSM enclosure
(way 643034011), whose long side runs at bearing 82.35: so the front faces 172.35. The statue GLB stands on TOP
(game/assets/manifest/statues-hpc.json).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from park_landmarks import Landmark, bvh, write
from wellington import prepare_mesh

ORIGIN = (528307.0, 180014.0)
FRONT = 172.35                      # bearing of the inscribed front (local -y)
TOP = 24.5
# grey Dartmoor granite, pink Peterhead granite, the inscription panel, shaded grey
PALETTE = "8f8b85 a8857a 7c6159 74706b"


def main():
    m = Landmark("achilles-pedestal", ORIGIN, 180-FRONT, "1056_360", PALETTE)
    ground = min(m.grade(x, y) for x in (-2.5, 2.5) for y in (-2.1, 2.1))
    assert 20.6 < ground < 21.2, ground
    for (hx, hy, z0, z1, tone) in [
        (2.5, 2.1, ground-.4, 21.85, 3),        # stage one: grey granite on the mound
        (2.3, 1.9, 21.85, 22.1, 0),
        (1.95, 1.55, 22.1, 22.35, 1),           # stage two: the pink die on its moulded base
        (1.8, 1.4, 22.35, 23.75, 1),
        (1.96, 1.56, 23.75, 23.95, 0),          # stage three: grey cap, cornice and top block
        (2.1, 1.7, 23.95, 24.3, 3),
        (1.94, 1.54, 24.3, TOP, 0),
    ]:
        m.box(-hx, hx, -hy, hy, z0, z1, tone)
    m.box(-1.25, 1.25, -1.43, -1.4, 22.7, 23.45, 2)  # the inscription on the south front
    _, verts, triangles = bvh(m)
    assert abs(max(p[2] for p in verts)-TOP) < 1e-6
    print(f"achilles-pedestal: {triangles} triangles, ground {ground:.2f}, top {TOP}")
    write(m, prepare_mesh)


if __name__ == "__main__":
    main()
