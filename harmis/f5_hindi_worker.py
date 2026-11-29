"""Standalone local GPU Hindi human-voice worker (SPRINGLab/F5-Hindi-24KHz on GTX 1650).
Executed via .venv_tts/Scripts/python.exe so heavy PyTorch/CUDA stays isolated from main Python.

Usage:
  .venv_tts/Scripts/python.exe f5_hindi_worker.py --req <req.json> --out <out.wav> --meta <ranges.json>
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

MODEL_DIR = Path(r"C:\GAMES\project harmis\models\f5_hindi_24khz")
CKPT_FILE = MODEL_DIR / "model_2500000.safetensors"
VOCAB_FILE = MODEL_DIR / "vocab.txt"

# Common tech / Hinglish terms -> crisp spoken Devanagari (vocab.txt is pure Devanagari + punctuation)
WORD_MAP = {
    "ai": "एआई",
    "build": "बिल्ड",
    "pdf": "पीडीएफ",
    "dm": "डीएम",
    "url": "यूआरएल",
    "https": "एचटीटीपीएस",
    "ssl": "एसएसएल",
    "html": "एचटीएमएल",
    "css": "सीएसएस",
    "api": "एपीआई",
    "otp": "ओटीपी",
    "upi": "यूपीआई",
    "sim": "सिम",
    "wifi": "वाईफाई",
    "app": "ऐप",
    "apps": "ऐप्स",
    "link": "लिंक",
    "live": "लाइव",
    "free": "फ्री",
    "pro": "प्रो",
    "step": "स्टेप",
    "comment": "कमेंट",
    "follow": "फॉलो",
    "save": "सेव",
    "share": "शेयर",
    "reel": "रील",
    "reels": "रील्स",
    "prompt": "प्रॉम्प्ट",
    "gemini": "जेमिनी",
    "claude": "क्लॉड",
    "chatgpt": "चैटजीपीटी",
    "cloudflare": "क्लाउडफ्लेयर",
    "pages": "पेजेस",
    "github": "गिटहब",
    "youtube": "यूट्यूब",
    "instagram": "इंस्टाग्राम",
    "whatsapp": "व्हाट्सऐप",
    "iphone": "आईफोन",
    "android": "एंड्रॉयड",
    "laptop": "लैपटॉप",
    "phone": "फोन",
    "website": "वेबसाइट",
    "portfolio": "पोर्टफोलियो",
    "client": "क्लाइंट",
    "placement": "प्लेसमेंट",
    "coding": "कोडिंग",
    "hosting": "होस्टिंग",
    "design": "डिज़ाइन",
    "drag": "ड्रैग",
    "drop": "ड्रॉप",
    "paste": "पेस्ट",
    "code": "कोड",
    "clean": "क्लीन",
    "ready": "रेडी",
    "screen": "स्क्रीन",
    "kit": "किट",
    "skill": "स्किल",
    "scam": "स्कैम",
    "safe": "सेफ",
    "hack": "हैक",
    "deepfake": "डीपफेक",
    "neuralvortex": "न्यूरलवॉर्टेक्स",
    "zero": "ज़ीरो",
}


def to_devanagari(text: str, allowed_chars: set[str]) -> str:
    """Normalize Hinglish/punctuation cleanly into F5-Hindi's exact 105-char Devanagari vocabulary."""
    t = text.replace("—", ", ").replace("–", ", ").replace("…", "...").replace("“", '"').replace("”", '"')
    t = t.replace("₹0", "ज़ीरो रुपये").replace("₹", "रुपये ")

    def _sub_latin(m):
        w = m.group(0)
        lo = w.lower()
        if lo in WORD_MAP:
            return WORD_MAP[lo]
        return w

    t = re.sub(r"[A-Za-z]+", _sub_latin, t)
    # Strip any characters outside vocab.txt (preserve spaces and Devanagari)
    cleaned = "".join(ch if ch in allowed_chars else " " for ch in t)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if cleaned and cleaned[-1] not in "।.!?":
        cleaned += "।"
    return cleaned


