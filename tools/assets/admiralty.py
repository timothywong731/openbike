"""Model Admiralty Arch with Blender in an isolated background process.

blender --background --factory-startup --python-exit-code 1 --python tools/assets/admiralty.py

Open references only (content/landmarks/SOURCES.md): the plan from the cached OSM footprint (relation 17074208, a multipolygon; its
two crescent faces in SECTIONS); heights from the EA LiDAR 1 m DSM/DTM composites (the street 7.35-7.5 m OD under the arch, the
centrepiece's blind attic and its end blocks 29.2-29.3 m, the wings' mansard roofs a flat 26.0 m); the storeys, orders and parapets
from Historic England's list entry 1238982 (two storeys, an attic storey, a dormered slate mansard and a basement; the centrepiece's
banded triple carriage arches under engaged giant Corinthian columns, the wings' giant pilasters; a balustraded parapet; a blind attic
with the bronze inscription; channelled, pedimented end pavilions facing the Mall); the levels between from look-only Wikimedia Commons
photographs scaled to those heights (the main cornice 12.7 m above the street, the attic storey and balustrade above it). Art bible
palette as vertex colour (`Finish`, linear) in three materials: Portland Stone (the game's ashlar shader), London Finish, London Glazing.

The arcade was measured on Diliff's frontal, perspective-corrected Commons photograph (June 2009), scaled from the street at the
central arch's piers (7.5 m) to the blind attic's top (29.25 m), 40.4 px/m; the pedestrian bays stand nearer the camera, so they were
scaled by the giant column beside each (pedestal top 9.70 m to capitals, 4 % larger there). Reading error about 0.1 m:
- carriage arches: semicircular, 6.07 m span, springing 14.13 m OD, crown 17.16 m (SPRING, SPRING + CARRIAGE_RISE);
- pedestrian arches: semicircular heads, spans 2.28 m (north) and 2.16 m (south), springing 10.49 and 10.70 m (PEDESTRIAN_SPRING
  takes 10.60), heads 1.17 and 1.10 m (PEDESTRIAN_RISE takes 1.17);
- the central gate (gate()): its transom 14.1 m, its gilt crest centred at 15.7 m.

Gameplay fits, not measurements: the three carriage arches span 10.30 m (CARRIAGE_RADIUS; the real ones 6.07 m) so the Mall's 9 m
ride passes through the northern one, with the measured springing and crown, so their heads are segmental; their pitch (11.95 m, the
real one 8.0 m) and the pedestrian arches' places follow from the widened spans, and the arcade is centred on the ridden arch, so the
centrepiece runs about 4.7 m further south than the LiDAR attic does; the south pedestrian arch spans 2.06 m to keep a pier beside the
widened southern carriage arch.
"""
import bisect
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import palace
from _lettering import outline

ORIGIN = (529967.8, 180310.29)
ANGLE = 1.084553
SIN, COS = math.sin(ANGLE), math.cos(ANGLE)
BASE = 4.85      # the basement areas' floor (m OD, as every height here)
STREET = 7.5     # the Mall under the arch (LiDAR DTM 7.35-7.5)
SPRING = 14.13           # the carriage arches' springing and head (measured; the docstring)
CARRIAGE_RADIUS = 5.15   # their half-span: a gameplay fit (the real arches 3.03 m)
CARRIAGE_RISE = 3.03
PEDESTRIAN_SPRING = 10.60
PEDESTRIAN_RISE = 1.17
ORDER = 18.50    # the giant order's capitals: its entablature starts (11.0 m above the street)
CORNICE = 20.20  # the main cornice's top (12.7 m: the wing photographs, scaled to the LiDAR roofs)
ATTIC = 23.10    # the attic storey's cornice
PARAPET = 24.50  # the balustrade's coping
MANSARD = 26.00  # the dormered slate mansard's top: the LiDAR wing roofs, a flat 26.0
TOP = 29.25      # the centrepiece's blind attic and its end blocks (LiDAR 29.2-29.3)
POLE = 9.10      # the attic flagpole above TOP (too thin for the LiDAR; kept from 0.12)
PAVILION = 27.0  # the end pavilions' tops facing the Mall (LiDAR 26.3-26.8 at the crescent's ends, photographs above the mansard)

