"""London borough polygons, for the street furniture's borough key (`b`) and the street context.

Source: ONS Open Geography Portal, "Local Authority Districts (December 2024) Boundaries UK BFE" (full resolution, extent of the
realm, so the Thames is split between its boroughs and a bridge's middle has one), the 33 London districts (LAD24CD E09*), queried in
EPSG:27700 from the portal's ArcGIS feature service and cached as data/raw/ons_lad_2024_london_bfe.geojson (gitignored).
Licence: Open Government Licence v3.0. Source: Office for National Statistics licensed under the Open Government Licence v.3.0;
contains OS data (c) Crown copyright and database right 2024.

Codes as docs/superpowers/specs/2026-12-14-street-furniture-layers.md section 4 (KEYS; any other borough its name lower-cased, spaces
to "-"); the palette (street-palettes.json) is keyed by them. Inside a Royal Park the code is `rpk`. Outside every polygon: none.
"""
import json
from pathlib import Path

from shapely import STRtree
from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[1]
URL = ("https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/"
       "Local_Authority_Districts_December_2024_Boundaries_UK_BFE/FeatureServer/0/query")
CACHE = "ons_lad_2024_london_bfe.geojson"
ATTRIBUTION = ("Borough boundaries: Office for National Statistics, Local Authority Districts (December 2024) Boundaries UK BFE, "
               "licensed under the Open Government Licence v3.0; contains OS data (c) Crown copyright and database right 2024")
KEYS = {"E09000001": "col", "E09000033": "wcc", "E09000020": "rbkc", "E09000013": "lbhf", "E09000018": "hou", "E09000009": "eal",
        "E09000027": "rich", "E09000032": "wand", "E09000022": "lamb", "E09000028": "sou", "E09000030": "tham", "E09000007": "cam",
        "E09000019": "isl", "E09000005": "bre"}   # the spec's codes; any other borough: its name lower-cased, spaces to "-"
ROYAL_PARKS = "rpk"   # inside a Royal Park (OSM leisure=park operated by The Royal Parks): it overrides the borough


def fetch(raw):
    """The cached GeoJSON (EPSG:27700), downloaded once."""
    p = Path(raw) / CACHE
    if not p.exists():
        from . import net
        r = net.request("GET", URL, params={"where": "LAD24CD LIKE 'E09%'", "outFields": "LAD24CD,LAD24NM", "outSR": "27700",
                                            "f": "geojson"})
        d = r.json()
        if len(d.get("features", [])) != 33:
            raise RuntimeError(f"ONS LAD query returned {len(d.get('features', []))} London districts, not 33")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d), encoding="utf-8")
    return json.loads(p.read_text(encoding="utf-8"))


class Boroughs:
    """at(e, n) -> the borough key there, or None."""

    def __init__(self, geojson, parks=()):
        feats = geojson.get("features", [])
        self.keys = [KEYS.get(f["properties"]["LAD24CD"], f["properties"]["LAD24NM"].lower().replace(" ", "-")) for f in feats]
        self.names = {k: f["properties"]["LAD24NM"] for k, f in zip(self.keys, feats)}
        self.geoms = [shape(f["geometry"]) for f in feats]
        self.tree = STRtree(self.geoms)
        self.attribution = ATTRIBUTION
        self.parks = [g if g.is_valid else g.buffer(0) for g in parks]
        self.ptree = STRtree(self.parks) if self.parks else None

    def at(self, e, n):
        p = Point(e, n)
        if self.ptree is not None and len(self.ptree.query(p, predicate="intersects")):
            return ROYAL_PARKS
        for i in self.tree.query(p, predicate="intersects"):
            return self.keys[i]
        return None


def load(raw=None, parks=()):
    """The borough lookup; parks: the Royal Parks' polygons (code rpk inside them)."""
    return Boroughs(fetch(raw or ROOT / "data" / "raw"), parks)
