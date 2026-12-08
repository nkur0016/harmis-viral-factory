#!/usr/bin/env python3
"""Deterministic YouTube Channel Video Curation & SEO Optimizer (`tools/curate_youtube_channels.py`).

Supports:
  --mode active  -> Curates currently authenticated channels (in2, us1, us5, in4)
  --mode reauth  -> Curates expired-token channels once re-authorized (in1, in3, livecut)
  --mode all     -> Runs both groups
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ROOT = Path(r"C:\GAMES\project harmis")

CHANNEL_TARGETS: dict[str, dict[str, Any]] = {
    "in2": {
        "name": "Cyber Shield India",
        "token_file": ROOT / "secrets" / "yt_in2_cyber_shield.json",
        "group": "active",
    },
    "us1": {
        "name": "Ancient Human Lab",
        "token_file": ROOT / "secrets" / "yt_ch1_ancient_body.json",
        "group": "active",
    },
    "us5": {
        "name": "AI Systems Lab",
        "token_file": ROOT / "secrets" / "yt_ch5_ai_saas_lab.json",
        "group": "active",
    },
    "in4": {
        "name": "Bharat Itihas Lab",
        "token_file": ROOT / "secrets" / "yt_in4_bharat_itihas.json",
        "group": "active",
    },
    "in1": {
        "name": "NeuralVortex AI",
        "token_file": ROOT / "secrets" / "yt_in1_neuralvortex_ai.json",
        "group": "reauth",
    },
    "in3": {
        "name": "Paisa Blueprint",
        "token_file": ROOT / "secrets" / "yt_in3_paisa_blueprint.json",
        "group": "reauth",
    },
    "livecut": {
        "name": "LiveCut Verdict",
        "token_file": Path(r"D:\stream-clip-factory\secrets\youtube_token.json"),
        "group": "reauth",
    },
}


def _yt_service(token_path: Path):
    if not token_path.exists():
        raise FileNotFoundError(f"Missing token file: {token_path}")
    creds = Credentials.from_authorized_user_file(str(token_path))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def _fetch_all_videos(yt) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    ch_resp = yt.channels().list(
        part="snippet,contentDetails,brandingSettings,statistics", mine=True
    ).execute()
    items = ch_resp.get("items") or []
    if not items:
        raise RuntimeError("No channel returned for token.")
    ch = items[0]
    uploads_pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    vids: list[dict[str, Any]] = []
    npt = None
    while True:
        pl = yt.playlistItems().list(
            part="contentDetails", playlistId=uploads_pl, maxResults=50, pageToken=npt
        ).execute()
        ids = [x["contentDetails"]["videoId"] for x in pl.get("items", [])]
        if ids:
            vr = yt.videos().list(
                part="snippet,status,statistics,contentDetails", id=",".join(ids)
            ).execute()
            vids.extend(vr.get("items", []))
        npt = pl.get("nextPageToken")
        if not npt or len(vids) >= 200:
            break
    return ch, vids


def _update_video(
    yt,
    video_obj: dict[str, Any],
    *,
    privacy: str | None = None,
    title: str | None = None,
    description: str | None = None,
    tags: list[str] | None = None,
    category_id: str | None = None,
    made_for_kids: bool = False,
) -> dict[str, Any]:
    vid = video_obj["id"]
    cur_sn = dict(video_obj.get("snippet") or {})
    cur_st = dict(video_obj.get("status") or {})

    new_sn: dict[str, Any] = {
        "title": (title if title is not None else cur_sn.get("title", ""))[:100],
        "description": (description if description is not None else cur_sn.get("description", ""))[:4950],
        "categoryId": str(category_id or cur_sn.get("categoryId") or "27"),
    }
    final_tags = tags if tags is not None else (cur_sn.get("tags") or [])
    if final_tags:
        new_sn["tags"] = final_tags[:30]
    if cur_sn.get("defaultLanguage"):
        new_sn["defaultLanguage"] = cur_sn["defaultLanguage"]
    if cur_sn.get("defaultAudioLanguage"):
        new_sn["defaultAudioLanguage"] = cur_sn["defaultAudioLanguage"]

    target_privacy = privacy or cur_st.get("privacyStatus") or "unlisted"
    new_st = {
        "privacyStatus": target_privacy,
        "selfDeclaredMadeForKids": made_for_kids,
    }
    if "embeddable" in cur_st:
        new_st["embeddable"] = bool(cur_st["embeddable"])
    if "publicStatsViewable" in cur_st:
        new_st["publicStatsViewable"] = bool(cur_st["publicStatsViewable"])

    res = yt.videos().update(
        part="snippet,status",
        body={"id": vid, "snippet": new_sn, "status": new_st},
    ).execute()
    return {
        "id": vid,
        "old_privacy": cur_st.get("privacyStatus"),
        "new_privacy": (res.get("status") or {}).get("privacyStatus"),
        "title": (res.get("snippet") or {}).get("title"),
    }


def _curate_in2(yt, ch: dict[str, Any], vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {v["id"]: v for v in vids}
    actions: list[dict[str, Any]] = []

    for vid in ("NWHKrgL7MTk", "qjZI9NFd3kI", "DsreY8M1iVw", "PyaAXlknKwo"):
        if vid in by_id:
            actions.append(_update_video(yt, by_id[vid], privacy="unlisted", made_for_kids=False))

    if "55tnrhDg5N4" in by_id:
        v = by_id["55tnrhDg5N4"]
        cur_desc = (v.get("snippet") or {}).get("description") or ""
        checklist = (
            "Digital Arrest Scam Exposed: Asli Technical Logic 🚨 1 Step Se Bacho!\n\n"
            "3-Step Cyber Shield Protection Checklist:\n"
            "1️⃣ Police / CBI / RBI kabhi bhi WhatsApp Video Call par 'Digital Arrest' nahi karti.\n"
            "2️⃣ Kisi bhi unknown screen-sharing app ya UPI collect request ko turant block karein.\n"
            "3️⃣ Cyber fraud hone par turant 1930 dial karein ya cybercrime.gov.in par report karein.\n\n"
            "Subscribe @CyberShieldIN for 45-sec UPI, AI Voice Clone & Digital Scam Protection.\n"
            "#CyberShieldIndia #DigitalArrest #UPIScam #CyberSafety #Shorts"
        )
        new_desc = checklist if "1930" not in cur_desc else cur_desc
        actions.append(
            _update_video(
                yt,
                v,
                privacy="public",
                title="Digital Arrest Scam Exposed: Asli Technical Logic 🚨 1 Step Se Bacho #shorts",
                description=new_desc,
                tags=[
                    "digital arrest scam",
                    "cyber shield india",
                    "upi fraud",
                    "online scam alert india",
                    "police scam call",
                    "digital arrest reality",
                    "cyber safety hindi",
                    "scam alert india",
                    "how to stop digital arrest",
                    "1930 cyber helpline",
                    "whatsapp video call scam",
                    "ai voice clone scam",
                    "banking fraud india",
                    "cyber crime awareness",
                    "tech safety india",
                    "fraud awareness shorts",
                    "cybershieldin",
                    "shorts",
                ],
                category_id="27",
                made_for_kids=False,
            )
        )

    # Point channel trailer for unsubscribed visitors to clean on-niche hero video
    cur_brand = dict((ch.get("brandingSettings") or {}).get("channel") or {})
    if cur_brand.get("unsubscribedTrailer") != "55tnrhDg5N4":
        cur_brand["unsubscribedTrailer"] = "55tnrhDg5N4"
        yt.channels().update(
            part="brandingSettings",
            body={"id": ch["id"], "brandingSettings": {"channel": cur_brand}},
        ).execute()
        actions.append({"id": ch["id"], "action": "unsubscribedTrailer -> 55tnrhDg5N4"})

    return actions


def _curate_us1(yt, ch: dict[str, Any], vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {v["id"]: v for v in vids}
    actions: list[dict[str, Any]] = []

    if "frYeEInoS90" in by_id:
        v = by_id["frYeEInoS90"]
        cur_desc = (v.get("snippet") or {}).get("description") or ""
        link_line = "WATCH FULL DOCUMENTARY BREAKDOWN: https://youtu.be/qqQxype9t48"
        if "qqQxype9t48" not in cur_desc:
            new_desc = f"{link_line}\n\n{cur_desc}".strip()
        else:
            new_desc = cur_desc
        actions.append(
            _update_video(
                yt,
                v,
                privacy="public",
                title="What Happens To Your Blood At 30,000 Feet? 💀 #shorts",
                description=new_desc,
                tags=[
                    "30000 feet blood",
                    "cabin depressurization science",
                    "human body extreme altitude",
                    "hypoxia explained",
                    "ancient human lab",
                    "human physiology shorts",
                    "altitude sickness biology",
                    "time of useful consciousness",
                    "science shorts",
                    "human survival limits",
                    "aviation physiology",
                    "evolutionary biology",
                    "boiling point body",
                    "oxygen deprivation",
                    "biology explained",
                    "science documentary",
                    "shorts",
                ],
                category_id="28",
                made_for_kids=False,
            )
        )

    if "qqQxype9t48" in by_id:
        v = by_id["qqQxype9t48"]
        cur_tags = list((v.get("snippet") or {}).get("tags") or [])
        extra_tags = [
            "what happens at 30000 feet",
            "cabin depressurization documentary",
            "hypoxia human body",
            "ancient human lab",
            "human survival biology",
        ]
        merged_tags = cur_tags + [t for t in extra_tags if t not in cur_tags]
        actions.append(
            _update_video(
                yt,
                v,
                privacy="public",
                title="What Actually Happens to Your Body at 30,000 Feet (Depressurization Science)",
                tags=merged_tags[:25],
                category_id="28",
                made_for_kids=False,
            )
        )

    if "sMXjnNcf4U0" in by_id:
        actions.append(_update_video(yt, by_id["sMXjnNcf4U0"], privacy="unlisted", made_for_kids=False))

    return actions


def _curate_us5(yt, ch: dict[str, Any], vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {v["id"]: v for v in vids}
    actions: list[dict[str, Any]] = []

    if "B18a7wsGGPg" in by_id:
        actions.append(_update_video(yt, by_id["B18a7wsGGPg"], privacy="unlisted", made_for_kids=False))

    if "PQNSGshz4Qo" in by_id:
        v = by_id["PQNSGshz4Qo"]
        cur_desc = (v.get("snippet") or {}).get("description") or ""
        cta = "\n\nSubscribe to @AISystemsLab-p5s for production $0 AI engineering stacks, workflows & SaaS automation."
        new_desc = cur_desc if "AISystemsLab" in cur_desc else f"{cur_desc.rstrip()}{cta}"
        actions.append(
            _update_video(
                yt,
                v,
                privacy="public",
                description=new_desc,
                tags=[
                    "ai automation",
                    "ai systems",
                    "ai systems lab",
                    "ai shorts workflow",
                    "free ai stack",
                    "zero dollar saas",
                    "ai engineering",
                    "saas automation",
                    "youtube shorts ai strategy",
                    "ai agents 2026",
                    "no code ai pipeline",
                    "faceless ai channel",
                    "indie hacker ai",
                    "llm workflow",
                    "open source ai tools",
                    "tech shorts",
                    "ai productivity",
                    "shorts",
                ],
                category_id="28",
                made_for_kids=False,
            )
        )

    return actions


def _curate_in4(yt, ch: dict[str, Any], vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    for v in vids:
        st = v.get("status") or {}
        cd = v.get("contentDetails") or {}
        if st.get("privacyStatus") == "unlisted" and st.get("uploadStatus") == "processed" and cd.get("duration") != "P0D":
            actions.append(_update_video(yt, v, privacy="public", made_for_kids=False))
    return actions


def _curate_livecut(yt, ch: dict[str, Any], vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {v["id"]: v for v in vids}
    actions: list[dict[str, Any]] = []
    for vid in ("xk8RY9RFPmY", "tGkf8orYSC0"):
        if vid in by_id:
            actions.append(_update_video(yt, by_id[vid], privacy="unlisted", made_for_kids=False))
    for v in vids:
        st = v.get("status") or {}
        cd = v.get("contentDetails") or {}
        vid = v["id"]
        title_l = ((v.get("snippet") or {}).get("title") or "").lower()
        if (
            vid not in ("xk8RY9RFPmY", "tGkf8orYSC0")
            and st.get("privacyStatus") == "unlisted"
            and st.get("uploadStatus") == "processed"
            and cd.get("duration") != "P0D"
            and "scam" not in title_l
        ):
            actions.append(_update_video(yt, v, privacy="public", made_for_kids=False))
    return actions


def _curate_in3(yt, ch: dict[str, Any], vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {v["id"]: v for v in vids}
    actions: list[dict[str, Any]] = []
    for vid in ("IwKvZGUBXCc", "2ert2xy1hHo"):
        if vid in by_id:
            actions.append(_update_video(yt, by_id[vid], privacy="unlisted", made_for_kids=False))
    for v in vids:
        st = v.get("status") or {}
        cd = v.get("contentDetails") or {}
        if (
            v["id"] not in ("IwKvZGUBXCc", "2ert2xy1hHo")
            and st.get("privacyStatus") == "unlisted"
            and st.get("uploadStatus") == "processed"
            and cd.get("duration") != "P0D"
        ):
            actions.append(_update_video(yt, v, privacy="public", made_for_kids=False))
    return actions


def _curate_in1(yt, ch: dict[str, Any], vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    for v in vids:
        st = v.get("status") or {}
        cd = v.get("contentDetails") or {}
        if (
            st.get("privacyStatus") == "unlisted"
            and st.get("uploadStatus") == "processed"
            and cd.get("duration") != "P0D"
        ):
            actions.append(_update_video(yt, v, privacy="public", made_for_kids=False))
    return actions


HANDLERS = {
    "in2": _curate_in2,
    "us1": _curate_us1,
    "us5": _curate_us5,
    "in4": _curate_in4,
    "livecut": _curate_livecut,
    "in3": _curate_in3,
    "in1": _curate_in1,
}


def run_curation(mode: str) -> dict[str, Any]:
    summary: dict[str, Any] = {"mode": mode, "channels": {}}
    for slot, cfg in CHANNEL_TARGETS.items():
        if mode != "all" and cfg["group"] != mode:
            continue
        try:
            yt = _yt_service(cfg["token_file"])
            ch, vids = _fetch_all_videos(yt)
            actions = HANDLERS[slot](yt, ch, vids)
            # Read-back verification
            _, post_vids = _fetch_all_videos(yt)
            counts: dict[str, int] = {}
            readback = []
            for pv in post_vids:
                priv = (pv.get("status") or {}).get("privacyStatus", "?")
                counts[priv] = counts.get(priv, 0) + 1
                readback.append({
                    "id": pv["id"],
                    "privacy": priv,
                    "uploadStatus": (pv.get("status") or {}).get("uploadStatus", "?"),
                    "duration": (pv.get("contentDetails") or {}).get("duration", "?"),
                    "views": int((pv.get("statistics") or {}).get("viewCount", 0)),
                    "title": (pv.get("snippet") or {}).get("title", ""),
                })
            summary["channels"][slot] = {
                "ok": True,
                "channel_id": ch["id"],
                "title": ch["snippet"]["title"],
                "actions": actions,
                "post_counts": counts,
                "videos": readback,
            }
            print(f"[{slot}] OK ({ch['snippet']['title']}) -> actions={len(actions)} counts={counts}")
        except Exception as exc:
            summary["channels"][slot] = {"ok": False, "error": str(exc)[:220]}
            print(f"[{slot}] SKIP/ERROR: {str(exc)[:180]}")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["active", "reauth", "all"], default="active")
    args = ap.parse_args()
    res = run_curation(args.mode)
    out = ROOT / "output" / f"curate_youtube_{args.mode}_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print("REPORT_SAVED:", out)
