"""Generate Hollywood-grade cinema tension audio layers (sub-bass drone, reverse riser, sub-drop, digital ping)
using warm analog-modeled synthesis + pink-noise filtering to pair with our real Mixkit studio SFX & BGM."""
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, filtfilt

OUT = Path(r"C:\GAMES\project harmis\studio\public\audio")
OUT.mkdir(parents=True, exist_ok=True)
SR = 48000


def save_wav(path: Path, stereo: np.ndarray):
    peak = np.max(np.abs(stereo)) + 1e-9
    s = np.clip(stereo / peak * 0.92, -1.0, 1.0)
    pcm = (s * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("generated:", path.name, f"({len(s)/SR:.2f}s)")


def lowpass(x, cutoff, order=4):
    b, a = butter(order, cutoff / (SR / 2), btype="low")
    return filtfilt(b, a, x)


def bandpass(x, lo, hi, order=3):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band")
    return filtfilt(b, a, x)


def make_tension_bed(dur_s=240.0):
    """Deep dark cinema sub-bass pulse + airy dark pad (Netflix/Vox thriller bed)."""
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    # Deep 55Hz (A1) + 82.4Hz (E2 fifth) + 110Hz warm detuned sub pad
    lfo = 0.68 + 0.32 * np.sin(2 * np.pi * 0.75 * t)  # subtle 45 BPM heartbeat tension pulse
    sub = (0.55 * np.sin(2 * np.pi * 55.0 * t)
           + 0.28 * np.sin(2 * np.pi * 55.25 * t)
           + 0.22 * np.sin(2 * np.pi * 82.41 * t)
           + 0.14 * np.sin(2 * np.pi * 110.0 * t + 0.4)) * lfo
    # Subtle dark atmospheric air (band-passed noise)
    rng = np.random.default_rng(42)
    air_l = bandpass(rng.standard_normal(len(t)), 180, 620, order=2) * 0.14
    air_r = bandpass(rng.standard_normal(len(t)), 180, 620, order=2) * 0.14
    # Soft rhythmic cinematic muted tick pulse every 0.5s (120 BPM investigation pulse)
    beat_phase = (t % 0.5)
    pulse = np.exp(-beat_phase * 28.0) * np.sin(2 * np.pi * 92.0 * beat_phase) * 0.34
    # Accent every 4th beat (bar downbeat)
    bar_env = np.where((np.floor(t / 0.5) % 4) == 0, 1.35, 0.7)
    L = lowpass(sub + pulse * bar_env + air_l, 900, order=3)
    R = lowpass(sub * 0.98 + pulse * bar_env + air_r, 900, order=3)
    save_wav(OUT / "cinema_tension_bed.wav", np.stack([L, R], axis=1))


def make_riser(dur_s=1.8):
    """Smooth dark cinematic reverse-noise + pitch swell riser for hooks & twist setups."""
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    env = np.power(t / dur_s, 2.6) * np.exp(-np.maximum(0, (t - (dur_s - 0.06)) * 45))
    rng = np.random.default_rng(7)
    n1 = bandpass(rng.standard_normal(len(t)), 250, 4200, order=3)
    n2 = bandpass(rng.standard_normal(len(t)), 250, 4200, order=3)
    freq = 65 + 420 * np.power(t / dur_s, 2.4)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    tone = 0.45 * np.sin(phase) + 0.25 * np.sin(phase * 1.5)
    L = (n1 * 0.65 + tone) * env
    R = (n2 * 0.65 + tone) * env
    save_wav(OUT / "cinema_riser.wav", np.stack([L, R], axis=1))


def make_sub_drop(dur_s=1.6):
    """Heavy Hans-Zimmer-style sub-bass pitch drop impact for 0.00s hook & twist reveals."""
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    freq = 36 + 98 * np.exp(-t * 5.2)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.minimum(1.0, t / 0.008) * np.exp(-t * 2.1)
    rng = np.random.default_rng(9)
    punch = lowpass(rng.standard_normal(len(t)), 900, order=3) * np.exp(-t * 26.0) * 0.7
    sig = (np.sin(phase) + 0.35 * np.sin(phase * 2.0) * np.exp(-t * 4.0) + punch) * env
    save_wav(OUT / "cinema_subdrop.wav", np.stack([sig, sig], axis=1))


def make_alert_ping(dur_s=0.65):
    """Crisp glassy dark-UI notification chime for email/call/bank alerts."""
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    e1 = np.exp(-t * 9.0) * np.minimum(1.0, t / 0.004)
    t2 = np.maximum(0, t - 0.09)
    e2 = np.where(t >= 0.09, np.exp(-t2 * 8.5) * np.minimum(1.0, t2 / 0.004), 0.0)
    s = 0.6 * np.sin(2 * np.pi * 880 * t) * e1 + 0.65 * np.sin(2 * np.pi * 1318.5 * t2) * e2
    save_wav(OUT / "cinema_ping.wav", np.stack([s, s], axis=1))


if __name__ == "__main__":
    make_tension_bed(240.0)
    make_riser(1.8)
    make_sub_drop(1.6)
    make_alert_ping(0.65)
