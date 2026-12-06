#!/usr/bin/env python3
"""Zero-Secret-Leakage Cloud Sync Engine:
1. Syncs `site/` (all PDFs + catalog.json + drops.json) to public GitHub Pages repo `nkur0016/vault`
2. Migrates any legacy `neuralvortex-ai.github.io` links in SQLite + live YouTube starter/reply comments
3. Syncs .env API keys + YouTube/Instagram tokens + per-video mappings to Cloudflare Worker (`neuralvortex-ig-bot`)
4. Triggers & verifies a live cloud sweep on `https://neuralvortex-ig-bot.nkur-harmis.workers.dev/api/run-now`
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

ROOT = Path(r"C:\GAMES\project harmis")
sys.path.insert(0, str(ROOT))

WORKER_URL = "https://neuralvortex-ig-bot.nkur-harmis.workers.dev"
VAULT_URL = "https://nkur0016.github.io/vault/"
ADMIN_KEY_FILE = ROOT / "secrets" / "ig_bot_sync.key"
VERIFY_TOKEN_FILE = ROOT / "secrets" / "ig_webhook_verify.txt"


def sync_public_vault_repo() -> int:
    """Push any new PDFs / catalog.json from `site/` into public repo `nkur0016/vault`."""
    from harmis.video_detail_resolver import build_and_save_catalog

    cat = build_and_save_catalog()
    tmp = Path(tempfile.mkdtemp(prefix="harmis_vault_"))
    try:
        r = subprocess.run(
            ["gh", "repo", "clone", "nkur0016/vault", str(tmp / "vault")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if r.returncode != 0:
            print("[vault] clone warning:", r.stderr[:200])
            return cat["count"]

        vdir = tmp / "vault"
        site_dir = ROOT / "site"
        copied = 0
        for src in site_dir.rglob("*"):
            if src.is_file():
                rel = src.relative_to(site_dir)
                dst = vdir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                copied += 1

        subprocess.run(["git", "config", "user.name", "Harmis Cloud Vault"], cwd=vdir, check=False)
        subprocess.run(["git", "config", "user.email", "harmis-cloud@users.noreply.github.com"], cwd=vdir, check=False)
        subprocess.run(["git", "add", "-A"], cwd=vdir, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=vdir)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", f"Sync {copied} vault files & 124-video catalog"], cwd=vdir, check=True)
            subprocess.run(["git", "push", "origin", "HEAD"], cwd=vdir, check=True)
            print(f"[vault] Pushed updated PDFs & catalog.json ({cat['count']} entries) -> {VAULT_URL}")
        else:
            print(f"[vault] Public vault already in sync ({cat['count']} entries).")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return cat["count"]


def fix_sqlite_and_live_youtube_links() -> dict[str, int]:
    """Rewrite legacy 404 neuralvortex-ai.github.io links in SQLite and live YouTube comments."""
    dbp = ROOT / "production_log.db"
    updated_rows = 0
    updated_yt_comments = 0
    if dbp.exists():
        with sqlite3.connect(dbp) as con:
            rows = con.execute("SELECT id, link, dm_message FROM posts").fetchall()
            for pid, lnk, dm in rows:
                new_lnk = re.sub(r"https?://neuralvortex-ai\.github\.io/vault/?", VAULT_URL, str(lnk or ""), flags=re.I)
                new_dm = re.sub(r"https?://neuralvortex-ai\.github\.io/vault/?", VAULT_URL, str(dm or ""), flags=re.I)
                if new_lnk != (lnk or "") or new_dm != (dm or ""):
                    con.execute("UPDATE posts SET link=?, dm_message=? WHERE id=?", (new_lnk, new_dm, pid))
                    updated_rows += 1
            con.commit()

    # Update live YouTube comments on connected channel if any contain legacy neuralvortex-ai.github.io URL
    tok_file = ROOT / "secrets" / "youtube_token.json"
    if tok_file.exists():
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            creds = Credentials.from_authorized_user_file(str(tok_file))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tok_file.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds)
            my_cid = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
            threads = (
                yt.commentThreads()
                .list(part="snippet,replies", allThreadsRelatedToChannelId=my_cid, maxResults=30, textFormat="plainText")
                .execute()
                .get("items", [])
            )
            for th in threads:
                top = th["snippet"]["topLevelComment"]
                top_sn = top["snippet"]
                if (top_sn.get("authorChannelId") or {}).get("value") == my_cid and "neuralvortex-ai.github.io" in (top_sn.get("textDisplay") or ""):
                    fixed = re.sub(r"https?://neuralvortex-ai\.github\.io/vault/?", VAULT_URL, top_sn["textDisplay"], flags=re.I)
                    yt.comments().update(part="snippet", body={"id": top["id"], "snippet": {"textOriginal": fixed}}).execute()
                    updated_yt_comments += 1
                for rep in (th.get("replies") or {}).get("comments") or []:
                    rsn = rep["snippet"]
                    if (rsn.get("authorChannelId") or {}).get("value") == my_cid and "neuralvortex-ai.github.io" in (rsn.get("textDisplay") or ""):
                        fixed_r = re.sub(r"https?://neuralvortex-ai\.github\.io/vault/?", VAULT_URL, rsn["textDisplay"], flags=re.I)
                        yt.comments().update(part="snippet", body={"id": rep["id"], "snippet": {"textOriginal": fixed_r}}).execute()
                        updated_yt_comments += 1
        except Exception as e:
            print("[yt-link-fix] note:", str(e)[:140])

    return {"sqlite_rows_fixed": updated_rows, "yt_comments_fixed": updated_yt_comments}


def sync_tokens_to_cloudflare_worker(bootstrap_nonce: str | None = None) -> dict[str, Any]:
    """Push local tokens & video mappings securely over HTTPS to Cloudflare Worker KV."""
    load_dotenv(ROOT / ".env", override=True)
    ADMIN_KEY_FILE.parent.mkdir(parents=True, exist_ok=True)

    if ADMIN_KEY_FILE.exists():
        admin_key = ADMIN_KEY_FILE.read_text(encoding="utf-8").strip()
    else:
        admin_key = secrets.token_urlsafe(32)
        ADMIN_KEY_FILE.write_text(admin_key, encoding="utf-8")

    if bootstrap_nonce:
        br = requests.post(
            f"{WORKER_URL}/api/bootstrap-key",
            json={"nonce": bootstrap_nonce, "new_admin_key": admin_key},
            timeout=20,
        )
        print("[cloudflare] bootstrap-key status:", br.status_code)

    if VERIFY_TOKEN_FILE.exists():
        verify_token = VERIFY_TOKEN_FILE.read_text(encoding="utf-8").strip()
    else:
        verify_token = "harmis_ig_webhook_" + secrets.token_hex(8)
        VERIFY_TOKEN_FILE.write_text(verify_token, encoding="utf-8")

    # Collect all YouTube OAuth tokens across Harmis & Stream Clip Factory
    yt_tokens: dict[str, Any] = {}
    yt_candidates = [("in1", ROOT / "secrets" / "youtube_token.json")]
    for fp in sorted((ROOT / "secrets").glob("yt_*.json")):
        yt_candidates.append((fp.stem.replace("yt_", ""), fp))
    livecut_fp = Path(r"D:\stream-clip-factory\secrets\youtube_token.json")
    if livecut_fp.exists():
        yt_candidates.append(("livecut", livecut_fp))

    seen_rt: set[str] = set()
    for label, fp in yt_candidates:
        if not fp.exists():
            continue
        try:
            d = json.loads(fp.read_text(encoding="utf-8"))
            rt = str(d.get("refresh_token") or "").strip()
            if rt and rt not in seen_rt:
                seen_rt.add(rt)
                yt_tokens[label] = {
                    "refresh_token": rt,
                    "client_id": d.get("client_id") or os.getenv("YOUTUBE_CLIENT_ID", ""),
                    "client_secret": d.get("client_secret") or os.getenv("YOUTUBE_CLIENT_SECRET", ""),
                }
        except Exception:
            continue

    # Collect all Instagram Graph tokens across all 5 active slots + any extra slots
    ig_tokens: dict[str, Any] = {}
    default_handles = {
        "in1": "neuralvortex_ai",
        "livecut": "livecutverdict",
        "in3": "paisablueprintin",
        "us1": "ancienthumanlab",
        "in2": "cybershieldin",
    }
    cid_to_slot = {
        "in1_neuralvortex_ai": "in1",
        "livecut_verdict": "livecut",
        "in3_paisa_blueprint": "in3",
        "ch1_ancient_body": "us1",
        "in2_cyber_shield": "in2",
    }
    for slot_id in ("in1", "livecut", "in3", "us1", "in2"):
        sfx = slot_id.upper()
        uid = os.getenv(f"IG_USER_ID_{sfx}", "").strip()
        tok = os.getenv(f"IG_ACCESS_TOKEN_{sfx}", "").strip()
        hdl = (os.getenv(f"IG_HANDLE_{sfx}") or default_handles[slot_id]).strip().lstrip("@")
        if uid and tok:
            ig_tokens[slot_id] = {"label": slot_id, "user_id": uid, "token": tok, "handle": hdl}

    if "in1" not in ig_tokens and os.getenv("IG_USER_ID") and os.getenv("IG_ACCESS_TOKEN"):
        ig_tokens["in1"] = {
            "label": "in1",
            "user_id": os.getenv("IG_USER_ID", "").strip(),
            "token": os.getenv("IG_ACCESS_TOKEN", "").strip(),
            "handle": os.getenv("IG_HANDLE", "neuralvortex_ai").strip().lstrip("@"),
        }
    for fp in sorted((ROOT / "secrets").glob("ig_*.json")):
        try:
            d = json.loads(fp.read_text(encoding="utf-8"))
            uid = str(d.get("ig_user_id") or d.get("user_id") or "").strip()
            tok = str(d.get("access_token") or d.get("token") or "").strip()
            if uid and tok:
                raw_cid = fp.stem[3:] if fp.stem.startswith("ig_") else fp.stem
                lbl = str(d.get("slot") or cid_to_slot.get(raw_cid) or fp.stem).strip().lower()
                if lbl not in ig_tokens:
                    ig_tokens[lbl] = {
                        "label": lbl,
                        "user_id": uid,
                        "token": tok,
                        "handle": str(d.get("username") or default_handles.get(lbl, "neuralvortex_ai")).lstrip("@"),
                    }
        except Exception:
            continue

    # Collect per-video mappings from SQLite posts table + Master Hub 11-channel receipts
    mappings: list[dict[str, str]] = []
    seen_vids: set[str] = set()
    dbp = ROOT / "production_log.db"
    if dbp.exists():
        with sqlite3.connect(dbp) as con:
            for slug, plat, rid, kw, dm, lnk, meta in con.execute(
                "SELECT slug, platform, remote_id, cta_keyword, dm_message, link, meta FROM posts WHERE remote_id IS NOT NULL"
            ).fetchall():
                title = slug or ""
                if meta:
                    try:
                        title = json.loads(meta).get("title") or title
                    except Exception:
                        pass
                vid_s = str(rid).strip()
                if vid_s:
                    seen_vids.add(vid_s)
                mappings.append({
                    "platform": str(plat),
                    "video_id": vid_s,
                    "title": str(title),
                    "keyword": str(kw or ""),
                    "link": str(lnk or ""),
                    "details": str(dm or "").replace("{link}", str(lnk or ""))[:240],
                })

    rec_path = ROOT / "output" / "master_upload_receipts.json"
    if rec_path.exists():
        try:
            from harmis.video_detail_resolver import resolve_for_video
            rec_uploads = (json.loads(rec_path.read_text(encoding="utf-8")).get("uploads") or {}).values()
            for r in rec_uploads:
                vid_s = str(r.get("video_id") or r.get("media_id") or "").strip()
                if not vid_s or vid_s in seen_vids:
                    continue
                seen_vids.add(vid_s)
                plat = "instagram" if r.get("slot_id") == "instagram_trial" else "youtube"
                title = str(r.get("title") or "")
                det = resolve_for_video(title=title)
                mappings.append({
                    "platform": plat,
                    "video_id": vid_s,
                    "title": title,
                    "keyword": str(det.get("cta_keyword") or ""),
                    "link": str(det.get("link") or ""),
                    "details": str(det.get("details") or "")[:240],
                })
        except Exception as e:
            print("[receipts-map] note:", str(e)[:140])

    payload = {
        "config": {
            "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY", ""),
            "YOUTUBE_CLIENT_ID": os.getenv("YOUTUBE_CLIENT_ID", ""),
            "YOUTUBE_CLIENT_SECRET": os.getenv("YOUTUBE_CLIENT_SECRET", ""),
            "VERIFY_TOKEN": verify_token,
            "APP_SECRET": os.getenv("IG_APP_SECRET", ""),
        },
        "youtube_tokens": yt_tokens,
        "instagram_tokens": ig_tokens,
        "video_mappings": mappings,
    }

    sr = requests.post(
        f"{WORKER_URL}/api/sync-tokens",
        headers={"X-Admin-Key": admin_key},
        json=payload,
        timeout=30,
    )
    sr.raise_for_status()
    sync_res = sr.json()

    rr = requests.post(
        f"{WORKER_URL}/api/run-now",
        headers={"X-Admin-Key": admin_key},
        timeout=45,
    )
    rr.raise_for_status()
    run_res = rr.json()
    return {"sync": sync_res, "live_sweep": run_res}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nonce", default=None, help="One-time Cloudflare bootstrap nonce")
    ap.add_argument("--skip-vault-git", action="store_true", help="Skip cloning/pushing nkur0016/vault")
    args = ap.parse_args()

    if not args.skip_vault_git:
        sync_public_vault_repo()
    fixes = fix_sqlite_and_live_youtube_links()
    print("[fixes]", json.dumps(fixes))
    cloud = sync_tokens_to_cloudflare_worker(bootstrap_nonce=args.nonce)
    print("[cloud]", json.dumps(cloud, indent=2))


if __name__ == "__main__":
    main()
