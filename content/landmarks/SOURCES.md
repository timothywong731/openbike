# Palace pilot sources

## Original authored models

`buckingham-palace.blend`, `game/assets/models/landmarks/buckingham-palace.glb`, `victoria-memorial.glb` and `palace-furniture.glb` are original OpenBike geometry, authored with `tools/assets/palace.py`, under the project's MIT licence. No third-party landmark model, photographic texture, scan or generated concept bitmap is embedded in these assets.

The saved Blender file uses metres and a local BNG anchor at E529076, N179683. Blender +Y is north; glTF export converts to Godot's north -Z. It contains separately named Palace, memorial and furniture collections, a review camera and a daylight rig. Source camera/lights are excluded from the three GLB exports. Use an isolated/background Blender process when rebuilding; the script resets that process's scene.

Rebuild from the repository root, with the existing London world data present:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --factory-startup --python-exit-code 1 --python tools/assets/palace.py
```

The generator asserts finite geometry, the Palace frame, road clearance for placed lamps/trees, output existence and triangle ceilings. `asset-stats.json` records the resulting source counts. Godot's import presets generate mesh LODs and shadow meshes. Repeated static ornament is merged per material; the exported entire site is below 100k source triangles. The GLBs contain no external texture dependencies.

## Site data and visual references

- Palace footprint `osm-5208404`, memorial `osm-374945234`, sculpture groups `osm-554703202` / `osm-554703205`, road placement and local tree/height context: the project's existing OpenStreetMap/Environment Agency world build. **© OpenStreetMap contributors**, ODbL; **Contains Environment Agency information © Environment Agency and database right**, Open Government Licence v3.0. These credits remain in the game's existing world-data attribution.
- Architectural interpretation: [Royal Household Palace report, architectural history on page 7](https://www.royal.uk/sites/default/files/media/buckingham_palace_reservicing_programme_summary_report.pdf#page=11).
- Monument interpretation and initial registration reference: [Historic England, Queen Victoria Memorial](https://historicengland.org.uk/listing/the-list/list-entry/1273864).
- Formal gardens and scarlet planting direction: [The Royal Parks, St James's Park monuments and Memorial Gardens](https://www.royalparks.org.uk/visit/parks/st-jamess-park/monuments).
- Gate, lantern and paving observations: historical Street View panoramas identified in the [approved design](../../docs/superpowers/specs/2026-12-05-buckingham-palace-design.md). Used for observation only; no imagery was traced, extracted or converted into meshes/textures.
- Timothy's supplied concepts and the generated design preview establish style. They are review documents only and are not shipped in the game.

Sculptures, coats of arms, roof details and rear elevations are deliberately simplified into readable low-poly shapes, rather than claimed as exact architectural/sculptural reproductions. The cycling graph and terrain measurements are retained.

## People and shaders

Gate visitors reuse the existing Kenney Animated Characters models/skins and idle animation, CC0, already documented in `game/assets/SOURCES.md`. Their visible count is reserved from the existing walker budget only near the Palace. Leaves reuse OpenBike's foliage sway shader; fountain water reuses its water shader. No new asset licence or runtime service is required.
## Nearby London landmarks

Admiralty Arch, Apsley Gate and Marble Arch use original Blender meshes, with the supplied concepts and photos for visual reference and cached OpenStreetMap and Environment Agency data for fitting. The [London design](../../docs/superpowers/specs/2026-12-05-london-nearby-design.md) records the Historic England and Royal Parks references. Admiralty's widths and its southern connection were fitted to the user's follow-up photo. Its three carriage openings share a 10.30 m span and 3.28 m head rise. Gate lettering and relief are simplified. The Marble Arch southeast return tapers to fit the mapped cycle ribbon.

From the repository root, run `blender -b --factory-startup --python-exit-code 1 --python tools/assets/admiralty.py` and `blender -b --factory-startup --python-exit-code 1 --python tools/assets/park_landmarks.py`. Each script saves editable sources and exports metre-scale GLBs and validates the routed passages. The Palace script accepts `-- --furniture-only` to update the fitted approaches while retaining the two existing monument exports.

## Wellington Arch

[wellington-arch.blend](wellington-arch.blend) and its GLB replace the generated passage at OSM footprint `osm-24923117`. The fitted monument uses one barrel vault, fluted Corinthian columns, carved cornice bands and a faceted bronze quadriga with four horses and a winged Peace figure. The model uses the supplied Wellington Arch concept and the observed Portland stone structure. [Historic England listing](https://historicengland.org.uk/listing/the-list/list-entry/1278092) · [Google Street View, August 2022](https://www.google.com/maps/@?api=1&map_action=pano&pano=0Z6Q5HHgsc8JnCVxQf2Q4Q&heading=236&pitch=14)

Rebuild using `blender -b --factory-startup --python-exit-code 1 --python tools/assets/wellington.py` with London world data present. The original geometry is anchored at BNG E528445.05, N179799.05. The generator verifies the route's full width and 6 m of clearance through the vault using the actual track elevations. It exports 11,628 triangles in two materials and rises 21.42 m above pavement. Blender’s game asset check passed. The assembly retains hidden contact faces and uses overlapping planar UVs for the procedural stone finish. The arch is on **Hyde Park Corner ⇄ Charing Cross**.
