"""Pure core of the route audit: way tags, thresholds, tall-cell clusters, report writers.

Data loading and the CLI live elsewhere; nothing here touches world data.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import shapely

TALL_M = 3.0
FLAT_M = 0.5
MIN_FLAT = 0.6
MIN_AREA_M2 = 60.0
FRONTAGE_NEAR_M = 6.0
FRONTAGE_FAR_M = 40.0
LEVEL_FAR_M = 60.0
DECK_GAP_M = 2.5
SUNKEN_DROP_M = 2.5
PLACED_PAD_M = 1.5
SITE_RADIUS_M = 8.0
GENUS_CROWN_M = 5.0
HEADER = ("route", "along_m", "e", "n", "kind", "severity", "detail", "live_url")

_WALKWAYS = {"footway", "path", "pedestrian", "steps", "cycleway", "corridor"}


@dataclass(frozen=True)
class Finding:
    route: str
    along_m: float
    e: float
    n: float
    kind: str
    severity: int
    detail: str
    key: str
    magnitude: float


def levels(value: str | None) -> list[int]:
    if not value:
        return []
    try:
        return [int(p) for p in re.split(r"[;,]", value)]
    except ValueError:
        return []


def way_kind(tags: dict) -> str | None:
    if tags.get("tunnel", "no") != "no" or tags.get("indoor") == "yes":
        return None
    if tags.get("highway") not in _WALKWAYS:
        return None
    lv = levels(tags.get("level"))
    if tags.get("bridge", "no") != "no" or max(levels(tags.get("layer")), default=0) >= 1 \
            or (lv and min(lv) >= 1):
        return "deck"
    return "sunken"


def _severity(value: float, floor: float) -> int:
    if not value >= floor:  # NaN never flags
        return 0
    return 3 if value >= 5.0 else 2 if value >= 3.5 else 1


def deck_severity(dsm_minus_game: float) -> int:
    return _severity(dsm_minus_game, DECK_GAP_M)


def sunken_severity(street_minus_dtm: float) -> int:
    return _severity(street_minus_dtm, SUNKEN_DROP_M)


def frontage_severity(area_m2: float) -> int:
    return 3 if area_m2 >= 400 else 2 if area_m2 >= 150 else 1


def tree_radius(height_m: float) -> float:
    return min(8.0, max(2.0, 0.3 * height_m))


def clusters(xy: np.ndarray, rise: np.ndarray, flat: np.ndarray, masked: np.ndarray,
             cell: float = 1.0) -> list[dict]:
    with np.errstate(invalid="ignore"):  # NaN compares False, so never tall
        keep = (rise > TALL_M) & ~masked
    if not keep.any():
        return []
    pts, r, fl = xy[keep], rise[keep], flat[keep]
    h = cell / 2
    # ponytail: unary_union of cell boxes, O(cells); a raster labeller if routes ever exceed ~200k tall cells
    union = shapely.unary_union(shapely.box(pts[:, 0] - h, pts[:, 1] - h, pts[:, 0] + h, pts[:, 1] + h))
    out = []
    for poly in getattr(union, "geoms", [union]):
        if poly.area < MIN_AREA_M2:
            continue
        inside = shapely.contains_xy(poly, pts[:, 0], pts[:, 1])
        if fl[inside].mean() < MIN_FLAT:
            continue
        c = poly.centroid
        out.append({"centroid": (c.x, c.y), "area": poly.area, "max_rise": float(r[inside].max())})
    return out


def dedupe(findings: list[Finding]) -> list[Finding]:
    best: dict[str, Finding] = {}
    for f in findings:
        o = best.get(f.key)
        if o is None or (-f.severity, f.along_m) < (-o.severity, o.along_m):
            best[f.key] = f
    return list(best.values())


def ranked(findings) -> list[Finding]:
    return sorted(findings, key=lambda f: (-f.severity, -f.magnitude, f.along_m))


def write_csv(path: Path, findings, live: Callable[[str, float], str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(HEADER)
        for f in findings:
            w.writerow([f.route, round(f.along_m, 1), round(f.e, 1), round(f.n, 1), f.kind,
                        f.severity, f.detail, live(f.route, f.along_m)])


def write_md(path: Path, route_id: str, findings, live: Callable[[str, float], str]) -> None:
    counts = Counter((f.kind, f.severity) for f in findings)
    lines = [f"# Audit: {route_id}", "", "## Counts", ""]
    lines += [f"- {k} s{s}: {n}" for (k, s), n in sorted(counts.items())]
    lines += ["", "## Top 20", ""]
    for f in ranked(findings)[:20]:
        lines.append(f"- **{f.kind} s{f.severity}** at {round(f.along_m, 1)} m "
                     f"(E {round(f.e, 1)}, N {round(f.n, 1)}): {f.detail}. "
                     f"[look]({live(f.route, f.along_m)})")
    lines += ["", "Google views are a look-only check. Take every shape and height from OSM and LiDAR.", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")
