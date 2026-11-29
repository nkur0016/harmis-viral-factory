#!/usr/bin/env python3
"""One-command zero-laptop Cloud Factory deployer:
1. Auto-discovers numeric TELEGRAM_CHAT_ID after user taps /start on @hnehalbot
2. Creates/pushes GitHub repo cleanly (zero secrets committed)
3. Syncs .env + secrets/yt_*.json + secrets/ig_*.json into GitHub Encrypted Secrets
4. Deploys cloud-hub/ Cloudflare Worker (24/7 Mobile Telegram Bot + Web Control Center)
5. Registers Telegram webhook + sends Mobile Control URL + Quick Buttons to user's phone!
"""
from __future__ import annotations

import argparse
import os
import re
import secrets as pysecrets
import subprocess
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402
from harmis import store  # noqa: E402
from harmis.network.auth import sync_github_secrets  # noqa: E402

ENV_PATH = ROOT / ".env"
SECRETS_DIR = ROOT / "secrets"
CLOUD_HUB_DIR = ROOT / "cloud-hub"
WORKER_SECRETS_FILE = SECRETS_DIR / "cloud_hub_secrets.env"


def run(cmd: list[str], cwd: Path = ROOT, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        check=check,
        capture_output=capture,
    )


def ensure_telegram_chat_id() -> str:
    load_dotenv(ENV_PATH, override=True)
    cid = (os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    if cid.lstrip("-").isdigit():
        return cid
    discovered = store.discover_telegram_chat_id()
    if discovered:
        txt = ENV_PATH.read_text(encoding="utf-8")
        if re.search(r"^TELEGRAM_CHAT_ID=", txt, re.M):
            txt = re.sub(r"^TELEGRAM_CHAT_ID=.*$", f"TELEGRAM_CHAT_ID={discovered}", txt, flags=re.M)
        else:
            txt += f"\nTELEGRAM_CHAT_ID={discovered}\n"
        ENV_PATH.write_text(txt, encoding="utf-8")
        os.environ["TELEGRAM_CHAT_ID"] = discovered
        print(f"[telegram] Auto-discovered & saved TELEGRAM_CHAT_ID={discovered}")
        return discovered
    print("[telegram] WARNING: TELEGRAM_CHAT_ID not numeric yet — tap /start on @hnehalbot first.")
    return ""


def ensure_git_and_push(repo_name: str, visibility: str) -> str:
    # Verify gh CLI is logged in and wire git credential helper to gh
    st = run(["gh", "auth", "status"], check=False, capture=True)
    if st.returncode != 0:
        raise SystemExit("GitHub CLI not logged in yet. Run: gh auth login")
    run(["gh", "auth", "setup-git"], check=False, capture=True)

    if not (ROOT / ".git").exists():
        run(["git", "init", "-b", "main"])

    # Ensure identity exists locally
    email_r = run(["git", "config", "user.email"], check=False, capture=True)
    if not email_r.stdout.strip():
        run(["git", "config", "user.email", "harmis-cloud@users.noreply.github.com"])
    name_r = run(["git", "config", "user.name"], check=False, capture=True)
    if not name_r.stdout.strip():
        run(["git", "config", "user.name", "Harmis Cloud Factory"])

    # Double-check secrets are NOT tracked
    run(["git", "add", "-A"])
    staged = run(["git", "diff", "--cached", "--name-only"], capture=True).stdout.splitlines()
    forbidden = [f for f in staged if f == ".env" or f.startswith("secrets/") or f.endswith(".token")]
    if forbidden:
        raise SystemExit(f"REFUSING to commit secret files: {forbidden}")

    if staged:
        run(["git", "commit", "-m", "Sync Harmis 24/7 Cloud + Mobile Factory"])

    remote_r = run(["git", "remote", "get-url", "origin"], check=False, capture=True)
    if remote_r.returncode != 0 or not remote_r.stdout.strip():
        flag = "--public" if visibility == "public" else "--private"
        run(["gh", "repo", "create", repo_name, flag, "--source", ".", "--remote", "origin", "--push"])
    else:
        run(["git", "push", "-u", "origin", "main"])

    repo_slug = run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"], capture=True).stdout.strip()
    print(f"[github] Repository live: https://github.com/{repo_slug}")
    return repo_slug


def load_or_create_worker_secrets(repo_slug: str, tg_chat_id: str) -> dict[str, str]:
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    existing: dict[str, str] = {}
    if WORKER_SECRETS_FILE.exists():
        for line in WORKER_SECRETS_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                existing[k.strip()] = v.strip()

    gh_token = run(["gh", "auth", "token"], capture=True).stdout.strip()
    tg_token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()

    data = {
        "TELEGRAM_BOT_TOKEN": tg_token,
        "TELEGRAM_CHAT_ID": tg_chat_id,
        "TELEGRAM_WEBHOOK_SECRET": existing.get("TELEGRAM_WEBHOOK_SECRET") or pysecrets.token_urlsafe(32),
        "GH_TOKEN": gh_token,
        "GH_REPO": repo_slug,
        "DASHBOARD_KEY": existing.get("DASHBOARD_KEY") or pysecrets.token_urlsafe(24),
    }
    WORKER_SECRETS_FILE.write_text(
        "\n".join(f"{k}={v}" for k, v in data.items()) + "\n",
        encoding="utf-8",
    )
    return data


def deploy_cloudflare_hub(worker_secrets: dict[str, str]) -> str:
    rel_secrets = os.path.relpath(WORKER_SECRETS_FILE, CLOUD_HUB_DIR)
    proc = run(["cf", "deploy", "--secrets-file", rel_secrets], cwd=CLOUD_HUB_DIR, capture=True)
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    print(combined)
    m = re.search(r"https://[a-zA-Z0-9._-]+\.workers\.dev", combined)
    if not m:
        raise RuntimeError("Cloudflare deploy succeeded but could not detect workers.dev URL from output.")
    worker_url = m.group(0).rstrip("/")
    print(f"[cloudflare] Mobile Command Hub LIVE: {worker_url}")
    return worker_url


def wire_telegram_webhook(worker_url: str, worker_secrets: dict[str, str]) -> None:
    tg_token = worker_secrets["TELEGRAM_BOT_TOKEN"]
    if not tg_token:
        return
    r = requests.post(
        f"https://api.telegram.org/bot{tg_token}/setWebhook",
        json={
            "url": f"{worker_url}/telegram",
            "secret_token": worker_secrets["TELEGRAM_WEBHOOK_SECRET"],
            "allowed_updates": ["message", "callback_query"],
        },
        timeout=20,
    )
    print("[telegram] setWebhook:", r.status_code, r.text[:200])
    r.raise_for_status()

    if worker_secrets["TELEGRAM_CHAT_ID"]:
        dash_url = f"{worker_url}/?key={worker_secrets['DASHBOARD_KEY']}"
        store.telegram(
            "🚀 Harmis 24/7 Cloud + Mobile Factory LIVE hai (Zero Laptop Needed)!\n\n"
            f"📱 Mobile Control Center:\n{dash_url}\n\n"
            "Ab aap kahin se bhi mobile par:\n"
            "• /run in1 (ya us5 / us1 / all)\n"
            "• /short in1 <new topic>\n"
            "• /try <any new experiment>\n"
            "• /runs — live cloud status\n\n"
            "Har video upload hote hi turant yahin notification aa jayega 🔔",
            chat_id=worker_secrets["TELEGRAM_CHAT_ID"],
        )


def main() -> int:
    ap = argparse.ArgumentParser(description="Deploy Harmis 24/7 Cloud + Mobile Factory")
    ap.add_argument("--repo-name", default="harmis-viral-factory", help="GitHub repository name")
    ap.add_argument("--visibility", choices=["private", "public"], default="private", help="GitHub repo visibility")
    ap.add_argument("--skip-cloudflare", action="store_true", help="Only push GitHub repo + sync secrets")
    args = ap.parse_args()

    load_dotenv(ENV_PATH, override=True)
    tg_chat_id = ensure_telegram_chat_id()
    repo_slug = ensure_git_and_push(args.repo_name, args.visibility)

    # Sync all .env + secrets/yt_*.json + secrets/ig_*.json into GitHub Encrypted Secrets
    sync_github_secrets(repo=repo_slug)

    if not args.skip_cloudflare:
        w_secrets = load_or_create_worker_secrets(repo_slug, tg_chat_id)
        worker_url = deploy_cloudflare_hub(w_secrets)
        wire_telegram_webhook(worker_url, w_secrets)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
