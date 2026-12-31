---
name: openbike-landmark-modelling
description: Create, correct or verify selected OpenBike landmarks in Blender and Godot using photographs and measured sources. Use for 3D assets, architectural likeness, photographic audits of existing models and placement issues. Use openbike-landmark-research for shortlisting proposed sites.
---

# Model the actual landmark

The rider should recognise the place from its massing and street elevation with its name hidden. Every distinguishing feature needs traceable evidence. Treat existing meshes, screenshots, generator defaults and earlier review notes as claims to test. Never invent a design to finish a batch.

## 1. Establish identity and scope

When the user supplies a shortlist, work only on the IDs they select. Carry forward its evidence and open questions, recheck the sources and confirm the measurements before building. A directly named landmark can start here without a shortlist.

Read the current checkout's AGENTS.md. Use the required worktree for repository changes. Keep research-only tasks read-only. Identify the exact site ID, name and aliases, address, building part, target date, road, rider approach and visible sides. For a correction trace the ID through the survey, Blender builder, exported mesh, manifest and runtime. Check the existing model and in-game camera before deciding whether the problem is geometry, placement or an obstructed view.

For a portfolio, join the model inventory and source tables by ID. Give each physical site its own evidence and decision. Report variants and unmodelled map pins separately. Start with reported errors, repeated designs, guessed crowns and buildings visible from multiple streets. Run through the process below for each site. Continue work on supported sites if another lacks evidence.

## 2. Gather and evaluate evidence

Read [Sources and measurements](references/sources.md). Start a [site record](references/site-record.md) before modelling. Use web and image search, follow each useful result to the original page, and open actual photographs. Search the alternate name, street number, rear road, architect, former use and project year. Look for independent views, including an oblique that explains depth. Check that each shows the correct building, face and period. A link, thumbnail label or nearby pin alone cannot verify a feature.

Establish three things independently.

- **Where and how big** — verify the footprint and parts against the street context. Derive widths, depths, offsets, entrance level and roof heights in metres. State datum, uncertainty, source and method for each.
- **What it looks like** — inspect photographs of the rider-facing side and any other distinctive side. Record silhouette, visible storeys, left-to-right bay sequence, setbacks, materials, roofline and unique details. Verify style with a listing, architect or comparable primary record. If unnamed, describe visible construction directly.
- **What may be used** — distinguish leads, inspected references, and evidence cleared for offline use. Keep rights and attribution with each source. Keep restricted imagery and secrets out of the game and repo.

Resolve conflicts per feature, considering capture date, perspective, survey quality and documented alterations. Investigate a wrong parcel or date before rescaling. If the identity, main silhouette, scale or rider-facing appearance cannot be substantiated with suitable data and genuine photographs, leave the shipped asset unchanged. Record the specific missing evidence and next searches. A provisional massing study may remain outside the shipped set. For an unseen minor face close only the supported volume and label the limitation. Never reflect the front onto an unseen rear.

## 3. Build in Blender

Read [Blender and OpenBike](references/blender.md) before editing or exporting. Transfer measurements into the owning generator. Block out the footprint, height breaks and negative spaces first. Overlay or compare against the permitted plan and match the camera to the reference. Correct the blockout before adding details. Work from structural bays to window depths to small ornament. Model the returns and roof visible to a rider. Keep every doorway, turret, dial, motif, sign and sculpture specific to the site. Reuse construction tools only where the real geometry repeats.

## 4. Verify the result and report honestly

- Check the exported geometry against the dimensional record, including local ground, facing and the footprint. Inspect front, side, plan and three-quarter renders. Compare like-for-like photo angles, without labels. If an unsupported feature survived, remove or correct it.
- Check the actual game from both approaches and at close range. Distinguish differences in lens or pose from real errors. Inspect kerbs, entrances, adjoining buildings, trees, sightlines, duplicate scenery and clearances. Fix and recapture. Run the relevant tests and lane check.
- Return the changed IDs, model and generator paths, evidence links, numerical comparisons, visual review and test results. Identify which views remain unknown. Keep each result separate — sourced, modelled, mesh tested, photo compared and seen in game. Only claim checks actually performed. For research or planning requests return evidence and a modelling decision without changing assets. For batch work give counts and an itemised list of unresolved IDs with the reason for each.

A clean mesh or a photograph in a table cannot establish a likeness by itself.
