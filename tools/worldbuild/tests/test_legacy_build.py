"""The M1 single-loop area must build byte-for-byte as before the network pipeline (the M1-M4 ride path reads it)."""
import hashlib
from pathlib import Path

import pytest

from worldbuild import build_area

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
PINNED = {  # sha256 of the regents_park build at 8fc8cc9, before the network pipeline; changed on purpose since (each says why)
    "world.json": "d310295fd66f215834c46ec11596d16f44be413682d685d1100cb6bb41812e60",
    "footpaths.json": "f87c0cc06c2f17ac718772077c64b94f31a08dd047dec72f1c31b69272b729d0",
    "lanes.json": "6d14e93d57f377802844ce3dc7c7d11c5a34f66744dccc79049d915b6185ac40",
    "poi.json": "8b4a628f8d1b1289c80ba8d702da66868aeab97c9306f6c38869cac85efdf2cb",
    "terrain.r32": "415aa72de470604248cb67afd4df8ce64dea72321472c5a3a57a6d2824391f1a",
    "landcover.u8": "4a8d3e1ab7d1aa884552913b3ab8b75551affda1c826f197d946a31a00a9f918",   # M12: paved highway areas are never grass
}


@pytest.mark.skipif(not (RAW / "osm_regents_park.json").exists() or not list((RAW / "lidar" / "dtm").glob("*.tif")),
                    reason="regents_park inputs not cached")
def test_regents_park_builds_exactly_as_before(tmp_path):
    build_area.build("regents_park", tmp_path)
    got = {f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest() for f in PINNED}
    assert got == PINNED
