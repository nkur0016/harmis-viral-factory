#!/usr/bin/env python3
"""Import a custom user-pasted 100-topic markdown/text file into `config/mass_curiosity_100_topics.json`."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

VF_ROOT = Path(__file__).resolve().parent.parent
CORE_ROOT = Path("/home/antigravity/nkur0016/harmis-autonomous-core")


def _parse_topics_text(text: str) -> tuple[list[str], list[str]]:
    us_titles: list[str] = []
    in_titles: list[str] = []
    cur_channel = "us"
    for raw_ln in text.splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        low = ln.lower()
        if "channel 2" in low or "neuralvortex" in low or "hinglish" in low:
            cur_channel = "in"
            continue
        if "channel 1" in low or "ancienthuman" in low or "us english" in low:
            cur_channel = "us"
            continue
        if low.startswith(("bucket ", "#", "---")):
            continue
        m = re.match(r"^(?:\d{1,3}[.)]\s*|[-*]\s+)(.+)$", ln)
        if m:
            title = m.group(1).strip()
            title = re.sub(r"\s*[\(\[].*?[\)\]]\s*$", "", title).strip()
            if len(title) >= 12:
                if cur_channel == "in":
                    in_titles.append(title)
                else:
                    us_titles.append(title)
    return us_titles, in_titles


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input_file", type=Path, help="Path to user custom 100-topic markdown/text file")
    args = ap.parse_args()

    text = args.input_file.read_text(encoding="utf-8")
    us_titles, in_titles = _parse_topics_text(text)
    if not us_titles and not in_titles:
        raise SystemExit("No numbered topics parsed from input file.")

    cfg_path = VF_ROOT / "config" / "mass_curiosity_100_topics.json"
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    sys.path.insert(0, str(CORE_ROOT))
    from engine.script_architect import BreakoutScriptArchitect

    arch = BreakoutScriptArchitect()
    us_idx = 0
    in_idx = 0
    for rec in data.get("topics", []):
        is_hi = rec.get("target_channel_id") == "UC1KiVEq_2by7V091FpUNBbA"
        if not is_hi and us_idx < len(us_titles):
            new_t = us_titles[us_idx][:54].strip()
            us_idx += 1
        elif is_hi and in_idx < len(in_titles):
            new_t = in_titles[in_idx][:54].strip()
            in_idx += 1
        else:
            continue
        pkg = arch.build_package({
            "item_id": rec["item_id"],
            "target_channel_id": rec["target_channel_id"],
            "niche": rec["niche"],
            "format": "short",
            "topic": new_t,
            "sources": rec["sources"],
        })
        rec["title"] = pkg["title"]
        rec["lines"] = pkg["lines"]
        rec["description"] = pkg["description"]
        rec["pinned_comment"] = pkg["packaging"]["pinned_comment"]
        rec["physical_visual_object"]["object_name"] = new_t
        rec["physical_visual_object"]["wikimedia_queries"] = [new_t, rec["physical_visual_object"]["wikimedia_queries"][0]]

    out_txt = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    cfg_path.write_text(out_txt, encoding="utf-8")
    shutil.copy2(cfg_path, CORE_ROOT / "config" / "mass_curiosity_100_topics.json")
    print(f"IMPORTED custom titles cleanly: us={us_idx}, in={in_idx}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
