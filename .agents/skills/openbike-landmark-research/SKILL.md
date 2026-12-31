---
name: openbike-landmark-research
description: Discover, research and shortlist proposed London landmarks for OpenBike. Use for route coverage gaps, candidate lists, comparison and prioritisation before the user chooses what to model. For building or correcting a selected 3D asset use openbike-landmark-modelling.
---

# Shortlist landmarks for a ride

Help the user decide which real places to model. Return a ranked, evidence-backed shortlist and stop at selection. Keep the checkout read-only unless the user requests a saved research document. Do not generate meshes, edit game data or start the modelling skill during discovery.

## Find gaps along the route

1. Read the checkout's AGENTS.md. Respect the requested roads, area, types, count and time period. If a named ride is given, follow its ordered `segments` and `dir` in `game/world_data/london_p1/routes.json`. For the whole network use all rideable edges in `graph.json`, including roads outside the default rides. Look in the primary checkout for ignored data. If the graph is unavailable, use the area configuration and road descriptions and flag unverified proximity.
2. Look for distinctive silhouettes, entrances, public art, engineering works and historic sites that a rider could actually see. Combine the local OSM extract or chunks with heritage listings, borough records, local histories, operator and architect sites, and web and image searches. For broad surveys compare neighbourhoods and stretches with few existing landmarks. Record the stretches searched and gaps remaining.
3. Match each proposal against `game/assets/manifest/destinations.json` (pins), `heritage.json` in the same folder (models), `tools/assets/street_landmarks.json`, other family surveys and previous proposals. Check names, aliases, address, OSM elements, coordinates and embedded features of larger models. Inspect nearby matches before merging them. Before calling a site pin-only, search `game/assets/models`, `game/world` and `game/scripts/world` for separate assets and placements. For example, `PalaceDressing.cs` loads Buckingham Palace directly. Count each physical site once. Separate pin-only upgrades, existing model corrections and duplicate names from genuinely new additions.
4. Match the visible face or footprint to the relevant edge polyline in British National Grid metres. Report road, edge ID, approach and approximate offset with its method. Check which side faces the rider, barriers, trees, intervening buildings and changes of level. A close pin alone cannot establish visibility. Mark sightlines as observed, inferred or unknown.

## Substantiate each proposal

Use the shared [sources and measurement guide](../openbike-landmark-modelling/references/sources.md). Verify the address, correct structure and current use. Open the actual photographs and check the visible face, date and surroundings. Record what identifies this place from the road, including form, materials and distinctive details. Track direct source URLs, photographer, date, licence and intended use. Distinguish an inspected view from a search lead. Keep restricted services such as Google Maps for authorised live viewing only.

Find a credible basis for the footprint and height, such as OSM geometry plus EA LiDAR coverage, or dimensioned as-built drawings. State which dimensions were measured, estimated or remain unknown. A portal link alone does not establish coverage. Leave detailed measurement and mesh work to the modelling stage.

## Present a decision

Rank by visibility on the requested ride, recognisability and significance, added coverage and strength of evidence. Explain the ranking in rider terms. A distinctive but poorly documented site can remain a research lead. Do not pad a requested quota with duplicates or speculative designs.

| Rank | Proposed ID and name | Road and approach | What a rider sees | Inventory match | Evidence and gaps | Recommendation |
|---|---|---|---|---|---|---|

Use stable lowercase hyphenated IDs, checking for collisions. Retain the existing ID for an upgrade. Link each row to its supporting notes, using the [site record](../openbike-landmark-modelling/references/site-record.md) for longer dossiers. Include address, coordinates and CRS, OSM or listing identifiers where available, inspected views, scale sources and unresolved questions. Keep links usable in a later session. For large lists a compact table plus a source register keyed by ID is sufficient.

Recommend **Ready for modelling** only when the identity, route relevance, distinctive appearance and a credible scale source are supported by usable evidence including a real photograph. Mark other promising sites **Needs research** with the exact missing view, measurement or rights check. Summarise excluded matches and any shortfall separately. Leave the final choice to the user.

End with a copyable next step using actual proposed IDs as examples and the shortlist path if saved. In a new conversation include the evidence notes or the saved document.

```text
$openbike-landmark-modelling Model only <selected IDs> from this shortlist. Recheck the evidence and flag any unresolved dimensions before export.
```
