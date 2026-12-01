"""Phase 0: Autonomous Local & Cloud Environment, GPU, and Tool Discovery (`D:/yt_empire/pipeline/00_phase0_audit.py`).

Inspects OS, CPU cores, disk space, NVIDIA CUDA / NVENC hardware encoders, CLI binaries, Python AI/video libraries,
and existing OAuth/API credential presence (recording key names ONLY — never printing or storing secret values),
then writes `config/system_capabilities.json`.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

EMPIRE_ROOT = Path(__file__).resolve().parent.parent
HARMIS_ROOT = Path(r"C:\GAMES\project harmis")


def _cmd_ver(cmd: list[str]) -> str | None:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        out = (r.stdout or r.stderr or "").strip().splitlines()
        return out[0][:140] if out else "available"
    except Exception:
        return None


def run_phase0_audit() -> dict[str, Any]:
    bins: dict[str, Any] = {}
    for b, args in [
        ("python", [sys.executable, "--version"]),
        ("pip", [sys.executable, "-m", "pip", "--version"]),
        ("node", ["node", "--version"]),
        ("npm", ["npm", "--version"]),
        ("ffmpeg", ["ffmpeg", "-version"]),
        ("ffprobe", ["ffprobe", "-version"]),
        ("magick", ["magick", "-version"]),
        ("docker", ["docker", "--version"]),
        ("git", ["git", "--version"]),
        ("gh", ["gh", "--version"]),
        ("yt-dlp", ["yt-dlp", "--version"]),
        ("ollama", ["ollama", "--version"]),
        ("nvidia-smi", ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]),
    ]:
        p = sys.executable if b in ("python", "pip") else shutil.which(b)
        bins[b] = {"installed": bool(p), "path": p, "version": _cmd_ver(args) if p else None}

    nvenc_ok = False
    try:
        enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=8).stdout
        nvenc_ok = "h264_nvenc" in enc
    except Exception:
        nvenc_ok = False

    py_pkgs: dict[str, bool] = {}
    for mod_name, import_name in [
        ("faster-whisper", "faster_whisper"),
        ("openai-whisper", "whisper"),
        ("skia-python", "skia"),
        ("playwright", "playwright"),
        ("edge-tts", "edge_tts"),
        ("gtts", "gtts"),
        ("pillow", "PIL"),
        ("numpy", "numpy"),
        ("scipy", "scipy"),
        ("matplotlib", "matplotlib"),
        ("opencv-python", "cv2"),
        ("moviepy", "moviepy"),
        ("mediapipe", "mediapipe"),
        ("manim", "manim"),
        ("soundfile", "soundfile"),
        ("google-api-python-client", "googleapiclient"),
        ("google-genai", "google.genai"),
        ("instagrapi", "instagrapi"),
    ]:
        try:
            __import__(import_name)
            py_pkgs[mod_name] = True
        except Exception:
            py_pkgs[mod_name] = False

    disk_info: dict[str, float] = {}
    for drv in ("D:\\", "C:\\", "/"):
        try:
            if Path(drv).exists():
                disk_info[drv] = round(shutil.disk_usage(drv).free / (1024**3), 2)
        except Exception:
            pass

    env_keys_present: list[str] = []
    for env_candidate in (EMPIRE_ROOT / ".env", HARMIS_ROOT / ".env"):
        if env_candidate.exists():
            for ln in env_candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = ln.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    if v.strip().strip('"').strip("'") and k.strip() not in env_keys_present:
                        env_keys_present.append(k.strip())

    secrets_dir = HARMIS_ROOT / "secrets" if (HARMIS_ROOT / "secrets").exists() else (EMPIRE_ROOT / "secrets")
    yt_tokens = sorted(p.name for p in secrets_dir.glob("yt_*.json")) if secrets_dir.exists() else []
    ig_tokens = sorted(p.name for p in secrets_dir.glob("ig*.json")) if secrets_dir.exists() else []

    gpu_str = bins["nvidia-smi"]["version"] or "CPU-only"
    caps = {
        "audited_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "system": {
            "os": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_cores": os.cpu_count() or 4,
            "python_executable": sys.executable,
            "python_version": platform.python_version(),
            "free_disk_gb": disk_info,
            "gpu": gpu_str,
            "h264_nvenc_available": nvenc_ok,
        },
        "cli_tools": bins,
        "python_packages": py_pkgs,
        "credentials_inventory_names_only": {
            "dotenv_keys_configured": env_keys_present,
            "youtube_oauth_token_files": yt_tokens,
            "instagram_session_or_token_files": ig_tokens,
            "cloud_hub_url": "https://harmis-cloud-hub.nkur-harmis.workers.dev",
            "github_cloud_repo": "https://github.com/nkur0016/harmis-viral-factory",
        },
        "selected_fast_stack": {
            "video_encoder": "h264_nvenc" if (nvenc_ok and "NVIDIA" in gpu_str.upper()) else "libx264",
            "fallback_encoder": "libx264",
            "graphics_engine": "skia-python + pillow + playwright-chromium",
            "caption_engine": "faster-whisper" if py_pkgs.get("faster-whisper") else "acoustic-energy-word-aligner",
            "tts_chain": ["gemini-flash-studio-tts", "cartesia-sonic", "edge-tts", "gtts-cloud-failover"],
            "llm_chain": ["gemini-2.5-flash", "groq", "openrouter", "pollinations", "ollama"],
        },
    }
    out_p = EMPIRE_ROOT / "config" / "system_capabilities.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(caps, indent=2), encoding="utf-8")
    return caps


if __name__ == "__main__":
    print(json.dumps(run_phase0_audit(), indent=2))
