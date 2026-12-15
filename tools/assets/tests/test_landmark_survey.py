"""tools/assets/_landmark_survey.py against a stub LiDAR and a two-building fixture world."""
import json
import math
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Polygon

import _landmark_survey as ls

E0, N0 = 530000.0, 180000.0


def sq(e, n, w=20.0, h=10.0):
    return [[e, n], [e, n + h], [e + w, n + h], [e + w, n]]   # clockwise on purpose


class Stub:
    def at(self, kind, pts):
        p = np.asarray(pts, float).reshape(-1, 2)
        if kind == "dtm":
            return 10 + 0.1 * (p[:, 0] - E0)
        inside = (p[:, 0] >= E0) & (p[:, 0] <= E0 + 40) & (p[:, 1] >= N0) & (p[:, 1] <= N0 + 10)
        return np.where(inside, 25.0, 12.0)


@pytest.fixture
def world(tmp_path):
    b = lambda i, fp: dict(id=i, name="", footprint=fp, base_h=10, height_m=15, style="brick")
    c1, c2 = tmp_path / "chunks" / "1_1", tmp_path / "chunks" / "1_2"
    c1.mkdir(parents=True), c2.mkdir(parents=True)
    # osm-2 is stored in both chunks: deduped by id
    (c1 / "world.json").write_text(json.dumps({"buildings": [b("osm-1", sq(E0, N0)), b("osm-2", sq(E0 + 20, N0))]}))
    (c2 / "world.json").write_text(json.dumps({"buildings": [b("osm-2", sq(E0 + 20, N0)), b("osm-9", sq(E0 + 900, N0))]}))
    (tmp_path / "facades.json").write_text(json.dumps({"buildings": {"osm-1": {"grade": "II*", "nhle": "1234567"}}}), encoding="utf-8")
    return tmp_path


def area(ring):
    return Polygon(ring).area


def test_outline_ccw_and_relative(world):
    s = ls.survey_site("a", ["osm-1"], world, Stub())
    assert area(s["outline"]) > 0
    c = Polygon(s["outline"]).centroid
    assert abs(c.x) < .05 and abs(c.y) < .05
    assert s["site"] == [E0 + 10, N0 + 5]
    assert s["ways"] == [1]


def test_heights_on_slope(world):
    s = ls.survey_site("a", ["osm-1"], world, Stub())
    assert s["ground_min"] < s["ground"]
    assert s["top"] == 25 and s["eaves"] == 25
    assert s["levels"] == round((25 - s["ground"]) / 3.4)


def test_ground_min_is_the_lowest_outline_vertex(world):
    # the slope falls to the west: the outline's west corners (E0) stand lowest, 0.05 m below the first cell centre
    assert ls.survey_site("a", ["osm-1"], world, Stub())["ground_min"] == pytest.approx(10, abs=.005)


def test_footprint_narrower_than_a_cell(world):
    c = world / "chunks" / "1_4"
    c.mkdir()
    (c / "world.json").write_text(json.dumps({"buildings": [dict(id="osm-5", name="", footprint=sq(E0 + 3.2, N0 + 30, .4, .4),
                                                                 base_h=10, height_m=3, style="brick")]}))
    s = ls.survey_site("a", ["osm-5"], world, Stub())
    assert s["ground_min"] == pytest.approx(10.32, abs=.005) and not math.isnan(s["ground"])


def test_bearing_faces_toward(world):
    s = ls.survey_site("a", ["osm-1"], world, Stub(), toward=(E0 + 10, N0 - 25))
    assert abs(s["bearing"] - 180) < 1
    assert ls.survey_site("a", ["osm-1"], world, Stub())["bearing"] == 0


def test_two_ids_union(world):
    s = ls.survey_site("a", ["1", "osm-2"], world, Stub())
    assert len(s["outline"]) == 4 and area(s["outline"]) == pytest.approx(400, abs=2)


def test_grade_from_facades(world):
    s = ls.survey_site("a", ["osm-1"], world, Stub())
    assert (s["grade"], s["nhle"]) == ("II*", "1234567")
    assert ls.survey_site("a", ["osm-2"], world, Stub())["grade"] is None


def test_missing_id_raises(world):
    with pytest.raises(KeyError):
        ls.survey_site("a", ["osm-404"], world, Stub())


def test_split_id_kept_as_string(world):
    c = world / "chunks" / "1_3"
    c.mkdir()
    (c / "world.json").write_text(json.dumps({"buildings": [dict(id="osm-77-1", name="", footprint=sq(E0, N0 + 20), base_h=10, height_m=15, style="brick")]}))
    s = ls.survey_site("a", ["osm-1", "osm-77-1"], world, Stub())
    assert s["ways"] == [1, "osm-77-1"]


def test_keys_superset_of_districts(world):
    d = json.loads((Path(ls.__file__).parent / "districts.json").read_text(encoding="utf-8"))
    keys = set().union(*(p.keys() for p in d.values())) - {"front", "budget"}   # front, budget: optional, only some plots, set by hand
    assert keys <= ls.survey_site("a", ["osm-1"], world, Stub()).keys()
    assert ls.survey_site("a", ["osm-1"], world, Stub())["wall"] == "brick"
    assert ls.survey_site("a", ["osm-1"], world, Stub(), wall="clay")["wall"] == "clay"


def test_cli_wall_suffix(world, monkeypatch):
    monkeypatch.setattr(ls, "HERE", world)
    assert ls.main(["w", "a=osm-1,osm-2:clay", "b=osm-1", "--world", str(world)], lidar=Stub()) == 0
    out = json.loads((world / "w_survey.json").read_text())
    assert (out["a"]["wall"], out["b"]["wall"], out["a"]["ways"]) == ("clay", "brick", [1, 2])
