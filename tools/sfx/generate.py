"""Generate OpenBike sound effects with ElevenLabs Sound Effects (run once, commit the output).

Usage: python tools/sfx/generate.py [--env PATH] [--only id,..] [--force] [--out DIR]
The API key is read from ELEVENLABS_API_KEY (environment, else --env file) and is never printed.
Every take is requested as lossless 16-bit PCM (pcm_44100) and written as a mono WAV into content/sfx-raw/<today>/ (in git; --out
for another folder). A take is the master: never overwritten, even with --force; master.py masters it into the game's file (README
"Masters"). A sound the game already has (game/assets/sfx) is skipped unless --force.
"""
import argparse, array, json, os, sys, time, tomllib, urllib.error, urllib.request, wave
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
GAME = HERE.parent.parent / "game/assets/sfx"     # master.py's output: never written here
RAW = HERE.parent.parent / "content/sfx-raw"     # the takes, one dated folder per batch
URL = "https://api.elevenlabs.io/v1/sound-generation"
DEFAULT_ENV = "D:/Repositories/openbike/.env"
MIN_SECONDS = 0.5  # API minimum
RETRIES = 4


class HttpError(Exception):
    def __init__(self, status, detail=""):
        super().__init__(f"HTTP {status}")  # detail deliberately not in the message
        self.status = status


def parse_env(path):
    out = {}
    p = Path(path)
    if p.is_file():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def load_key(env_path):
    return os.environ.get("ELEVENLABS_API_KEY") or parse_env(env_path).get("ELEVENLABS_API_KEY")


def load_entries(path):
    with open(path, "rb") as f:
        return tomllib.load(f)["sfx"]


def build_request(entry, key):
    fmt = "pcm_44100"   # lossless, every effect: the take is the master
    body = {"text": entry["prompt"], "duration_seconds": max(MIN_SECONDS, float(entry["seconds"])),
            "prompt_influence": 0.5}
    if entry.get("loop"):
        body["loop"] = True  # API-side seamless loop
    return f"{URL}?output_format={fmt}", {"xi-api-key": key, "Content-Type": "application/json"}, body


def http_post(url, headers, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise HttpError(e.code) from None


def to_mono(pcm):
    """The API's pcm_44100 comes back as interleaved stereo; the game wants 16-bit mono."""
    a = array.array("h")
    a.frombytes(pcm[: len(pcm) // 4 * 4])
    return array.array("h", ((a[i] + a[i + 1]) // 2 for i in range(0, len(a), 2))).tobytes()


def fetch(entry, key):
    url, headers, body = build_request(entry, key)
    for attempt in range(RETRIES + 1):
        try:
            return http_post(url, headers, body)
        except HttpError as e:
            if (e.status == 429 or e.status >= 500) and attempt < RETRIES:
                time.sleep(2 ** attempt)
                continue
            raise


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default=DEFAULT_ENV)
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--toml", default=str(HERE / "sfx.toml"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    key = load_key(a.env)
    print("key loaded:", bool(key))
    if not key:
        return 2
    only = set(a.only.split(",")) if a.only else None
    out = Path(a.out) if a.out else RAW / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    rc = 0
    for e in load_entries(a.toml):
        if only and e["id"] not in only:
            continue
        dest = out / (e["id"] + ".wav")
        has = lambda d: any((d / (e["id"] + x)).exists() for x in (".wav", ".mp3"))   # 0.11's one-shots are .mp3
        if has(out) or (has(GAME) and not a.force):   # a take is never overwritten, --force or not
            print("skip", e["id"])
            continue
        try:
            data = fetch(e, key)
        except HttpError as err:
            print(f"FAILED {e['id']}: {err}")
            rc = 1
            continue
        with wave.open(str(dest), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
            w.writeframes(to_mono(data))
        print("wrote", dest.name)
    return rc


if __name__ == "__main__":
    sys.exit(main())
