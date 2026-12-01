"""Zero-Laptop Bidirectional Telegram YES/NO Approval & Notification Bridge (`D:/yt_empire/telegram_bridge.py`).

Works 100% when the laptop is OFF:
  1. Sends instant alerts, QA reports, and YouTube upload links to Telegram (`@hnehalbot`).
  2. When any cloud/autonomous pipeline needs a YES/NO confirmation or config choice from Nehaal, it sends
     an interactive Telegram message with `[✅ YES]` and `[❌ NO]` tap buttons (and supports plain-text
     `YES` / `NO` / `haan` / `nahi` replies).
  3. Persists pending questions + answers in Cloudflare Hub (`https://harmis-cloud-hub.nkur-harmis.workers.dev`)
     backed by GitHub Repository Variables (`HARMIS_PENDING_Q`, `HARMIS_LAST_DECISION`) so answers can be
     pulled asynchronously or auto-dispatch cloud workflows with zero laptop involvement!
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

import requests

EMPIRE_ROOT = Path(__file__).resolve().parent
HARMIS_ROOT = Path(r"C:\GAMES\project harmis")


def _load_env() -> dict[str, str]:
    merged: dict[str, str] = {}
    for p in (HARMIS_ROOT / ".env", EMPIRE_ROOT / ".env"):
        if p.exists():
            for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = ln.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    merged[k.strip()] = v.strip().strip('"').strip("'")
    for k, v in os.environ.items():
        if v:
            merged[k] = v
    return merged


def send_telegram(text: str, reply_markup: dict[str, Any] | None = None) -> bool:
    env = _load_env()
    tok = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    cid = env.get("TELEGRAM_CHAT_ID", "").strip()
    if not tok or not cid:
        return False
    body: dict[str, Any] = {"chat_id": cid, "text": text[:4000], "disable_web_page_preview": True}
    if reply_markup:
        body["reply_markup"] = reply_markup
    try:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json=body, timeout=15)
        return r.ok
    except Exception:
        return False


def _set_github_var(name: str, value: str, repo: str = "nkur0016/harmis-viral-factory") -> bool:
    env = _load_env()
    gh_pat = env.get("GH_PAT") or env.get("GH_TOKEN") or ""
    if gh_pat:
        headers = {
            "Authorization": f"Bearer {gh_pat}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        r = requests.patch(
            f"https://api.github.com/repos/{repo}/actions/variables/{name}",
            headers=headers,
            json={"name": name, "value": value},
            timeout=15,
        )
        if r.status_code in (200, 204):
            return True
        r2 = requests.post(
            f"https://api.github.com/repos/{repo}/actions/variables",
            headers=headers,
            json={"name": name, "value": value},
            timeout=15,
        )
        if r2.ok:
            return True
    try:
        cp = subprocess.run(
            ["gh", "variable", "set", name, "--repo", repo, "--body", value],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return cp.returncode == 0
    except Exception:
        return False


def _get_github_var(name: str, repo: str = "nkur0016/harmis-viral-factory") -> str | None:
    env = _load_env()
    gh_pat = env.get("GH_PAT") or env.get("GH_TOKEN") or ""
    if gh_pat:
        headers = {
            "Authorization": f"Bearer {gh_pat}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        r = requests.get(f"https://api.github.com/repos/{repo}/actions/variables/{name}", headers=headers, timeout=15)
        if r.ok:
            return str(r.json().get("value") or "")
    try:
        cp = subprocess.run(
            ["gh", "variable", "get", name, "--repo", repo],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if cp.returncode == 0:
            return cp.stdout.strip()
    except Exception:
        pass
    return None


def ask_yes_no_via_telegram(
    question_id: str,
    question_text: str,
    on_yes_workflow: str = "",
    on_yes_inputs: dict[str, str] | None = None,
    wait_seconds: int = 0,
) -> dict[str, Any]:
    """Send a YES/NO prompt directly to Telegram `@hnehalbot` and optionally pull the user's answer."""
    q_payload = {
        "id": question_id,
        "question": question_text,
        "asked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "on_yes_workflow": on_yes_workflow,
        "on_yes_inputs": on_yes_inputs or {},
        "status": "PENDING",
    }
    _set_github_var("HARMIS_PENDING_Q", json.dumps(q_payload, ensure_ascii=False))

    markup = {
        "inline_keyboard": [
            [
                {"text": "✅ YES (Haan, Kar Do)", "callback_data": f"yn:yes:{question_id}"},
                {"text": "❌ NO (Abhi Skip Karo)", "callback_data": f"yn:no:{question_id}"},
            ]
        ]
    }
    msg = (
        f"🤖 Antigravity Cloud Confirmation [{question_id}]\n\n"
        f"{question_text}\n\n"
        f"👉 Neeche YES / NO tap karein (ya chat mein seedha 'YES' / 'NO' likh kar bhej dein — cloud khud pull karke complete kar dega):"
    )
    sent = send_telegram(msg, reply_markup=markup)

    if wait_seconds <= 0:
        return {"sent": sent, "question_id": question_id, "answer": None, "mode": "async_cloud_webhook"}

    deadline = time.time() + wait_seconds
    while time.time() < deadline:
        ans = pull_telegram_decision(question_id)
        if ans in ("YES", "NO"):
            return {"sent": sent, "question_id": question_id, "answer": ans, "mode": "pulled"}
        time.sleep(5)
    return {"sent": sent, "question_id": question_id, "answer": "TIMEOUT", "mode": "timeout"}


def pull_telegram_decision(question_id: str) -> str | None:
    """Pull the latest YES/NO answer recorded by the 24/7 Cloudflare Telegram Webhook."""
    raw = _get_github_var("HARMIS_LAST_DECISION")
    if not raw:
        return None
    try:
        data = json.loads(raw)
        if data.get("id") == question_id and data.get("answer") in ("YES", "NO"):
            return str(data["answer"])
    except Exception:
        pass
    return None


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Telegram Zero-Laptop YES/NO Bridge")
    ap.add_argument("--ask", help="Send a YES/NO question to Telegram")
    ap.add_argument("--id", default="q_auto", help="Question ID")
    ap.add_argument("--workflow", default="", help="Workflow to auto-run on YES")
    ap.add_argument("--pull", help="Pull decision for Question ID")
    args = ap.parse_args()
    if args.pull:
        print(json.dumps({"id": args.pull, "answer": pull_telegram_decision(args.pull)}, indent=2))
    elif args.ask:
        print(json.dumps(ask_yes_no_via_telegram(args.id, args.ask, on_yes_workflow=args.workflow), indent=2))
