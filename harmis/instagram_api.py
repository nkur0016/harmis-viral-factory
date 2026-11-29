"""Official Instagram Graph API (Professional account): Reel publishing, comments, keyword DMs.
Needs IG_USER_ID + IG_ACCESS_TOKEN in .env (permissions: instagram_basic,
instagram_content_publish, instagram_manage_comments, instagram_manage_messages, pages_show_list)."""
import json
import time
from pathlib import Path

import requests

from .config import IG_ACCESS_TOKEN, IG_GRAPH, IG_USER_ID

def _base() -> str:
    tok = (IG_ACCESS_TOKEN or "").strip()
    host = "https://graph.instagram.com" if tok.startswith("IG") else "https://graph.facebook.com"
    return f"{host}/{IG_GRAPH}"


def _check():
    if not (IG_USER_ID and IG_ACCESS_TOKEN):
        raise RuntimeError("IG_USER_ID / IG_ACCESS_TOKEN missing in .env (see SETUP.md)")


def _get(path, **params):
    params["access_token"] = IG_ACCESS_TOKEN
    r = requests.get(f"{_base()}/{path}", params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def _post(path, **data):
    data["access_token"] = IG_ACCESS_TOKEN
    r = requests.post(f"{_base()}/{path}", data=data, timeout=120)
    if not r.ok:
        raise RuntimeError(f"IG API {r.status_code}: {r.text}")
    return r.json()


def publish_reel(mp4: Path, caption: str, cover_offset_ms=0, share_to_feed=False,
                 trial: bool = True, graduation_strategy: str = "MANUAL",
                 strict_trial_only: bool = True) -> str:
    """Resumable upload of a LOCAL file (no public hosting needed).
    When trial=True, publishes strictly as an Instagram Trial Reel (shown to non-followers first,
    kept OFF main profile grid until >= 1,000 views & >= 35 likes auto-graduation)."""
    _check()
    params = dict(media_type="REELS", upload_type="resumable", caption=caption,
                  share_to_feed="false" if trial else str(share_to_feed).lower(), thumb_offset=cover_offset_ms)
    if trial:
        params["trial_params"] = json.dumps({"graduation_strategy": graduation_strategy})
    try:
        c = _post(f"{IG_USER_ID}/media", **params)
    except RuntimeError as e:
        if trial and not strict_trial_only and ("trial" in str(e).lower() or "eligib" in str(e).lower() or "100" in str(e)):
            print("[ig] Trial Reels not yet unlocked on this account; falling back to standard Reel:", str(e)[:120])
            params.pop("trial_params", None)
            c = _post(f"{IG_USER_ID}/media", **params)
        else:
            raise
    cid = c["id"]
    size = Path(mp4).stat().st_size
    with open(mp4, "rb") as f:
        r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{IG_GRAPH}/{cid}",
                          headers={"Authorization": f"OAuth {IG_ACCESS_TOKEN}", "offset": "0",
                                   "file_size": str(size)}, data=f, timeout=600)
    if not r.ok:
        raise RuntimeError(f"IG upload failed: {r.text}")
    for _ in range(60):                       # wait for processing
        st = _get(cid, fields="status_code,status")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"IG processing error: {st}")
        time.sleep(10)
    return _post(f"{IG_USER_ID}/media_publish", creation_id=cid)["id"]


def recent_media(limit=10):
    _check()
    return _get(f"{IG_USER_ID}/media", fields="id,caption,timestamp,permalink", limit=limit).get("data", [])


def comments(media_id):
    return _get(f"{media_id}/comments", fields="id,text,username,timestamp,replies{id,username}").get("data", [])


def reply(comment_id, text):
    return _post(f"{comment_id}/replies", message=text)


def private_reply(comment_id, text):
    """Sends ONE DM to the commenter (Meta 'private replies' — allowed within 7 days of the comment)."""
    _check()
    r = requests.post(f"{_base()}/{IG_USER_ID}/messages", params={"access_token": IG_ACCESS_TOKEN},
                      json={"recipient": {"comment_id": comment_id}, "message": {"text": text}}, timeout=60)
    if not r.ok:
        raise RuntimeError(f"IG DM {r.status_code}: {r.text}")
    return r.json()


def me():
    _check()
    return _get(IG_USER_ID, fields="username,followers_count,media_count")
