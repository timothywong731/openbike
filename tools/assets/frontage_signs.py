"""Generate the original shop fascia lettering for the London frontage atlas.

Invented names only, eight a trade (LondonFacades.SignBlock: pubs, cafes, dining rooms, tea rooms, tailors and outfitters, books and
records, florists, grocers): no real shop, chain or brand. Set in Nunito ExtraBold (OFL), each name as large as its row allows, so a
fascia reads from the saddle across a London street (delivery plan F3).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
NAMES = (
    "THE LANTERN & OAK",
    "THE COPPER HART",
    "THE QUILL & ANCHOR",
    "ROSE & FINCH",
    "THE GILDED STOAT",
    "THE STOCKBRICK INN",
    "THE WIMPOLE TAP",
    "THE IRON HERON",
    "THIMBLE COFFEE",
    "NORTH ROW ESPRESSO",
    "THE CLAY CUP",
    "EARLY BIRD CAFE",
    "THE BAKER'S TABLE",
    "THE FINCH BAKERY",
    "WAGTAIL COFFEE",
    "HINDE ST. CAFE",
    "TABLE ON WIGMORE",
    "THE SOUTH WINDOW",
    "ORCHARD BRASSERIE",
    "TAVISTOCK GRILL",
    "THE COPPER KETTLE",
    "THE GROVE",
    "PARK & CO. DINING",
    "WEST END KITCHEN",
    "ROSEHIP TEA ROOM",
    "THE TEA DRESSER",
    "ELDER & EARL",
    "STOCKBRICK TEAS",
    "THE PORCELAIN CUP",
    "PORTMAN TEA ROOMS",
    "THE LACE PARLOUR",
    "LANE & CUP",
    "CUT & SEAM",
    "THE LINEN ROOM",
    "PORTMAN TAILORS",
    "HOUNDSTOOTH",
    "LARK & LINEN",
    "SILK & SAGE",
    "SEYMOUR TAILORS",
    "OXFORD OUTFITTERS",
    "THE FOLDED PAGE",
    "MONTAGU BOOK ROOM",
    "HART & LEAF BOOKS",
    "CHAPTER HOUSE",
    "MARYLEBONE BOOKS",
    "PAPER & INK",
    "LANE RECORDS",
    "BRASS NEEDLE RECORDS",
    "DAHLIA STUDIO",
    "PETAL & THORN",
    "HINDE STREET BLOOMS",
    "CLOVER STEMS",
    "PORTMAN FLOWERS",
    "MONTAGU FLORIST",
    "CLOVER & THYME",
    "HOLLYHOCK FLOWERS",
    "HEARTH PROVISIONS",
    "THE LITTLE LARDER",
    "ORCHARD PANTRY",
    "MARKET & VINE",
    "THE LONDON PANTRY",
    "MAYFAIR GROCERS",
    "THE CORNER DELI",
    "WEST END GOODS",
)
assert len(NAMES) == 64
WIDTH, ROW = 512, 64
image = Image.new("L", (WIDTH, len(NAMES) * ROW))
draw = ImageDraw.Draw(image)


def font(size):
    f = ImageFont.truetype(str(ROOT / "game/assets/fonts/Nunito.ttf"), size)
    f.set_variation_by_axes([800])   # ExtraBold: the variable font defaults to ExtraLight, too thin to read at riding distance
    return f


FONTS = {size: font(size) for size in range(24, 41)}
for i, name in enumerate(NAMES):
    y = ROW * (i + .5)
    room = WIDTH - (100 if i % 4 == 2 else 56)   # clear of the lozenges
    size = max(s for s in FONTS if s == 24 or draw.textlength(name, font=FONTS[s]) <= room)
    draw.text((WIDTH / 2, y), name, font=FONTS[size], anchor="mm", fill=255)
    if i % 4 == 1:
        draw.line((84,y+22,WIDTH-84,y+22), fill=168, width=2)
    if i % 4 == 2:
        for x in (29, WIDTH-29):
            draw.polygon(((x-7,y),(x,y-7),(x+7,y),(x,y+7)),fill=205)
image.save(ROOT / "game/assets/textures/urban/frontage-signs.png", optimize=True)
