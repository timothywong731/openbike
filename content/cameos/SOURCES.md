# Destination cameos

`game/assets/cameos/<id>.webp` are the square images on roam's destination cards (the junction prompt and the roam start picker).

**Method.** Each one is a frame rendered by OpenBike itself, from its own world: the roads, buildings, landmarks, trees and street
furniture built from OpenStreetMap, Environment Agency LiDAR, Historic England list entries and OpenBike's own models (see the other
`content/*/SOURCES.md` files for those). No photograph, map tile, Street View or other third-party image was used, and there is no
AI repaint step.

**How to make them.** `Ride.tscn -- --cameo-shot <dir under %TEMP%> [--cameo-only id,id] --settings-path <temp settings>` (see
`game/scripts/RideSceneCameos.cs`) renders every reachable destination and every direction at a junction. Use
`--cameo-only turns` to refresh the road views alone. It writes a PNG, a 352 px square WebP at quality 80 and numbered
review sheets. The camera looks along the outgoing street or towards the destination in golden-hour light, with no HUD,
riders, walkers or traffic. Per-view adjustments live in `game/assets/cameos/views.json`. The release tests check all
destination images and every legal choice in the built London graph.

**Licence.** As OpenBike's original art: CC BY-SA 4.0, built on the open data credited in the other `SOURCES.md` files (OpenStreetMap
data © OpenStreetMap contributors, ODbL).