# From north to south, sections through the two cached crescent elevations.
# The two faces diverge toward the ends where they meet the return buildings.
SECTIONS = (
    (-16.0, 25.55, -24.35, -15.24),
    (-14.6, 23.00, -21.50, -13.84),
    (-13.0, 18.62, -18.35, -10.73),
    (-10.5, 14.52, -14.40, -8.33),
    (-8.0, 11.46, -10.00, -6.48),
    (-5.25, 9.02, -5.42, -5.32),
    (-1.9, 6.46, -1.90, -4.92),
    (2.1, 4.42, 2.10, -5.77),
    (5.45, 3.60, 5.45, -6.52),
    (9.5, 3.20, 7.96, -7.78),
    (13.5, 3.33, 11.75, -9.56),
    (18.2, 4.27, 15.80, -13.13),
    (23.3, 7.00, 18.80, -15.71),
    (27.4, 9.64, 21.40, -19.85),
    (30.2, 12.73, 22.63, -22.94),
    (32.4, 16.63, 23.48, -28.35),
    (33.65, 19.45, 23.10, -30.72),
    (34.15, 19.42, 23.76, -31.43),
    (37.55, 18.93, 26.43, -34.42),
    (40.20, 18.16, 28.30, -35.61),
)
STATIONS = tuple(s[0] for s in SECTIONS)
NORTH_END, SOUTH_END = STATIONS[0], STATIONS[-1]
OPENINGS = (
    (-8.02, 1.14, PEDESTRIAN_SPRING, PEDESTRIAN_RISE),
    (0.10, CARRIAGE_RADIUS, SPRING, CARRIAGE_RISE),
    (12.05, CARRIAGE_RADIUS, SPRING, CARRIAGE_RISE),
    (23.95, CARRIAGE_RADIUS, SPRING, CARRIAGE_RISE),
    (30.82, 1.03, PEDESTRIAN_SPRING, PEDESTRIAN_RISE),
)
STONE = ("Limestone", "Limestone Warm", "Limestone Pale")
STONE_MAT, FINISH_MAT, GLAZING_MAT = "Portland Stone", "London Finish", "London Glazing"
MATERIALS = {STONE_MAT: (.87, 0), FINISH_MAT: (.81, .06), GLAZING_MAT: (.33, .08)}   # roughness, metallic (art bible section 3)
# Each tone the geometry names: its material and its albedo (art bible section 2: slate, lead, cast iron, bronze, gilt; the window glass
# and white sashes as the frontage kit's). The stone is the bible's Portland #ebddc4 and its shades at 0.78 in linear light: at #ebddc4
# the crescent's face, square to the golden-hour sun, clipped to #fff9dc in game (the concept's sunlit Portland is #fee8cf).
TONES = {
    "Limestone": (STONE_MAT, "d3c6af"), "Limestone Warm": (STONE_MAT, "cdbea5"), "Limestone Pale": (STONE_MAT, "d6cbb7"),
    "Limestone Trim": (STONE_MAT, "d9d0be"), "Limestone Shade": (STONE_MAT, "bdaf97"), "Soffit": (STONE_MAT, "ab9e86"),
    "Recess": (STONE_MAT, "897f6e"),
    "Window Sash": (FINISH_MAT, "eee5d3"), "Lead": (FINISH_MAT, "b0aeb7"), "Slate": (FINISH_MAT, "897f80"),
    "Iron": (FINISH_MAT, "1c1b20"), "Bronze": (FINISH_MAT, "59504e"),
    "Window Glass": (GLAZING_MAT, "526b7e"), "Gilt": (GLAZING_MAT, "d9a52a"),
}


def xyz(p):
    q, d, z = p
    return (q * COS - d * SIN, -q * SIN - d * COS, z)


class ArchBatch(palace.Batch):
    def mesh(self, vertices, faces, material):
        # The author's crosswise/frontward axes reverse Blender's handedness.
        super().mesh(vertices, [tuple(reversed(f)) for f in faces], material)

    def finish(self):
        """One mesh per material (three draw calls), each tone a face colour in the `Finish` attribute."""
        groups = defaultdict(lambda: ([], [], []))
        for tone, (vertices, faces, _) in self.parts.items():   # palace's tints: unused, the tones are vertex colours
            material, hexcode = TONES[tone]
            verts, polys, colours = groups[material]
            start = len(verts)
            verts.extend(vertices)
            polys.extend(tuple(start + i for i in f) for f in faces)
            colours.extend([tuple(palace.linear(int(hexcode[i:i + 2], 16) / 255) for i in (0, 2, 4))] * len(faces))
        collection = bpy.data.collections.new(self.name)
        bpy.context.scene.collection.children.link(collection)
        for material, (verts, polys, colours) in groups.items():
            assert all(math.isfinite(x) for v in verts for x in v), material
            mesh = bpy.data.meshes.new(f"{self.name}_{material}")
            mesh.from_pydata(verts, [], polys)
            mesh.materials.append(palace.MATERIALS[material])
            finish = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
            for polygon, colour in zip(mesh.polygons, colours):
                for li in polygon.loop_indices:
                    finish.data[li].color = (*colour, 1)
            mesh.update()
            obj = bpy.data.objects.new(mesh.name, mesh)
            collection.objects.link(obj)
            self.objects.append(obj)


def profile(q, side):
    i = max(0, min(len(SECTIONS) - 2, bisect.bisect_right(STATIONS, q) - 1))
    a, b = SECTIONS[i:i + 2]
    t = (q - a[0]) / (b[0] - a[0])
    u, d = (0, 1) if side > 0 else (2, 3)
    return Vector((a[u] + (b[u] - a[u]) * t, a[d] + (b[d] - a[d]) * t))


def face(q, side, offset=0):
    p = profile(q, side)
    if offset:
        tangent = (profile(q + .08, side) - profile(q - .08, side)).normalized()
        p += Vector((-tangent.y, tangent.x)) * (side * offset)
    return p


