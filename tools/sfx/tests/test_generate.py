import json, sys, wave
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import generate as g

FAKE = "fake-key-123"


def test_parse_env(tmp_path):
    p = tmp_path / ".env"
    p.write_text('# c\nOTHER=1\nELEVENLABS_API_KEY="' + FAKE + '"\n')
    assert g.parse_env(p)["ELEVENLABS_API_KEY"] == FAKE


def test_load_key_prefers_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "from-env")
    assert g.load_key(tmp_path / "missing.env") == "from-env"


def test_request_shape_lossless_for_every_effect():
    u, h, b = g.build_request({"id": "x", "prompt": "p", "seconds": 2.0, "loop": False}, FAKE)
    assert u.endswith("/v1/sound-generation?output_format=pcm_44100") and h["xi-api-key"] == FAKE
    assert b["text"] == "p" and b["duration_seconds"] == 2.0 and "prompt_influence" in b and not b.get("loop")
    u, _, b = g.build_request({"id": "x_loop", "prompt": "p", "seconds": 8, "loop": True}, FAKE)
    assert "output_format=pcm_44100" in u and b["loop"] is True


def test_duration_clamped_to_api_minimum():
    _, _, b = g.build_request({"id": "x", "prompt": "p", "seconds": 0.3, "loop": False}, FAKE)
    assert b["duration_seconds"] == 0.5


def run(tmp_path, monkeypatch, entries, post, argv=(), out=True):
    toml = tmp_path / "sfx.toml"
    toml.write_text("".join(
        f'[[sfx]]\nid="{i}"\nprompt="p"\nseconds=1\nloop={str(i.endswith("_loop")).lower()}\n' for i in entries))
    monkeypatch.setattr(g, "http_post", post)
    monkeypatch.setattr(g.time, "sleep", lambda s: None)
    monkeypatch.setattr(g, "GAME", tmp_path / "game")
    monkeypatch.setattr(g, "RAW", tmp_path / "raw")
    monkeypatch.setenv("ELEVENLABS_API_KEY", FAKE)
    return g.main(["--toml", str(toml), *(["--out", str(tmp_path / "out")] if out else []), *argv])


def test_writes_mono_wavs_and_never_overwrites_a_take(tmp_path, monkeypatch, capsys):
    calls = []
    def post(url, headers, body):
        calls.append(url); return b"\x00\x01" * 2000
    run(tmp_path, monkeypatch, ["a", "b_loop"], post)
    out = tmp_path / "out"
    for name in ("a.wav", "b_loop.wav"):   # one-shots too: lossless, never an MP3
        with wave.open(str(out / name)) as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 44100, 1000)
    assert not list(out.glob("*.mp3"))
    run(tmp_path, monkeypatch, ["a", "b_loop"], post)
    assert len(calls) == 2  # skipped
    run(tmp_path, monkeypatch, ["a", "b_loop"], post, ["--force", "--only", "a"])
    assert len(calls) == 2  # a take is a master: --force never overwrites one (a new take goes in another folder)
    (out / "a.wav").unlink(); (out / "a.mp3").write_bytes(b"")  # an older MP3 take of it (0.11): still there
    run(tmp_path, monkeypatch, ["a"], post)
    assert len(calls) == 2
    cap = capsys.readouterr()
    assert FAKE not in cap.out + cap.err


def test_takes_default_to_a_dated_raw_folder_and_skip_what_the_game_has(tmp_path, monkeypatch):
    calls = []
    def post(url, headers, body):
        calls.append(url); return b"\x00\x01" * 2000
    (tmp_path / "game").mkdir(); (tmp_path / "game" / "c.mp3").write_bytes(b"")
    run(tmp_path, monkeypatch, ["a", "c"], post, out=False)
    day = tmp_path / "raw" / g.date.today().isoformat()
    assert len(calls) == 1 and (day / "a.wav").exists() and not (day / "c.wav").exists()
    run(tmp_path, monkeypatch, ["c"], post, ["--force"], out=False)   # --force: a new take of a sound the game has
    assert len(calls) == 2 and (day / "c.wav").exists()
    assert (tmp_path / "game" / "c.mp3").read_bytes() == b""   # the game's file is master.py's to write, never this tool's


def test_retry_5xx_then_ok_and_4xx_stops(tmp_path, monkeypatch, capsys):
    n = {"c": 0}
    def post(url, headers, body):
        n["c"] += 1
        if n["c"] < 3: raise g.HttpError(503)
        return b"abc"
    run(tmp_path, monkeypatch, ["a"], post)
    assert n["c"] == 3 and (tmp_path / "out" / "a.wav").exists()
    def bad(url, headers, body): raise g.HttpError(401, "echo " + FAKE)
    rc = run(tmp_path, monkeypatch, ["z"], bad)
    assert rc != 0 and not (tmp_path / "out" / "z.wav").exists()
    cap = capsys.readouterr()
    assert FAKE not in cap.out + cap.err


def test_real_toml_is_valid():
    es = g.load_entries(Path(__file__).parent.parent / "sfx.toml")
    assert len(es) == 33 and len({e["id"] for e in es}) == 33


def test_to_mono_averages_interleaved_stereo():
    import array
    st = array.array("h", [10, 20, -4, 4]).tobytes()
    assert array.array("h", g.to_mono(st)).tolist() == [15, 0]
