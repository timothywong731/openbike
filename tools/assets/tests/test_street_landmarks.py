"""Survey placement, scale and geometry checks on the 1.7.5 street landmarks."""
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
SITES = json.loads((ROOT / "tools/assets/street_landmarks.json").read_bytes())


def test_distinct_sites_with_local_destinations():
    pins = json.loads((ROOT / "game/assets/manifest/destinations.json").read_bytes())["destinations"]
    by_id = {p["id"]: p for p in pins}
    assert len({s["way"] for s in SITES.values()}) == len(SITES) > 100
    for key, site in SITES.items():
        assert [by_id[key]["e"], by_id[key]["n"]] == site["site"]
        assert by_id[key]["name"] == site["title"]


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
