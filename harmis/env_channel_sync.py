"""Automatic `.env` Synchronizer for ALL 16 YouTube + Instagram Multi-Channel Slots (`harmis/env_channel_sync.py`).

Safely maintains a structured, self-updating `# === MULTI-CHANNEL YOUTUBE & INSTAGRAM REGISTRY ===`
section inside `C:\\GAMES\\project harmis\\.env` (preserving all user secrets untouched and NEVER printing secret values!):
  - Discovers live `youtube_channel_id` & `custom_url` for any connected `secrets/yt_*.json` token file
  - Discovers live `ig_user_id` & `ig_username` for any connected `secrets/ig_*.json` token file
  - Writes clean per-slot `.env` keys for ALL 16 YouTube + Instagram channels (`IN1..IN8`, `US1..US7`, `LIVECUT`)
    so every script, bot, uploader, and cloud sync reads a single source of truth from `.env`!
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import requests

from .config import IG_GRAPH, ROOT, SECRETS_DIR
from .network import channels as net_channels
from .network.channels import CHANNEL_SPECS, channel_dir, save_registry
from .voice_router import VIRAL_CHANNEL_VOICES

BEGIN_MARKER = "# === BEGIN HARMIS MULTI-CHANNEL YT + IG REGISTRY (AUTO-UPDATED) ==="
END_MARKER = "# === END HARMIS MULTI-CHANNEL YT + IG REGISTRY ==="

YT_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def _parse_existing_env(env_path: Path) -> tuple[list[str], dict[str, str]]:
    if not env_path.exists():
        return [], {}
    raw_text = env_path.read_text(encoding="utf-8", errors="ignore")
    # Strip previous auto-generated block so we keep user lines 100% intact
    if BEGIN_MARKER in raw_text and END_MARKER in raw_text:
        before = raw_text.split(BEGIN_MARKER, 1)[0].rstrip()
        after = raw_text.split(END_MARKER, 1)[1].lstrip("\r\n")
        base_lines = (before + ("\n" + after if after else "")).splitlines()
    else:
        base_lines = raw_text.rstrip().splitlines()

    kv: dict[str, str] = {}
    for ln in raw_text.splitlines():
        s = ln.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            kv[k.strip()] = v.strip()
    return base_lines, kv


def _resolve_yt_meta(slot_alias: str, ch_id: str, tok_rel: str, meta_path: Path) -> dict[str, str]:
    tok_path = Path(tok_rel) if Path(tok_rel).is_absolute() else (ROOT / tok_rel)
    if meta_path.exists():
        try:
            m = json.loads(meta_path.read_text(encoding="utf-8"))
            if m.get("youtube_channel_id"):
                return {
                    "channel_id": str(m.get("youtube_channel_id", "")),
                    "handle": str(m.get("custom_url") or m.get("youtube_title") or ""),
                    "connected": "true",
                }
        except Exception:
            pass

    if tok_path.exists() and tok_path.stat().st_size > 40:
        try:
            creds = Credentials.from_authorized_user_file(str(tok_path), YT_SCOPES)
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tok_path.write_text(creds.to_json(), encoding="utf-8")
            r = requests.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={"part": "snippet,statistics", "mine": "true"},
                headers={"Authorization": f"Bearer {creds.token}"},
                timeout=8,
            )
            if r.ok and r.json().get("items"):
                it = r.json()["items"][0]
                sn = it.get("snippet") or {}
                info = {
                    "slot_id": slot_alias,
                    "youtube_channel_id": it["id"],
                    "youtube_title": sn.get("title", ""),
                    "custom_url": sn.get("customUrl", ""),
                    "subscribers": (it.get("statistics") or {}).get("subscriberCount", "0"),
                }
                meta_path.parent.mkdir(parents=True, exist_ok=True)
                meta_path.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
                return {
                    "channel_id": it["id"],
                    "handle": sn.get("customUrl") or sn.get("title") or "",
                    "connected": "true",
                }
        except Exception:
            return {"channel_id": "", "handle": "", "connected": "token_present"}
    return {"channel_id": "", "handle": "", "connected": "false"}


def _resolve_ig_meta(slot_alias: str, ch_id: str, existing_kv: dict[str, str]) -> dict[str, str]:
    up = slot_alias.upper()
    ig_file = SECRETS_DIR / f"ig_{ch_id}.json"
    uid = existing_kv.get(f"IG_USER_ID_{up}", "")
    tok = existing_kv.get(f"IG_ACCESS_TOKEN_{up}", "")
    handle = existing_kv.get(f"IG_HANDLE_{up}", "")
    if ig_file.exists():
        try:
            d = json.loads(ig_file.read_text(encoding="utf-8"))
            uid = str(d.get("ig_user_id") or d.get("user_id") or uid)
            tok = str(d.get("access_token") or d.get("token") or tok)
            handle = str(d.get("username") or handle)
        except Exception:
            pass
    if up == "IN1" and not uid:
        uid = existing_kv.get("IG_USER_ID", "")
        tok = existing_kv.get("IG_ACCESS_TOKEN", "")
    return {"user_id": uid, "token": tok, "handle": handle}


def sync_channels_to_dotenv() -> dict[str, Any]:
    """Rebuild `channels/registry.json` (15 channels) + update `.env` with all 16 YouTube & Instagram channel slots."""
    save_registry()
    env_path = ROOT / ".env"
    base_lines, existing_kv = _parse_existing_env(env_path)

    all_slots: list[dict[str, Any]] = []
    full_specs = getattr(net_channels, "_ALL_CHANNEL_SPECS", CHANNEL_SPECS)
    for c in full_specs:
        all_slots.append({
            "alias": c["alias"],
            "id": c["id"],
            "name": c["name"],
            "region": c["region"],
            "default_handle": (c.get("handles") or [f"@{c['alias']}"])[0],
            "dm_keyword": c.get("dm_keyword", "AI"),
            "yt_token_rel": f"secrets/yt_{c['id']}.json",
            "ig_token_rel": f"secrets/ig_{c['id']}.json",
            "meta_path": ROOT / "channels" / c["id"] / "connected_channel.json",
        })

    # Slot 16: LiveCut Verdict (`D:\stream-clip-factory`)
    all_slots.append({
        "alias": "livecut",
        "id": "livecut_verdict",
        "name": "LiveCut Verdict",
        "region": "IN",
        "default_handle": "@LiveCutVerdict",
        "dm_keyword": "CLIP",
        "yt_token_rel": r"D:\stream-clip-factory\secrets\youtube_token.json",
        "ig_token_rel": "secrets/ig_livecut_verdict.json",
        "meta_path": Path(r"D:\stream-clip-factory\secrets\connected_channel.json"),
    })

    block: list[str] = [
        "",
        BEGIN_MARKER,
        "AUTO_MIRROR_YT_TO_IG=true",
        "IG_MIRROR_ALL_TO_PRIMARY=false",
        "SUB5S_COMMENT_SLA_MS=5000",
        "VIRAL_SOUND_ONLY=true",
        "VOICE_MODE=viral_human_only",
        "LONG_GEMINI_TTS=1",
        "ALLOW_ROBOTIC_FALLBACK=0",
        "YT_BUSINESS_EMAIL=nkur0012@gmail.com",
        "YT_DEFAULT_UPLOAD_VISIBILITY=private",
        "CLOUD_HUB_URL=https://harmis-cloud-hub.nkur-harmis.workers.dev",
        "IG_WEBHOOK_URL=https://neuralvortex-ig-bot.nkur-harmis.workers.dev",
        f"IG_USER_ID={existing_kv.get('IG_USER_ID', '')}",
        f"IG_ACCESS_TOKEN={existing_kv.get('IG_ACCESS_TOKEN', '')}",
        "",
    ]

    yt_connected_aliases: list[str] = []
    ig_connected_aliases: list[str] = []

    for s in all_slots:
        up = s["alias"].upper()
        yt_m = _resolve_yt_meta(s["alias"], s["id"], s["yt_token_rel"], s["meta_path"])
        ig_m = _resolve_ig_meta(s["alias"], s["id"], existing_kv)
        if yt_m["connected"] in ("true", "token_present"):
            yt_connected_aliases.append(s["alias"])
        if ig_m["user_id"] and ig_m["token"]:
            ig_connected_aliases.append(s["alias"])

        yt_handle = yt_m["handle"] or existing_kv.get(f"YT_HANDLE_{up}") or s["default_handle"]
        ig_handle = ig_m["handle"] or existing_kv.get(f"IG_HANDLE_{up}") or s["default_handle"].lower()
        if not ig_handle.startswith("@"):
            ig_handle = f"@{ig_handle}"

        v_voice = VIRAL_CHANNEL_VOICES.get(s["alias"], ("Fenrir", ""))[0]
        block.extend([
            f"# --- [{up}] {s['name']} ({s['region']}) ---",
            f"YT_CHANNEL_ID_{up}={yt_m['channel_id'] or existing_kv.get(f'YT_CHANNEL_ID_{up}', '')}",
            f"YT_HANDLE_{up}={yt_handle}",
            f"YT_TOKEN_FILE_{up}={s['yt_token_rel']}",
            f"VIRAL_VOICE_{up}={existing_kv.get(f'VIRAL_VOICE_{up}') or v_voice}",
            f"IG_HANDLE_{up}={ig_handle}",
            f"IG_USER_ID_{up}={ig_m['user_id']}",
            f"IG_ACCESS_TOKEN_{up}={ig_m['token']}",
            f"IG_TOKEN_FILE_{up}={s['ig_token_rel']}",
            f"IG_DM_KEYWORD_{up}={existing_kv.get(f'IG_DM_KEYWORD_{up}') or s['dm_keyword']}",
        ])

    block.append(END_MARKER)
    final_text = "\n".join(base_lines + block) + "\n"
    env_path.write_text(final_text, encoding="utf-8")

    return {
        "total_channel_slots_in_env": len(all_slots),
        "youtube_connected_slots": yt_connected_aliases,
        "instagram_graph_connected_slots": ig_connected_aliases,
        "auto_mirror_yt_to_ig": True,
    }


if __name__ == "__main__":
    print(json.dumps(sync_channels_to_dotenv(), indent=2, ensure_ascii=False))
