import importlib.util
import sys
from pathlib import Path

import numpy as np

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
