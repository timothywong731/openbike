# London environment review

The new environment is available in the local Windows preview on `feat/buckingham-palace`. The textures, foliage, lighting and street details follow the supplied concepts in `C:/Users/Timothy Wong/Downloads/examples`.

![London inspection views captured in Godot](assets/london-nearby/implemented/environment-review.jpg)

- [Windows preview](../../../build/london-preview/OpenBike.exe). Select **Hyde Park Corner ⇄ Charing Cross** for Apsley Gate, Constitution Hill, the Palace, The Mall and Admiralty Arch. Use **Regent's Park to Hyde Park** to reach Marble Arch. Keep the executable alongside its accompanying files.
- [43-second gameplay reel](../../../build/london-preview/London-ride-through.mp4). Apsley Gate, Constitution Hill, The Mall and Admiralty Arch at regular simulation speed, edited into four short sections. The offline render's HUD timer shows wall time.
- [Live inspection camera](../../../build/london-preview/InspectLondon.cmd). Launch at Admiralty Arch. Move with WASD/QE and look with the right mouse button. The launcher accepts `admiralty-east`, `apsley`, `marble`, `route:600`, `route:1230` or `kit:0` through `kit:4` as arguments.
- [Matched gameplay comparison](assets/london-nearby/implemented/gameplay-comparison.jpg), [daylight and surface comparison](assets/london-nearby/implemented/lighting-comparison.jpg) and [street kit sheet](assets/london-nearby/implemented/street-kit.jpg).

## What changed

The Mobile renderer uses a shared mipmapped texture for asphalt aggregate, grass variation and fine stone detail. The surface position comes from the same world frame as terrain and road markings. Cool ambient fill, a warmer directional sun and filtered cascades give trees and architecture more depth. Mature London planes and nearby lamps cast shadows on Medium or High as appropriate. The Low setting uses a shorter light range. Stone and pavement use restrained joints and roughness variation.

The 30-piece reusable pack includes the red K6 kiosk, London hydrant plate and cover, modular kerbs, bollards, lanterns, ironwork, signals, paving, benches, street and park bins, and three plane trees. The inspection stage shows the whole set. Selected props are fitted to the requested sites. The kiosk and hydrant pieces are available for manually verified site placements. [Editable kit and rebuild instructions](../../../content/urban/SOURCES.md)

