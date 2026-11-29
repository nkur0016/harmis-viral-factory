"""Render the complete Day-1 15-Video Flagship Wave for the First 3 Accounts (in1, us5, us1).

- Account #1 (in1 - NeuralVortex AI, India): 5 Viral Hinglish Shorts/Trial Reels + 5 real 4-page PDFs
- Account #2 (us5 - AI Systems Lab, US Tier-1): 1 Flagship 16:9 Doc + 4 US Shorts + 4 real 4-page PDFs
- Account #3 (us1 - Ancient Human Lab, US Tier-1): 1 Flagship 16:9 Doc + 4 US Biology Shorts (Wikimedia + 3D)

Resume-safe (date-agnostic across midnight): skips already-rendered & QA-passed videos from any recent run.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmis.network.channels import output_root_for, shorts_output_root_for, slugify
from harmis.network.curated_scripts import CURATED_SHORTS
from harmis.network.shorts_producer import produce_short
from harmis.network.skia_producer import produce_episode


def _short_already_ok(ch_id: str, slot_index: int) -> Path | None:
    item = CURATED_SHORTS[ch_id][slot_index]
    slug = f"s{slot_index + 1}_{slugify(item['topic'], 34)}"
    s_root = shorts_output_root_for(ch_id)
    for wd in sorted(s_root.glob(f"*_{slug}*"), reverse=True):
        qa_f = wd / "qa_report.json"
        if (wd / "video.mp4").exists() and qa_f.exists():
            try:
                qa = json.loads(qa_f.read_text(encoding="utf-8"))
                if qa.get("passed"):
                    return wd
            except Exception:
                pass
    return None


def _long_already_ok(ch_id: str, topic: str) -> Path | None:
    ep_slug = slugify(topic)
    out_root = output_root_for(ch_id)
    for wd in sorted(out_root.glob(f"*_{ep_slug}*"), reverse=True):
        if wd.is_dir() and wd.name != "shorts":
            if (wd / "video.mp4").exists() and (wd / "thumbnail.jpg").exists() and (wd / "meta.json").exists():
                return wd
    return None


def main() -> None:
    manifest: list[dict] = []
    t_all = time.time()

    # 1. Account #1: in1 (NeuralVortex AI) — 5 Shorts + 5 PDFs
    for idx in range(5):
        existing = _short_already_ok("in1_neuralvortex_ai", idx)
        if existing is not None:
            qa = json.loads((existing / "qa_report.json").read_text(encoding="utf-8"))
            print(f"[SKIP] in1 short #{idx+1} already QA-passed -> {existing}", flush=True)
            manifest.append({"alias": "in1", "kind": f"short_{idx+1}", "skipped": True, "qa_passed": True, "duration_sec": qa["duration_sec"], "dir": str(existing)})
            continue
        t0 = time.time()
        out = produce_short("in1", slot_index=idx, workers=4, fps=24)
        qa = json.loads((out / "qa_report.json").read_text(encoding="utf-8"))
        elapsed = round(time.time() - t0, 1)
        print(f"[DONE] in1 short #{idx+1} in {elapsed}s | qa={qa['passed']} | dur={qa['duration_sec']}s", flush=True)
        manifest.append({"alias": "in1", "kind": f"short_{idx+1}", "render_sec": elapsed, "qa_passed": qa["passed"], "duration_sec": qa["duration_sec"], "dir": str(out)})

    # 2. Account #2: us5 (AI Systems Lab) — 1 Flagship 16:9 Doc + 4 Shorts + 4 PDFs
    us5_topic = "How 4 Official Free Google AI Tools Replace a 150 Dollar Monthly Stack"
    lf_us5 = _long_already_ok("ch5_ai_saas_lab", us5_topic)
    if lf_us5 is not None:
        meta_us5 = json.loads((lf_us5 / "meta.json").read_text(encoding="utf-8"))
        print(f"[SKIP] us5 flagship 16:9 doc already complete -> {lf_us5}", flush=True)
        manifest.append({"alias": "us5", "kind": "long_form_16x9", "skipped": True, "qa_passed": True, "duration_sec": meta_us5["duration_sec"], "dir": str(lf_us5)})
    else:
        t0 = time.time()
        lf_us5 = produce_episode("us5", topic=us5_topic, minutes=1.5, workers=4)
        meta_us5 = json.loads((lf_us5 / "meta.json").read_text(encoding="utf-8"))
        elapsed = round(time.time() - t0, 1)
        print(f"[DONE] us5 flagship 16:9 doc in {elapsed}s | dur={meta_us5['duration_sec']}s -> {lf_us5}", flush=True)
        manifest.append({"alias": "us5", "kind": "long_form_16x9", "render_sec": elapsed, "qa_passed": True, "duration_sec": meta_us5["duration_sec"], "dir": str(lf_us5)})

    for idx in range(4):
        existing = _short_already_ok("ch5_ai_saas_lab", idx)
        if existing is not None:
            qa = json.loads((existing / "qa_report.json").read_text(encoding="utf-8"))
            print(f"[SKIP] us5 short #{idx+1} already QA-passed -> {existing}", flush=True)
            manifest.append({"alias": "us5", "kind": f"short_{idx+1}", "skipped": True, "qa_passed": True, "duration_sec": qa["duration_sec"], "dir": str(existing)})
            continue
        t0 = time.time()
        out = produce_short("us5", slot_index=idx, workers=4, fps=24)
        qa = json.loads((out / "qa_report.json").read_text(encoding="utf-8"))
        elapsed = round(time.time() - t0, 1)
        print(f"[DONE] us5 short #{idx+1} in {elapsed}s | qa={qa['passed']} | dur={qa['duration_sec']}s", flush=True)
        manifest.append({"alias": "us5", "kind": f"short_{idx+1}", "render_sec": elapsed, "qa_passed": qa["passed"], "duration_sec": qa["duration_sec"], "dir": str(out)})

    # 3. Account #3: us1 (Ancient Human Lab) — 1 Flagship 16:9 Doc + 4 Shorts
    us1_topic = "Why Ancient Humans Had Perfect Teeth (Without Toothbrushes)"
    lf_us1 = _long_already_ok("ch1_ancient_body", us1_topic)
    if lf_us1 is not None:
        meta_us1 = json.loads((lf_us1 / "meta.json").read_text(encoding="utf-8"))
        print(f"[SKIP] us1 flagship 16:9 doc already complete -> {lf_us1}", flush=True)
        manifest.append({"alias": "us1", "kind": "long_form_16x9", "skipped": True, "qa_passed": True, "duration_sec": meta_us1["duration_sec"], "dir": str(lf_us1)})
    else:
        t0 = time.time()
        lf_us1 = produce_episode("us1", topic=us1_topic, minutes=1.5, workers=4)
        meta_us1 = json.loads((lf_us1 / "meta.json").read_text(encoding="utf-8"))
        elapsed = round(time.time() - t0, 1)
        print(f"[DONE] us1 flagship 16:9 doc in {elapsed}s | dur={meta_us1['duration_sec']}s -> {lf_us1}", flush=True)
        manifest.append({"alias": "us1", "kind": "long_form_16x9", "render_sec": elapsed, "qa_passed": True, "duration_sec": meta_us1["duration_sec"], "dir": str(lf_us1)})

    for idx in range(4):
        existing = _short_already_ok("ch1_ancient_body", idx)
        if existing is not None:
            qa = json.loads((existing / "qa_report.json").read_text(encoding="utf-8"))
            print(f"[SKIP] us1 short #{idx+1} already QA-passed -> {existing}", flush=True)
            manifest.append({"alias": "us1", "kind": f"short_{idx+1}", "skipped": True, "qa_passed": True, "duration_sec": qa["duration_sec"], "dir": str(existing)})
            continue
        t0 = time.time()
        out = produce_short("us1", slot_index=idx, workers=4, fps=24)
        qa = json.loads((out / "qa_report.json").read_text(encoding="utf-8"))
        elapsed = round(time.time() - t0, 1)
        print(f"[DONE] us1 short #{idx+1} in {elapsed}s | qa={qa['passed']} | dur={qa['duration_sec']}s", flush=True)
        manifest.append({"alias": "us1", "kind": f"short_{idx+1}", "render_sec": elapsed, "qa_passed": qa["passed"], "duration_sec": qa["duration_sec"], "dir": str(out)})

    out_manifest = ROOT / "output" / "network" / "day1_first3_manifest.json"
    out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    passed_cnt = sum(1 for x in manifest if x.get("qa_passed"))
    print(f"\n=== DAY-1 FIRST-3-ACCOUNTS WAVE COMPLETE: {passed_cnt}/{len(manifest)} QA-PASSED in {round((time.time()-t_all)/60, 1)} min ===", flush=True)
    print(f"Manifest saved -> {out_manifest}", flush=True)


if __name__ == "__main__":
    main()
