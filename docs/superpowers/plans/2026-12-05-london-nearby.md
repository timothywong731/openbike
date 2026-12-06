# London textures, shadows and nearby landmarks implementation plan

Approved by Timothy with “approve”. Work in the existing Palace review worktree from `6cfe5e4`.

The [approved design](../specs/2026-12-05-london-nearby-design.md) defines the visual reference, scope, placement limits and delivery evidence. Model assets can be authored concurrently in separate Blender background processes. Calibrate materials in Godot before applying them to the new landmarks.

- [x] Calibrate the shared surface finish. Add an original mipmapped detail tile, sample road and terrain in metre coordinates, add stone variation to authored landmarks and retain road marking UVs. Tune the sun, ambient fill, vegetation palette and selected shadow casters for Godot Mobile. Compare Constitution Hill, Palace, Hyde and Regent's views with the baseline.
- [x] Produce the reusable London kit. Check actual GLB dimensions, triangle counts, material and pivot in `tools/assets/urban.py`. Use the existing batch helper and asset loader. Supply the editable source and inspection view with the local playable build.
- [x] Install three landmark GLBs from `tools/assets/admiralty.py` and `tools/assets/park_landmarks.py` in the existing Mall and Hyde Park scenes. Only suppress exact generated IDs if the corresponding model is available. Verify actual route clearance against the complete openings and check absent-model fallback.
- [x] Dress Mall, Constitution Hill, Apsley and Marble using the imported kit at fitted ground heights. Keep the Mall red and its separate Union Flags waving at Medium/High. Keep track widths and path openings clear. Verify masks, shared boundaries and terrain contact in both directions.
- [x] Verify and deliver. Save fixed views, matched gameplay, an ordinary-speed video, the kit sheet, source provenance and the Windows preview. Test Core fallback/placement rules, build/import/export, run two laps and load fresh world data from separate output. Measure frame times and visible geometry at Low/Medium/High, get an independent complete-change review and fix material findings.

The user’s additional Admiralty photo prompted three matching carriage arches and the wider four-lane Mall with a three-lane transition. See the [implementation report](../specs/2026-12-06-london-nearby-verification.md).
