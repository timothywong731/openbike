"""The Willis Building, 51 Lime Street (Foster + Partners, 2004-08; not listed; OSM way 150335048), from open data and look-only
photographs.

python tools/assets/build_assets.py citycluster_willis_building

Survey (lm164_citycluster_survey.json "willis-building", bearing 0: x east, y north, metres about the outline's centroid; z metres OD).
Foster's three stepped "shell" tiers. The west front on Lime Street, facing the Lloyd's building, is a concave curve: the OSM outline's
west side fits a circle of radius 56.5 m centred 68 m west and 34 m north of the site to within 0.1 m. The tiers step back from it on
circles round the same centre, at the radii where the EA LiDAR DSM steps: the whole plan to 66 m over the 16.2 m ground, beyond 68 m
from the centre to 97 m and beyond 83 m to 124 m, with plant to the DSM top (142.9 m OD); Wikipedia's "Willis Building, London" gives
125 m, 26 storeys and the setbacks at 97 and 68 m. The ground on the north-east side was dug out when the LiDAR was flown (the Scalpel's
site next door, 1.4-5.7 m OD), so the walls run down to the lowest DTM point.

Facade, from the look-only Wikimedia Commons photographs "London - Lime Street - Willis Building - Lloyd's Building.jpg" and
"51 Lime Street - Willis Building - geograph.org.uk - 2428504.jpg": dark tinted glass behind close-set stainless mullions (every 1.5 m
here), a thin grey band at each floor (4.6 m, estimated), and a light coping round each curved tier. No lettering, no company name.

Lane rule: every wall stands 0.4 m inside the OSM outline (guard()).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _citycluster_kit import guard, run, tier   # noqa: E402
from city_landmarks import box   # noqa: E402
from urban import KitMesh   # noqa: E402

NAME = "willis-building"
INSCRIPTIONS = {}
TOPS = {}
BUDGET = 15000
FINISH = {"wb-glass": "3e4d59", "wb-band": "6f7a82", "wb-fin": "c5c9cb", "wb-coping": "b6babd", "wb-roof": "8f9396"}
GLASS, BAND, FIN, COPING, ROOF = FINISH
C = {"glass": GLASS, "band": BAND, "louvre": ROOF, "coping": COPING}
STREET, G = 16.8, 16.2
FLOOR = 4.6
# the tiers (x, y): the outline 0.4 m in; the same 0.3 m in again, less the disc of radius 68 m round (-68, 33.6); and again, less 83 m
T1 = [(-19.8, -19.6), (-21.0, -20.9), (-9.8, -22.5), (-1.7, -22.6), (-2.5, -24.1), (5.2, -23.2), (16.7, -20.6), (22.6, -16.6),
      (24.9, -13.3), (26.5, -9.6), (27.3, -4.6), (27.1, 1.2), (26.0, 4.8), (19.2, 14.2), (13.9, 19.5), (13.6, 18.4), (9.6, 22.2),
      (4.1, 26.1), (-1.6, 29.1), (-1.4, 27.6), (-6.1, 30.0), (-14.6, 33.2), (-14.0, 24.5), (-14.5, 20.3), (-15.2, 15.4), (-18.4, 5.0),
      (-21.5, -1.0), (-24.9, -6.5), (-28.7, -11.3), (-33.2, -15.6), (-29.6, -17.2)]
T2 = [(-24.0, -18.2), (-19.2, -19.4), (-20.4, -20.7), (-9.7, -22.2), (-1.3, -22.3), (-2.0, -23.8), (5.2, -22.9), (16.6, -20.3),
      (22.4, -16.4), (24.6, -13.2), (26.3, -9.5), (27.0, -4.6), (26.8, 1.2), (25.7, 4.7), (18.9, 14.0), (14.0, 18.9), (13.7, 17.8),
      (9.4, 21.9), (4.0, 25.9), (-.3, 28.1), (-1.3, 20.3), (-2.3, 16.0), (-3.6, 11.7), (-7.0, 3.5), (-9.1, -.4), (-14.1, -7.8),
      (-19.9, -14.5)]
T3 = [(13.4, 17.7), (11.8, 10.6), (10.3, 6.2), (6.8, -2.4), (2.3, -10.6), (-.3, -14.4), (-6.3, -21.9), (-.8, -22.0), (-1.5, -23.4),
      (5.1, -22.6), (16.5, -20.0), (22.2, -16.2), (24.3, -13.0), (26.0, -9.4), (26.7, -4.6), (26.5, 1.1), (25.4, 4.5), (18.7, 13.8)]
Z1, Z2, Z3 = G + 66.0, G + 97.0, G + 124.0


def build(p):
    m = KitMesh()
    lo = p["ground_min"] - .3
    tier(m, T1, lo, Z1, C, FLOOR, first=STREET + 6.0, fins=(1.5, FIN))
    tier(m, T2, Z1 - .05, Z2, C, FLOOR, first=Z1 + FLOOR, fins=(1.5, FIN))
    tier(m, T3, Z2 - .05, Z3, C, FLOOR, first=Z2 + FLOOR, fins=(1.5, FIN), louvre=4.0)
    box(m, 8.0, 20.0, -14.0, 2.0, Z3 + .15, 142.8, ROOF)            # the plant on the top tier, to the DSM top
    guard(m, p, STREET)
    return m


if __name__ == "__main__":
    run(NAME, build, FINISH, BUDGET)
