"""The rich-materials pilot's texture set (tools/assets/rich_textures.py): six square layers per strip, under the 15 MB budget."""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RICH = ROOT / "game/assets/textures/rich"


def webp_size(path):
    """Width and height of a lossy (VP8) or extended (VP8X) WebP."""
    data = path.read_bytes()[:40]
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if data[12:16] == b"VP8X":
        return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
    assert data[12:16] == b"VP8 ", data[12:16]
    w, h = struct.unpack_from("<HH", data, 26)
    return w & 0x3FFF, h & 0x3FFF


def test_two_strips_of_six_layers_under_budget():
    strips = sorted(RICH.glob("*.webp"))
    assert [p.name for p in strips] == ["rich-albedo.webp", "rich-nrm.webp"]
    for p in strips:
        assert webp_size(p) == (1024, 6 * 1024), p.name
        assert "slices/vertical=6" in (p.parent / (p.name + ".import")).read_text()
    assert sum(p.stat().st_size for p in strips) < 15e6