def block(batch, a, b, low, high, material, front=0, rear=0, side=0, caps=(True, True)):
    """A four-corner horizontal strip with flat or sloping top and bottom."""
    heights = lambda value: (value, value) if isinstance(value, (float, int)) else value
    low, high = heights(low), heights(high)
    if side:
        outer, inner = (front, rear) if side > 0 else (rear, front)
        if side > 0:
            corners = [face(a, side, inner), face(b, side, inner), face(b, side, outer), face(a, side, outer)]
        else:
            corners = [face(a, side, outer), face(b, side, outer), face(b, side, inner), face(a, side, inner)]
    else:
        corners = [face(a, -1, rear), face(b, -1, rear), face(b, 1, front), face(a, 1, front)]
    vertices = [(p.x, p.y, h) for heights_at_ends in (low, high)
                for p, h in zip(corners, (*heights_at_ends, *heights_at_ends[::-1]))]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6)]
    if caps[0]:
        faces.append((3,0,4,7))
    if caps[1]:
        faces.append((1,2,6,5))
    batch.mesh(vertices, faces, material)


def band(batch, a, b, low, high, material, outer=0, inner=0, side=0):
    qs = [a, *(q for q in STATIONS if a < q < b), b]
    for l, r in zip(qs, qs[1:]):
        back, front = (outer, inner) if side < 0 else (inner, outer)
        block(batch, l, r, low, high, material, front, back, side, (l == a, r == b))


def box_at(batch, q, side, offset, z, sizes, material):
    p = face(q, side, offset)
    tangent = profile(q + .05, side) - profile(q - .05, side)
    batch.box((*p, z), sizes, material, math.atan2(tangent.y, tangent.x))


def pane(batch, p, tangent, side, z, width, height, material):
    a, b = p - tangent * width / 2, p + tangent * width / 2
    low, high = z - height / 2, z + height / 2
    batch.mesh([(*a, low), (*b, low), (*b, high), (*a, high)],
               [(0,1,2,3) if side < 0 else (3,2,1,0)], material)


def column(batch, q, side, base=STREET, tall=9.80, radius=.43, engaged=False):
    p = face(q, side, .27 if engaged else .52)
    box_at(batch, q, side, .30, base + .12, (radius * 2.85, 1.03, .24), "Limestone Shade")
    for z, h, r, rt in ((.22, .14, 1.30, 1.30), (.36, .12, 1.23, 1.05), (.48, .13, 1.05, 1.00),
                        (.61, tall - 1.23, 1.0, .83), (tall - .62, .14, .94, 1.02),
                        (tall - .48, .49, .95, 1.24)):
        batch.cylinder((*p, base + z), radius * r, h, "Limestone Trim", radius * rt, sides=8)
    box_at(batch, q, side, .37, base + tall + .04, (radius * 2.8, 1.02, .13), "Limestone Trim")
    for s in (-1, 1):
        v = profile(q + s * .06, side) - profile(q, side)
        v.normalize()
        batch.ellipsoid((p.x + v.x * radius, p.y + v.y * radius, base + tall - .24),
                        (radius * .37, radius * .37, .16), "Limestone Shade")


def window(batch, q, side, width, bottom, top, pediment=False):
    mid = (bottom + top) / 2
    height = top - bottom
    tangent_vector = profile(q + .07, side) - profile(q - .07, side)
    tangent = tangent_vector.length / .14
    tangent_vector.normalize()
    pane(batch, face(q, side, -.26), tangent_vector, side, mid, width + .06, height, "Recess")
    pane(batch, face(q, side, -.22), tangent_vector, side, mid, width - .05, height - .08, "Window Glass")
    for sign in (-1, 1):
        jamb = q + sign * (width / 2 + .08) / tangent
        box_at(batch, jamb, side, -.04, mid, (.18, .52, height + .14), "Limestone Trim")
    for z, out, w, h in ((bottom - .075, .11, width + .48, .16), (top + .07, .05, width + .37, .15)):   # the sill 5 mm proud of the band
        box_at(batch, q, side, out, z, (w, .53, h), "Limestone Trim")
    p = face(q, side, -.19)
    pane(batch, p, tangent_vector, side, mid, .049, height - .10, "Window Sash")
    for z in (bottom + height * .32, bottom + height * .67):
        pane(batch, p, tangent_vector, side, z, width - .08, .043, "Window Sash")
    if pediment:
        sil = top + .17
        ridge = (*face(q, side, .17), sil + .27)
        for s in (-1, 1):
            batch.beam((*face(q + s * (width / 2 + .15) / tangent, side, .17), sil),
                       ridge, .15, "Limestone Trim", .14)


def windows(batch, bays, left, right, bottom, top, width, side, heads=False):
    end = left
    step = (right - left) / len(bays)
    for q in bays:
        tangent = (profile(q + .07, side) - profile(q - .07, side)).length / .14
        half = min(width / (2 * tangent), step * .39)
        band(batch, end, q - half, bottom, top, "Limestone", .01, -.72, side)
        window(batch, q, side, 2 * half * tangent, bottom, top, heads)
        end = q + half
    band(batch, end, right, bottom, top, "Limestone", .01, -.72, side)


def piers(batch, left, right, side):
    band(batch, left, right, BASE, STREET + .07, "Limestone Shade", .13, -.09, side)
    band(batch, left, right, STREET + .07, STREET + .31, "Limestone Trim", .19, -.10, side)
    for i in range(math.ceil((ORDER - STREET - .31) / .79)):
        z = STREET + .31 + i * .79
        band(batch, left, right, z + .026, min(z + .79, ORDER), STONE[i % 3], .10, -.07, side)


