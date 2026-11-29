"""Build a lead-magnet guide (HTML -> PDF + tall PNG) from a simple JSON spec.
spec = {"slug","title","subtitle","pages":[{"title","cards":[{"h","p","pill","tone"}], "steps":[...]}]}"""
import html as H
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "site" / "guides" / "github-student-pack.html").read_text(encoding="utf-8").split("<style>")[1].split("</style>")[0]


def build(spec: dict) -> Path:
    e = H.escape
    parts = [f'<div class="page"><span class="tag">FREE GUIDE · @neuralvortex_ai</span><h1>{e(spec["title"])}</h1>'
             f'<div class="sub">{e(spec.get("subtitle", ""))}</div>']
    for i, pg in enumerate(spec["pages"]):
        if i > 0:
            parts.append('<div class="page">')
        parts.append(f'<h2>{e(pg["title"])}</h2>')
        for c in pg.get("cards", []):
            pill = f'<span class="pill {c.get("tone", "g")}">{e(c["pill"])}</span>' if c.get("pill") else ""
            parts.append(f'<div class="card"><b>{e(c["h"])}</b>{pill}<p>{e(c.get("p", ""))}</p></div>')
        if pg.get("steps"):
            parts.append("<ol>" + "".join(f"<li>{e(s)}</li>" for s in pg["steps"]) + "</ol>")
        if pg.get("foot"):
            parts.append(f'<div class="foot">{e(pg["foot"])}</div>')
        parts.append("</div>")
    doc = f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{"".join(parts)}</body></html>'
    out = ROOT / "site" / "guides" / f'{spec["slug"]}.html'
    out.write_text(doc, encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "tools" / "html_to_guide.py"), str(out)], check=True)
    return out.with_suffix(".png")


if __name__ == "__main__":
    print(build(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))))
