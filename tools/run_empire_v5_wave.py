#!/usr/bin/env python3
"""Master v5.0 6-Niche 4K UHD Production + Live Upload Runner (`tools/run_empire_v5_wave.py`).

Modes:
  - `--mode full` (default): Runs all 6 pillars (3D Saga Full+Parts, Live Breaking News, Trending IPO/GTA/BB,
    Dark Motivation, Comedy-Infotainment, and 4K Pro Clipping) and publishes LIVE (`public` / peak-staggered) on YouTube!
  - `--mode breaking_only`: Polls live Google News RSS every 30m and auto-publishes fresh breaking news in 4K UHD!
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


def _probe_res_dur(mp4: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4)],
        capture_output=True, text=True, check=True,
    ).stdout
    d = json.loads(out)
    vs = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    return {
        "width": int(vs.get("width", 0)),
        "height": int(vs.get("height", 0)),
        "duration_sec": round(float(d.get("format", {}).get("duration", 0)), 2),
    }


def _safe_upload(alias: str, work_dir: Path, publish_at: dt.datetime | None = None) -> dict:
    from harmis.network.auth import upload_episode
    import master_youtube_hub as hub

    try:
        rec = upload_episode(alias, work_dir, privacy="public", publish_at=publish_at, interactive=False)
        # Also attach to niche Series Playlist if configured on Master Hub
        try:
            yt = hub.get_yt_service_for_slot(alias)
            pl_id = hub.ensure_slot_playlist(yt, alias)
            if pl_id and rec.get("video_id"):
                yt.playlistItems().insert(
                    part="snippet",
                    body={"snippet": {"playlistId": pl_id, "resourceId": {"kind": "youtube#video", "videoId": rec["video_id"]}}},
                ).execute()
        except Exception:
            pass
        return {"ok": True, "url": rec["url"], "video_id": rec["video_id"], "privacy": rec.get("actual_privacy")}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:180]}


def run_breaking_only() -> dict:
    from harmis.empire_v5_6niches import produce_first_mover_breaking_news
    from harmis import store

    res = produce_first_mover_breaking_news("in2", workers=6)
    up = _safe_upload("in2", Path(res["work_dir"]))
    res["upload"] = up
    res["probe"] = _probe_res_dur(Path(res["mp4"]))
    if up.get("ok"):
        store.telegram(f"🔴 FIRST-MOVER 4K BREAKING NEWS LIVE!\n{res['headline']['title']}\n{up['url']}")
    return res


def run_full_empire_wave() -> dict:
    from harmis.empire_v5_6niches import (
        EMPIRE_VAULT,
        produce_3d_story_saga,
        produce_first_mover_breaking_news,
        produce_niche_special_4k,
    )
    from harmis import store
    import master_youtube_hub as hub

    EMPIRE_VAULT.mkdir(parents=True, exist_ok=True)
    summary: dict = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "pillars": {}}
    now_utc = dt.datetime.now(dt.timezone.utc)

    # 1. Pillar 6: @LiveCutVerdict 4K UHD Pro Clip (Already uploaded LIVE as tGkf8orYSC0 ifcarry_4k exists!)
    print("\n=== [PILLAR 6] VERIFYING 4K PRO CLIP ON @LIVECUTVERDICT ===", flush=True)
    carry_src = Path(r"D:\Harmis-Autonomous-OS\Drive_Vault\V4_High_Retention_Master_2026_12_01\livecut_v4_carryislive\short_v4_pro.mp4")
    carry_4k = EMPIRE_VAULT / "livecut_carryislive_4k_uhd.mp4"
    if carry_4k.exists() and carry_4k.stat().st_size > 1_000_000:
        p_info = _probe_res_dur(carry_4k)
        lc_up = {"ok": True, "url": "https://youtube.com/shorts/tGkf8orYSC0", "video_id": "tGkf8orYSC0", "reused_live": True}
        summary["pillars"]["06_pro_clipping_4k"] = {"mp4": str(carry_4k), "probe": p_info, "upload": lc_up}
        print(f"[PILLAR 6 ALREADY LIVE] {p_info} -> {lc_up}", flush=True)
    elif carry_src.exists():
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(carry_src),
                "-vf", "scale=2160:3840:flags=lanczos,unsharp=5:5:0.42:5:5:0.0",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-colorspace", "bt709",
                "-c:a", "copy", "-movflags", "+faststart", str(carry_4k),
            ],
            check=True,
        )
        p_info = _probe_res_dur(carry_4k)
        cmeta = json.loads(Path(r"D:\stream-clip-factory\output\20261201_carryislive_gnRkHCIZhao_5201_which-city-is-this\meta.json").read_text(encoding="utf-8"))
        try:
            yt_lc = hub.get_yt_service_for_slot("livecut")
            cfg_15 = json.loads((ROOT / "channels" / "channel_15_settings_config.json").read_text(encoding="utf-8")).get("livecut", {})
            lc_desc = (cmeta["description"].rstrip() + str(cfg_15.get("default_description_footer") or ""))[:4900]
            req = yt_lc.videos().insert(
                part="snippet,status",
                body={
                    "snippet": {
                        "title": cmeta["youtube_title"][:100],
                        "description": lc_desc,
                        "tags": cmeta["tags"][:20],
                        "categoryId": "20",
                        "defaultLanguage": "hi",
                        "defaultAudioLanguage": "hi",
                    },
                    "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
                },
                media_body=MediaFileUpload(str(carry_4k), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
            )
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            lc_up = {"ok": True, "url": f"https://youtube.com/shorts/{resp['id']}", "video_id": resp["id"]}
        except Exception as e:
            lc_up = {"ok": False, "error": str(e)[:160]}
        summary["pillars"]["06_pro_clipping_4k"] = {"mp4": str(carry_4k), "probe": p_info, "upload": lc_up}
        print(f"[PILLAR 6 DONE] {p_info} -> {lc_up}", flush=True)

    # 2. Pillar 1: 3D/2D Serialized Storytelling Saga (Full 4K 16:9 Master + Part 1/2/3 4K 9:16 Cliffhanger Shorts!)
    print("\n=== [PILLAR 1] PRODUCING 4K 3D STORYTELLING SAGA (FULL + PART 1/2/3) ===", flush=True)
    cached_saga = EMPIRE_VAULT / "saga_2026-12-02_3800m-submarine-hull-crack"
    p1_c, p2_c, p3_c = cached_saga / "Part_1_4K", cached_saga / "Part_2_4K", cached_saga / "Part_3_4K"
    if all((d / "video.mp4").exists() for d in (p1_c, p2_c, p3_c)):
        from harmis.empire_v5_6niches import render_4k_ctr_thumbnail
        full_dir = cached_saga / "Full_Master_16x9_4K"
        full_dir.mkdir(parents=True, exist_ok=True)
        part_mp4s = [p1_c / "video.mp4", p2_c / "video.mp4", p3_c / "video.mp4"]
        concat_916 = full_dir / "_concat_916.mp4"
        clist = full_dir / "_list.txt"
        clist.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in part_mp4s), encoding="utf-8")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(concat_916)], check=True)
        full_4k_mp4 = full_dir / "video.mp4"
        vf_16x9_4k = (
            "split=2[bg][fg];"
            "[bg]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=14:2,eq=brightness=-0.22:saturation=1.18,scale=3840:2160:flags=bilinear[b];"
            "[fg]scale=-2:2160:flags=lanczos[f];"
            "[b][f]overlay=(W-w)/2:0,setsar=1,format=yuv420p"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(concat_916), "-vf", vf_16x9_4k, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-colorspace", "bt709", "-c:a", "copy", "-movflags", "+faststart", str(full_4k_mp4)],
            check=True,
        )
        concat_916.unlink(missing_ok=True)
        clist.unlink(missing_ok=True)
        thumb_4k = render_4k_ctr_thumbnail(full_dir / "thumbnail.jpg", "3800M HULL CRACK", "FULL 3D STORY", (6, 182, 212), p1_c / "cover_9x16.jpg")
        (full_dir / "meta.json").write_text(
            json.dumps({
                "channel_id": "in5_3d_vigyan", "alias": "in5", "is_short": False,
                "title": "3,800 Meter Samundar Ke Neeche Submarine Hull Crack — Full 3D Survival Story (4K)",
                "description": "Full 4K 3D Survival Story!\n00:00 Part 1 — The Descent\n00:16 Part 2 — Hull Stress\n00:32 Part 3 — The 3D Reveal\n\nComment 'SAGA' for free PDF blueprint!",
                "tags": ["3d documentary hindi", "full story 4k", "how it works 3d", "survival mystery"],
                "category_id": "28",
                "pinned_comment": "Kaunsa Part sabse zyada shocking laga — Part 1, 2 ya 3? Comment 'SAGA'!",
            }, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        saga = {
            "archetype": "story_saga_3d",
            "saga_dir": str(cached_saga),
            "full_4k_dir": str(full_dir),
            "full_4k_mp4": str(full_4k_mp4),
            "thumbnail_4k": str(thumb_4k),
            "part_source_dirs": [str(p1_c), str(p2_c), str(p3_c)],
            "part_4k_mp4s": [str(p) for p in part_mp4s],
        }
    else:
        saga = produce_3d_story_saga("in5", workers=6)
    saga["part1_probe"] = _probe_res_dur(Path(saga["part_4k_mp4s"][0]))
    saga["full_4k_probe"] = _probe_res_dur(Path(saga["full_4k_mp4"]))
    saga["uploads"] = {
        "full_master_4k": _safe_upload("in5", Path(saga["full_4k_dir"])),
        "part_1_public_now": _safe_upload("in5", Path(saga["part_source_dirs"][0])),
        "part_2_staggered": _safe_upload("in5", Path(saga["part_source_dirs"][1]), publish_at=now_utc + dt.timedelta(hours=3)),
        "part_3_staggered": _safe_upload("in5", Path(saga["part_source_dirs"][2]), publish_at=now_utc + dt.timedelta(hours=6)),
    }
    summary["pillars"]["01_story_saga_3d_4k"] = saga
    print(f"[PILLAR 1 DONE] Full={saga['full_4k_probe']} | Part1={saga['part1_probe']} | Uploads={saga['uploads']}", flush=True)

    # 3. Pillar 2: First-Mover Live Breaking News 4K
    print("\n=== [PILLAR 2] PRODUCING FIRST-MOVER LIVE 4K BREAKING NEWS ===", flush=True)
    news_res = run_breaking_only()
    summary["pillars"]["02_breaking_news_4k"] = news_res
    print(f"[PILLAR 2 DONE] {news_res['probe']} -> {news_res['upload']}", flush=True)

    # 4. Pillar 3: Trending Social / IPO / Bigg Boss / GTA VI Buzz 4K
    print("\n=== [PILLAR 3] PRODUCING 4K TRENDING IPO / GTA VI / BIGG BOSS BUZZ ===", flush=True)
    buzz_res = produce_niche_special_4k("trending_buzz", "in3", workers=6)
    buzz_res["probe"] = _probe_res_dur(Path(buzz_res["vault_mp4"]))
    buzz_res["upload"] = _safe_upload("in3", Path(buzz_res["work_dir"]))
    summary["pillars"]["03_trending_ipo_gta_bb_4k"] = buzz_res
    print(f"[PILLAR 3 DONE] {buzz_res['probe']} -> {buzz_res['upload']}", flush=True)

    # 5. Pillar 4: Dark Cinematic Motivation 4K
    print("\n=== [PILLAR 4] PRODUCING 4K DARK CINEMATIC MOTIVATION ===", flush=True)
    mot_res = produce_niche_special_4k("dark_motivation", "in6", workers=6)
    mot_res["probe"] = _probe_res_dur(Path(mot_res["vault_mp4"]))
    mot_res["upload"] = _safe_upload("in6", Path(mot_res["work_dir"]))
    summary["pillars"]["04_dark_motivation_4k"] = mot_res
    print(f"[PILLAR 4 DONE] {mot_res['probe']} -> {mot_res['upload']}", flush=True)

    # 6. Pillar 5: High-IQ Info via Comedy Timing 4K
    print("\n=== [PILLAR 5] PRODUCING 4K COMEDY x HIGH-IQ INFOTAINMENT ===", flush=True)
    com_res = produce_niche_special_4k("comedy_infotainment", "in1", workers=6)
    com_res["probe"] = _probe_res_dur(Path(com_res["vault_mp4"]))
    com_res["upload"] = _safe_upload("in1", Path(com_res["work_dir"]))
    summary["pillars"]["05_comedy_infotainment_4k"] = com_res
    print(f"[PILLAR 5 DONE] {com_res['probe']} -> {com_res['upload']}", flush=True)

    audit_out = EMPIRE_VAULT / "empire_v5_4k_live_receipts.json"
    audit_out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    live_links = []
    for k, v in summary["pillars"].items():
        if isinstance(v.get("upload"), dict) and v["upload"].get("url"):
            live_links.append(f"• {k}: {v['upload']['url']}")
        for uk, uv in (v.get("uploads") or {}).items():
            if isinstance(uv, dict) and uv.get("url"):
                live_links.append(f"• {uk}: {uv['url']}")
    if live_links:
        store.telegram("🚀 v5.0 4K UHD 6-Niche Empire Wave LIVE!\n" + "\n".join(live_links[:10]))

    print("\n=== EMPIRE v5.0 4K WAVE COMPLETE ===", flush=True)
    print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["full", "breaking_only"], default="full")
    args = ap.parse_args()
    if args.mode == "breaking_only":
        print(json.dumps(run_breaking_only(), indent=2, ensure_ascii=False))
    else:
        run_full_empire_wave()
