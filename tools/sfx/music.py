"""OpenBike music: generate area tracks with ElevenLabs Music, encode them for the game, and check them.

    python tools/sfx/music.py generate [--areas a,b] [--max-minutes 58] [--env PATH] [--raw DIR]
    python tools/sfx/music.py encode IN OUT.ogg          # any track -> the game's OGG (also how the 2026-12 mp3s were converted)
    python tools/sfx/music.py check FILE.ogg ...

generate: every [[track]] of music.toml (prompt + the shared `brief`, instrumental forced) is requested from POST /v1/music as
mp3, kept as the raw take in --raw (default build/music-raw/<today>/ in the primary checkout, git-ignored), encoded to
game/assets/music/<area>/<title>.ogg and checked. A track that fails the check is generated once more; a second failure is
reported and not written. A track the game already has is skipped. It stops at the first error that isn't a 429/5xx (quota,
plan limit, bad request) and before --max-minutes of audio has been requested. The key is ELEVENLABS_API_KEY (environment, else
the --env file) and is never printed.

encode: trims leading/trailing silence, gains to -14 LUFS integrated with a -2 dBFS limiter (-3.5 when the encoded true peak still lands over -0.5 dBTP), 20 ms fade-in, 3 s fade-out,
44.1 kHz stereo OGG Vorbis at 112 kbps. check: length 110-160 s, no silence over 2 s, true peak at or under -0.5 dBTP, loudness
-14 +/- 1 LUFS, and no low-energy stretch (short-term loudness 10 LU or more under the track's for 8 s or longer, away from the
ends). Vocals can't be measured here: force_instrumental guarantees none (API docs).
"""
import argparse, json, re, subprocess, sys, time, tomllib, urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate import HttpError, http_post, load_key  # noqa: E402  same key handling and HTTP as the sfx tool

HERE = Path(__file__).parent
MUSIC = HERE.parent.parent / "game/assets/music"
URL = "https://api.elevenlabs.io/v1/music"
FORMAT = "mp3_44100_128"
DEFAULT_ENV = "D:/Repositories/openbike/.env"
DEFAULT_RAW = Path("D:/Repositories/openbike/build/music-raw")
TARGET_LUFS, LIMIT_DBFS, FADE_OUT_S, BITRATE = -14.0, -2.0, 3.0, "112k"
MIN_S, MAX_S, MAX_SILENCE_S, MAX_TP = 110, 160, 2.0, -0.5
LOW_LU, LOW_S, EDGE_IN_S, EDGE_OUT_S = 10.0, 8.0, 4.0, 6.0
RETRIES = 2
BAD_NAME = re.compile(r'[\\/:*?"<>|]')


