"""Master a generated sound for the game: mono, trimmed (one-shots) or seamless (loops), at one loudness.

  python tools/sfx/master.py IN OUT.wav [--loop] [--segment A B] [--fadein S] [--even | --even-bands] [--lowpass HZ] [--crest DB]
                                       [--xfade S] [--lufs -16]
  python tools/sfx/master.py --report DIR [--sheet out.png]     # contact list (length, loudness, true peak, seam, tone) and a look sheet

Decodes with ffmpeg (on PATH). Loudness is BS.1770-4 integrated (K-weighted, gated; a sound under 400 ms is one block), true peak at
4x oversampling. Output: 16-bit mono 44.1 kHz WAV (the game loops WAVs sample-exactly; MP3 padding would click at the seam).
"""
import argparse, subprocess, sys, wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter, resample_poly, sosfiltfilt, spectrogram

SR = 44100
# BS.1770 K-weighting at 48 kHz (the standard's own coefficients): a high shelf, then the RLB high-pass.
B1, A1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
B2, A2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]


def decode(path, segment=None):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    return x[int(segment[0] * SR): int(segment[1] * SR)] if segment else x


def loudness(x):
    y = resample_poly(np.asarray(x, np.float64), 160, 147)  # 44.1 -> 48 kHz, where the K-filter coefficients are given
    y = lfilter(B2, A2, lfilter(B1, A1, y))
    blk, hop = 19200, 4800  # 400 ms blocks, 75 % overlap
    if len(y) < blk:
        z = np.array([np.mean(y ** 2)])
    else:
        c = np.concatenate([[0], np.cumsum(y ** 2)])
        s = np.arange(0, len(y) - blk + 1, hop)
        z = (c[s + blk] - c[s]) / blk
    lk = lambda v: -0.691 + 10 * np.log10(v + 1e-20)
    z = z[lk(z) > -70]
    if not len(z):
        return -70.0
    z = z[lk(z) > lk(z.mean()) - 10]
    return float(lk(z.mean()))


def true_peak_db(x):
    return float(20 * np.log10(np.abs(resample_poly(x, 4, 1)).max() + 1e-12))


