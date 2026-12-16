"""The 1.6.4 cityarch survey: tools/assets/_landmark_survey.py, plus the outlines the world chunks do not hold.

D:/Repositories/openbike/tools/worldbuild/.venv/Scripts/python.exe tools/assets/_cityarch_survey.py

Writes tools/assets/lm164_cityarch_survey.json. Paternoster Square Column's octagonal base (osm-1244235520) and the Italian Gardens'
Pavilion of the Fountains (osm-27186037) are chunk buildings and are surveyed as every landmark is. The others are not chunk buildings, so the game draws nothing there today and the models are sited by
heritage.json alone, as the cenotaph is (no NearbySite arm; their survey entries carry "ways": [] and the OSM element in "osm"):
- Temple Bar is OSM way 100684524, but a footway runs through its central arch, so worldbuild never extrudes it; its ring below is the
  way's nodes in BNG (Geofabrik greater-london extract, 2026-12-11);
- the three memorials are OSM nodes; their outlines are regular polygons about the node, the size of the real base (see each builder).
"""
import math
import sys

import _landmark_survey as ls

WAVE, ROUTE = "lm164_cityarch", "canary-wharf"
TEMPLE_BAR = [(531964.95, 181195.3), (531966.27, 181195.46), (531966.91, 181195.55), (531967.59, 181195.63), (531971.67, 181196.14),
              (531975.61, 181196.62), (531976.4, 181196.72), (531977.11, 181196.81), (531978.46, 181196.98), (531979.18, 181191.25),
              (531977.83, 181191.08), (531977.11, 181190.99), (531976.32, 181190.9), (531972.27, 181190.39), (531968.31, 181189.9),
              (531967.62, 181189.81), (531967.02, 181189.74), (531965.67, 181189.57)]


def polygon(e, n, r, sides, phase=0.0):
    return [(round(e + r * math.cos(phase + math.tau * k / sides), 2), round(n + r * math.sin(phase + math.tau * k / sides), 2))
            for k in range(sides)]


# name: (osm element, footprint, the route it faces)
EXTRA = {
    "temple-bar": ("way 100684524", TEMPLE_BAR, "canary-wharf"),
    "national-firefighters-memorial": ("node 441950766", polygon(532054.2, 181043.6, 1.75, 12), "canary-wharf"),
    "little-ben": ("node 294898184", polygon(529027.1, 179137.2, 1.1, 4, math.pi / 4), "chelsea-bridge-westminster"),
    "seven-dials-pillar": ("node 344093927", polygon(530066.3, 181090.4, 2.6, 16), "albert-bridge"),
}

_chunk_footprints = ls._footprints


def _footprints(world, ids):
    extra = {f"osm-{k}": EXTRA[k][1] for k in EXTRA}
    found = {i: extra[i] for i in map(ls._oid, ids) if i in extra}
    rest = [i for i in map(ls._oid, ids) if i not in extra]
    return found | (_chunk_footprints(world, rest) if rest else {})


def main():
    ls._footprints = _footprints
    ls.main([WAVE, "paternoster-square-column=1244235520:limestone", "--route", "royal-exchange"])
    ls.main([WAVE, "pavilion-of-the-fountains=27186037:limestone", "--route", "trafalgar-three-parks"])
    for name, (_, _, route) in EXTRA.items():
        ls.main([WAVE, f"{name}=osm-{name}:limestone", "--route", route])
    path = ls.HERE / f"{WAVE}_survey.json"
    data = ls.json.loads(path.read_text(encoding="utf-8"))
    for name, (osm, _, _) in EXTRA.items():
        data[name] |= {"ways": [], "osm": osm}
    path.write_text(ls.json.dumps(data, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
