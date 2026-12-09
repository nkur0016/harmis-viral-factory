#!/usr/bin/env python3
"""Sync local Master Hub (:8765) snapshot & live Cloudflare Tunnel URL to BOTH:
  1. Permanent Global GitHub Pages Login Portal (`https://nkur0016.github.io/vault/hub/`) — zero KV write caps!
  2. 24/7 Cloudflare Worker Hub (`https://harmis-cloud-hub.nkur-harmis.workers.dev/`)

Throttles unchanged syncs to once every 20 minutes (unless `tunnel_url` changed or `--force` is passed).
Never writes any password or secret into public `site/hub/live_endpoint.json`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import requests

HARMIS_ROOT = Path(r"C:\GAMES\project harmis")
VAULT_ROOT = Path(r"D:\Harmis-Autonomous-OS")
STATUS_PATH = HARMIS_ROOT / "output" / "master_hub_status.json"
RECEIPTS_PATH = HARMIS_ROOT / "output" / "master_upload_receipts.json"
LIVE_LINK_PATH = VAULT_ROOT / "Drive_Vault" / "LIVE_MOBILE_LINK.txt"
TUNNEL_8765_LOG = VAULT_ROOT / "Drive_Vault" / "logs" / "tunnel_8765.log"
SYNC_STATE_CACHE = VAULT_ROOT / "Drive_Vault" / "logs" / "last_cloud_sync_state.json"
SITE_HUB_DIR = HARMIS_ROOT / "site" / "hub"
CLOUD_HUB_BASE = "https://harmis-cloud-hub.nkur-harmis.workers.dev"
GLOBAL_PORTAL_URL = "https://nkur0016.github.io/vault/hub/"
MIN_INTERVAL_SEC = 1200


def load_dashboard_key() -> str:
    env_k = (os.getenv("HARMIS_DASHBOARD_KEY") or "").strip()
    if not env_k and (HARMIS_ROOT / ".env").exists():
        for ln in (HARMIS_ROOT / ".env").read_text(encoding="utf-8", errors="ignore").splitlines():
            if ln.strip().startswith("HARMIS_DASHBOARD_KEY="):
                env_k = ln.split("=", 1)[1].strip().strip('"').strip("'")
                break
    if env_k:
        return env_k
    if LIVE_LINK_PATH.exists():
        raw_b = LIVE_LINK_PATH.read_bytes()
        txt = raw_b.decode("utf-16", errors="ignore") if b"\x00" in raw_b[:40] else raw_b.decode("utf-8", errors="ignore")
        m = re.search(r"PASSWORD\s*/\s*KEY:\s*([A-Za-z0-9_-]+)", txt) or re.search(r"[?&]key=([A-Za-z0-9_-]+)", txt)
        if m:
            return m.group(1).strip()
    return ""


def read_latest_tunnel_url() -> str:
    if not TUNNEL_8765_LOG.exists():
        return ""
    txt = TUNNEL_8765_LOG.read_text(encoding="utf-8", errors="ignore")
    matches = re.findall(r"https://(?!api\.)[a-z0-9]+(?:-[a-z0-9]+){2,}\.trycloudflare\.com", txt)
    return matches[-1].rstrip("/") if matches else ""


def refresh_local_status() -> dict[str, Any]:
    try:
        r = requests.get("http://127.0.0.1:8765/status", timeout=4)
        if r.ok:
            return r.json()
    except Exception:
        pass
    if STATUS_PATH.exists():
        try:
            return json.loads(STATUS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def build_sanitized_snapshot() -> dict[str, Any]:
    raw_status = refresh_local_status()
    raw_slots = raw_status.get("slots") or {}
    compact_slots: dict[str, dict[str, Any]] = {}
    for sid, s in raw_slots.items():
        if not isinstance(s, dict):
            continue
        compact_slots[str(sid)] = {
            "label": str(s.get("label") or sid),
            "mode": str(s.get("mode") or "standalone"),
            "region": str(s.get("region") or ""),
            "connected": bool(s.get("connected")),
            "channel_title": str(s.get("channel_title") or ""),
            "custom_url": str(s.get("custom_url") or ""),
            "queue_total": int(s.get("queue_total") or 0),
            "uploaded": int(s.get("uploaded") or 0),
            "pending": int(s.get("pending") or 0),
        }

    recent_uploads: list[dict[str, Any]] = []
    if RECEIPTS_PATH.exists():
        try:
            rec_data = json.loads(RECEIPTS_PATH.read_text(encoding="utf-8")).get("uploads") or {}
            items = list(rec_data.values())
            for item in reversed(items[-25:]):
                if not isinstance(item, dict):
                    continue
                recent_uploads.append(
                    {
                        "slot_id": str(item.get("slot_id") or ""),
                        "title": str(item.get("title") or "")[:110],
                        "url": str(item.get("url") or ""),
                        "actual_privacy": str(item.get("actual_privacy") or ""),
                        "publish_at": item.get("publish_at"),
                        "uploaded_at": str(item.get("uploaded_at") or ""),
                    }
                )
        except Exception:
            pass

    return {
        "updated_at": str(raw_status.get("updated_at") or dt.datetime.now(dt.timezone.utc).isoformat()),
        "total_channels": int(raw_status.get("total_channels") or len(compact_slots)),
        "connected_channels": int(raw_status.get("connected_channels") or 0),
        "active_total": int(raw_status.get("active_total") or 0),
        "active_connected": int(raw_status.get("active_connected") or 0),
        "receipts_count": int(raw_status.get("receipts_count") or len(recent_uploads)),
        "slots": compact_slots,
        "recent_uploads": recent_uploads,
    }


def sync_github_pages_portal(tunnel_url: str) -> bool:
    """Publish public non-secret `hub/index.html` + `hub/live_endpoint.json` to `nkur0016/vault`."""
    if not tunnel_url:
        return False
    SITE_HUB_DIR.mkdir(parents=True, exist_ok=True)
    now_ist = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%d %b %Y %I:%M %p IST")
    endpoint_doc = {
        "tunnel_url": tunnel_url,
        "cloud_hub_url": CLOUD_HUB_BASE,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "updated_ist": now_ist,
    }
    (SITE_HUB_DIR / "live_endpoint.json").write_text(json.dumps(endpoint_doc, indent=2), encoding="utf-8")

    tmp = Path(tempfile.mkdtemp(prefix="harmis_hub_portal_"))
    try:
        r = subprocess.run(
            ["gh", "repo", "clone", "nkur0016/vault", str(tmp / "vault"), "--", "--depth", "1"],
            capture_output=True,
            text=True,
            timeout=35,
        )
        if r.returncode != 0:
            return False
        vdir = tmp / "vault"
        dst_hub = vdir / "hub"
        dst_hub.mkdir(parents=True, exist_ok=True)
        for fn in ("index.html", "live_endpoint.json"):
            src = SITE_HUB_DIR / fn
            if src.exists():
                shutil.copy2(src, dst_hub / fn)
        subprocess.run(["git", "config", "user.name", "Harmis Cloud Vault"], cwd=vdir, check=False)
        subprocess.run(["git", "config", "user.email", "harmis-cloud@users.noreply.github.com"], cwd=vdir, check=False)
        subprocess.run(["git", "add", "hub/"], cwd=vdir, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=vdir)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", f"Sync live Anywhere Hub tunnel ({now_ist})"], cwd=vdir, check=True)
            subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=vdir, check=True, timeout=45)
        return True
    except Exception as exc:
        print(f"sync_github_pages_portal warn: {exc}", file=sys.stderr)
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def write_live_link_file(key: str, tunnel_url: str) -> None:
    LIVE_LINK_PATH.parent.mkdir(parents=True, exist_ok=True)
    now_str = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %I:%M %p IST")
    cloud_url = f"{CLOUD_HUB_BASE}/?key={key}"
    direct_magic_url = f"{tunnel_url}/?key={key}" if tunnel_url else ""
    lines = [
        "1. PERMANENT GLOBAL LOGIN PORTAL (WORKS ANYWHERE — ENTER USERNAME + PASSWORD):",
        GLOBAL_PORTAL_URL,
        "USERNAME: nkur0012@gmail.com (or nehaal)",
        f"PASSWORD / KEY: {key}",
        "",
        "2. PERMANENT 24/7 ZERO-LAPTOP CLOUD HUB (WORKS EVEN WHEN LAPTOP IS OFF):",
        cloud_url,
        "",
        "3. ACTIVE LIVE :8765 HTTPS TUNNEL (USERNAME/PASSWORD PROTECTED):",
        tunnel_url or "(waiting for active cloudflared tunnel)",
        f"1-CLICK AUTO-LOGIN: {direct_magic_url}" if direct_magic_url else "",
        "",
        "4. LOCAL LAPTOP HUB:",
        "http://localhost:8765/",
        "",
        f"LAST SYNCED: {now_str}",
        "",
    ]
    LIVE_LINK_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Force immediate sync regardless of throttle interval")
    args = parser.parse_args()

    key = load_dashboard_key()
    if not key:
        print("sync_hub_to_cloud: Dashboard key not found in HARMIS_DASHBOARD_KEY or LIVE_MOBILE_LINK.txt", file=sys.stderr)
        return 1

    snapshot = build_sanitized_snapshot()
    tunnel_url = read_latest_tunnel_url()

    digest_obj = {"slots": snapshot.get("slots"), "receipts_count": snapshot.get("receipts_count"), "tunnel": tunnel_url}
    digest = hashlib.sha256(json.dumps(digest_obj, sort_keys=True).encode("utf-8")).hexdigest()

    now_epoch = time.time()
    prev_tunnel = ""
    if SYNC_STATE_CACHE.exists():
        try:
            prev = json.loads(SYNC_STATE_CACHE.read_text(encoding="utf-8"))
            prev_tunnel = str(prev.get("tunnel_url") or "")
            same_tunnel = (prev_tunnel == tunnel_url) and bool(tunnel_url)
            same_digest = prev.get("digest") == digest
            elapsed = now_epoch - float(prev.get("synced_at_epoch") or 0)
            if not args.force and same_tunnel and (same_digest or elapsed < MIN_INTERVAL_SEC) and elapsed < 3600:
                return 0
        except Exception:
            pass

    portal_ok = False
    if tunnel_url and (args.force or tunnel_url != prev_tunnel):
        portal_ok = sync_github_pages_portal(tunnel_url)

    payload: dict[str, Any] = {
        "snapshot": snapshot,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if tunnel_url:
        payload["tunnel_url"] = tunnel_url

    cf_ok = False
    try:
        resp = requests.post(
            f"{CLOUD_HUB_BASE}/api/hub-sync",
            headers={"X-Harmis-Key": key, "Content-Type": "application/json"},
            json=payload,
            timeout=12,
        )
        cf_ok = resp.ok
    except Exception:
        cf_ok = False

    SYNC_STATE_CACHE.parent.mkdir(parents=True, exist_ok=True)
    SYNC_STATE_CACHE.write_text(
        json.dumps({"tunnel_url": tunnel_url, "digest": digest, "synced_at_epoch": now_epoch}, indent=2),
        encoding="utf-8",
    )
    write_live_link_file(key, tunnel_url)
    print(
        f"sync_hub_to_cloud OK: channels={snapshot.get('connected_channels')}/{snapshot.get('total_channels')} "
        f"portal_synced={portal_ok} cf_synced={cf_ok} tunnel={tunnel_url}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
