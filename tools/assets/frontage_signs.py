"""Generate the original shop fascia lettering for the London frontage atlas."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
NAMES = (
    "MARYLEBONE BOOKS", "THE BAKER'S TABLE", "PARK & CO.", "ORCHARD OPTICAL",
    "WEST END GOODS", "PAPER & INK", "THE CORNER DELI", "OXFORD OUTFITTERS",
    "PORTMAN FLOWERS", "NORTH STAR COFFEE", "THE GROVE", "LANE RECORDS",
    "BOND STREET STUDIO", "THE LONDON PANTRY", "SEYMOUR TAILORS", "WIMPOLE HOME",
    "WIGMORE HATTERS", "LARK & LINEN", "THE FINCH BAKERY", "MONTAGU FLORIST",
    "MARBLE NEWS", "THE LACE SHOP", "NORTH ROW CYCLES", "THE READING ROOM",
    "MAYFAIR GROCERS", "SILK & SAGE", "HINDE ST. CAFE", "RED LION RECORDS",
    "WEST END POTTERY", "THE COPPER KETTLE", "DUKE STREET PRINTS", "CLOVER & THYME",
)
WIDTH, ROW = 512, 64
image = Image.new("L", (WIDTH, len(NAMES) * ROW))
draw = ImageDraw.Draw(image)
fonts = [ImageFont.truetype(str(ROOT / "game/assets/fonts/Nunito.ttf"), size) for size in (27,32,36)]
for i, name in enumerate(NAMES):
    y = ROW * (i + .5)
    font = fonts[(i * 5) % 3]
    draw.text((WIDTH / 2, y), name, font=font, anchor="mm", fill=255)
    if i % 4 == 1:
        draw.line((84,y+22,WIDTH-84,y+22), fill=168, width=2)
    if i % 4 == 2:
        for x in (29, WIDTH-29):
            draw.polygon(((x-7,y),(x,y-7),(x+7,y),(x,y+7)),fill=205)
image.save(ROOT / "game/assets/textures/urban/frontage-signs.png", optimize=True)