def passage(batch, opening):
    q, radius, spring, rise = opening
    angles = [i * math.pi / 18 for i in range(19)]
    qs = sorted([q + radius * math.cos(t) for t in angles] +
                [station for station in STATIONS if abs(station - q) < radius])
    arch_height = lambda u: spring + rise * math.sqrt(max(0, 1 - ((u - q) / radius) ** 2))
    for a, b in zip(qs, qs[1:]):
        low = arch_height(a), arch_height(b)
        caps = a == qs[0], b == qs[-1]
        block(batch, a, b, low, ORDER, "Soffit", -.24, -.24, caps=caps)
        for side in (-1, 1):
            outer = .24 if radius > 2 else .18
            block(batch, a, b, low, ORDER, "Limestone Shade",
                  outer if side > 0 else -.24, outer if side < 0 else -.24, side, caps)
        # Shallow transverse stone courses catch light across the full barrel.
        for t in (.26, .69):
            corners = []
            for u, sign in ((a, -1), (b, -1), (b, 1), (a, 1)):
                p, p2 = profile(u, -1), profile(u, 1)
                corners.append(p.lerp(p2, t + sign * .115 / (p2 - p).length))
            verts = [(*p, z + lift) for lift in (-.105, .02)
                     for p, z in zip(corners, (*low, *low[::-1]))]
            batch.mesh(verts, [(0,3,2,1),(0,1,5,4),(2,3,7,6)], "Limestone Shade")
    # Individual radial stones expose the joints at both tunnel mouths.
    for side in (-1, 1):
        ring = .67 if radius > 2 else .34
        for i, t in enumerate(angles[:-1]):
            t1 = t + .008
            t2 = angles[i + 1] - .008
            ring_outline = ((radius, rise, t1), (radius + ring, rise + ring, t1),
                            (radius + ring, rise + ring, t2), (radius, rise, t2))
            verts = [(*face(q + r * math.cos(x), side, depth), spring + h * math.sin(x))
                     for depth in (.235, .345 + (.07 if i in (8, 9) else 0))
                     for r, h, x in ring_outline]
            faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
            batch.mesh(verts, faces if side < 0 else [f[::-1] for f in faces], STONE[i % 3])
        for s in (-1, 1):
            edge = q + s * radius
            a, b = sorted((edge, edge + s * ring))
            band(batch, a, b, spring - .18, spring - .02, "Limestone Trim", .36, .17, side)


def sweep(batch):
    # Through-tunnel piers carry the arch barrels. Wings have separate recessed facades.
    end = OPENINGS[0][0] - OPENINGS[0][1]
    for q, radius, spring, rise in OPENINGS:
        if end < q - radius:
            band(batch, end, q - radius, BASE, ORDER, "Soffit")
            for side in (-1, 1):
                piers(batch, end, q - radius, side)
        passage(batch, (q, radius, spring, rise))
        end = q + radius
    arch_left, arch_right = OPENINGS[0][0] - OPENINGS[0][1], end
    for left, right, count in ((NORTH_END, arch_left, 6), (arch_right, SOUTH_END, 5)):
        band(batch, left, right, BASE, ORDER - .02, "Limestone Shade", -.73, -.73)
        for side in (-1, 1):
            piers(batch, left, left + .28, side)
            piers(batch, right - .28, right, side)
            bays = [left + (i + .5) * (right - left) / count for i in range(count)]
            floor = STREET + .45
            band(batch, left, right, BASE, floor, "Limestone Shade", .17, -.72, side)
            below = floor
            for bottom, top, heads in ((STREET + 2.3, STREET + 5.6, True), (STREET + 6.4, STREET + 9.6, False)):
                band(batch, left, right, below, bottom, "Limestone", .018, -.72, side)
                windows(batch, bays, left, right, bottom, top, 1.15, side, heads)
                below = top
            band(batch, left, right, below, ORDER, "Limestone", .05, -.72, side)
            for q in [left + i * (right - left) / count for i in range(1, count)]:
                column(batch, q, side, STREET + .33, ORDER - STREET - .33 - .11, .25, True)

    band(batch, NORTH_END, SOUTH_END, ORDER, ATTIC - .05, "Limestone Shade", -.74, -.74)
    stretch = (CORNICE - ORDER) / 1.18   # the entablature's mouldings, as drawn at 1.18 m, stretched to the measured 1.70 m
    for side in (-1, 1):
        for q in (-5.86, 6.60, 17.99, 29.46):
            column(batch, q, side, tall=ORDER - STREET - .11, radius=.48)
        for z, h, offset, mat in (
            (0, .27, .30, "Limestone Shade"), (.27, .41, .40, "Limestone"),
            (.68, .16, .55, "Limestone Trim"), (.84, .22, .63, "Limestone Trim"),
            (1.06, .12, .43, "Limestone Shade"),
        ):
            band(batch, NORTH_END, SOUTH_END, ORDER + z * stretch, ORDER + (z + h) * stretch, mat, offset, -.77, side)
        for z, h, offset, mat in (
            (ATTIC - .66, .24, .33, "Limestone Trim"), (ATTIC - .42, .14, .44, "Limestone Trim"),
            (ATTIC - .28, .28, .31, "Limestone Shade"), (PARAPET - .33, .15, .37, "Limestone Shade"),
            (PARAPET - .18, .18, .46, "Limestone Trim"),
        ):
            band(batch, NORTH_END, SOUTH_END, z, z+h, mat, offset, -.77, side)
        count = 110
        for i in range(count):
            q = NORTH_END + (i + .5) * (SOUTH_END - NORTH_END) / count
            box_at(batch, q, side, .43, ORDER + .64 * stretch, (.13, .27, .14 * stretch), "Limestone Shade")
        # The attic storey: a window over each bay below the attic cornice
        bays = [NORTH_END + (i + .5) * (SOUTH_END - NORTH_END) / 27 for i in range(27)]
        windows(batch, bays, NORTH_END, SOUTH_END, CORNICE + .25, ATTIC - .95, 1.00, side)
        for low, high in ((CORNICE, CORNICE + .25), (ATTIC - .95, ATTIC - .66)):
            band(batch, NORTH_END, SOUTH_END, low, high, "Limestone", .05, -.72, side)
        # The balustraded parapet
        band(batch, NORTH_END, SOUTH_END, ATTIC, ATTIC + .12, "Limestone Trim", .16, -.77, side)
        for i in range(70):
            q = NORTH_END + (i + .5) * (SOUTH_END - NORTH_END) / 70
            p = face(q, side, .12)
            if i % 4:
                batch.cylinder((*p, ATTIC + .12), .12, .42, "Limestone Trim", .08, sides=5)
                batch.cylinder((*p, ATTIC + .54), .08, .53, "Limestone Trim", .11, sides=5)
            else:
                box_at(batch, q, side, .12, ATTIC + .60, (.44, .52, .96), "Limestone")
        mansard(batch, side, bays)
    band(batch, NORTH_END, SOUTH_END, ATTIC - .05, ATTIC + .05, "Lead", -.77, -.77)
    band(batch, NORTH_END, SOUTH_END, MANSARD - .12, MANSARD, "Lead", -2.55, -2.55)


