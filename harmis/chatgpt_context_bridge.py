"""ChatGPT Context Pull Bridge + Natural-Language Expert Command Router (Mobile / Telegram / Web).

Capabilities:
1. Pulls ChatGPT conversations & notes from:
   - Shared ChatGPT URLs (`https://chatgpt.com/share/...` or `https://chat.openai.com/share/...`)
   - Mobile PWA Share-Sheet (`share_target` text/url shared directly from ChatGPT mobile app, YouTube, Chrome)
   - OpenAI `conversations.json` export files dropped into `Drive_Vault/ChatGPT_Context_Memory/`
   - Direct Custom GPT Webhook (`/api/chatgpt-webhook`)
2. Translates ANY free-form Hindi / Hinglish / English user instruction ("ek video post karo",
   "is viral video ko reverse engineer karo", "comments reply karo", "speaker listing dikhao",
   "closing statement bhejo") into deterministic automated execution!
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import threading
from pathlib import Path
from typing import Any

import requests

from . import store
from .config import DRIVE_VAULT_DIR

MEMORY_DIR = DRIVE_VAULT_DIR / "ChatGPT_Context_Memory"
INBOX_JSONL = MEMORY_DIR / "context_inbox.jsonl"
MOBILE_REPLIES_JSONL = DRIVE_VAULT_DIR / "logs" / "mobile_replies.jsonl"

CHATGPT_SHARE_RE = re.compile(r"https?://(?:chatgpt\.com|chat\.openai\.com)/share/[A-Za-z0-9\-]+", re.I)
YOUTUBE_URL_RE = re.compile(r"https?://(?:www\.)?(?:youtube\.com/\S+|youtu\.be/\S+)", re.I)


def pull_chatgpt_share_url(url: str) -> dict[str, Any]:
    """Fetch public shared ChatGPT link and extract title + visible conversation text."""
    try:
        r = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile"},
            timeout=20,
        )
        raw = r.text
        title_m = re.search(r"<title>([^<]+)</title>", raw, re.I)
        title = html.unescape(title_m.group(1).strip()) if title_m else "ChatGPT Shared Conversation"
        # Extract JSON embedded state or strip tags cleanly
        og_desc_m = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', raw, re.I)
        og_desc = html.unescape(og_desc_m.group(1)) if og_desc_m else ""
        # Extract readable text blocks from Remix/Next flight payload if present
        text_chunks = re.findall(r'"parts":\s*\[\s*"((?:[^"\\]|\\.){12,2000})"\s*\]', raw)
        decoded_parts = []
        for ch in text_chunks[:30]:
            try:
                decoded_parts.append(json.loads(f'"{ch}"'))
            except Exception:
                decoded_parts.append(ch)
        transcript = "\n\n".join(decoded_parts) if decoded_parts else og_desc
        return {
            "ok": True,
            "source": "chatgpt_share_url",
            "url": url,
            "title": title[:160],
            "extracted_text": (transcript or title)[:8000],
            "http_status": r.status_code,
        }
    except Exception as e:
        return {"ok": False, "source": "chatgpt_share_url", "url": url, "error": str(e), "extracted_text": ""}


def ingest_external_context(
    text: str = "",
    url: str = "",
    title: str = "",
    source: str = "mobile_share",
    auto_execute: bool = False,
) -> dict[str, Any]:
    """Pull & store external AI / ChatGPT / YouTube context into Unified Memory Vault and extract action items."""
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    combined = f"{title}\n{text}\n{url}".strip()

    pulled: dict[str, Any] = {}
    share_m = CHATGPT_SHARE_RE.search(combined)
    if share_m:
        pulled = pull_chatgpt_share_url(share_m.group(0))
        if pulled.get("extracted_text"):
            combined = f"{combined}\n\n[Pulled ChatGPT Content]:\n{pulled['extracted_text']}"
        if not title and pulled.get("title"):
            title = pulled["title"]

    # Summarize actionable next steps via multi-model LLM router (with deterministic fallback)
    action_summary = ""
    suggested_command = ""
    try:
        from .llm_router import chat_json
        res = chat_json(
            f"Input Context:\n{combined[:4000]}",
            system=(
                "Extract key ideas and 1 concrete automation command from the user's note/ChatGPT chat. "
                "Return JSON: {\"summary\": \"...\", \"suggested_topic\": \"...\", \"target_channel\": \"in1\"}"
            ),
            temperature=0.3,
        )
        if isinstance(res, dict):
            action_summary = str(res.get("summary") or "")
            if res.get("suggested_topic"):
                suggested_command = f"short {res.get('target_channel', 'in1')} {res['suggested_topic']}"
    except Exception:
        pass

    if not action_summary:
        action_summary = re.sub(r"\s+", " ", combined)[:260]

    record = {
        "id": f"ctx_{int(dt.datetime.now().timestamp() * 1000)}",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": source,
        "title": (title or action_summary[:70] or "Synced Note"),
        "url": url,
        "raw_text": combined[:10000],
        "summary": action_summary,
        "suggested_command": suggested_command,
    }
    with open(INBOX_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    exec_result = None
    if auto_execute and combined:
        exec_result = classify_and_route_instruction(combined, execute_async=True)
    record["execution"] = exec_result
    return record


def list_recent_contexts(limit: int = 15) -> list[dict[str, Any]]:
    if not INBOX_JSONL.exists():
        return []
    lines = INBOX_JSONL.read_text(encoding="utf-8", errors="ignore").splitlines()
    out = []
    for ln in reversed(lines[-limit:]):
        try:
            out.append(json.loads(ln))
        except Exception:
            continue
    return out


def classify_instruction(raw_text: str) -> dict[str, Any]:
    """Deterministic + AI intent classifier for Hindi / Hinglish / English natural-language instructions."""
    txt = (raw_text or "").strip()
    low = txt.lower()

    # 1. Check for ChatGPT shared link
    if CHATGPT_SHARE_RE.search(txt):
        return {"intent": "ingest_chatgpt", "url": CHATGPT_SHARE_RE.search(txt).group(0), "raw": txt}

    # 2. Check for YouTube viral link -> reverse engineer dual Hindi + English
    yt_m = YOUTUBE_URL_RE.search(txt)
    if yt_m or any(k in low for k in ("reverse engineer", "रिवर्स इंजीनियर", "viral outlier", "viral video")):
        return {
            "intent": "reverse_viral",
            "url": yt_m.group(0) if yt_m else "",
            "topic": YOUTUBE_URL_RE.sub("", txt).strip(),
            "channel": "in1",
        }

    # 3. Auto-comment / Auto-DM
    if any(k in low for k in ("comment", "कमेंट", "auto dm", "डीएम", "reply all")):
        return {"intent": "run_comments", "raw": txt}

    # 4. Flipkart / E-commerce / Listing / Sourcing / Orders
    if any(k in low for k in ("flipkart", "listing", "लिस्टिंग", "speaker", "स्पीकर", "brush", "toothbrush", "sourcing", "सोर्सिंग", "order")):
        return {"intent": "run_ecom", "raw": txt}

    # 5. Daily Closing Statement
    if any(k in low for k in ("closing", "क्लोजिंग", "daily report", "status report", "aaj ka report")):
        return {"intent": "run_closing", "raw": txt}

    # 6. 15-videos / 10-channel full wave
    ch_match = re.search(r"\b(in[1-5]|us[1-5]|all|in|us)\b", low)
    target_ch = ch_match.group(1) if ch_match else "in1"
    if any(k in low for k in ("15 video", "15 वीडियो", "10 channel", "10 चैनल", "daily wave", "full wave")):
        return {"intent": "daily_15", "channel": target_ch if ch_match else "all", "raw": txt}

    # 7. Single video / Short creation & upload ("ek video post karo ...", "/short ...", etc.)
    if any(k in low for k in ("video", "वीडियो", "short", "reel", "post", "पोस्ट", "upload", "अपलोड", "banao", "बनाओ")):
        clean_topic = re.sub(
            r"\b(ek|1|video|short|reel|post|upload|karo|kardo|kar|do|on|pe|par|channel|in[1-5]|us[1-5]|banao)\b",
            " ",
            txt,
            flags=re.I,
        )
        clean_topic = re.sub(r"\s+", " ", clean_topic).strip(" -:,.।")
        return {"intent": "produce_short", "channel": target_ch, "topic": clean_topic, "raw": txt}

    return {"intent": "save_note_and_reply", "channel": target_ch, "raw": txt}


def _execute_intent_worker(parsed: dict[str, Any]) -> None:
    intent = parsed["intent"]
    try:
        if intent == "run_comments":
            from .comment_bot import run_all
            rep = run_all(max_per_account=25, notify_always=True)
            store.telegram(f"✅ Auto-Comment & Auto-DM Completed: YT={rep['youtube_replies']}, IG={rep['instagram_replies']}")
        elif intent == "run_ecom":
            from .ecom_engine import run_full_ecom_suite
            run_full_ecom_suite(notify=True)
        elif intent == "run_closing":
            from .closing_statement import run_closing_statement
            run_closing_statement(notify=True)
        elif intent == "reverse_viral":
            from .viral_reverse_engine import execute_dual_viral_production
            execute_dual_viral_production(
                video_url_or_id=parsed.get("url") or None,
                custom_topic=parsed.get("topic") or "",
                preview=False,
                upload=True,
            )
        elif intent == "daily_15":
            from .network.orchestrator import run_daily_wave
            run_daily_wave(
                target=parsed.get("channel", "in1"),
                shorts_override=15,
                skip_long=True,
                privacy="public",
                post_instagram=True,
            )
        elif intent == "produce_short":
            from .hybrid_publisher import publish_video_smart
            from .network.shorts_producer import produce_short
            ch = parsed.get("channel") or "in1"
            out_dir = produce_short(ch, topic=parsed.get("topic") or None, workers=4)
            pub = publish_video_smart(ch, Path(out_dir), privacy="public", post_instagram=True)
            store.telegram(f"✅ Mobile Command Video Ready [{ch.upper()}]\nDir: {out_dir}\nPublish: {json.dumps(pub)[:240]}")
        elif intent == "ingest_chatgpt":
            rec = ingest_external_context(url=parsed.get("url", ""), source="chatgpt_share")
            store.telegram(f"🧠 ChatGPT Context Pulled & Saved!\nTitle: {rec['title']}\nSummary: {rec['summary'][:200]}")
    except Exception as exc:
        store.telegram(f"⚠️ Background task error ({intent}): {exc}")


def classify_and_route_instruction(raw_text: str, execute_async: bool = True, chat_ref: str = "") -> dict[str, Any]:
    """Log mobile reply/command and immediately launch execution in background thread."""
    parsed = classify_instruction(raw_text)
    MOBILE_REPLIES_JSONL.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
        "chat_ref": chat_ref,
        "text": raw_text,
        "parsed": parsed,
    }
    with open(MOBILE_REPLIES_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    if execute_async and parsed["intent"] != "save_note_and_reply":
        t = threading.Thread(target=_execute_intent_worker, args=(parsed,), daemon=True)
        t.start()
        parsed["dispatched"] = True
    else:
        parsed["dispatched"] = False
    return parsed
