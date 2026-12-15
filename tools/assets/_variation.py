"""Per-instance variation masks for street props (furniture plan §4.3, art bible §3 "Paint and state slots").

Every new street mesh carries a second UV map, `Mask` (glTF TEXCOORD_1, Godot UV2), beside its first one:

- UV2.x, the paint slot: 0 fixed (galvanised, glass, stone, rubber), 0.25 primary paint, 0.5 secondary or band paint, 0.75 lid or
  accent. The game multiplies a painted face's vertex colour by the slot's palette tint, so author painted faces white x occlusion.
- UV2.y, the state code `1 + 8*slot + mask` / 256, the frontages' `Bay.shown` convention: state slot 0-6, mask a bit per state
  (bit s set: the face shows in state s, s = 0-2). The game rolls one state per slot per instance (Core `PropVariation`) and drops
  the faces whose bit is off. Any UV2.y of 0.25 or more (no code) means always shown.

glTF stores v flipped (1 - v), so Blender holds 1 - code/256. A face this module never touches reads (0, 1) in Godot: fixed paint,
always shown. Call these on a part's mesh before the parts are joined, or pass `faces` (polygon indices) on a joined mesh.
"""

MASK = "Mask"
PAINT = {0: 0.0, 1: 0.25, 2: 0.5, 3: 0.75}   # paint slot -> UV2.x
ALWAYS = 1.0                                   # UV2.y of a face with no state code


def state_code(slot, mask):
    """The frontages code for state slot 0-6 shown in the states whose bits are set in mask (1-7)."""
    assert 0 <= slot <= 6 and 1 <= mask <= 7, (slot, mask)   # slot 7 would reach UV2.y 0.25, which means always shown
    return 1 + 8 * slot + mask


def godot_uv2(paint_slot=0, code=0):
    """The (UV2.x, UV2.y) Godot reads for a face: paint slot 0-3 and state code (0: always shown)."""
    return PAINT[paint_slot], code / 256 if code else ALWAYS


def decode(uv2):
    """Inverse of godot_uv2 for one (x, y): (paint slot, state code or 0)."""
    x, y = uv2
    return round(x * 4), round(y * 256) if y < 0.25 else 0


def _layers(mesh):
    """The mesh's Mask layer, made second: a mesh with no UV map gets an empty `UVMap` first, so Mask always exports as TEXCOORD_1."""
    if MASK in mesh.uv_layers:
        return mesh.uv_layers[MASK]
    if not len(mesh.uv_layers):
        mesh.uv_layers.new(name="UVMap")
    assert len(mesh.uv_layers) == 1, f"{mesh.name}: Mask must be the second UV map, found {[u.name for u in mesh.uv_layers]}"
    mask = mesh.uv_layers.new(name=MASK)
    for loop in mask.data:   # Blender v 0 is glTF v 1: always shown
        loop.uv = (0.0, 0.0)
    return mask


def _loops(mesh, faces):
    polys = mesh.polygons if faces is None else (mesh.polygons[i] for i in faces)
    return [li for p in polys for li in p.loop_indices]


def paint(mesh, slot, faces=None):
    """Paint slot 0-3 on the mesh's faces (all, or the polygon indices in faces)."""
    x = PAINT[slot]
    mask = _layers(mesh)
    for li in _loops(mesh, faces):
        mask.data[li].uv = (x, mask.data[li].uv[1])


def state(mesh, slot, mask, faces=None):
    """The faces show only in the states of state slot 0-6 whose bits are set in mask (1-7): e.g. a sticker on slot 0 shown in state 1
    is state(m, 0, 0b010); a closed lid state(m, 1, 0b001) and the open lid state(m, 1, 0b010)."""
    v = 1 - state_code(slot, mask) / 256   # glTF flips v
    layer = _layers(mesh)
    for li in _loops(mesh, faces):
        layer.data[li].uv = (layer.data[li].uv[0], v)


# The kit scripts' swatch names for painted faces (white x occlusion; urban.PALETTE, the street_* SWATCHES): name -> (paint slot,
# (state slot, mask) or None). A "-cavity" suffix (the swatch x the cavity occlusion) takes its base name's entry.
NAMED = {"paint": (1, None), "paint2": (2, None), "paint3": (3, None)}


def by_name(mesh, names, table=NAMED):
    """Paint and state codes per face from its swatch name (names: one per polygon, as urban.KitMesh.finishes holds them). A mesh with
    no named face is left without a Mask layer, so a GLB this does not concern exports as before."""
    groups = {}
    for i, name in enumerate(names):
        entry = table.get(name.removesuffix("-cavity"))
        if entry:
            groups.setdefault(entry, []).append(i)
    for (slot, code), faces in groups.items():
        if slot:
            paint(mesh, slot, faces)
        if code:
            state(mesh, *code, faces)
    return bool(groups)
