"""Portcullis House (tools/assets/westminster_portcullis_house.py): the colonnade under the plot, the chimney row at the EA DSM's
height (peaks 40-41 m OD over a 37 m ridge, content/landmarks/SOURCES.md)."""
import json
from pathlib import Path

import numpy as np

import glb_inspect

ROOT = Path(__file__).resolve().parents[3]
PLOT = json.loads((ROOT / "tools/assets/districts.json").read_bytes())["portcullis-house"]


def test_colonnade_inside_the_plot_and_fourteen_chimneys():
    v = glb_inspect.combine(glb_inspect.load(ROOT / "game/assets/models/landmarks/portcullis-house.glb")).vertices
    x, y, z = v[:, 0], -v[:, 2], v[:, 1]
    low = z < PLOT["ground"] + 7.5   # under the first floor's bronze sill
    ring = PLOT["outline"]
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        out = ((x - ax) * (by - ay) - (y - ay) * (bx - ax)) / np.hypot(bx - ax, by - ay)   # beyond a counterclockwise edge
        assert out[low].max() < .15
    tops = np.column_stack([x, y])[z > 38.5]
    stacks = []
    for p in tops:
        if not any(np.hypot(*(p - s)) < 6 for s in stacks):
            stacks.append(p)
    assert len(stacks) == 14
    assert 40.3 < z.max() < 41.3
