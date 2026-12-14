import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _edges import edge_near, polyline_dist


def edge(id, e0, e1, n=0):
    return {"id": id, "points": [{"e": e0, "n": n, "h": 0}, {"e": e1, "n": n, "h": 0}]}


GRAPH = {"edges": [edge("road-1", 0, 100), edge("road-2", 100, 200), edge("road-3", 200, 300),
                   edge("road-north", 0, 300, n=5)]}


def test_nearest_numbered_piece_never_prefix_sibling():
    assert edge_near(GRAPH, "road", 250, 10)["id"] == "road-3"
    assert edge_near(GRAPH, "road", 50, 10)["id"] == "road-1"


def test_unsplit_exact_id():
    assert edge_near({"edges": [edge("road", 0, 10)]}, "road", 5, 1)["id"] == "road"


def test_missing_base_raises():
    with pytest.raises(ValueError, match="nothing"):
        edge_near(GRAPH, "nothing", 0, 0)


def test_real_west_carriage_drive():
    p = Path(__file__).resolve().parents[3] / "game/world_data/london_p1/graph.json"
    if not p.exists():
        pytest.skip("world data not built")
    r = edge_near(json.loads(p.read_text()), "west-carriage-drive", 526919.5, 180172.8)
    print("bridge edge:", r["id"])
    assert polyline_dist(r, 526919.5, 180172.8) < 15