def trim(x, floor_db=-50, pre_s=0.005, tail_s=0.1, fade_in_s=0.002):
    """One-shot: cut the silence before and after (below floor_db under the peak), with short fades so nothing clicks. A take cut in
    mid-sound (--segment) wants a longer fade_in_s, so it swells in rather than starts."""
    on = np.flatnonzero(np.abs(x) > np.abs(x).max() * 10 ** (floor_db / 20))
    y = x[max(0, on[0] - int(pre_s * SR)): min(len(x), on[-1] + int(tail_s * SR))].copy()
    fi, fo = int(fade_in_s * SR), min(int(0.03 * SR), len(y) // 4)
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.linspace(1, 0, fo)
    return y


def _moving(v, n, fn):
    from scipy.ndimage import uniform_filter1d, minimum_filter1d
    return uniform_filter1d(v, n, mode="wrap") if fn == "mean" else minimum_filter1d(v, n, mode="wrap")


def even(x, win_s=0.4, max_db=8):
    """Loop beds: flatten slow level swings (a 400 ms RMS envelope pulled to the file's mean level, at most max_db either way), so a
    texture doesn't pulse every time the loop comes round. Wraps at the ends: the loop's seam gets the same treatment."""
    env_db = 10 * np.log10(_moving(x ** 2, int(win_s * SR), "mean") + 1e-12)
    g_db = np.clip(env_db.mean() - env_db, -max_db, max_db)
    return x * 10 ** (_moving(g_db, int(win_s * SR / 2), "mean") / 20)


BANDS = (300, 600, 1200, 2400, 4000, 6000, 8000, 10000, 12000, 14000)  # Hz: --even-bands splits


def even_bands(x, max_db=12):
    """even() in each of eleven bands (complementary zero-phase splits, so the bands add back up to x exactly): a loop bed whose tone
    colour drifts (a take that goes dull for seconds, then bright) keeps one colour all the way round, not just one level."""
    out, rest = np.zeros_like(x), x
    for hz in BANDS:
        band = zphase(rest, hz, "lowpass", 4, loop=True)
        out += even(band, max_db=max_db); rest = rest - band
    return out + even(rest, max_db=max_db)


def crest(x, db, win_s=0.002):
    """Tame spikes: peaks held to db over the RMS (a fast limiter: per-sample gain, a moving minimum, then smoothed under it)."""
    thr = np.sqrt(np.mean(x ** 2)) * 10 ** (db / 20)
    g = np.minimum(1.0, thr / (np.abs(x) + 1e-12))
    n = max(1, int(win_s * SR))
    return x * _moving(_moving(g, 2 * n + 1, "min"), n, "mean")


def loop_seam(x, xfade_s):
    """Seamless loop: the last xfade_s fades (equal power: these are uncorrelated textures) into the first, and is dropped, so the end
    runs straight on into the start."""
    n = int(xfade_s * SR)
    t = np.arange(n) / n
    y = x[:-n].copy()
    y[:n] = x[:n] * np.sin(t * np.pi / 2) + x[-n:] * np.cos(t * np.pi / 2)
    return y


def master(x, loop, lufs=-16.0, tp_max=-1.0):
    """Gain to lufs integrated; the gain is held back if the true peak would pass tp_max (info["capped"])."""
    x = x - x.mean()
    y = x * 10 ** ((lufs - loudness(x)) / 20)
    tp, capped = true_peak_db(y), False
    if tp > tp_max:
        y *= 10 ** ((tp_max - tp) / 20); capped = True
    return y, {"lufs": loudness(y), "tp": true_peak_db(y), "capped": capped, "seconds": len(y) / SR, "loop": loop}


def write_wav(path, y):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.round(np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


def zphase(x, hz, kind, order, loop=False):
    """Zero-phase Butterworth. A loop is filtered round its seam (three copies end to end, the middle kept), so an already seamless loop
    stays seamless."""
    sos = butter(order, hz, kind, fs=SR, output="sos")
    return sosfiltfilt(sos, np.concatenate([x, x, x]))[len(x): 2 * len(x)] if loop else sosfiltfilt(sos, x)


def highpass(x, hz=30, loop=False):
    """Rumble and DC out: sub-30 Hz wander eats headroom and makes a loop's seam step."""
    return zphase(x, hz, "highpass", 2, loop)


def lowpass(x, hz, loop=False):
    """A steep top cut: an MP3 take's encoder low-pass switches between ~13 and ~16 kHz, so its top octave comes and goes; cut under
    it, the loop has no hiss that bursts in each time round."""
    return zphase(x, hz, "lowpass", 8, loop)


def seam_step(x):
    """The loop point's sample step against the 99.9th-percentile step inside the file (<= ~1: no click as it comes round)."""
    return float(abs(x[0] - x[-1]) / (np.percentile(np.abs(np.diff(x)), 99.9) + 1e-12))


def top_swing(x, hz=12000, win_s=1.0):
    """A loop's tone steadiness: how far (dB) the share of its energy above hz moves between 1 s windows, half overlapped, round the
    seam as the game plays it. Steady beds read 1-3 dB; a top band that comes and goes reads 10-20 dB (a hiss heard every time round)."""
    n = int(win_s * SR)
    f, _, s = spectrogram(np.concatenate([x, x[:n]]), SR, nperseg=1024, noverlap=512)
    k = n // 512
    win = lambda v: np.convolve(v, np.ones(k), "valid")[:: k // 2]
    r = 10 * np.log10(win(s[f >= hz].sum(0)) / (win(s.sum(0)) + 1e-30) + 1e-20)
    return float(r.max() - r.min())


def process(src, out, loop=False, segment=None, do_even=False, crest_db=None, xfade=0.25, lufs=-16.0, bands=False, lowpass_hz=None,
            fade_in=0.002):
    x = highpass(decode(src, segment), loop=loop)
    if do_even: x = even(x)
    if bands: x = even_bands(x)
    if lowpass_hz: x = lowpass(x, lowpass_hz, loop)
    if crest_db: x = crest(x, crest_db)
    if not loop: x = trim(x, fade_in_s=fade_in)
    elif xfade > 0: x = loop_seam(x, xfade)  # --xfade 0: an already seamless WAV loop, kept sample for sample
    y, info = master(x, loop, lufs)
    write_wav(out, y)
    return info


def report(folder, sheet=None):
    rows = []
    files = sorted(p for p in Path(folder).iterdir() if p.suffix in (".wav", ".mp3"))
    for p in files:
        x = decode(p)
        rows.append((p.name, len(x) / SR, loudness(x), true_peak_db(x), x))
    print("| file | s | LUFS | dBTP | loop seam step | >12 kHz swing dB |\n|---|---|---|---|---|---|")
    for n, s, l, tp, x in rows:
        lp = "_loop" in n
        print(f"| {n} | {s:.2f} | {l:.1f} | {tp:.1f} | {f'{seam_step(x):.2f}' if lp else '-'} | {f'{top_swing(x):.1f}' if lp else '-'} |")
    if sheet:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, axs = plt.subplots(len(rows), 3, figsize=(18, 1.5 * len(rows)), gridspec_kw={"width_ratios": [3, 3, 1]}, squeeze=False)
        for i, (n, s, l, tp, x) in enumerate(rows):
            axs[i, 0].plot(np.arange(len(x)) / SR, x, lw=0.3); axs[i, 0].set_ylim(-1, 1)
            axs[i, 0].set_ylabel(n.rsplit(".", 1)[0], rotation=0, ha="right", fontsize=8)
            axs[i, 0].text(0.99, 0.75, f"{s:.2f} s  {l:.1f} LUFS  {tp:.1f} dBTP", transform=axs[i, 0].transAxes, ha="right", fontsize=7)
            axs[i, 1].specgram(x + 1e-9, NFFT=1024, Fs=SR, noverlap=768, cmap="magma", vmin=-140, vmax=-20); axs[i, 1].set_ylim(0, 16000)
            k = int(0.02 * SR)  # the loop point: last 20 ms then first 20 ms, as the game plays it round
            axs[i, 2].plot(np.concatenate([x[-k:], x[:k]]), lw=0.5); axs[i, 2].axvline(k, color="r", lw=0.5); axs[i, 2].set_xticks([])
        axs[0, 2].set_title("seam (end | start)", fontsize=8)
        plt.tight_layout(); plt.savefig(sheet, dpi=70)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?"); ap.add_argument("out", nargs="?")
    ap.add_argument("--loop", action="store_true"); ap.add_argument("--segment", nargs=2, type=float)
    ap.add_argument("--even", action="store_true"); ap.add_argument("--crest", type=float)
    ap.add_argument("--even-bands", action="store_true"); ap.add_argument("--lowpass", type=float)
    ap.add_argument("--fadein", type=float, default=0.002)
    ap.add_argument("--xfade", type=float, default=0.25); ap.add_argument("--lufs", type=float, default=-16.0)
    ap.add_argument("--report"); ap.add_argument("--sheet")
    a = ap.parse_args(argv)
    if a.report:
        report(a.report, a.sheet); return 0
    info = process(a.src, a.out, a.loop or Path(a.out).stem.endswith("_loop"), a.segment, a.even, a.crest, a.xfade, a.lufs,
                   a.even_bands, a.lowpass, a.fadein)
    print(f"{Path(a.out).name}: {info['seconds']:.2f} s, {info['lufs']:.1f} LUFS, {info['tp']:.1f} dBTP{' (peak-capped)' if info['capped'] else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
