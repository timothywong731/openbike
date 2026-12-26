"""Historical scenery surveys run against today's roads without adding game presets."""
import json
from pathlib import Path
import shutil

import pytest

from worldbuild import network


@pytest.fixture(scope="session")
def survey_world(tmp_path_factory):
    here = Path(__file__).resolve().parent
    src = here.parents[2] / "game/world_data/london_p1"
    if not (src / "routes.json").exists():
        pytest.skip("London data is not built")
    graph = json.loads((src / "graph.json").read_bytes())
    routes = json.loads((src / "routes.json").read_bytes())
    for key, path in json.loads((here / "survey_paths.json").read_bytes()).items():
        segments = [{"edge": s.lstrip("-"), "dir": -1 if s.startswith("-") else 1} for s in path.split()]
        route = {"id": key, "segments": segments, "loop": True}
        network.check_route(route, graph["nodes"], graph["edges"])
        routes.append(route)
    out = tmp_path_factory.mktemp("surveys") / src.name
    shutil.copytree(src, out)
    (out / "routes.json").write_text(json.dumps(routes), encoding="utf-8")
    return out
