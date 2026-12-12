import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("master", Path(__file__).parent.parent / "master.py")
m = importlib.util.module_from_spec(spec)
sys.modules["master"] = m
spec.loader.exec_module(m)

SR = m.SR


def sine(freq, seconds, amp=1.0):
    t = np.arange(int(seconds * SR)) / SR
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_loudness_full_scale_sine_is_minus_3():
    # BS.1770: a 0 dBFS 997 Hz sine on one channel reads -3.01 LKFS
    assert abs(m.loudness(sine(997, 3)) - -3.01) < 0.1


def test_loudness_short_sound_is_one_block():
    assert abs(m.loudness(sine(997, 0.2)) - -3.01) < 0.2  # under 400 ms: the whole sound is the block


def test_master_hits_target_and_caps_true_peak():
    rng = np.random.default_rng(1)
    noise = (rng.standard_normal(SR * 3) * 0.01).astype(np.float32)
    y, info = m.master(noise, loop=False)
    assert abs(m.loudness(y) - -16) < 0.5 and info["tp"] <= -1.0 + 1e-6
    spiky = noise.copy(); spiky[SR] = 0.9  # one spike: loudness target would push the peak past 0 dBFS
    y, info = m.master(spiky, loop=False)
    assert info["tp"] <= -1.0 + 1e-6 and info["capped"]


def test_trim_removes_silence_but_keeps_the_sound():
    x = np.concatenate([np.zeros(SR), sine(440, 0.5, 0.5), np.zeros(SR)])
    y = m.trim(x)
    assert 0.5 * SR <= len(y) <= 0.7 * SR
    assert abs(y[0]) < 1e-3 and abs(y[-1]) < 1e-3  # faded at both ends: no click


def test_loop_seam_is_continuous():
    x = sine(441.7, 2, 0.5)  # not a whole number of cycles: looping it raw jumps at the seam
    x *= np.linspace(0.3, 1, len(x)).astype(np.float32)  # and the level differs either side of the seam
    raw_jump = abs(x[-1] - x[0])
    y = m.loop_seam(x, 0.2)
    inner = np.abs(np.diff(y)).max()
    assert raw_jump > 2 * inner  # the raw file would click
    assert abs(y[-1] - y[0]) <= 1.05 * inner  # the seam is no bigger a step than any inside the loop
    assert len(y) == len(x) - int(0.2 * SR)


def test_even_flattens_level_and_crest_tames_spikes():
    rng = np.random.default_rng(2)
    x = (rng.standard_normal(SR * 4) * 0.05).astype(np.float32)
    x[: SR * 2] *= 4  # 12 dB louder first half
    y = m.even(x)
    r1, r2 = (20 * np.log10(np.sqrt(np.mean(h ** 2))) for h in (y[SR // 2: SR * 3 // 2], y[SR * 5 // 2: SR * 7 // 2]))
    assert abs(r1 - r2) < 3
    z = (rng.standard_normal(SR * 2) * 0.05).astype(np.float32); z[SR] = 1.0  # steady noise with one spike
    w = m.crest(z, 12)
    thr = np.sqrt(np.mean(z ** 2)) * 10 ** (12 / 20)
    assert np.abs(w).max() <= thr * 1.01 and abs(w[SR]) < 0.5  # the spike is held to 12 dB over the RMS
    assert np.mean(np.abs(w - z)) < 1e-3  # and the texture around it barely touched


def test_highpass_removes_dc_and_seam_step_flags_a_click():
    x = sine(441.7, 1, 0.5) + 0.3
    assert abs(m.highpass(x)[SR // 4: -SR // 4].mean()) < 1e-3
    assert m.seam_step(x) > 2 and m.seam_step(m.loop_seam(x, 0.2)) < 1.1


def test_lowpass_cuts_the_top_and_keeps_a_loop_seamless():
    x = sine(1000, 1, 0.3) + sine(15000, 1, 0.3)  # whole cycles of both in 1 s: the raw loop is seamless
    y = m.lowpass(x, 12000, loop=True)
    top = np.abs(np.fft.rfft(y))[15000]  # 1 s at 44.1 kHz: bin k is k Hz
    assert top < np.abs(np.fft.rfft(x))[15000] * 0.01  # the 15 kHz tone is 40 dB down
    assert m.seam_step(y) < 1.1  # and filtering round the seam left no step there


def test_even_bands_add_back_up_and_steady_a_top_that_comes_and_goes():
    rng = np.random.default_rng(3)
    n = rng.standard_normal(SR * 6) * 0.05
    low, high = m.lowpass(n, 6000, loop=True), n - m.lowpass(n, 6000, loop=True)
    gate = np.where(np.arange(len(n)) < SR * 2, 1.0, 0.15)  # bright for 2 s, then 16 dB duller: the tyre takes' fault
    x = low + high * m._moving(gate, SR // 5, "mean")
    assert np.allclose(m.even_bands(x, max_db=0), x)  # no gain: the band split is exact
    assert m.top_swing(x, hz=8000) > 10
    assert m.top_swing(m.even_bands(x), hz=8000) < 3


SFX = Path(__file__).parents[3] / "game" / "assets" / "sfx"


def read_wav(path):
    import wave
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768


@pytest.mark.needs("game/assets/sfx/roll_asphalt_loop.wav")  # the loops are git-ignored: without them the loop below checks nothing
def test_tyre_loops_keep_one_tone_all_the_way_round():
    # these play all ride long: a top band that bursts in once a loop (one take swung 15 dB) is heard every ~6 s
    for p in sorted(SFX.glob("roll_*_loop.wav")):
        assert m.top_swing(read_wav(p)) <= 3, p.name


@pytest.mark.needs("game/assets/sfx/bus_pass.wav", "game/assets/sfx/cab_pass.wav")
def test_pass_bys_peak_about_where_car_pass_does():
    # a pass-by plays once, where the car is when it comes within 15 m: the loudest moment wants to land as it passes, ~1.3 s on
    for name in ("bus_pass.wav", "cab_pass.wav"):
        x = read_wav(SFX / name)
        k = int(0.1 * SR)
        rms = [np.mean(x[i: i + k] ** 2) for i in range(0, len(x) - k, k // 2)]
        assert 1.0 <= np.argmax(rms) * 0.05 <= 1.5, name
