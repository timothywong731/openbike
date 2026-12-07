"""Buckingham Palace's east front and its forecourt (palace.py palace() and furniture(), M10): the parapet at the EA LiDAR's height,
the forecourt railings on OSM's line (way 153405712) with nothing left on the old line, the two sentry boxes inside, the Memorial
Gardens' beds within OSM's garden outlines, and Canada and Australia Gates at their surveyed places. Reads the exported GLBs."""
import numpy as np
import pytest

import glb_inspect as gi
from test_memorial import MODELS, UE, UN, tops


def xz(u, v):
    """Godot (x, z) of a point in the east-front frame (palace.py site)."""
    return u * UE - v * UN, -(u * UN + v * UE)


def site(vertices):
    """The east-front frame's (u, v) of Godot vertices."""
    de, dn = vertices[:, 0], -vertices[:, 2]
    return np.column_stack([de * UE + dn * UN, -de * UN + dn * UE])


@pytest.fixture(scope="module")
def furniture():
    return {m.name.rsplit("_", 1)[-1]: m for m in gi.load(MODELS / "palace-furniture.glb")}


def test_the_parapet_meets_the_lidar():
    tris = np.concatenate([m.vertices[m.faces] for m in gi.load(MODELS / "buckingham-palace.glb")])
    parapet = tops(tris, np.array([xz(u, -.5) for u in (-40, -30, -20, -10, 10, 20, 30, 40)]))
    assert parapet == pytest.approx(30.35, abs=.15)   # EA LiDAR DSM 30.2-30.5 m AOD along the east front's parapet


def test_the_railings_stand_on_the_osm_line(furniture):
    uv = site(np.concatenate([furniture["iron"].vertices, furniture["gold"].vertices]))
    front = uv[np.abs(uv[:, 1] - 39) < .2]
    assert front[:, 0].min() < -72 and front[:, 0].max() > 71   # the whole front, corner to corner
    assert not np.any((np.abs(uv[:, 0]) < 70) & (uv[:, 1] > 39.6) & (uv[:, 1] < 50)), "ironwork left on the old line"


def test_two_sentry_boxes_stand_in_the_forecourt(furniture):
    uv = site(furniture["recess"].vertices)
    for u in (-13.5, 13.5):
        near = np.hypot(uv[:, 0] - u, uv[:, 1] - 5) < 1
        assert near.any(), f"no sentry box's back panel at u {u}"


def test_the_garden_beds_lie_within_the_memorial_gardens(furniture):
    uv = site(furniture["red"].vertices)
    south, north = uv[uv[:, 0] > 0], uv[uv[:, 0] < 0]
    assert len(south) and len(north)
    # OSM leisure=garden 374951657-663 and 1173052793-799, their extents in this frame
    assert south[:, 0].min() > 17 and south[:, 0].max() < 79.1 and south[:, 1].min() > 114.2 and south[:, 1].max() < 176.2
    assert north[:, 0].min() > -81 and north[:, 0].max() < -18.5 and north[:, 1].min() > 115.2 and north[:, 1].max() < 177


@pytest.mark.parametrize("u,v,radius", [(-93.5, 97, 11.5), (91.6, 86, 3.5), (91.2, 109.2, 3.5)],
                         ids=["canada-gate", "australia-gate-north", "australia-gate-south"])
def test_the_park_gates_are_gilded_at_their_surveyed_places(furniture, u, v, radius):
    uv = site(furniture["gold"].vertices)
    assert np.any(np.hypot(uv[:, 0] - u, uv[:, 1] - v) < radius)