def slope(batch, a, b, side, low, high, near, far, material):
    """A roof slope along one face from (near offset, low) up to (far offset, high), with end caps."""
    qs = [a, *(q for q in STATIONS if a < q < b), b]
    for l, r in zip(qs, qs[1:]):
        verts = [(*face(l, side, near), low), (*face(r, side, near), low), (*face(r, side, far), high), (*face(l, side, far), high)]
        batch.mesh(verts, [(0, 1, 2, 3) if side < 0 else (3, 2, 1, 0)], material)
    for q, flip in ((a, side > 0), (b, side < 0)):
        verts = [(*face(q, side, near), low), (*face(q, side, far), low), (*face(q, side, far), high)]
        batch.mesh(verts, [(0, 1, 2) if flip else (2, 1, 0)], material)


def mansard(batch, side, bays):
    """The dormered slate mansard behind the balustrade (Historic England), its top the LiDAR's 26.0 m."""
    slope(batch, NORTH_END, SOUTH_END, side, ATTIC + .05, MANSARD - .12, -.95, -2.55, "Slate")
    for q in bays[1::3]:
        box_at(batch, q, side, -1.75, ATTIC + 1.45, (1.25, 1.0, 1.35), "Slate")
        tangent = (profile(q + .07, side) - profile(q - .07, side)).normalized()
        pane(batch, face(q, side, -1.23), tangent, side, ATTIC + 1.40, .78, .92, "Window Glass")


def medallion(batch, q, side, z, scale, offset=.40):
    """A carved cartouche standing proud of the face `offset` m out (the front of the block it is carved on)."""
    for dx, dz, w, h in ((0, 0, .44, .68), (0, -.77, .23, .15), (0, .75, .22, .12),
                         (-.46, -.26, .13, .39), (.46, -.26, .13, .39),
                         (-.42, .28, .10, .36), (.42, .28, .10, .36)):
        p = face(q + dx * scale, side, offset)
        batch.ellipsoid((*p, z + dz * scale), (w * scale, .19 * scale, h * scale), "Limestone Trim")