def load(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


def build_request(cfg, track, key):
    body = {"prompt": f"{track['prompt'].strip()} {cfg['brief'].strip()}", "music_length_ms": int(cfg["seconds"] * 1000),
            "model_id": cfg["model"], "force_instrumental": True}
    return f"{URL}?output_format={FORMAT}", {"xi-api-key": key, "Content-Type": "application/json"}, body


def fetch(cfg, track, key):
    url, headers, body = build_request(cfg, track, key)
    for attempt in range(RETRIES + 1):
        try:
            return http_post(url, headers, body)
        except HttpError as e:
            if (e.status == 429 or e.status >= 500) and attempt < RETRIES:
                time.sleep(5 * 2 ** attempt)
                continue
            raise


def usage(key):
    """Credits used and the period's limit (no key in the output)."""
    req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": key})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    return d["character_count"], d["character_limit"]


# ---------- analysis ----------
def ffmpeg(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stderr


def parse_ebur128(log):
    """(integrated LUFS, true peak dBTP, [(t, short-term LUFS)]) from ffmpeg's ebur128 log."""
    frames = [(float(t), float(s)) for t, s in re.findall(r"t:\s*([\d.]+)\s.*?S:\s*(-?[\d.]+|-inf)", log) if s != "-inf"]
    summary = log[log.rfind("Summary:"):]
    i = float(re.search(r"I:\s*(-?[\d.]+) LUFS", summary).group(1))
    peak = re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", summary)
    return i, float(peak.group(1)) if peak and peak.group(1) != "-inf" else -99.0, frames


def parse_silences(log, duration):
    """[(start, end)] from silencedetect; a silence still open at the end runs to the duration."""
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", log)]
    return [(max(0.0, s), ends[k] if k < len(ends) else duration) for k, s in enumerate(starts)]


def low_energy(frames, integrated, duration):
    """Longest stretch (s) where short-term loudness sits LOW_LU or more under the track's, ignoring the intro and outro."""
    longest, run_from = 0.0, None
    for t, s in frames:
        quiet = EDGE_IN_S <= t <= duration - EDGE_OUT_S and s <= integrated - LOW_LU
        if quiet and run_from is None:
            run_from = t
        elif not quiet and run_from is not None:
            longest, run_from = max(longest, t - run_from), None
    if run_from is not None:
        longest = max(longest, min(frames[-1][0], duration - EDGE_OUT_S) - run_from)
    return longest


def duration_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout
    return float(out.strip())


def verdict(duration, integrated, peak, silences, low_s):
    bad = []
    if not MIN_S <= duration <= MAX_S: bad.append(f"length {duration:.0f} s")
    if long := [round(e - s, 1) for s, e in silences if e - s > MAX_SILENCE_S]: bad.append(f"silence {long} s")
    if peak > MAX_TP: bad.append(f"true peak {peak:+.1f} dBTP")
    if abs(integrated - TARGET_LUFS) > 1: bad.append(f"loudness {integrated:.1f} LUFS")
    if low_s >= LOW_S: bad.append(f"low-energy stretch {low_s:.0f} s")
    return bad


def check(path):
    d = duration_of(path)
    i, tp, frames = parse_ebur128(ffmpeg(["-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"]))
    sil = parse_silences(ffmpeg(["-i", str(path), "-af", "silencedetect=n=-50dB:d=0.5", "-f", "null", "-"]), d)
    low = low_energy(frames, i, d)
    return verdict(d, i, tp, sil, low), f"{d:.0f} s, {i:.1f} LUFS, {tp:+.1f} dBTP, low {low:.0f} s"


def encode(src, dest, title=None, limit_dbfs=LIMIT_DBFS):
    d = duration_of(src)
    sil = parse_silences(ffmpeg(["-i", str(src), "-af", "silencedetect=n=-55dB:d=0.3", "-f", "null", "-"]), d)
    start = next((e for s, e in sil if s <= 0.05), 0.0)                      # leading silence
    end = next((s for s, e in sil if e >= d - 0.05 and s > start), d)        # trailing silence / reverb tail into nothing
    i, _, _ = parse_ebur128(ffmpeg(["-ss", f"{start}", "-to", f"{end}", "-i", str(src), "-af", "ebur128", "-f", "null", "-"]))
    n = end - start
    af = (f"volume={TARGET_LUFS - i:.2f}dB,alimiter=limit={10 ** (limit_dbfs / 20):.4f}:attack=5:release=60:level=false,"
          f"afade=t=in:d=0.02,afade=t=out:st={max(0.0, n - FADE_OUT_S):.3f}:d={FADE_OUT_S},aresample=44100")
    dest.parent.mkdir(parents=True, exist_ok=True)
    meta = ["-metadata", f"title={title}"] if title else []
    r = subprocess.run(["ffmpeg", "-hide_banner", "-y", "-ss", f"{start}", "-to", f"{end}", "-i", str(src), "-map", "0:a",
                        "-map_metadata", "-1", *meta, "-af", af, "-ac", "2", "-c:a", "libvorbis", "-b:a", BITRATE, str(dest)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg failed on {src}")


# ---------- generate ----------
def generate(a):
    cfg = load(a.toml)
    key = load_key(a.env)
    print("key loaded:", bool(key))
    if not key:
        return 2
    areas = a.areas.split(",") if a.areas else None
    raw = Path(a.raw) if a.raw else DEFAULT_RAW / date.today().isoformat()
    c0, limit = usage(key)
    print(f"credits used {c0} of {limit}")
    budget_s, spent_s, rc = a.max_minutes * 60, 0.0, 0
    for t in cfg["track"]:
        if areas and t["area"] not in areas:
            continue
        dest = MUSIC / t["area"] / f"{t['title']}.ogg"
        if dest.exists():
            print("skip", dest.relative_to(MUSIC)); continue
        for take in (1, 2):
            if spent_s + cfg["seconds"] > budget_s:
                print(f"STOP: budget of {a.max_minutes} min reached"); return finish(key, c0, rc or 3)
            raw_path = raw / t["area"] / (t["title"] + ("" if take == 1 else f" (take {take})") + ".mp3")
            if raw_path.exists():
                data = None
            else:
                try:
                    data = fetch(cfg, t, key)
                except HttpError as e:
                    print(f"STOP: {t['area']}/{t['title']}: {e}"); return finish(key, c0, 1)
                spent_s += cfg["seconds"]
                raw_path.parent.mkdir(parents=True, exist_ok=True); raw_path.write_bytes(data)
            encode(raw_path, dest, t["title"])
            bad, info = check(dest)
            if bad and all(b.startswith("true peak") for b in bad):  # Vorbis overshoot, not the take: limit harder before regenerating
                encode(raw_path, dest, t["title"], LIMIT_DBFS - 1.5)
                bad, info = check(dest)
            print(f"{t['area']}/{t['title']} take {take}: {info}: {'ok' if not bad else 'FAIL ' + '; '.join(bad)}", flush=True)
            if not bad:
                break
            dest.unlink()
            if take == 2:
                rc = 1
    return finish(key, c0, rc)


def finish(key, c0, rc):
    c1, limit = usage(key)
    print(f"credits used this run {c1 - c0} (now {c1} of {limit})")
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--areas"); g.add_argument("--env", default=DEFAULT_ENV); g.add_argument("--raw")
    g.add_argument("--toml", default=str(HERE / "music.toml")); g.add_argument("--max-minutes", type=float, default=58)
    e = sub.add_parser("encode"); e.add_argument("src"); e.add_argument("dest"); e.add_argument("--title")
    c = sub.add_parser("check"); c.add_argument("files", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "generate":
        return generate(a)
    if a.cmd == "encode":
        encode(Path(a.src), Path(a.dest), a.title or Path(a.dest).stem)
        return 0
    rc = 0
    for f in a.files:
        bad, info = check(Path(f))
        print(f"{f}: {info}: {'ok' if not bad else 'FAIL ' + '; '.join(bad)}")
        rc |= bool(bad)
    return rc


if __name__ == "__main__":
    sys.exit(main())
