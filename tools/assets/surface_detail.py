"""Generate the shared, seamless world-surface detail tile using only the standard library."""
import random
import struct
import zlib
from pathlib import Path

SIZE = 512
randomizer = random.Random(731)
grids = [[randomizer.uniform(-1, 1) for _ in range(n * n)] for n in (8, 32, 128)]


def lerp(a, b, t):
    return a + (b - a) * t


def field(grid, n, x, y):
    u, v = x * n / SIZE, y * n / SIZE
    i, j = int(u), int(v)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    lo = lerp(grid[j * n + i], grid[j * n + (i + 1) % n], a)
    hi = lerp(grid[((j + 1) % n) * n + i], grid[((j + 1) % n) * n + (i + 1) % n], a)
    return lerp(lo, hi, b)


def chunk(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))


def encode(x):
    return round(127.5 + 127 * x)


image = bytearray()
for y in range(SIZE):
    image.append(0)
    for x in range(SIZE):
        broad, mids, fine = (field(g, n, x, y) for g, n in zip(grids, (8, 32, 128)))
        grain = 0.30 * mids + 0.45 * fine + 0.25 * randomizer.uniform(-1, 1)
        image.extend((encode(grain), encode(broad), encode(0.65 * mids + 0.35 * fine)))

path = Path(__file__).resolve().parents[2] / "game/assets/textures/urban/surface-detail.png"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", SIZE, SIZE, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(image, 9)) + chunk(b"IEND", b""))