def return_wings(batch):
    returns = (
        ((-16,25.55),(-20.45,25.84),(-39.52,8.66),(-40.55,7.53),(-24.35,-15.24)),
        ((40.20,18.16),(44.78,-.60),(47.57,-3.93),(46.34,-6.50),
         (51.19,-27.65),(48.80,-31.49),(28.30,-35.61)),
    )
    for perimeter in returns:
        ring = list(reversed(perimeter)) if sum(a[0]*b[1]-b[0]*a[1] for a,b in
                                              zip(perimeter, perimeter[1:]+perimeter[:1])) < 0 else list(perimeter)
        n = len(ring)
        verts = [(*p, z) for z in (BASE, PARAPET) for p in ring]
        batch.mesh(verts, [tuple(range(n-1,-1,-1)), tuple(range(n,n*2))] +
                   [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], "Limestone")
        # The mansard behind the parapet: the outline drawn in toward its middle, slate to the LiDAR's 26.0 m with a lead flat
        middle = sum((Vector(p) for p in ring), Vector((0, 0))) / n
        span = max((Vector(p) - middle).length for p in ring)
        inner = [middle + (Vector(p) - middle) * (1 - 2.2 / span) for p in ring]
        roof = [(*p, z) for z in (PARAPET - .1, MANSARD) for p in inner]
        batch.mesh(roof, [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], "Slate")
        batch.mesh([(*p, MANSARD + .01) for p in inner], [tuple(range(n))], "Lead")
        for a,b in zip(perimeter[:-1],perimeter[1:]):
            start,end = Vector(a),Vector(b)
            distance = (end - start).length
            tangent = (end - start).normalized()
            sign = 1 if ring == list(perimeter) else -1
            normal = Vector((tangent.y, -tangent.x)) * sign
            yaw = math.atan2(tangent.y, tangent.x)
            for z, size, offset, material in ((STREET + .32,.35,.08,"Limestone Shade"), (13.5,.18,.08,"Limestone Trim"),
                                               (ORDER + .25,.42,.18,"Limestone Shade"), (CORNICE - .2,.32,.26,"Limestone Trim"),
                                               (ATTIC - .2,.32,.21,"Limestone Trim"), (PARAPET - .2,.40,.12,"Limestone")):
                p = (start + end) / 2 + normal * offset
                batch.box((*p,z),(distance+.18,.49,size),material,yaw)
            bays = max(1, round(distance / 4))
            for i in range(bays):
                p = start.lerp(end,(i+.5)/bays)
                for z, h in ((STREET + 3.95, 3.3), (STREET + 8.0, 3.2), (CORNICE + 1.2, 1.6)):
                    frame = p + normal * .06
                    light = p + normal * .14
                    batch.box((*frame,z),(1.29,.19,h+.14),"Limestone Trim",yaw)
                    pane(batch, light + normal * .03, tangent, -sign, z, 1.07, h, "Window Glass")
                    pane(batch, light + normal * .06, tangent, -sign, z, .054, h, "Window Sash")
    # The end pavilions facing the Mall: a channelled bay to the order's capitals, a pediment on the main cornice, then a block over
    # the mansard to PAVILION carrying a cartouche (Historic England; the seated figures at their feet are left out)
    for q in (NORTH_END + .53, SOUTH_END - .61):
        for side in (-1, 1):
            p = face(q, side, .30)
            box_at(batch, q, side, .11, (STREET + ORDER) / 2, (3.4, .70, ORDER - STREET), "Limestone Shade")
            for z in range(8, math.ceil(ORDER)):
                box_at(batch, q, side, .41, z, (3.25, .20, .92), STONE[z % 3])
            box_at(batch, q, side, .41, ORDER + .13, (4.38,.67,.26), "Limestone Trim")
            tangent = (profile(q + .07, side) - profile(q - .07, side)).normalized()
            for s in (-1, 1):
                truss = p + tangent * (2.2 * s)
                batch.beam((*truss, CORNICE + .1), (*p, CORNICE + 1.36), .25, "Limestone Trim", .60)
            box_at(batch, q, side, .06, (CORNICE + PAVILION - .29) / 2, (3.64, 1.15, PAVILION - .29 - CORNICE), "Limestone")
            box_at(batch, q, side, .22, PAVILION - .145, (4.05,1.55,.29), "Limestone Trim")
            medallion(batch, q, side, 15.6, 1.14, .45)
            medallion(batch, q, side, PAVILION - 2.6, .9, .64)


ATTIC_FACE = -.55   # the blind attic stands back behind the balustrade; its end blocks come forward to the facade
# The dedication's lines: (text, cap-height centre m OD, widest x-span m). Measured on the 1.3 lines in Blender's built-in font (size
# .66 stretched 1.43x, baselines 26.35 and 25.60): the centre is the mid-height of all their vertices (capitals only, no descenders).
DEDICATION = (("ANNO DECIMO EDWARDI SEPTIMI REGIS", 26.575, 17.377),
              ("VICTORIAE REGINAE CIVES GRATISSIMI MDCCCCX", 25.825, 21.533))


