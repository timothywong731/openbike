"""Generate the original shop fascia lettering for the London frontage atlas."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
NAMES = (
    "MARYLEBONE BOOKS", "THE BAKER'S TABLE", "PARK & CO.", "ORCHARD OPTICAL",
    "WEST END GOODS", "PAPER & INK", "THE CORNER DELI", "OXFORD OUTFITTERS",
    "PORTMAN FLOWERS", "NORTH STAR COFFEE", "THE GROVE", "LANE RECORDS",
    "BOND STREET STUDIO", "THE LONDON PANTRY", "SEYMOUR TAILORS", "WIMPOLE HOME",
)
WIDTH, ROW = 512, 64
image = Image.new("L", (WIDTH, len(NAMES) * ROW))
draw = ImageDraw.Draw(image)
font = ImageFont.truetype(str(ROOT / "game/assets/fonts/Nunito.ttf"), 32)
for i, name in enumerate(NAMES):
    draw.text((WIDTH / 2, ROW * (i + .5)), name, font=font, anchor="mm", fill=255)
image.save(ROOT / "game/assets/textures/urban/frontage-signs.png", optimize=True)
