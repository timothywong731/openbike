"""The ealing-broadway-trafalgar-square route (Ealing Broadway to Notting Hill Gate)'s landmarks (W5): Blender 5.3, metres, vertex heights OD.

blender -b --factory-startup --python-exit-code 1 --python tools/assets/ealing_landmarks.py [-- <model> ...]

Every model lives in its own module, tools/assets/_ealing_<model>.py (build_assets.py runs none of them on its own), which defines
NAME (the model, a key of ealing_survey.json), INSCRIPTIONS (a list of (text, source) pairs; the builder letters only those),
optionally TOP (a (metres OD, reason) pair, when the model's top is meant to differ from the survey's LiDAR top) and optionally
PALETTE (extra colours, name: hex), and build(p) -> KitMesh, where p is ealing_survey.json[NAME]. A module imports bpy and the
builders inside build(), so the tests can read NAME, INSCRIPTIONS and TOP without Blender. A model is built in its survey frame (x
across, y along the bearing, +y toward the street; z metres OD; the outline about the site) and exported yawed by the bearing, so
the GLB's origin is the survey site at 0 m OD, +X east and +Y north. Sources: content/landmarks/SOURCES.md.

The picks (the survey's ways; Historic England list entries):

| model | OSM ways | grade, NHLE list entry |
|---|---|---|
| christ-the-saviour-ealing | osm-89702384 | II*, 1079392 (Sir George Gilbert Scott, 1852; Bodley's additions c1906) |
| acton-police-station | osm-318887955 | not listed (owner's pick; plain POLICE, no crest) |
| acton-hill-church | osm-1067597609 | II, 1079420 (Acton Hill Methodist Church) |
| old-fire-station-acton | osm-108646380 | not listed nationally; locally listed by Ealing (No. 216 High Street, 1899) |
| acton-supermarket | osm-26295319 | not listed (owner's pick; the supermarket's form with a generic trade word, no brand) |
| st-mary-acton | osm-107288953 | II, 1189297 |
| george-and-dragon-acton | osm-1066503791 | II, 1358766 |
| acton-library | osm-1065872462 | II, 1390680 |
| former-dominion-cinema-acton | osm-543985620 | II, 1385098 (former Dominion cinema, 1937) |
| bush-theatre | osm-112603207 | not statutorily listed; a local Building of Merit (former Passmore Edwards library, 1895) |
| royal-crescent | osm-790740428 (survey), osm-790740430, osm-790740427 (its round end houses) | II*, 1265914 (7-44 Royal Crescent) |
| royal-crescent-east | osm-790669284 (survey), osm-790669283, osm-790669282 (its round end houses) | II*, 1226300 (1-6 Royal Crescent) |
"""
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SURVEY = json.loads((HERE / "ealing_survey.json").read_text(encoding="utf-8"))


def _modules():
    found = {}
    for path in sorted(HERE.glob("_ealing_*.py")):
        module = importlib.import_module(path.stem)
        if module.NAME in found:
            raise ValueError(f"{path.name} and {found[module.NAME].__file__} both build {module.NAME}")
        found[module.NAME] = module
    return found


MODELS = _modules()
INSCRIPTIONS: dict[str, list[tuple[str, str]]] = {name: list(module.INSCRIPTIONS) for name, module in MODELS.items()}


def main():
    import bpy
    from city_landmarks import PALETTE as CITY, export
    from district_landmarks import PALETTE as DISTRICT
    from urban import COLORS, MATERIALS, linear, make_material
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATERIALS[False] = make_material("London Finish", .79, .02)
    MATERIALS[True] = make_material("City Glass", .3, .1)
    palette = {**CITY, **DISTRICT}
    for module in MODELS.values():   # a module adds colours, never changes one another model uses
        for name, value in getattr(module, "PALETTE", {}).items():
            if palette.setdefault(name, value) != value:
                raise ValueError(f"{module.__name__}: colour {name} is already {palette[name]}")
    for name, value in palette.items():
        COLORS[name] = tuple(linear(int(value[i:i + 2], 16) / 255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    unknown = set(only) - MODELS.keys()
    if unknown:
        raise SystemExit(f"no _ealing_*.py module builds {sorted(unknown)}; known: {sorted(MODELS)}")
    for name, module in MODELS.items():
        if not only or name in only:
            export(name, module.build(SURVEY[name]), 15000, SURVEY[name]["bearing"])


if __name__ == "__main__":
    main()
