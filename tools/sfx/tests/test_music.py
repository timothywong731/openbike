"""music.py: request building, the prompt file, and the analysis that decides whether a track is kept (HTTP and ffmpeg mocked)."""
import json, re, sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import music as m
from generate import HttpError

FAKE = "fake-key-123"
CFG = m.load(Path(__file__).parent.parent / "music.toml")
AREAS = json.loads((Path(__file__).resolve().parents[3] / "game/assets/music/areas.json").read_text(encoding="utf-8"))["areas"]


def test_request_is_instrumental_with_the_brief_and_length():
    t = {"area": "city", "title": "X", "prompt": "Driving breakbeat at 128 BPM in A major."}
    url, headers, body = m.build_request(CFG, t, FAKE)
    assert url == "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128"
    assert headers["xi-api-key"] == FAKE and FAKE not in url
    assert body["force_instrumental"] is True and body["model_id"] == CFG["model"]
    assert body["music_length_ms"] == CFG["seconds"] * 1000
    assert body["prompt"].startswith(t["prompt"]) and body["prompt"].endswith(CFG["brief"])


def test_every_request_carries_the_upbeat_brief():
    for w in ("Upbeat", "positive", "steady driving beat", "no minor-key gloom", "no vocals"):
        assert w in CFG["brief"]
    assert all(m.build_request(CFG, t, FAKE)[2]["prompt"].endswith(CFG["brief"]) for t in CFG["track"])


def test_prompt_file_six_tracks_for_every_area():
    by_area = {}
    for t in CFG["track"]:
        by_area.setdefault(t["area"], []).append(t["title"])
    assert sorted(by_area) == sorted(a["id"] for a in AREAS)
    assert all(len(v) == 6 for v in by_area.values())
    titles = [t["title"] for t in CFG["track"]]
    assert len(set(titles)) == len(titles) and not any(m.BAD_NAME.search(x) for x in titles)
    assert 120 <= CFG["seconds"] <= 150


def test_prompts_are_upbeat_major_and_in_tempo():
    for t in CFG["track"]:
        bpm = int(re.search(r"(\d+) BPM", t["prompt"]).group(1))
        assert 110 <= bpm <= 130, t["title"]
        assert " major" in t["prompt"] and "minor" not in t["prompt"].lower(), t["title"]
        assert not re.search(r"\b(sad|melanchol|slow|sleepy|ambient|gloom|vocal|sing)", t["prompt"], re.I), t["title"]


def test_fetch_retries_rate_limits_then_stops_on_quota(monkeypatch):
    calls = []
    def post(url, headers, body):
        calls.append(1)
        raise HttpError(429 if len(calls) == 1 else 402)
    monkeypatch.setattr(m, "http_post", post); monkeypatch.setattr(m.time, "sleep", lambda s: None)
    with pytest.raises(HttpError) as e:
        m.fetch(CFG, CFG["track"][0], FAKE)
    assert e.value.status == 402 and len(calls) == 2  # one retry for the 429, none for the 402


def test_fetch_gives_up_after_the_retries(monkeypatch):
    calls = []
    def post(*a):
        calls.append(1); raise HttpError(503)
    monkeypatch.setattr(m, "http_post", post); monkeypatch.setattr(m.time, "sleep", lambda s: None)
    with pytest.raises(HttpError):
        m.fetch(CFG, CFG["track"][0], FAKE)
    assert len(calls) == m.RETRIES + 1


EBUR = """[Parsed_ebur128_0 @ 0x1] t: 0.0999773  TARGET:-23 LUFS    M:-120.7 S:-120.7     I: -70.0 LUFS       LRA:   0.0 LU  FTPK: -inf -inf dBFS  TPK: -inf -inf dBFS
[Parsed_ebur128_0 @ 0x1] t: 1.0999773  TARGET:-23 LUFS    M: -14.2 S: -14.0     I: -14.0 LUFS       LRA:   0.0 LU
[Parsed_ebur128_0 @ 0x1] t: 2.0999773  TARGET:-23 LUFS    M: -14.2 S:  -inf     I: -14.0 LUFS       LRA:   0.0 LU
[Parsed_ebur128_0 @ 0x1] Summary:

  Integrated loudness:
    I:         -14.1 LUFS
    Threshold: -24.1 LUFS

  True peak:
    Peak:       -0.9 dBFS
"""


def test_parse_ebur128():
    i, tp, frames = m.parse_ebur128(EBUR)
    assert (i, tp) == (-14.1, -0.9)
    assert frames == [(0.0999773, -120.7), (1.0999773, -14.0)]  # -inf frames dropped


def test_parse_silences_open_one_runs_to_the_end():
    log = "silence_start: -0.002\nsilence_end: 0.6 | silence_duration: 0.6\nsilence_start: 121.5\n"
    assert m.parse_silences(log, 124.0) == [(0.0, 0.6), (121.5, 124.0)]


def frames(levels):  # one short-term value per 0.1 s
    return [(round(k * 0.1, 1), s) for k, s in enumerate(levels)]


def test_low_energy_finds_a_quiet_breakdown_but_not_the_intro_or_outro():
    loud, quiet = -14.0, -26.0
    track = [quiet] * 30 + [loud] * 400 + [quiet] * 90 + [loud] * 600 + [quiet] * 50  # 3 s intro, 9 s breakdown, 5 s outro
    assert m.low_energy(frames(track), -14.0, len(track) / 10) == pytest.approx(9.0, abs=0.2)
    steady = [quiet] * 30 + [loud] * 1100 + [quiet] * 50
    assert m.low_energy(frames(steady), -14.0, len(steady) / 10) == 0


def test_verdict():
    assert m.verdict(125, -14.1, -1.2, [(0, 0.3)], 2) == []
    bad = m.verdict(95, -11.0, 0.2, [(40, 43.5)], 12)
    assert [b.split()[0] for b in bad] == ["length", "silence", "true", "loudness", "low-energy"]
