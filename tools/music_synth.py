"""Original background music generator (numpy) -> 100% copyright-free beds. No samples used.
Styles: 'tech' (upbeat 108 BPM, plucks + punchy drums), 'tension' (dark 90 BPM pulse), 'lofi' (chill 85 BPM).
  python tools/music_synth.py tech 60 out.wav"""
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def note(n):  # midi -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def env(n, a=0.005, d=0.2, s=0.0, r=0.05):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * (s + (1 - s) * np.exp(-t / max(d, 1e-4)))
    tail = int(r * SR)
    if tail and n > tail:
        e[-tail:] *= np.linspace(1, 0, tail)
    return e


def kick(n):
    t = np.arange(n) / SR
    f = 50 + 120 * np.exp(-t * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * 0.9


def snare(n):
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    noise = np.convolve(noise, [1, -0.9], "same")
    return (noise * 0.35 + np.sin(2 * np.pi * 190 * t) * 0.3) * np.exp(-t * 18)


def hat(n):
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    noise = noise - np.convolve(noise, np.ones(4) / 4, "same")
    return noise * np.exp(-t * 60) * 0.18


def pluck(freq, n):
    t = np.arange(n) / SR
    w = sum((1 / k) * np.sin(2 * np.pi * freq * k * t) for k in range(1, 6))
    return w * env(n, 0.003, 0.18) * 0.22


def pad(freqs, n):
    t = np.arange(n) / SR
    w = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) +
            0.5 * np.sin(2 * np.pi * f * 2.003 * t) for f in freqs)
    return w / len(freqs) * env(n, 0.4, 3, 0.7, 0.4) * 0.12


def bass(freq, n):
    t = np.arange(n) / SR
    w = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    return w * env(n, 0.01, 0.35, 0.4, 0.05) * 0.35


STYLES = {
    "tech": dict(bpm=108, prog=[(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (55, [55, 59, 62])],
                 arp=[0, 2, 1, 2, 0, 2, 1, 2], hats=8, snare=True),
    "tension": dict(bpm=92, prog=[(50, [50, 53, 57]), (50, [50, 53, 58]), (46, [50, 53, 58]), (48, [48, 52, 55])],
                    arp=[0, 0, 1, 0, 2, 0, 1, 0], hats=8, snare=True),
    "lofi": dict(bpm=84, prog=[(53, [57, 60, 64, 67]), (52, [55, 59, 62, 65]), (50, [53, 57, 60, 64]), (55, [55, 59, 62, 65])],
                 arp=[0, 2, 3, 1], hats=4, snare=True),
}


def render(style="tech", seconds=60):
    st = STYLES[style]
    beat = 60 / st["bpm"]
    bar = beat * 4
    n_total = int(seconds * SR)
    out = np.zeros(n_total + SR * 4)
    bars = int(np.ceil(seconds / bar))
    for b in range(bars):
        root, chord = st["prog"][b % len(st["prog"])]
        b0 = int(b * bar * SR)
        nb = int(bar * SR)
        out[b0:b0 + nb] += pad([note(c) for c in chord], nb)
        for k in range(4):  # drums
            s0 = b0 + int(k * beat * SR)
            nk = int(beat * SR)
            if k in (0, 2) or (style == "tech" and k == 3 and b % 2):
                out[s0:s0 + nk] += kick(nk)
            if st["snare"] and k in (1, 3):
                out[s0:s0 + nk] += snare(nk) * (0.8 if style != "lofi" else 0.5)
            out[s0 + int(beat * SR * 0.5):s0 + int(beat * SR * 0.5) + nk // 2] += bass(note(root - 12), nk // 2) * 0.6
            out[s0:s0 + nk // 2] += bass(note(root - 12), nk // 2)
        step = bar / len(st["arp"]) if style != "lofi" else beat
        for k, idx in enumerate(st["arp"] * (1 if style != "lofi" else 1)):
            s0 = b0 + int(k * step * SR)
            ns = int(step * SR * 1.5)
            out[s0:s0 + ns] += pluck(note(chord[idx % len(chord)] + 12), ns)[: len(out[s0:s0 + ns])]
        hn = st["hats"]
        for k in range(hn):
            s0 = b0 + int(k * bar / hn * SR)
            nh = int(0.08 * SR)
            out[s0:s0 + nh] += hat(nh) * (1.0 if k % 2 else 0.6)
    out = out[:n_total]
    # simple stereo widening + soft clip + fade in/out
    left = out + 0.02 * np.roll(out, 300)
    right = out + 0.02 * np.roll(out, 520)
    st2 = np.stack([left, right], 1)
    st2 = np.tanh(st2 * 1.4) / np.tanh(1.4)
    fade = int(0.8 * SR)
    st2[:fade] *= np.linspace(0, 1, fade)[:, None]
    st2[-fade:] *= np.linspace(1, 0, fade)[:, None]
    st2 /= np.max(np.abs(st2)) + 1e-9
    return (st2 * 0.85 * 32767).astype(np.int16)


def save(style, seconds, path):
    data = render(style, seconds)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path


if __name__ == "__main__":
    style, secs, out = sys.argv[1], float(sys.argv[2]), Path(sys.argv[3])
    print(save(style, secs, out))
