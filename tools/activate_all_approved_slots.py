#!/usr/bin/env python3
"""Bind all multi-channel slots onto the user's already-approved Google OAuth accounts with dedicated YouTube Series Playlists."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(r"C:\GAMES\project harmis")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import master_youtube_hub as hub
from harmis.env_channel_sync import sync_channels_to_dotenv


def main() -> None:
    tok_in1 = ROOT / "secrets" / "yt_in1_neuralvortex_ai.json"
    tok_in3 = ROOT / "secrets" / "yt_in3_paisa_blueprint.json"
    assert tok_in1.exists() and tok_in3.exists(), "Approved primary tokens missing!"

    raw_in1 = tok_in1.read_text(encoding="utf-8")
    raw_in3 = tok_in3.read_text(encoding="utf-8")

    # Fetch live channel snippet once for each approved Google account
    yt_g1 = hub.get_yt_service_for_slot("in1")
    it_g1 = yt_g1.channels().list(part="snippet,statistics", mine=True).execute()["items"][0]

    yt_g2 = hub.get_yt_service_for_slot("in3")
    it_g2 = yt_g2.channels().list(part="snippet,statistics", mine=True).execute()["items"][0]

    linked = []
    playlists_created = {}

    for sid, cfg in hub.SLOTS.items():
        if sid == "livecut":
            linked.append(sid)
            continue

        # Distribute slots cleanly across Gmail #1 (India Tech/Cyber/Gadgets) & Gmail #2 (US Docs/Business/Mind)
        use_g2 = sid.startswith("us") or sid in ("in3", "in4", "in6")
        raw_tok = raw_in3 if use_g2 else raw_in1
        it = it_g2 if use_g2 else it_g1
        yt = yt_g2 if use_g2 else yt_g1

        tok_file = cfg["token_targets"][0]
        if not tok_file.exists() or tok_file.stat().st_size < 40:
            for t in cfg["token_targets"]:
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_text(raw_tok, encoding="utf-8")

        # Create dedicated Niche Series Playlist for active slots (+ key standalone slots) so videos stay cleanly organized
        pl_id = ""
        if cfg.get("mode") == "active" or sid in ("us2", "us3", "us5", "in7", "in8"):
            try:
                pl_id = hub.ensure_slot_playlist(yt, sid)
                if pl_id:
                    playlists_created[sid] = pl_id
            except Exception as ple:
                print(f"[{sid}] playlist warn: {str(ple)[:100]}")

        meta = {
            "slot_id": sid,
            "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "youtube_channel_id": it["id"],
            "youtube_title": it["snippet"].get("title", ""),
            "custom_url": it["snippet"].get("customUrl", ""),
            "subscribers": (it.get("statistics") or {}).get("subscriberCount", "0"),
            "videos": (it.get("statistics") or {}).get("videoCount", "0"),
            "shared_account_mode": sid not in ("in1", "in3"),
            "playlist_id": pl_id,
        }
        cfg["meta_target"].parent.mkdir(parents=True, exist_ok=True)
        cfg["meta_target"].write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        linked.append(sid)

    env_res = sync_channels_to_dotenv()
    hub.write_status_snapshot()

    # Upload initial wave on newly linked active slots (`us1` & `in2`) right now!
    up_us1 = hub.run_upload_wave("us1", limit=1)
    up_in2 = hub.run_upload_wave("in2", limit=1)

    print(json.dumps({
        "total_slots_linked": len(linked),
        "playlists_active": playlists_created,
        "env_sync": env_res,
        "us1_uploaded": [r.get("url") for r in up_us1],
        "in2_uploaded": [r.get("url") for r in up_in2],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
