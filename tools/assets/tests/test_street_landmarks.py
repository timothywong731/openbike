"""Survey placement, scale and geometry checks on the London street landmarks."""
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
SITES = json.loads((ROOT / "tools/assets/street_landmarks.json").read_bytes())


def test_distinct_sites_with_local_destinations():
    pins = json.loads((ROOT / "game/assets/manifest/destinations.json").read_bytes())["destinations"]
    by_id = {p["id"]: p for p in pins}
    assert len({s["way"] for s in SITES.values()}) == len(SITES) >= 166
    additions = [s for s in SITES.values() if "detail" in s]
    assert len(additions) >= 71
    assert len({s["title"] for s in additions}) == len(additions)
    for key, site in SITES.items():
        assert [by_id[key]["e"], by_id[key]["n"]] == site["site"]
        assert by_id[key]["name"] == site["title"]


def test_oxford_circus_has_four_separate_curved_corners():
    crossing = np.array([529023.3, 181234.8])
    for compass in ("nw", "ne", "sw", "se"):
        s = SITES["circus-" + compass]
        arc = np.array(s["outline"][:7]) + s["site"] - crossing
        assert s["kind"] == "quadrant"
        assert (arc[3, 0] > 0) == ("e" in compass)
        assert (arc[3, 1] > 0) == ("n" in compass)
        assert np.linalg.norm(arc[3] - (arc[0] + arc[-1]) / 2) > .5


@pytest.mark.parametrize("key", SITES)
def test_buildings_retain_their_surveyed_shell_and_roof(key, glb_triangles):
    site = SITES[key]
    tris = glb_triangles(key)
    assert np.isfinite(tris).all() and 2000 < len(tris) <= 36000
    points = tris.reshape(-1, 3)
    outline = np.asarray(site["outline"]) + site["site"]
    for corner in outline:
        assert np.min(np.linalg.norm(points[:, :2] - corner, axis=1)) < .08
    assert points[:, 2].min() < site["ground"]
    assert points[:, 2].max() >= site["ground"] + site["eaves"] - .1
