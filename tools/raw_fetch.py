"""Fetch files from a public GitHub repo via raw.githubusercontent.com (github.com/API unreachable on this network).
Discovers files by following relative links/paths mentioned in README / SKILL.md files.
  python tools/raw_fetch.py Moh4696/cinematic-skill main <dest>"""
import re
import sys
from pathlib import Path

import requests

repo, branch, dest = sys.argv[1], sys.argv[2], Path(sys.argv[3])
BASE = f"https://raw.githubusercontent.com/{repo}/{branch}/"
seen, queue = set(), ["README.md", "install.sh", "skills/cinematic-film/SKILL.md", "SKILL.md", "LICENSE",
                      ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"]
ok = []
while queue:
    p = queue.pop(0)
    if p in seen or len(seen) > 300:
        continue
    seen.add(p)
    try:
        r = requests.get(BASE + p, timeout=30)
    except Exception as e:
        print("ERR", p, e)
        continue
    if r.status_code != 200:
        continue
    out = dest / p
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(r.content)
    ok.append(p)
    print("got", p, len(r.content))
    if p.endswith((".md", ".json", ".sh", ".py", ".txt", ".toml", ".yaml", ".yml")):
        txt = r.text
        base_dir = str(Path(p).parent).replace("\\", "/")
        base_dir = "" if base_dir == "." else base_dir + "/"
        cands = set(re.findall(r"\]\(([^)#\s]+)\)", txt))
        cands |= set(re.findall(r"[`'\"(\s]((?:\.{0,2}/)?(?:skills|scripts|references|assets|templates|examples|docs|lib|src)/[\w./-]+\.\w+)", txt))
        cands |= set(re.findall(r"[`'\"(\s]((?:scripts|references|assets|templates|examples)/[\w./-]+\.\w+)", txt))
        for c in cands:
            if c.startswith(("http", "mailto")):
                continue
            c = c.lstrip("./") if c.startswith("./") else c
            full = c if c.startswith(("skills/", "scripts/", "docs/")) and not base_dir else base_dir + c
            full = re.sub(r"[^/]+/\.\./", "", full)
            for cand in {full, c}:
                if cand not in seen:
                    queue.append(cand)
print("TOTAL", len(ok))
