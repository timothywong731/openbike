# Destination cameos

`game/assets/cameos/<id>.webp` are the square images on roam's destination cards (the junction prompt and the roam start picker).

**Method.** Each one is a frame rendered by OpenBike itself, from its own world: the roads, buildings, landmarks, trees and street
furniture built from OpenStreetMap, Environment Agency LiDAR, Historic England list entries and OpenBike's own models (see the other
`content/*/SOURCES.md` files for those). No photograph, map tile, Street View or other third-party image was used, and there is no
AI repaint step.

**How to make them.** `Ride.tscn -- --cameo-shot <dir under %TEMP%> [--cameo-only id,id] --settings-path <temp settings>` (see
`game/scripts/RideSceneCameos.cs`) renders every destination of importance 2 or more plus the owner's picks
(`Destinations.OwnerPicks`) in golden-hour light, with no HUD, riders, walkers or traffic. It writes `<id>.png` (the frame's centre
square), `<id>.webp` (352 px, lossy, quality 80) and `sheet.jpg`. The camera is automatic (on the road near the destination, looking at
it) unless `game/assets/cameos/views.json` gives a viewpoint. Each WebP was looked at before it was kept; a destination whose render
did not show it clearly has no cameo (`"cameo": null` in `destinations.json`) and gets a text card.

**Licence.** As OpenBike's original art: CC BY-SA 4.0, built on the open data credited in the other `SOURCES.md` files (OpenStreetMap
data © OpenStreetMap contributors, ODbL).
