"""Pack the rich-materials pilot's tiling texture set (docs/art/rich-materials-pilot.md) from CC0 Poly Haven scans.

Each surface class is a 1024 px layer of two Texture2DArrays, lossy WebP strips in game/assets/textures/rich/ (layers top to bottom
in SETS order, as rich.gdshaderinc's RICH_* indices):
- rich-albedo.webp: the scan's colour divided by its own mean in linear light, stored at half (128 = x1.0), so the vertex colour
  stays the tint and the tile only adds the pattern (brick faces, joints, aggregate) and its local hue shifts;
- rich-nrm.webp: R, G the OpenGL normal's x and y, B roughness, A ambient occlusion (the cavity the grime gathers in).

Sources are downloaded once into build/texture-sources/ (gitignored) and recorded in content/urban/SOURCES.md. Pillow only, no bpy:
build_assets.py runs it in plain Python. Run from anywhere: python tools/assets/rich_textures.py
"""
import urllib.request
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "build/texture-sources"
OUT = ROOT / "game/assets/textures/rich"
SIZE = 1024
QUALITY = 80
ALPHA_QUALITY = 70  # the occlusion only darkens the light grime: compressed harder (1.4: the set 6.3 -> 3.3 MB)

# class -> Poly Haven asset id (CC0, https://polyhaven.com/a/<id>); the tile's real width is in the shader (rich.gdshaderinc).
SETS = {
    "brick": "yellow_brick",            # London stock brick
    "stone": "sandstone_blocks_08",     # ashlar: Portland, Anston, Bath
    "slate": "roof_slates_03",          # Welsh slate roofs
    "metal": "metal_plate_02",          # lead and copper sheet roofs, domes
    "paving": "rectangular_paving",     # York stone flags
    "asphalt": "asphalt_01",            # the carriageway
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl", "Rough": "rough", "AO": "ao"}


def source(asset, kind):
    """The 1K JPG of one map, from the cache or Poly Haven's CDN."""
    path = CACHE / f"{asset}_{MAPS[kind]}_1k.jpg"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        url = f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_{MAPS[kind]}_1k.jpg"
        request = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
        path.write_bytes(urllib.request.urlopen(request, timeout=60).read())
    return Image.open(path)


def linear(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def layers(asset):
    """One class's albedo ratio (RGB) and packed normal, roughness and occlusion (RGBA), SIZE square."""
    diffuse = source(asset, "Diffuse").convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    bands = []
    for band in diffuse.split():
        mean = sum(n * linear(v) for v, n in enumerate(band.histogram())) / (SIZE * SIZE)
        bands.append(band.point(lambda v, m=mean: min(255, round(128 * linear(v) / m))))
    normal = source(asset, "nor_gl").convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    rough = source(asset, "Rough").convert("L").resize((SIZE, SIZE), Image.LANCZOS)
    ao = source(asset, "AO").convert("L").resize((SIZE, SIZE), Image.LANCZOS)
    r, g, _ = normal.split()
    return Image.merge("RGB", bands), Image.merge("RGBA", (r, g, rough, ao))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    albedo = Image.new("RGB", (SIZE, SIZE * len(SETS)))
    packed = Image.new("RGBA", (SIZE, SIZE * len(SETS)))
    for i, asset in enumerate(SETS.values()):
        a, p = layers(asset)
        albedo.paste(a, (0, i * SIZE))
        packed.paste(p, (0, i * SIZE))
    albedo.save(OUT / "rich-albedo.webp", quality=QUALITY, method=6)
    packed.save(OUT / "rich-nrm.webp", quality=QUALITY, alpha_quality=ALPHA_QUALITY, method=6)
    total = sum(p.stat().st_size for p in OUT.glob("*.webp"))
    print(f"rich textures: {len(SETS)} layers, {total / 1e6:.2f} MB in {OUT.relative_to(ROOT)}")
    assert total < 4e6, "the rich texture set must stay under 4 MB (no LFS)"


if __name__ == "__main__":
    main()