def buried(verts, faces, depth, cuts):
    """outline's letters without their backs, which the attic hides, with outline steps under 20 degrees straightened (the
    serifs' brackets, millimetres here), and cut at x in cuts, where the attic bends, so no face spans a bend: whole, the two lines
    cost 13,200 triangles, and the arch has 42,700 of its 50,000."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        if any(verts[i][2] > -depth / 2 + 1e-6 for i in f):
            bm.faces.new([vs[i] for i in f])
    bm.normal_update()   # dissolve_limit reads the face normals
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(20), verts=bm.verts[:], edges=bm.edges[:])
    for x in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    out = [v.co[:] for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return out


def attic(batch):
    """The centrepiece's blind attic over the arches to the LiDAR's 29.25 m, the bronze inscription on its Mall face."""
    band(batch, -4.74, 28.20, ATTIC, TOP - .15, "Limestone Shade", -.9, -.9)
    band(batch, -4.74, 28.20, TOP - .15, TOP - .03, "Lead", -.92, -.92)
    for side in (-1, 1):
        band(batch, -4.73, 28.19, ATTIC, TOP, "Limestone", ATTIC_FACE, -.92, side)
        for z, h, offset, mat in ((PARAPET + .1, .18, ATTIC_FACE + .12, "Limestone Shade"),
                                  (TOP - 1.0, .23, ATTIC_FACE + .18, "Limestone Trim"),
                                  (TOP - .77, .19, ATTIC_FACE + .27, "Limestone Shade"),
                                  (TOP - .58, .20, ATTIC_FACE + .29, "Limestone Trim")):
            band(batch, -4.73, 28.19, z, z+h, mat, offset, -.94, side)
        for q in (-4.65, 28.10):
            box_at(batch, q, side, .30, (ATTIC + TOP - .37) / 2, (2.2, 1.24, TOP - .37 - ATTIC), "Limestone")
            box_at(batch, q, side, .59, TOP - .185, (2.6,1.18,.37), "Limestone Trim")
            medallion(batch, q, side, (PARAPET + TOP) / 2, 1.0, .93)
    # The bronze dedication in Cinzel on the attic's Mall face, which band() draws straight between its corners at the stations:
    # the letters run along that face by arc length from q = 11.9 (q itself runs up to 12 % short of it on the steeper stretches,
    # and bends sharply in offset at the corners), cut at its corners, backs 2 cm inside it and fronts 1.5 cm proud.
    qs = [-4.73, *(q for q in STATIONS if -4.73 < q < 28.19), 28.19]
    corners = [face(q, 1, ATTIC_FACE) for q in qs]
    arc = [0]
    for a, b in zip(corners, corners[1:]):
        arc.append(arc[-1] + (b - a).length)
    k = bisect.bisect_right(qs, 11.9) - 1
    start = arc[k] + (arc[k + 1] - arc[k]) * (11.9 - qs[k]) / (qs[k + 1] - qs[k])

    def on_attic(lx, ly, lz):
        s = start + lx
        i = max(0, min(len(arc) - 2, bisect.bisect_right(arc, s) - 1))
        a, b = corners[i], corners[i + 1]
        t = (b - a).normalized()
        return (*(a.lerp(b, (s - arc[i]) / (arc[i + 1] - arc[i])) + Vector((-t.y, t.x)) * (lz - .0025)), ly)

    depth = .035
    for line, centre, span in DEDICATION:
        cap = .48 * min(1, span / outline(line, "roman", .48, depth, log=False)[2])
        verts, faces = buried(*outline(line, "roman", cap, depth)[:2], depth, [s - start for s in arc])
        batch.mesh([on_attic(lx, centre + ly, lz) for lx, ly, lz in verts], [tuple(reversed(f)) for f in faces], "Bronze")
    p = face(12.05, 1, -3.4)
    batch.cylinder((*p, TOP - .2), .072, POLE + .2, "Limestone Trim", .036, sides=8)
    batch.ellipsoid((*p, TOP + POLE), (.098,.098,.105), "Gilt")


def gate(batch):
    q, radius, spring, rise = OPENINGS[2]
    gate_line = lambda u: profile(u, -1).lerp(profile(u, 1), .52)
    center = gate_line(q)
    stations = [q - radius + .05, *(u for u in STATIONS if abs(u - q) < radius), q + radius - .05]
    for i in range(-20, 21):
        offset = i * .25
        top = spring + rise * math.sqrt(1 - (offset / radius) ** 2) - .18
        p = gate_line(q + offset)
        batch.box((*p, (STREET + top) / 2), (.045, .12, top - STREET), "Iron")
    for z in (7.66, 8.19, 11.65, 14.1):
        for a, b in zip(stations, stations[1:]):
            batch.beam((*gate_line(a), z), (*gate_line(b), z), .16, "Iron", .13)
    batch.ellipsoid((*center, 15.65), (.48,.145,.63), "Gilt")
    for s in (-1, 1):
        for i in range(8):
            t = i * .17
            batch.ellipsoid((center.x + s * (.18 + .63 * math.sin(t)), center.y - .075,
                             15.46 + .65 * math.cos(t)), (.08,.10,.12), "Gilt")


def verify(batch, arch, edge):
    assert all(obj.location.length == 0 for obj in batch.objects), "The origin must remain at the passage anchor."
    mesh_vertices = []
    mesh_faces = []
    for obj in batch.objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        start = len(mesh_vertices)
        mesh_vertices.extend(v.co.copy() for v in mesh.vertices)
        mesh_faces.extend(tuple(start + i for i in t.vertices) for t in mesh.loop_triangles)
    assert 18000 <= len(mesh_faces) <= 50000, len(mesh_faces)   # hero landmark LOD0 (art bible section 5)
    mesh_tree = BVHTree.FromPolygons(mesh_vertices, mesh_faces, all_triangles=True)

    points = edge["points"]
    half_width = edge["widthM"] / 2 + .1
    cross_sections = []
    for i, p in enumerate(points):
        ahead, behind = points[min(i + 1, len(points) - 1)], points[max(0, i - 1)]
        tangent = Vector((ahead["e"] - behind["e"], ahead["n"] - behind["n"])).normalized()
        right = Vector((tangent.y, -tangent.x))
        e, n = p["e"] - ORIGIN[0], p["n"] - ORIGIN[1]
        if math.hypot(e, n) < 70:
            cross_sections.append([Vector((e + sign * half_width * right.x, n + sign * half_width * right.y,
                                           p["h"] + .165)) for sign in (-1, 1)])
    checked = 0
    for (a, b), (c, d) in zip(cross_sections, cross_sections[1:]):
        if max(x.y for x in (a, b, c, d)) < -10 or min(x.y for x in (a, b, c, d)) > 22:
            continue
        for bottom in ((a, b, c), (b, d, c)):
            top = tuple(p + Vector((0, 0, 6)) for p in bottom)
            sides = [(0,2,1),(3,4,5),(0,1,4),(0,4,3),(1,2,5),(1,5,4),(2,0,3),(2,3,5)]
            ribbon = BVHTree.FromPolygons((*bottom, *top), sides, all_triangles=True)
            intersections = mesh_tree.overlap(ribbon)
            assert not intersections, (
                f"Mesh touches the riding envelope near {tuple(bottom[0])}. "
                f"First triangle: {[tuple(mesh_vertices[i]) for i in mesh_faces[intersections[0][0]]]}"
            )
            # Also catch details entirely enclosed by the ribbon and unable to touch its faces.
            lo_x, hi_x = min(p.x for p in bottom), max(p.x for p in bottom)
            lo_y, hi_y = min(p.y for p in bottom), max(p.y for p in bottom)
            origin, v, w = bottom
            v, w = v - origin, w - origin
            determinant = v.x * w.y - v.y * w.x
            for p in mesh_vertices:
                if lo_x <= p.x <= hi_x and lo_y <= p.y <= hi_y:
                    diff = p - origin
                    j = (diff.x * w.y - diff.y * w.x) / determinant
                    k = (v.x * diff.y - v.y * diff.x) / determinant
                    if j >= 0 and k >= 0 and j + k <= 1:
                        z = origin.z + j * v.z + k * w.z
                        assert not z <= p.z <= z + 6, f"Detail inside riding envelope at {tuple(p)}."
            checked += 1
    assert checked > 24
    for i, (q, radius, spring, _) in enumerate(OPENINGS):
        offsets = (0,) if i == 2 else (-.60 * radius, 0, .60 * radius)
        for delta in offsets:
            rear = profile(q + delta, -1)
            front = profile(q + delta, 1)
            direction = (front - rear).normalized()
            a = Vector(xyz((*(rear - direction * 1.1), spring - .8)))
            b = Vector(xyz((*(front + direction * 1.1), spring - .8)))
            hit = mesh_tree.ray_cast(a, (b-a).normalized(), (b-a).length)[0]
            assert (hit is not None) == (i == 2), f"Unexpected geometry in arch {i + 1}, offset {delta:.2f}: {hit}"
    bounds = [(min(v[i] for v in mesh_vertices), max(v[i] for v in mesh_vertices)) for i in range(3)]
    for i in range(2):
        measured = min(p[i] for p in arch["footprint"]) - ORIGIN[i], max(p[i] for p in arch["footprint"]) - ORIGIN[i]
        assert all(abs(a - b) < 2 for a, b in zip(bounds[i], measured)), (bounds, measured)
    assert BASE - .01 < bounds[2][0] <= arch["base_h"] + .02 and abs(bounds[2][1] - TOP - POLE) < .15, bounds
    assert len(batch.objects) == 3, [o.name for o in batch.objects]
    print(f"Admiralty Arch: {len(mesh_faces):,} triangles in {len(batch.objects)} material meshes, "
          f"{checked} swept ribbon triangles verified at {edge['widthM'] + .2:.1f} m wide × 6 m high.",
          flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palace.xyz = xyz
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["bng_origin"] = ORIGIN
    scene["source"] = "OpenBike original geometry from cached OSM, EA LiDAR, Historic England 1238982 and look-only Commons photographs."
    for name, (roughness, metallic) in MATERIALS.items():
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        nodes = material.node_tree.nodes
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Finish"
        shader = nodes.get("Principled BSDF")
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metallic
        material.node_tree.links.new(colour.outputs["Color"], shader.inputs["Base Color"])
        palace.MATERIALS[name] = material

    site = json.loads((palace.DATA / "chunks/1059_360/world.json").read_text())
    arch = next(a for a in site["arches"] if a["id"] == "osm-17074208")
    edge = next(e for e in json.loads((palace.DATA / "graph.json").read_text())["edges"] if e["id"] == "the-mall")
    assert (arch["e"], arch["n"]) == ORIGIN and arch["heading_rad"] == ANGLE
    assert arch["clear_opening_width_m"] == edge["widthM"]
    batch = ArchBatch("Admiralty Arch")
    sweep(batch)
    return_wings(batch)
    attic(batch)
    gate(batch)
    batch.finish()
    verify(batch, arch, edge)

    camera = bpy.data.objects.new("Arch Review", bpy.data.cameras.new("Arch Review"))
    scene.collection.objects.link(camera)
    camera.location = xyz((-4, 91, 13))
    camera.rotation_euler = (Vector(xyz((7, 7, 17))) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 47
    scene.camera = camera
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(palace.SOURCE / "admiralty-arch.blend"), compress=True)
    for obj in batch.objects:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(palace.OUT / "admiralty-arch.glb"), export_format="GLB",
        use_selection=True, export_animations=False, export_yup=True, export_apply=True,
        export_vertex_color="NAME", export_vertex_color_name="Finish",
        export_copyright="OpenBike original geometry, MIT; OSM/EA layout attribution in SOURCES.md",
    )


if __name__ == "__main__":
    main()
