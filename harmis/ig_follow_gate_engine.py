"""Instagram 24/7 Follow-First Auto-Comment + Follow-Gated Auto-DM Engine (`harmis/ig_follow_gate_engine.py`).

Operates seamlessly via authenticated `secrets/ig_session_primary.json` (`instagrapi`) AND syncs state
across Local + GitHub Actions Cloud via Cloudflare Worker KV (`/api/ig-gate-state`), at ₹0 cost.

Exact Viewer Funnel:
1. Viewer comments anything (e.g. 'BUILD', 'Bulid', 'link', 'AI', question, praise) on any Reel / Trial Reel.
2. Engine checks real-time `user_friendship_v1(viewer_uid).followed_by`:
   - If NOT following `@neuralvortex_ai` yet:
     a) Replies publicly under their comment instructing them to Follow `@neuralvortex_ai` first & check DM.
     b) Sends Step-1 Follow-First Instruction DM (holds back the PDF link until they follow) & saves their
        exact video pack in `pending_follow` (persisted to SQLite + local JSON + Cloudflare KV).
   - If ALREADY following `@neuralvortex_ai`:
     a) Replies publicly thanking them for following & confirming the guide is in their DM.
     b) Sends the full Video-Specific PDF Guide + Steps directly in DM.
3. On every sweep, checks all `pending_follow` users & incoming DMs (`DONE` / keywords):
   - As soon as `followed_by == True`, automatically unlocks & sends the exact Video PDF Guide in DM!
   - If a gated user replies `DONE` before actually following, politely reminds them to tap Follow first.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from .config import ROOT, SECRETS_DIR
from .video_detail_resolver import build_and_save_catalog, resolve_for_video, viewer_wants_details

WORKER_URL = "https://neuralvortex-ig-bot.nkur-harmis.workers.dev"
ADMIN_KEY_PATH = SECRETS_DIR / "ig_bot_sync.key"
LOCAL_STATE_PATH = SECRETS_DIR / "ig_gate_state.json"
SESSION_PATH = SECRETS_DIR / "ig_session_primary.json"
DB_PATH = ROOT / "production_log.db"
DEFAULT_VAULT = "https://nkur0016.github.io/vault/"

SPAM_RE = re.compile(r"(http://|https://|www\.|t\.me/|whatsapp\.com|crypto\s*pump|earn\s*\$|dm\s+me\s+for)", re.I)
DONE_RE = re.compile(r"\b(done|followed|follow\s*kar\s*liya|follow\s*kiya|kar\s*diya|kar\s*liya|ho\s*gaya|check)\b", re.I)

EXPLICIT_REEL_PACKS: dict[str, dict[str, str]] = {
    "DgVFgGLusDA": {
        "title": "Free AI Se Agency-Level Live Website 5 Min Mein (₹0 Blueprint)",
        "cta_keyword": "BUILD",
        "link": f"{DEFAULT_VAULT}guides/free-ai-website-kit.pdf",
        "details": "1) Google AI Studio / Bolt mein layout prompt dalein  2) Clean HTML/React export karein  3) Cloudflare Pages / GitHub Pages par ₹0 mein 1-click live deploy karein.",
    },
    "DgCZbyVODBQ": {
        "title": "25 Ready-to-Paste AI Mirror Prompts Playbook",
        "cta_keyword": "AI",
        "link": f"{DEFAULT_VAULT}guides/mirror-prompts-playbook.pdf",
        "details": "3-Step Mirror Prompting Framework + 25 copy-paste prompts for coding, study, research & content.",
    },
    "DgCP0jyOIGP": {
        "title": "Digital Arrest & Cyber Fraud Family Safety Kit",
        "cta_keyword": "SAFE",
        "link": f"{DEFAULT_VAULT}guides/digital-arrest-scam.pdf",
        "details": "Police/CBI/RBI kabhi WhatsApp video call par 'Digital Arrest' nahi karte. National Cyber Helpline: 1930 | cybercrime.gov.in.",
    },
    "Df-MTKxuGHo": {
        "title": "₹1,00,000+ Free Verified Student AI & Coding Pack",
        "cta_keyword": "STUDENT",
        "link": f"{DEFAULT_VAULT}guides/github-student-pack.pdf",
        "details": "College ID / Admission receipt se GitHub Copilot Pro, JetBrains IDEs, Domains & Cloud Credits ₹0 mein activate karne ke exact steps.",
    },
}


def _load_merged_state() -> dict[str, Any]:
    state: dict[str, Any] = {
        "replied_comments": {},
        "pending_follow": {},
        "unlocked_users": {},
        "processed_dm_msgs": {},
        "fixed_starters": {},
    }
    if LOCAL_STATE_PATH.exists():
        try:
            loc = json.loads(LOCAL_STATE_PATH.read_text(encoding="utf-8"))
            for k in state:
                if isinstance(loc.get(k), dict):
                    state[k].update(loc[k])
        except Exception:
            pass

    if ADMIN_KEY_PATH.exists():
        ak = ADMIN_KEY_PATH.read_text(encoding="utf-8").strip()
        if ak:
            try:
                r = requests.get(f"{WORKER_URL}/api/ig-gate-state", headers={"X-Admin-Key": ak}, timeout=8)
                if r.ok:
                    rem = (r.json().get("state") or {})
                    for k in state:
                        if isinstance(rem.get(k), dict):
                            for sk, sv in rem[k].items():
                                if sk not in state[k]:
                                    state[k][sk] = sv
                    # If someone was unlocked in cloud, remove from local pending_follow
                    for uid in list(state["unlocked_users"].keys()):
                        state["pending_follow"].pop(uid, None)
            except Exception:
                pass
    return state


def _save_merged_state(state: dict[str, Any]) -> None:
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    LOCAL_STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    if ADMIN_KEY_PATH.exists():
        ak = ADMIN_KEY_PATH.read_text(encoding="utf-8").strip()
        if ak:
            try:
                requests.post(
                    f"{WORKER_URL}/api/ig-gate-state",
                    headers={"X-Admin-Key": ak},
                    json={"state": state},
                    timeout=10,
                )
            except Exception:
                pass


def repair_instagram_db_rows() -> int:
    """Fix any broken or Reel-self-pointing guide links in SQLite `posts` table."""
    if not DB_PATH.exists():
        return 0
    fixed = 0
    with sqlite3.connect(str(DB_PATH)) as con:
        for code, pack in EXPLICIT_REEL_PACKS.items():
            cur = con.execute(
                "SELECT id, cta_keyword, link, dm_message FROM posts WHERE platform='instagram' AND remote_id=?",
                (code,),
            ).fetchone()
            if cur:
                pid, kw, lnk, dm = cur
                if lnk != pack["link"] or not dm or kw == "ANYTHING":
                    con.execute(
                        "UPDATE posts SET cta_keyword=?, link=?, dm_message=? WHERE id=?",
                        (pack["cta_keyword"], pack["link"], pack["details"], pid),
                    )
                    fixed += 1
        con.commit()
    return fixed


def _load_ig_client():
    from instagrapi import Client

    load_dotenv(ROOT / ".env", override=False)
    uname = (os.getenv("INSTAGRAM_USERNAME") or "").strip()
    upass = (os.getenv("INSTAGRAM_PASSWORD") or "").strip()
    env_sess = (os.getenv("IG_SESSION_PRIMARY_JSON") or "").strip()

    if env_sess and not SESSION_PATH.exists():
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        SESSION_PATH.write_text(env_sess, encoding="utf-8")

    if not SESSION_PATH.exists() and not (uname and upass):
        return None, None

    cl = Client()
    cl.delay_range = [1, 2]
    if SESSION_PATH.exists():
        try:
            cl.load_settings(str(SESSION_PATH))
        except Exception:
            pass

    try:
        me = cl.account_info()
    except Exception:
        if not (uname and upass):
            return None, None
        cl.login(uname, upass)
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        cl.dump_settings(str(SESSION_PATH))
        me = cl.account_info()

    try:
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        cl.dump_settings(str(SESSION_PATH))
    except Exception:
        pass
    return cl, me


def _resolve_reel_pack(code: str, caption: str, catalog: dict[str, Any]) -> dict[str, str]:
    if code in EXPLICIT_REEL_PACKS:
        return dict(EXPLICIT_REEL_PACKS[code])
    title_line = (caption or "").splitlines()[0][:110] if caption else "AI & Tech Workflow Guide"
    db_row = None
    if DB_PATH.exists():
        with sqlite3.connect(str(DB_PATH)) as con:
            db_row = con.execute(
                "SELECT cta_keyword, dm_message, link, meta FROM posts WHERE platform='instagram' AND remote_id=?",
                (code,),
            ).fetchone()
    res = resolve_for_video(title=title_line, description_or_caption=caption or "", db_row=db_row, catalog=catalog)
    return {
        "title": res.get("title") or title_line,
        "cta_keyword": res.get("cta_keyword") or "AI",
        "link": res.get("link") or DEFAULT_VAULT,
        "details": res.get("details") or "Step-by-step workflow & official free links inside the PDF guide.",
    }


def _format_follow_gate_dm(viewer_uname: str, my_handle: str, pack: dict[str, str]) -> str:
    kw = pack.get("cta_keyword") or "DONE"
    return (
        f"👋 Hey @{viewer_uname}!\n\n"
        f"🎁 \"{pack['title']}\" ka Free Step-by-Step PDF Guide & Direct Link ready hai!\n\n"
        f"🔒 Link unlock karne ke liye pehle ye 1 chhota step complete karo:\n"
        f"1️⃣ Pehle @{my_handle} ko FOLLOW karo 👉 https://www.instagram.com/{my_handle}/\n"
        f"2️⃣ Follow karke isi DM mein \"DONE\" (ya \"{kw}\") likh kar bhej do!\n\n"
        f"Jaise hi aap follow karoge, turant poora PDF link + steps yahin DM mein aa jayega 🚀"
    )


def _format_unlocked_dm(viewer_uname: str, my_handle: str, pack: dict[str, str]) -> str:
    details = pack.get("details", "").strip()
    steps_block = f"\n\n📌 Quick Steps:\n{details}" if details else ""
    return (
        f"🙌 @{my_handle} ko follow karne ke liye shukriya @{viewer_uname}!\n\n"
        f"🎁 {pack['title']}{steps_block}\n\n"
        f"🔗 Direct Free PDF & Official Link:\n{pack['link']}\n\n"
        f"Koi bhi step puchna ho toh yahin DM mein likh sakte ho 🚀"
    )


def _check_is_follower(cl, viewer_uid: int | str) -> bool:
    try:
        fs = cl.user_friendship_v1(int(viewer_uid))
        return bool(getattr(fs, "followed_by", False))
    except Exception:
        return False


def run_follow_gated_instagram_sweep(max_actions: int = 30, fix_starters: bool = True) -> dict[str, Any]:
    """Full end-to-end Instagram sweep:
    1) Repairs broken DB rows & outdated/raw-link starter comments on Reels
    2) Replies to 100% of unanswered viewer comments + sends Follow-First Instruction DM (or Unlocked DM if already following)
    3) Auto-unlocks & delivers PDF links to pending users as soon as they follow `@neuralvortex_ai` or reply `DONE` in DM!
    """
    summary: dict[str, Any] = {
        "ok": False,
        "account": "",
        "db_rows_fixed": repair_instagram_db_rows(),
        "starters_updated": 0,
        "comments_replied": 0,
        "follow_gate_dms_sent": 0,
        "unlocked_dms_sent": 0,
        "dm_reminders_sent": 0,
        "actions": [],
    }

    cl, me = _load_ig_client()
    if not cl or not me:
        summary["note"] = "ig_session_not_configured"
        return summary

    my_pk = str(me.pk)
    my_handle = str(me.username)
    summary["ok"] = True
    summary["account"] = f"@{my_handle}"

    state = _load_merged_state()
    catalog = build_and_save_catalog()

    # Collect all live Reels (both main grid & Trial Reels / clips)
    seen_pks: set[str] = set()
    medias = []
    for fetcher in (lambda: cl.user_medias_v1(int(me.pk), amount=15), lambda: cl.user_clips_v1(int(me.pk), amount=15)):
        try:
            for m in fetcher():
                mpk = str(m.pk)
                if mpk not in seen_pks:
                    seen_pks.add(mpk)
                    medias.append(m)
        except Exception:
            pass

    actions_done = 0

    for m in medias:
        if actions_done >= max_actions:
            break
        mpk = str(m.pk)
        code = str(m.code)
        caption = m.caption_text or ""
        pack = _resolve_reel_pack(code, caption, catalog)

        try:
            comms = cl.media_comments(mpk, amount=50)
        except Exception as e:
            summary["actions"].append(f"[warn:{code}] media_comments failed: {str(e)[:90]}")
            continue

        # Map which parent comments already have a reply from `@neuralvortex_ai`
        replied_by_me_parents: set[str] = set()
        my_top_comments = []
        for c in comms:
            parent_id = getattr(c, "replied_to_comment_id", None)
            if str(c.user.pk) == my_pk:
                if parent_id:
                    replied_by_me_parents.add(str(parent_id))
                else:
                    my_top_comments.append(c)

        # 1. Clean up broken 404 or raw-link starter comments & ensure proper Follow-First starter comment
        if fix_starters and code not in state["fixed_starters"]:
            bad_comment_pks = []
            has_clean_starter = False
            for mc in my_top_comments:
                txt = mc.text or ""
                if "neuralvortex-ai.github.io" in txt or 'Comment "ANYTHING"' in txt or "education.github.com/pack" in txt:
                    bad_comment_pks.append(int(mc.pk))
                else:
                    has_clean_starter = True

            if bad_comment_pks:
                try:
                    cl.comment_bulk_delete(mpk, bad_comment_pks)
                    has_clean_starter = False
                    summary["actions"].append(f"[starter-clean:{code}] Deleted {len(bad_comment_pks)} outdated starter comment(s)")
                except Exception as de:
                    summary["actions"].append(f"[starter-clean-warn:{code}] {str(de)[:80]}")

            if not has_clean_starter:
                kw = pack["cta_keyword"]
                starter_msg = (
                    f"📩 Pehle @{my_handle} ko FOLLOW karo aur \"{kw}\" comment karo — "
                    f"is video ka Free Step-by-Step PDF Guide & Direct Link seedha aapke DM mein aa jayega! 🚀🔥"
                )
                try:
                    cl.media_comment(mpk, starter_msg)
                    summary["starters_updated"] += 1
                    summary["actions"].append(f"[starter-posted:{code}] Follow-First CTA comment live (keyword={kw})")
                except Exception as se:
                    summary["actions"].append(f"[starter-warn:{code}] {str(se)[:80]}")
            state["fixed_starters"][code] = dt.datetime.now(dt.timezone.utc).isoformat()

        # 2. Process every viewer comment on this Reel
        for c in comms:
            if actions_done >= max_actions:
                break
            cpk = str(c.pk)
            if str(c.user.pk) == my_pk:
                continue
            if getattr(c, "replied_to_comment_id", None):
                continue
            if cpk in state["replied_comments"] or cpk in replied_by_me_parents:
                state["replied_comments"].setdefault(cpk, "existing")
                continue

            raw_text = (c.text or "").strip()
            if not raw_text or SPAM_RE.search(raw_text):
                state["replied_comments"][cpk] = "spam_skip"
                continue

            viewer_uid = str(c.user.pk)
            viewer_uname = str(c.user.username)
            is_follower = _check_is_follower(cl, viewer_uid)

            if is_follower:
                pub_reply = (
                    f"@{viewer_uname} Follow karne ke liye shukriya! 🙌 "
                    f"Is video ka exact Free PDF Guide + Direct Link aapke DM mein bhej diya hai — inbox check karo 📩🔥"
                )
                dm_body = _format_unlocked_dm(viewer_uname, my_handle, pack)
            else:
                pub_reply = (
                    f"@{viewer_uname} DM check karo (Message Requests mein) 📩! "
                    f"Pehle @{my_handle} ko FOLLOW kar lo — follow karte hi is video ka Free PDF + Direct Link DM mein turant unlock ho jayega 🚀"
                )
                dm_body = _format_follow_gate_dm(viewer_uname, my_handle, pack)

            # Post public comment reply under viewer's comment
            try:
                cl.media_comment(mpk, pub_reply, replied_to_comment_id=int(cpk))
                summary["comments_replied"] += 1
            except Exception as ce:
                summary["actions"].append(f"[reply-err:{code}:@{viewer_uname}] {str(ce)[:100]}")
                continue

            # Send Follow-Gate Instruction DM (or Unlocked Guide DM if already following)
            dm_ok = False
            try:
                cl.direct_send(dm_body, user_ids=[int(viewer_uid)])
                dm_ok = True
                if is_follower:
                    summary["unlocked_dms_sent"] += 1
                    state["unlocked_users"][f"{viewer_uid}:{code}"] = {
                        "username": viewer_uname,
                        "unlocked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    }
                else:
                    summary["follow_gate_dms_sent"] += 1
                    state["pending_follow"][viewer_uid] = {
                        "user_id": viewer_uid,
                        "username": viewer_uname,
                        "media_code": code,
                        "pack": pack,
                        "gated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    }
            except Exception as dme:
                summary["actions"].append(f"[dm-err:@{viewer_uname}] {str(dme)[:100]}")

            state["replied_comments"][cpk] = {
                "username": viewer_uname,
                "media_code": code,
                "followed_at_comment": is_follower,
                "dm_sent": dm_ok,
                "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            summary["actions"].append(
                f"[comment-handled:{code}:@{viewer_uname}] text={repr(raw_text)} | is_follower={is_follower} | dm_sent={dm_ok}"
            )
            actions_done += 1
            time.sleep(1.2)

    # 3. Auto-unlock pending follow-gated users who have NOW followed `@neuralvortex_ai`!
    for uid, entry in list(state["pending_follow"].items()):
        if actions_done >= max_actions:
            break
        if _check_is_follower(cl, uid):
            uname = entry.get("username", "friend")
            pack = entry.get("pack") or EXPLICIT_REEL_PACKS["DgVFgGLusDA"]
            try:
                cl.direct_send(_format_unlocked_dm(uname, my_handle, pack), user_ids=[int(uid)])
                summary["unlocked_dms_sent"] += 1
                state["unlocked_users"][f"{uid}:{entry.get('media_code', 'any')}"] = {
                    "username": uname,
                    "unlocked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
                state["pending_follow"].pop(uid, None)
                summary["actions"].append(f"[follow-unlocked:@{uname}] Confirmed new follower -> delivered '{pack['title']}' PDF!")
                actions_done += 1
                time.sleep(1.0)
            except Exception as ue:
                summary["actions"].append(f"[unlock-err:@{uname}] {str(ue)[:90]}")

    # 4. Check recent DM threads + pending Message Requests for "DONE" or keyword requests
    threads = []
    try:
        threads.extend(cl.direct_threads(amount=12))
    except Exception:
        pass
    try:
        threads.extend(cl.direct_pending_inbox(amount=10))
    except Exception:
        pass

    for th in threads:
        if actions_done >= max_actions:
            break
        if not th.messages or not th.users:
            continue
        last_msg = th.messages[0]
        msg_id = str(last_msg.id)
        sender_id = str(last_msg.user_id)
        if sender_id == my_pk or msg_id in state["processed_dm_msgs"]:
            continue
        txt = (last_msg.text or "").strip()
        if not txt:
            state["processed_dm_msgs"][msg_id] = "non_text"
            continue

        peer = next((u for u in th.users if str(u.pk) == sender_id), th.users[0])
        peer_uname = str(peer.username)

        is_gated_user = sender_id in state["pending_follow"]
        wants_kw = viewer_wants_details(txt) or bool(DONE_RE.search(txt))

        # Safety guard: NEVER touch personal DM threads unless they commented on a Reel or explicitly sent a CTA keyword / DONE!
        if not is_gated_user and not wants_kw:
            state["processed_dm_msgs"][msg_id] = "personal_chat_skip"
            continue

        is_follower = _check_is_follower(cl, sender_id)
        if is_gated_user:
            pack = state["pending_follow"][sender_id]["pack"]
        else:
            res = resolve_for_video(title="", description_or_caption="", comment_text=txt, catalog=catalog)
            pack = {
                "title": res.get("title") or "Free AI & Builder Vault",
                "cta_keyword": res.get("cta_keyword") or "AI",
                "link": res.get("link") or f"{DEFAULT_VAULT}guides/free-ai-website-kit.pdf",
                "details": res.get("details") or "",
            }

        try:
            if is_follower:
                cl.direct_send(_format_unlocked_dm(peer_uname, my_handle, pack), user_ids=[int(sender_id)])
                summary["unlocked_dms_sent"] += 1
                state["pending_follow"].pop(sender_id, None)
                state["unlocked_users"][f"{sender_id}:dm"] = {
                    "username": peer_uname,
                    "unlocked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                }
                summary["actions"].append(f"[dm-unlocked:@{peer_uname}] Follower verified -> sent '{pack['title']}' PDF")
            else:
                if is_gated_user and DONE_RE.search(txt):
                    remind = (
                        f"😊 Hey @{peer_uname}, abhi aapka follow show nahi ho raha hai!\n\n"
                        f"👉 Bas @{my_handle} profile kholkar blue FOLLOW button tap kar do: https://www.instagram.com/{my_handle}/\n"
                        f"Aur phir yahin \"DONE\" bhej do — turant PDF link unlock ho jayega! 🔒🚀"
                    )
                    cl.direct_send(remind, user_ids=[int(sender_id)])
                    summary["dm_reminders_sent"] += 1
                    summary["actions"].append(f"[dm-remind-follow:@{peer_uname}] Not following yet -> sent gentle follow reminder")
                else:
                    cl.direct_send(_format_follow_gate_dm(peer_uname, my_handle, pack), user_ids=[int(sender_id)])
                    state["pending_follow"][sender_id] = {
                        "user_id": sender_id,
                        "username": peer_uname,
                        "media_code": "dm_request",
                        "pack": pack,
                        "gated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    }
                    summary["follow_gate_dms_sent"] += 1
                    summary["actions"].append(f"[dm-gated:@{peer_uname}] Sent Follow-First instruction DM")
            state["processed_dm_msgs"][msg_id] = "handled"
            actions_done += 1
        except Exception as de:
            summary["actions"].append(f"[dm-thread-err:@{peer_uname}] {str(de)[:90]}")

    _save_merged_state(state)
    return summary


if __name__ == "__main__":
    out = run_follow_gated_instagram_sweep()
    print(json.dumps(out, indent=2, ensure_ascii=False))
