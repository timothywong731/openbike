# Site record template

Copy one record per physical landmark. Fill only supported values. Mark unknowns explicitly. Avoid adding a second database to the project. Merge durable information into the existing survey, photo registers and content/landmarks/SOURCES.md.

## Identity

| Field | Value |
|---|---|
| ID, official and former names, address, target year | |
| Verified parcel, building part, OSM IDs, coordinates and CRS | |
| Road, visible elevations, direction of approach, street-facing edge | |
| Builder, manifest, existing GLB, current defects | |

## Source register

| Key | Permanent URL or dataset and tile | Author, publisher, capture date, access date | View or page, identity check and visible facts | Rights, credit and permitted use | Inspected, lead or rejected with reason |
|---|---|---|---|---|---|
| | | | | | |

## Decisions

| Feature or extent | Value, units and datum or observed form | Evidence keys and method | Uncertainty or conflict | Parameter or action |
|---|---|---|---|---|
| Footprint, wings, courts, frontage and depth | | | | |
| Ground range, threshold and steps | | | | |
| Eaves, parapet, ridge and highest point by part | | | | |
| Style, visible tiers, openings from left to right | | | | |
| Roof profile, materials, colours, recesses and details | | | | |
| Secondary elevation and unseen areas | | | | |

## Verification

Record actual dimensions of the export, differences from target and explanation. Include paths to the review sheet, matched camera views and ride captures, with corresponding evidence keys. Note confidence, discrepancies and remaining source searches. State separately which checks passed, failed or were skipped. Specify the decision for this site and the next action.

### OpenBike storage

Check the current headers and tests before writing.

- `content/landmarks/SOURCES.md` holds stable citations, measurement methods, attribution, licences, significant uncertainties and changes. Keep secret or restricted data out. Maintain any additional relevant family credits.
- `photographs.csv` holds one inspected primary reference per ID with the exact title, HTTPS link, credit and feature-specific observation. Do not duplicate primary URLs across site definitions that require unique references.
- `photo_views.csv` holds additional distinct Commons file views, credited and marked Candidate or Compared. The same link must not be both primary and additional for an ID.
- `photo_research.csv` holds publisher and research leads. Use `photo_review.csv` for the current site row and follow-up. Respect its status vocabulary and inconclusive-link rule. Distinguish old findings from the new review.
- Join by ID. Keep all references resolvable, using UTF-8 and a CSV writer for commas and quotes. Store local previews outside tracked data. Never mark a candidate Compared because it downloaded successfully.
