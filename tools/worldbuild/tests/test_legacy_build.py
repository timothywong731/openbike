"""The M1 single-loop area must build byte-for-byte as before the network pipeline (the M1-M4 ride path reads it)."""
import hashlib
from pathlib import Path

import pytest

from worldbuild import build_area

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
PINNED = {  # sha256 of the regents_park build at 8fc8cc9, before the network pipeline; changed on purpose since (each says why)
    "world.json": "57843fb335d053ba77edb03c522ee03ef82fa201f07264c0b5e0180729f8d6af",   # M12: trees off drawn roads and walls; side streets (edges too) under the loop; terrain pads (heights by the terraces)
    "footpaths.json": "e200cb170b0060e83b236d1d72083a5926745984e12728d51d174a45a6b6752c",   # M12 terrain pads: paths on the levelled aprons
    "lanes.json": "a06790366b97a3946007604b50ec34cf4bd416663b1051d9dd2327f7de9ce965",   # M12 terrain pads: Marylebone Road by Park Crescent
    "poi.json": "fd9c3b466adca0ab9155f06378218470485b5ad438f9e419b2a4c8d857c9a715",   # M12: the trees moved (tree clusters); terrain pads
    "terrain.r32": "fb0ddfcf7110f445808e9721638ef84831d1d58e302500eed9390d34324250c6",   # M12: terrain pads level the terraces' basement areas
    "landcover.u8": "4a8d3e1ab7d1aa884552913b3ab8b75551affda1c826f197d946a31a00a9f918",   # M12: paved highway areas are never grass
}


@pytest.mark.skipif(not (RAW / "osm_regents_park.json").exists() or not list((RAW / "lidar" / "dtm").glob("*.tif")),
                    reason="regents_park inputs not cached")
def test_regents_park_builds_exactly_as_before(tmp_path):
    build_area.build("regents_park", tmp_path)
    got = {f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest() for f in PINNED}
    assert got == PINNED