The wider red Mall has four marked lanes on the main stretch, then drops to three approaching the fork. The broad part of the rendered road is **18 m** wide, a visual fit based on the photos and mapped verges. The cached OSM ways `155313766`, `262756661` and `498958812` tag four lanes. Way `776630483` tags three. The photo and October 2024 panorama show the road proportions, flags and paved edges. [The Royal Parks landscape plan](https://www.royalparks.org.uk/media/2421/download?attachment=#page=139) · [OSM main avenue segment](https://www.openstreetmap.org/way/155313766) · [OSM three-lane segment](https://www.openstreetmap.org/way/776630483) · [Street View](https://www.google.com/maps/@?api=1&map_action=pano&pano=Mn7_kdvGgm5eYYtH7Xbg2Q&heading=236&pitch=-6)

Admiralty's three carriage openings share a modeled **10.30 m span** and **3.28 m head rise**. The centre has its bronze gate and the southern opening has a separate rendered approach. Simulated cycling follows the original north passage. The graph still uses its existing 9 m route envelope there. The broad visual section preserves the road elevation, marking phase and track centre through the taper. [Mall-facing facade](assets/london-nearby/implemented/admiralty-facade.png) · [Rear facade](assets/london-nearby/implemented/admiralty-rear.png)

Apsley retains the ridden western opening in the Ionic screen. At Marble Arch, the mapped footprint intruded into the route by about a metre at the southeast return. The authored return tapers locally to make room. The centre plaza passages remain clear. [Apsley Gate](assets/london-nearby/implemented/apsley-facade.png) · [Marble Arch](assets/london-nearby/implemented/marble-facade.png)

| Model | Exported triangles |
|---|---:|
| Admiralty Arch | 43,859 |
| Apsley Gate | 19,812 |
| Marble Arch | 20,044 |
| Street kit total across 30 shared assets | 21,787 |

Blender 5.3.0 rebuilt the revised Admiralty and Palace furniture sources in background processes. The generators checked fit, budgets, pivots, colour attributes and the complete route envelopes through the arches. Admiralty cleared a 9.2 m by 6 m envelope including margin and game road lift. The Apsley and Marble source checks covered their respective riding lines and 4 m plaza passages. Godot imports generate LODs and shadow meshes. [Editable landmark sources and provenance](../../../content/landmarks/SOURCES.md)

## Game checks

- The solution built with zero warnings and errors. All **587 tests** passed, including the nine new tests for replacement fallback, site boundaries, the Mall taper and unchanged ribbon centre/marking coordinates.
- All three new landmarks loaded in the packaged Windows build. The simulated ride reached the Admiralty passage with **20 chunk loads, 8 unloads and 0 holes**.
- The Hyde Park Corner ⇄ Charing Cross run completed two full laps with **38 loads, 20 unloads and 0 holes**. The 13,050 m Regent's Park to Hyde Park run traversed Marble Arch in both directions with **61 loads, 39 unloads and 0 holes**.
- Separate regenerated London data completed with 16 nodes, 18 edges and 41 chunks. The installed models appeared against the fresh output. [Regenerated capture](assets/london-nearby/implemented/regenerated-admiralty.png)
- Reviewed representative views in [the Palace area](assets/london-nearby/implemented/palace-regression.png), [Hyde Park](assets/london-nearby/implemented/hyde-park-regression.png) and [Regent's Park](assets/london-nearby/implemented/regents-park-regression.png).
- Independent review identified missing texture mipmaps, avoidable legacy asset loads, kerb seams and overlap with the Palace's existing kerbs. The shipped import now generates mipmaps, the legacy loop skips the urban kit, shared kerb endpoints follow the road tangent and the Palace boundaries use the original graph distances. Dropped kerbs and tactile modules are available at verified crossing fits. Street bins are selected on the town approaches.
- The old generated arches load under the developer `--nearby-off` switch. The Palace continues to load and a separate test confirmed the matching asset requirement for each generated-feature replacement.

## Performance

The fixed Constitution Hill camera was sampled on this RTX 4090 at 1280×720 using Godot 4.7.2 Mobile/Vulkan. Each run uses four seconds of warm-up and eight seconds of timing. The baseline uses the completed Palace build at `8cb25c6` with the matching camera. The final runs were taken after the wider Mall and kerb fixes.

| Detail | Baseline median / 1% low | Final median / 1% low | Average GPU time, before → after | Draws, before → after | Final rendered primitives/frame |
|---|---:|---:|---:|---:|---:|
| Low | 60.0 / 36.3 fps | 60.0 / 42.0 fps | 1.0 → 2.2 ms | 209 → 227 | 2,471,932 |
| Medium | 60.1 / 32.9 fps | 60.3 / 39.5 fps | 1.3 → 2.9 ms | 215 → 260 | 5,325,525 |
| High | 60.0 / 29.4 fps | 59.9 / 43.9 fps | 1.5 → 2.8 ms | 211 → 266 | 5,650,973 |

Nearby shadows add GPU work. Earlier after-pass High sampling showed a 27.0 fps 1% low, so the final 43.9 fps 1% low should be read as one short run in a variable band. [Timing summaries](assets/london-nearby/implemented/performance.json)

## Limits

Forced shutdown ran clean in several source tests. Some short captures produced resource-use messages. The verbose packaged run identified four retained audio WAVs at exit. The baseline also had shutdown resource messages. The general Blender QA script additionally flagged detached pieces and coplanar faces in the assembled meshes, which include separate decorative and intentionally intersecting parts. The targeted clearance and in-game visual checks passed. Additional close inspection may reveal trim needing cleanup.

The four-lane Mall is a visual approximation and the existing traffic model still follows its original two-way riding corridor. New roadside signals have static indications. Lower-power GPUs, Android and physical trainers remain outside these checks.
