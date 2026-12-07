"""Queue one API-format workflow on a local ComfyUI, wait for it, and download what it saved.

    python comfy_run.py comfy/image_to_3d_trellis2.json --image cut.png --set 13.seed=7 --set 19.seed=7 --out quadriga/horse --name horse
    python comfy_run.py comfy/concept_qwen_image.json --set 5.text="..." --set 8.seed=1 --out quadriga/horse --name horse

--set NODE.INPUT=VALUE overrides a workflow input (VALUE is parsed as JSON when it can be, else kept as text).
--image uploads a file and points every LoadImage node at it. The resolved workflow is written beside the outputs
as <name>.workflow.json, so each output carries the exact graph, prompt and seeds that made it. Stdlib only.
"""
import argparse
import json
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path


def call(host, path, data=None, headers=None):
    req = urllib.request.Request(host + path, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def upload(host, path):
    boundary = uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{path.name}\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + path.read_bytes() + \
        f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{boundary}--\r\n".encode()
    res = json.loads(call(host, "/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return f"{res['subfolder']}/{res['name']}" if res.get("subfolder") else res["name"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workflow", type=Path)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--image", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--host", default="http://127.0.0.1:8188")
    a = ap.parse_args()

    graph = json.loads(a.workflow.read_text(encoding="utf-8"))
    if a.image:
        name = upload(a.host, a.image)
        for node in graph.values():
            if node["class_type"] == "LoadImage":
                node["inputs"]["image"] = name
    for item in a.set:
        key, value = item.split("=", 1)
        node, field = key.split(".", 1)
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            pass
        graph[node]["inputs"][field] = value

    a.out.mkdir(parents=True, exist_ok=True)
    if (a.out / f"{a.name}.workflow.json").exists():
        raise SystemExit(f"{a.name} already ran in {a.out}: pick another --name")  # outputs would overwrite it
    (a.out / f"{a.name}.workflow.json").write_text(json.dumps(graph, indent=1), encoding="utf-8")
    pid = json.loads(call(a.host, "/prompt", json.dumps({"prompt": graph}).encode(),
                          {"Content-Type": "application/json"}))["prompt_id"]
    print("queued", pid, flush=True)
    while True:  # ponytail: plain polling, the websocket feed only matters for progress bars
        hist = json.loads(call(a.host, f"/history/{pid}")).get(pid)
        if hist:  # ComfyUI writes history only once the prompt has finished or failed
            break
        time.sleep(2)
    status = hist.get("status", {})
    if status.get("status_str") == "error":
        raise SystemExit(json.dumps(status.get("messages"), indent=1)[-4000:])
    for node_id, out in hist["outputs"].items():
        for files in out.values():
            for f in files if isinstance(files, list) else []:
                if not isinstance(f, dict) or "filename" not in f:
                    continue
                q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""),
                                            "type": f.get("type", "output")})
                dest = a.out / f"{a.name}.{graph[node_id]['class_type']}{Path(f['filename']).suffix}"
                dest.write_bytes(call(a.host, f"/view?{q}"))
                print("saved", dest, flush=True)


if __name__ == "__main__":
    main()
