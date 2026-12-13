"""Local, on-demand viewer. Google responses never enter the world build, asset files or logs."""
import argparse
import json
import math
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import requests

ROOT = Path(__file__).resolve().parents[3]
WORLD = ROOT / "game/world_data/london_p1"
TILES = "https://tile.googleapis.com"
NINE = ("canary-wharf", "royal-exchange", "blackfriars", "tower-bridge", "albert-hall", "richmond",
        "barnes", "albert-bridge", "inner-circle")


def api_key(root=ROOT):
    key = os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    # The project's worktrees live inside the primary checkout's .git/wt/.
    dirs = [root]
    if root.parent.name == "wt" and root.parents[1].name == ".git":
        dirs.append(root.parents[2])
    for folder in dirs:
        path = folder / ".env"
        if path.is_file():
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                name, _, raw = line.partition("=")
                if name.strip() == "GOOGLE_API_KEY" and raw.strip():
                    return raw.strip().strip("\"'")
    raise SystemExit("Set GOOGLE_API_KEY in the local OpenBike .env file.")


def viewpoints(world=WORLD):
    """Sample only our own road graph. Preserve riding direction on reversed edges."""
    edges = {e["id"]: e for e in json.loads((world / "graph.json").read_bytes())["edges"]}
    routes = {r["id"]: r for r in json.loads((world / "routes.json").read_bytes())}
    result = []
    for name in NINE:
        route, points = routes[name], []
        along = 0.0
        for seg in route["segments"]:
            edge = edges[seg["edge"]]
            pts = edge["points"][::seg["dir"]]
            for a, b in zip(pts, pts[1:]):
                dx, dy = b["e"]-a["e"], b["n"]-a["n"]
                if not points or along >= points[-1]["metres"] + 25:
                    points.append(dict(metres=round(along), lat=a["lat"], lon=a["lon"],
                                       heading=round(math.degrees(math.atan2(dx, dy))) % 360,
                                       street=edge["roadName"]))
                along += math.hypot(dx, dy)
        result.append(dict(id=name, name=route["name"], points=points))
    return result


def tile_path(url):
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.netloc != "tile.googleapis.com" or
            not parts.path.startswith("/v1/3dtiles/") or ".." in parts.path or "%" in parts.path or
            "\\" in parts.path or parts.fragment or "key" in parse_qs(parts.query, keep_blank_values=True)):
        raise ValueError("Invalid tile")
    return parts.path + ("?" + parts.query if parts.query else "")


def service(action, args, routes, key):
    """Constrain calls to the displayed route points and the renderer's Google tile resources."""
    def param(name):
        value, = args[name]
        return value

    def post(url, fields, payload):
        return requests.post(url, headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": fields},
                             json=payload, timeout=15, allow_redirects=False)

    if action == "/tiles":
        return requests.get(TILES + tile_path(param("url")), params={"key": key}, timeout=25, allow_redirects=False)
    route, index = int(param("route")), int(param("index"))
    if route < 0 or index < 0:
        raise ValueError("Unknown stop")
    stops = routes[route]["points"]
    stop = stops[index]
    center = dict(latitude=stop["lat"], longitude=stop["lon"])
    if action == "/street":
        options = dict(size="640x480", location=f'{stop["lat"]},{stop["lon"]}', source="outdoor", radius=60,
                       heading=(stop["heading"]+int(param("turn"))) % 360, fov=90, pitch=10,
                       return_error_code="true", key=key)
        return requests.get("https://maps.googleapis.com/maps/api/streetview", params=options,
                            timeout=15, allow_redirects=False)
    if action == "/places":
        return post("https://places.googleapis.com/v1/places:searchNearby",
                    "places.displayName,places.googleMapsUri,places.attributions",
                    dict(maxResultCount=5, locationRestriction=dict(circle=dict(center=center, radius=200))))
    if action == "/ride":
        end = stops[min(index+40, len(stops)-1)]
        if stop == end:
            raise ValueError("Select an earlier stop")
        return post("https://routes.googleapis.com/directions/v2:computeRoutes",
                    "routes.distanceMeters,routes.duration,routes.warnings,routes.legs.steps.navigationInstruction",
                    dict(origin=dict(location=dict(latLng=center)), travelMode="BICYCLE",
                         destination=dict(location=dict(latLng=dict(latitude=end["lat"], longitude=end["lon"])))))
    raise ValueError("Unknown view")


class Viewer(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Do not log upstream request URLs, tile sessions or response bodies.

    def reply(self, status, mime, data):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        try:
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self.reply(403, "text/plain", b"Local viewer only")
            parts = urlsplit(self.path)
            if parts.path == "/":
                return self.reply(200, "text/html; charset=utf-8", Path(__file__).with_suffix(".html").read_bytes())
            if self.headers.get("Sec-Fetch-Site") != "same-origin":
                return self.reply(403, "text/plain", b"Use the viewer")
            if parts.path == "/stops":
                return self.reply(200, "application/json", json.dumps(self.server.routes).encode())
            with service(parts.path, parse_qs(parts.query), self.server.routes, self.server.key) as response:
                if response.status_code != 200:
                    return self.reply(response.status_code, "text/plain", b"Service unavailable for this view")
                body = response.content
                if self.server.key.encode() in body:
                    return self.reply(502, "text/plain", b"Unexpected service response")
                self.reply(200, response.headers["Content-Type"], body)
        except (KeyError, ValueError, IndexError):
            self.reply(400, "text/plain", b"Check the selected stop")
        except requests.RequestException:
            self.reply(502, "text/plain", b"Google Maps request failed")
        except ConnectionError:
            pass  # The viewer moved on before this tile arrived.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8769)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Viewer) as server:
        server.key = api_key()
        server.routes = viewpoints()
        print(f"Open http://127.0.0.1:{server.server_port}/  (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
