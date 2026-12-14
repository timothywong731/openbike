"""The palace-limehouse wave's landmarks (Westminster, Victoria Embankment, the City, Tower Hill, Cable Street, Shadwell, Limehouse).
Run with build_assets.py palace_limehouse_landmarks. One private module per landmark, tools/assets/_palace_limehouse_<slug>.py, exposes
  MODELS: {model: builder(p) -> KitMesh}   p is the model's entry in palace_limehouse_survey.json (x across, y along p["bearing"], metres OD)
  INSCRIPTIONS: {model: [(text, source), ...]}   a pure literal: the tests read it with ast
  BUDGET: {model: triangles}   optional, default 15000, up to 22000 only with a written reason in the module
  GLASS: {model, ...}          optional, models that want the heritage window glass as MATERIALS[True]
  FINISH: {colour: "rrggbb"}   optional extra palette entries
  TOPS: {model: (metres OD, source)}   optional, a cited top where the DSM top is trees or a spire (read by the tests)
Pass `-- <model> ...` after the script to build only those. Survey notes in content/landmarks/SOURCES.md.

Picks, by local recognisability first (what a rider would say "I'm at the X" by), then grade, then prominence
(OSM way, NHLE list entry from the Historic England listed-building points, grade; "-" where not listed):
  norman-shaw-north              78294       1274511  I     Norman Shaw's banded brick and granite former New Scotland Yard on the Embankment
  cleopatras-needle              297331784   1066169  I     the obelisk and its bronze sphinxes on the Embankment river wall
  unilever-house                 159590822   1079108  II    the curved Portland stone front at Blackfriars
  the-black-friar                166320158   1285723  II*   the wedge-shaped Arts and Crafts pub at Blackfriars (no pub name lettered)
  institution-of-civil-engineers 31116957    1066740  II    the Baroque stone block at Parliament Square and Great George Street
  st-martin-within-ludgate       107643576   1359194  I     Wren's lead spire on Ludgate Hill, framing St Paul's
  st-mary-aldermary              155419713   1079145  I     Wren's Gothic tower and pinnacles on Queen Victoria Street
  st-margaret-pattens            141329939   1286593  I     Wren's tall lead spire on Eastcheap at Rood Lane
  all-hallows-by-the-tower       59213570    1064671  I     the brick tower and copper spire on Byward Street
  tower-hill-memorial            54949420    1260087  I     Lutyens's Mercantile Marine Memorial vault on Tower Hill
  st-georges-town-hall           41981763    1242346  II    the old vestry hall on Cable Street, with the mural's end wall (colour fields, no figures)
  st-mary-cable-street           192357239   1096892  II    the church and spire at Shadwell (footprint from OSM; the world build's road corridor drops it)
  cable-street-studios           96563206    -        -     the four-storey brick warehouse at Butcher Row (footprint from OSM; the corridor drops it)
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
    """Merge every _palace_limehouse_*.py module's tables: (models, budgets, glass names, finish colours)."""
    models, budget, glass, finish = {}, {}, set(), {}
    for path in sorted(HERE.glob("_palace_limehouse_*.py")):
        mod = importlib.import_module(path.stem)
        for name, make in mod.MODELS.items():
            if name in models:
                raise ValueError(f"{name}: declared by two _palace_limehouse_*.py modules (second: {path.name})")
            models[name] = make
        budget.update(getattr(mod, "BUDGET", {}))
        glass |= set(getattr(mod, "GLASS", ()))
        for key, value in getattr(mod, "FINISH", {}).items():
            if finish.setdefault(key, value) != value:
                raise ValueError(f"finish colour {key}: {finish[key]} and {value} (in {path.name})")
    return models, budget, glass, finish


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    survey = json.loads((HERE / "palace_limehouse_survey.json").read_text(encoding="utf-8"))
    models, budget, glass, finish = collect()
    MATERIALS[False] = make_material("London Finish", .79, .02)
    quay = make_material("Quay Glass", .28, .12)
    window = make_material("Heritage Window", .32, .04)
    for key, value in (PALETTE | finish).items():
        COLORS[key] = tuple(linear(int(value[i:i+2], 16)/255) for i in (0, 2, 4))
    only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    for name in only:
        if name not in models:
            raise KeyError(f"{name}: no _palace_limehouse_*.py module declares it")
    for name, make in models.items():
        if not only or name in only:
            p = survey[name]   # KeyError: a model with no survey entry
            MATERIALS[True] = window if name in glass else quay
            export(name, make(p), budget.get(name, DEFAULT_BUDGET), p["bearing"])