def trim_silence(wav: np.ndarray, sr: int, thresh: float = 0.008, pad_ms: int = 35) -> np.ndarray:
    """Trim leading/trailing dead air while preserving natural breath onset/tail."""
    if wav.size == 0:
        return wav
    amp = np.abs(wav)
    idx = np.where(amp > thresh)[0]
    if idx.size == 0:
        return wav
    pad = int(sr * pad_ms / 1000)
    s = max(0, int(idx[0]) - pad)
    e = min(wav.size, int(idx[-1]) + pad)
    return wav[s:e]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--req", required=True, help="JSON file with beats, preset, speed")
    ap.add_argument("--out", required=True, help="Output WAV path (24kHz mono float32)")
    ap.add_argument("--meta", required=True, help="Output JSON with exact beat ranges [[s,e],...]")
    args = ap.parse_args()

    req = json.loads(Path(args.req).read_text(encoding="utf-8-sig"))
    beats: list[str] = req["beats"]
    preset: str = req.get("preset", "friendly")
    speed: float = float(req.get("speed", 1.04))
    gap_s: float = float(req.get("gap_s", 0.12))
    nfe_step: int = int(req.get("nfe_step", 32))

    ref_wav = MODEL_DIR / f"ref_{preset}.wav"
    ref_txt_f = MODEL_DIR / f"ref_{preset}.txt"
    if not ref_wav.exists():
        ref_wav = MODEL_DIR / "ref_friendly.wav"
        ref_txt_f = MODEL_DIR / "ref_friendly.txt"
    ref_text = ref_txt_f.read_text(encoding="utf-8").strip()

    allowed = set(VOCAB_FILE.read_text(encoding="utf-8").splitlines())
    allowed.add(" ")

    from f5_tts.infer.utils_infer import infer_process, load_model, load_vocoder
    from f5_tts.model import DiT
    from safetensors import safe_open

    # Inspect actual checkpoint dimensions automatically (immune to config mismatch!)
    with safe_open(str(CKPT_FILE), framework="pt", device="cpu") as f:
        ks = list(f.keys())
        # Detect dim, depth, text_dim, conv_layers from saved tensor shapes
        dim = 768
        depth = 18
        text_dim = 512
        conv_layers = 4
        heads = 12
        for k in ks:
            if k.endswith("transformer.proj_out.weight"):
                dim = f.get_tensor(k).shape[1]
            if k.endswith("text_embed.text_embed.weight"):
                text_dim = f.get_tensor(k).shape[1]
        block_ids = [int(m.group(1)) for k in ks if (m := re.search(r"transformer_blocks\.(\d+)\.", k))]
        if block_ids:
            depth = max(block_ids) + 1
        conv_ids = [int(m.group(1)) for k in ks if (m := re.search(r"text_blocks\.(\d+)\.", k))]
        if conv_ids:
            conv_layers = max(conv_ids) + 1
        heads = max(8, dim // 64)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[f5-hindi] device={device} dim={dim} depth={depth} heads={heads} text_dim={text_dim} conv={conv_layers} preset={preset}", flush=True)

    vocoder = load_vocoder(vocoder_name="vocos", is_local=False, device=device)
    model_cfg = dict(dim=dim, depth=depth, heads=heads, ff_mult=2, text_dim=text_dim, conv_layers=conv_layers)
    model = load_model(
        model_cls=DiT,
        model_cfg=model_cfg,
        ckpt_path=str(CKPT_FILE),
        mel_spec_type="vocos",
        vocab_file=str(VOCAB_FILE),
        use_ema=True,
        device=device,
    )

    sr = 24000
    parts: list[np.ndarray] = []
    ranges: list[list[float]] = []
    cursor = 0.0
    gap = np.zeros(int(sr * gap_s), dtype=np.float32)

    for idx, raw_line in enumerate(beats):
        clean_line = to_devanagari(raw_line, allowed)
        print(f"[f5-hindi] beat {idx + 1}/{len(beats)}: {clean_line}", flush=True)
        with torch.inference_mode():
            wav, out_sr, _ = infer_process(
                ref_audio=str(ref_wav),
                ref_text=ref_text,
                gen_text=clean_line,
                model_obj=model,
                vocoder=vocoder,
                mel_spec_type="vocos",
                nfe_step=nfe_step,
                cfg_strength=2.0,
                sway_sampling_coef=-1.0,
                speed=speed,
                cross_fade_duration=0.10,
                device=device,
            )
        sr = int(out_sr)
        if isinstance(wav, torch.Tensor):
            wav = wav.detach().cpu().numpy()
        wav = np.asarray(wav, dtype=np.float32).squeeze()
        wav = trim_silence(wav, sr, thresh=0.007, pad_ms=40)
        # Gentle 8ms edge fade to prevent any click at stitch points
        fn = min(int(sr * 0.008), wav.size // 4)
        if fn > 1:
            ramp = np.linspace(0.0, 1.0, fn, dtype=np.float32)
            wav[:fn] *= ramp
            wav[-fn:] *= ramp[::-1]

        s0 = cursor
        dur_s = wav.size / sr
        s1 = s0 + dur_s
        ranges.append([round(s0, 3), round(s1, 3)])
        parts.append(wav)
        cursor = s1
        if idx + 1 < len(beats):
            if gap.size != int(sr * gap_s):
                gap = np.zeros(int(sr * gap_s), dtype=np.float32)
            parts.append(gap)
            cursor += gap.size / sr
        if device == "cuda":
            torch.cuda.empty_cache()

    full = np.concatenate(parts) if parts else np.zeros(sr, dtype=np.float32)
    # Normalize safely to -1.5 dBFS peak before ffmpeg broadcast chain
    pk = float(np.max(np.abs(full))) if full.size else 1.0
    if pk > 1e-4:
        full = full * (0.84 / pk)

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_p), full, sr, subtype="PCM_16")
    Path(args.meta).write_text(json.dumps({
        "provider": f"f5-hindi-24khz:{preset}",
        "sr": sr,
        "duration": round(full.size / sr, 3),
        "ranges": ranges,
    }, indent=2), encoding="utf-8")
    print(f"[f5-hindi] SAVED {out_p} ({full.size / sr:.2f}s across {len(ranges)} beats)", flush=True)


if __name__ == "__main__":
    main()
