"""Retention + compliance checker for yt-retention-5niche scripts.

Usage:
  python check_script.py --niche ch01_visual_curiosity --format short script.json
  python check_script.py --niche ch04_money_economics --format long script.txt --json

script.json: {"lines": ["scene 1 narration", ...], "sources": ["https://...", ...]}
script.txt : one narration line per scene (no sources -> any number fails).
Exit code 0 = PASS, 1 = FAIL, 2 = usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RULES = json.loads((Path(__file__).resolve().parent / "rules.json").read_text(encoding="utf-8"))
U = RULES["universal"]

STOPWORDS = set(
    "a an the of to in on at for and or but is are was were be been it its this that these those with from by as "
    "you your we our they their he she his her i me my what why how when where which who whom into than then so "
    "just very can will would could should about over under more most less all any some no not do does did".split()
)
LOOP_CONNECTORS = set(
    "of why how that because the to is and where when which what into for with from about as a an "
    "than like until while if so this these its their your you we they it can will".split()
)
NUMBER_RE = re.compile(
    r"(\$\s?\d|\d[\d,.]*\s?(%|percent|million|billion|trillion|k\b|m\b|bn\b)?|"
    r"\b(million|billion|trillion|percent|half|double|triple|thousand|hundred)\b)",
    re.I,
)


def words(s: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9$%'\-]+", s)


def load(path: Path) -> tuple[list[str], list[str]]:
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        lines = data.get("lines") or [s.get("narration_line", "") for s in data.get("scenes", [])]
        return [str(x).strip() for x in lines if str(x).strip()], list(data.get("sources") or [])
    return [ln.strip() for ln in path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()], []


def check(lines: list[str], sources: list[str], niche: str, fmt: str) -> dict:
    n = RULES["niches"][niche]
    fails: list[str] = []
    warns: list[str] = []
    passes: list[str] = []
    if not lines:
        return {"verdict": "FAIL", "fails": ["empty script"], "warns": [], "passes": []}

    first, last = lines[0], lines[-1]
    first_l = first.lower().strip(" \"'")
    all_words = [w for ln in lines for w in words(ln)]
    total_words = len(all_words)

    # --- Opener rules (both formats)
    bad_open = next((b for b in U["banned_openers"] if first_l.startswith(b)), None)
    fw = (words(first_l) or [""])[0].lower()
    if bad_open:
        fails.append(f"banned opener: '{bad_open}'")
    elif fw in U["banned_first_words"]:
        fails.append(f"banned first word: '{fw}'")
    else:
        passes.append("opener clean")

    # --- Ending rules (both formats)
    last_l = last.lower()
    bad_end = next((b for b in U["banned_endings"] if b in last_l), None)
    if bad_end:
        fails.append(f"banned ending phrase in last line: '{bad_end}'")

    # --- Sourcing: any number requires sources
    numeric_lines = [i + 1 for i, ln in enumerate(lines) if NUMBER_RE.search(ln)]
    if numeric_lines and not sources:
        fails.append(f"numbers in lines {numeric_lines[:8]} but sources[] is empty (Rule G)")
    elif numeric_lines:
        passes.append(f"{len(numeric_lines)} numeric lines, {len(sources)} sources listed")

    if fmt == "short":
        wps = n["shorts_words_per_sec"]
        lo, hi = n["shorts_sec"]
        est = total_words / wps
        if lo <= est <= hi:
            passes.append(f"est. duration {est:.1f}s within {lo}-{hi}s ({total_words} words @ {wps} w/s)")
        else:
            fails.append(f"est. duration {est:.1f}s outside niche window {lo}-{hi}s ({total_words} words @ {wps} w/s)")

        hook_w = words(first)
        hlo, hhi = U["hook_words"]
        if hlo <= len(hook_w) <= hhi:
            passes.append(f"hook length {len(hook_w)} words")
        elif len(hook_w) < 5 or len(hook_w) > 18:
            fails.append(f"hook length {len(hook_w)} words (target {hlo}-{hhi})")
        else:
            warns.append(f"hook length {len(hook_w)} words (target {hlo}-{hhi})")

        first12 = [w.lower() for w in all_words[: U["hook_tension_within_words"]]]
        if any(w in U["tension_words"] for w in first12):
            passes.append("tension word in first 12 words")
        else:
            warns.append("no tension/contrast word in first 12 words")

        # Loop bridge
        if re.search(r"[.!?]\s*[\"']?$", last.strip()):
            fails.append("loop: last line ends with terminal punctuation; it must flow into line 1")
        last_word = (words(last_l) or [""])[-1]
        if last_word not in LOOP_CONNECTORS:
            warns.append(f"loop: last word '{last_word}' is not a connector; read '{last} {first}' aloud")
        else:
            passes.append(f"loop connector '{last_word}' -> '{' '.join(words(first)[:4])}...'")
        hook_content = {w.lower() for w in words(first) if w.lower() not in STOPWORDS and len(w) > 3}
        tail = " ".join(lines[-2:])
        last_content = {w.lower() for w in words(tail) if w.lower() not in STOPWORDS}
        if hook_content & last_content:
            passes.append(f"loop echo word: {sorted(hook_content & last_content)[:3]}")
        else:
            warns.append("loop: last two lines repeat no distinctive hook word")

        # Beat length per line
        cmax = n["shorts_cut_sec"][1]
        long_beats = [i + 1 for i, ln in enumerate(lines) if len(words(ln)) / wps > max(cmax, 3.0)]
        if long_beats:
            warns.append(f"lines {long_beats[:8]} run >{max(cmax, 3.0)}s: add an internal visual change")
    else:
        wps_long = 2.4
        est_min = total_words / wps_long / 60
        lo, hi = n["long_min"]
        if lo <= est_min <= hi:
            passes.append(f"est. runtime {est_min:.1f} min within {lo}-{hi} min")
        else:
            warns.append(f"est. runtime {est_min:.1f} min outside niche window {lo}-{hi} min")
        early = " ".join(lines[:4]).lower()
        if "?" not in " ".join(lines[:6]) and not any(t in early for t in ("why", "how", "what", "but")):
            warns.append("no open question/curiosity loop in the first ~30s")

    return {
        "niche": niche,
        "format": fmt,
        "words": total_words,
        "verdict": "FAIL" if fails else "PASS",
        "fails": fails,
        "warns": warns,
        "passes": passes,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", type=Path)
    ap.add_argument("--niche", required=True, choices=sorted(RULES["niches"]))
    ap.add_argument("--format", required=True, choices=["short", "long"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.script.exists():
        print(f"not found: {a.script}", file=sys.stderr)
        return 2
    lines, sources = load(a.script)
    res = check(lines, sources, a.niche, a.format)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for p in res["passes"]:
            print(f"  ok    {p}")
        for w in res["warns"]:
            print(f"  WARN  {w}")
        for f in res["fails"]:
            print(f"  FAIL  {f}")
        print(f"VERDICT: {res['verdict']}" + (f" -- {res['fails'][0]}" if res["fails"] else ""))
    return 1 if res["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())

