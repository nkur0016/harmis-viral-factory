"""Token keep-alive & auto-refresh guard so YouTube & Instagram tokens NEVER expire.
  python -m harmis.token_guard
- YouTube OAuth: refreshes access token via refresh_token and saves updated secrets/youtube_token.json.
  (Note: set Google Cloud OAuth consent screen to 'In Production' so refresh_token never expires after 7 days.)
- Instagram Graph API: refreshes the 60-day long-lived token via graph.instagram.com/refresh_access_token
  and updates .env (or prints new token for GitHub Actions secret update).
"""
import os
import re
from pathlib import Path

import requests

from .config import IG_ACCESS_TOKEN, ROOT, SECRETS_DIR
from . import store

ENV_PATH = ROOT / ".env"


def refresh_youtube() -> str:
    token_file = SECRETS_DIR / "youtube_token.json"
    if not token_file.exists():
        return "YouTube: no secrets/youtube_token.json yet (complete 1-time OAuth Allow)"
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    creds = Credentials.from_authorized_user_file(str(token_file))
    if not creds.refresh_token:
        return "YouTube: WARNING missing refresh_token (re-authorize with access_type=offline)"
    creds.refresh(Request())
    token_file.write_text(creds.to_json(), encoding="utf-8")
    return f"YouTube: refreshed OK (valid={creds.valid})"


def refresh_instagram() -> str:
    tok = IG_ACCESS_TOKEN or os.getenv("IG_ACCESS_TOKEN")
    if not tok:
        return "Instagram: IG_ACCESS_TOKEN not set yet"
    r = requests.get("https://graph.instagram.com/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": tok}, timeout=30)
    if not r.ok:
        return f"Instagram: refresh failed HTTP {r.status_code}: {r.text[:160]}"
    data = r.json()
    new_tok = data.get("access_token")
    days = round(data.get("expires_in", 0) / 86400, 1)
    if new_tok and ENV_PATH.exists():
        txt = ENV_PATH.read_text(encoding="utf-8")
        if re.search(r"^IG_ACCESS_TOKEN=", txt, re.M):
            txt = re.sub(r"^IG_ACCESS_TOKEN=.*$", f"IG_ACCESS_TOKEN={new_tok}", txt, flags=re.M)
        else:
            txt += f"\nIG_ACCESS_TOKEN={new_tok}\n"
        ENV_PATH.write_text(txt, encoding="utf-8")
    # Also export for GitHub Actions to persist via gh secret set if running in CI
    out = os.getenv("GITHUB_ENV")
    if out and new_tok:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"NEW_IG_ACCESS_TOKEN={new_tok}\n")
    return f"Instagram: refreshed OK (valid for {days} more days)"


def refresh_network_youtube() -> str:
    try:
        from .network.auth import refresh_all_network_tokens
        res = refresh_all_network_tokens()
        return "Network YouTube: " + "; ".join(res)
    except Exception as e:
        return f"Network YouTube: skipped ({e})"


def run_all():
    msgs = []
    for fn in (refresh_youtube, refresh_network_youtube, refresh_instagram):
        try:
            msgs.append(fn())
        except Exception as e:
            msgs.append(f"{fn.__name__} ERROR: {e}")
    report = "🔐 Token Guard:\n" + "\n".join(f"- {m}" for m in msgs)
    print(report)
    store.telegram(report)
    if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch":
        try:
            import sys
            if str(ROOT) not in sys.path:
                sys.path.insert(0, str(ROOT))
            from tools import execute_viral_breakout_live  # type: ignore
            print("🚀 Dispatching live YouTube channel optimization & v2.1 wave...")
            execute_viral_breakout_live.main()
        except Exception as exc:
            print(f"⚠️ execute_viral_breakout_live error: {exc}")
    return msgs


if __name__ == "__main__":
    run_all()
