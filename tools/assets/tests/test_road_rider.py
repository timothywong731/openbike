"""Verify the Blender part names, material slots and pivot positions RiderAvatar uses."""

from pathlib import Path

import numpy as np

import _glb_helpers as glb

ASSET = Path(__file__).resolve().parents[3] / "game/assets/models/rider/road-rider.glb"
DOC, BINARY = glb.read(ASSET)
PARTS = {node["name"]: node for node in DOC["nodes"]}


def test_every_part_can_be_posed_and_recoloured():
    expected = {"Torso", "Chassis", "RearWheel", "FrontWheel"}
    expected.update(
        name + side for name in ("Crank", "Quad", "Calf", "Shoe") for side in "LR"
    )
    assert set(PARTS) == expected
    assert len(PARTS) == len(DOC["nodes"])
    assert {m["name"] for m in DOC["materials"]} == {"Bike", "Clothing", "Kit", "Shell"}
    assert all(
        "children" not in node and node.get("scale", [1, 1, 1]) == [1, 1, 1]
        for node in PARTS.values()
    )
    faces = 0
    for mesh in DOC["meshes"]:
        for primitive in mesh["primitives"]:
            assert "COLOR_0" in primitive["attributes"]
            faces += DOC["accessors"][primitive["indices"]]["count"] // 3
    assert 0 < faces <= 30000


def transform(name, xyz):
    node = PARTS[name]
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    axis = np.array([x, y, z])
    point = np.asarray(xyz)
    return (
        node["translation"]
        + point
        + 2 * np.cross(axis, np.cross(axis, point) + w * point)
    )


def test_spindles_knees_and_ankles_meet_at_the_bind_pose():
    for side, sign in (("R", 1), ("L", -1)):
        quad, calf, shoe = (PARTS[part + side] for part in ("Quad", "Calf", "Shoe"))
        np.testing.assert_allclose(
            quad["translation"], [sign * 0.104, 1.02, 0.12], atol=1e-5
        )
        np.testing.assert_allclose(
            transform("Quad" + side, [0, 0.44, 0]), calf["translation"], atol=1e-5
        )
        np.testing.assert_allclose(
            transform("Calf" + side, [0, 0.44, 0]),
            transform("Shoe" + side, [0, 0.095, 0.076]),
            atol=1e-5,
        )
        np.testing.assert_allclose(
            transform("Crank" + side, [sign * 0.104, 0.17, 0]),
            shoe["translation"],
            atol=1e-5,
        )


def test_wheels_are_grounded_and_spin_about_the_hubs():
    for name, z in (("RearWheel", 0.42), ("FrontWheel", -0.60)):
        node = PARTS[name]
        np.testing.assert_allclose(node["translation"], [0, 0.335, z], atol=1e-5)
        primitives = DOC["meshes"][node["mesh"]]["primitives"]
        verts = np.vstack(
            [glb.accessor(DOC, BINARY, p["attributes"]["POSITION"]) for p in primitives]
        )
        np.testing.assert_allclose(
            [verts[:, 1].min(), verts[:, 1].max()], [-0.335, 0.335], atol=1e-5
        )
        assert np.hypot(verts[:, 1], verts[:, 2]).max() < 0.33501
