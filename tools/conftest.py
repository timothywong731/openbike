"""Shared by the tools' tests (run pytest from the repository root, as every README does).

Tests that read git-ignored local data (the built world, the EA LiDAR and OSM caches, the decrypted sound effects, the music) carry
`@pytest.mark.needs("game/world_data/london_p1", ...)`: paths from the repository root. Where one is missing (a fresh clone, CI) the
test skips and names it, so `pytest -rs` lists every check that did NOT run; where the data is there, the test runs as before."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def pytest_configure(config):
    config.addinivalue_line("markers", "needs(*paths): skip unless these git-ignored paths (from the repository root) exist")


def pytest_collection_modifyitems(items):
    for item in items:
        missing = [p for mark in item.iter_markers("needs") for p in mark.args if not (ROOT / p).exists()]
        if missing:
            item.add_marker(pytest.mark.skip(reason=f"git-ignored local data missing: {', '.join(missing)}"))
