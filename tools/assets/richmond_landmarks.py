"""The richmond wave's landmarks (Richmond Hill, Richmond town centre, Kew Road and Kew Bridge).
Run with build_assets.py richmond_landmarks. One private module per landmark, tools/assets/_richmond_<slug>.py, exposes
  MODELS: {model: builder(p) -> KitMesh}   p is the model's entry in richmond_survey.json (x across, y along p["bearing"], metres OD)
  INSCRIPTIONS: {model: [(text, source), ...]}   a pure literal: the tests read it with ast
  BUDGET: {model: triangles}   optional, default 15000, up to 22000 only with a written reason in the module
  GLASS: {model, ...}          optional, models that want the heritage window glass as MATERIALS[True]
  FINISH: {colour: "rrggbb"}   optional extra palette entries
  TOPS: {model: (metres OD, source)}   optional, a cited top where the DSM top is trees or a spire (read by the tests)
Pass `-- <model> ...` after the script to build only those. Survey notes in content/landmarks/SOURCES.md.

Picks, by local recognisability first (what a rider would say "I'm at the X" by), then grade, then prominence
(OSM way, NHLE list entry from the Historic England listed-building points, grade; "-" where not listed):
  star-and-garter       24864723     1254353  II    the Royal Star and Garter Home, the top of Richmond Hill (route headline)
  old-vicarage-school   222578405    1249946  II*   the white castellated Gothic house on Richmond Hill
  odeon-richmond        91030820     1254263  II    the 1930 cinema's stone tower front on Hill Street (no operator name: a trade word)
  richmond-station      165333328    -        -     the 1937 Portland stone station and its shop range on the Quadrant and Kew Road
  orange-tree           432769894    -        -     the red brick and terracotta corner pub opposite the station (no pub name lettered)
  st-john-the-divine    296365927    1194182  II    Vulliamy's church and spire on Kew Road
  kew-campanile         118583562    1251642  II    Burton's Italianate chimney tower over the Kew Gardens wall
  kew-bridge-station    1086799782   1260672  II    the 1850 Italianate station building on Kew Bridge Road, Brentford
"""
import importlib
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "worldbuild")]
from city_landmarks import PALETTE, export
from urban import COLORS, MATERIALS, linear, make_material

DEFAULT_BUDGET = 15000


def collect():
    """Merge every _richmond_*.py module's tables: (models, budgets, glass names, finish colours)."""
    models, budget, glass, finish = {}, {}, set(), {}
    for path in sorted(HERE.glob("_richmond_*.py")):
        mod = importlib.import_module(path.stem)
        for name, make in mod.MODELS.items():
            if name in models:
                raise ValueError(f"{name}: declared by two _richmond_*.py modules (second: {path.name})")
            models[name] = make
        budget.update(getattr(mod, "BUDGET", {}))
        glass |= set(getattr(mod, "GLASS", ()))
        for key, value in getattr(mod, "FINISH", {}).items():
            if finish.setdefault(key, value) != value:
                raise ValueError(f"finish colour {key}: {finish[key]} and {value} (in {path.name})")
    return models, budget, glass, finish


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    survey = json.loads((HERE / "richmond_survey.json").read_text(encoding="utf-8"))
    models, budget, glass, finish = collect()
    MATERIALS[False] = make_material("London Finish", .79, .02)
    quay = make_material("Quay Glass", .28, .12)
    window = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name in only:
        if name not in models:
            raise KeyError(f"{name}: no _richmond_*.py module declares it")
    for name, make in models.items():
        if not only or name in only:
            p = survey[name]   # KeyError: a model with no survey entry
            MATERIALS[True] = window if name in glass else quay
            export(name, make(p), budget.get(name, DEFAULT_BUDGET), p["bearing"])
