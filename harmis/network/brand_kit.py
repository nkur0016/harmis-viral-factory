"""10-Channel Brand Kit & High-CTR Thumbnail Renderer (Playwright Chromium HTML/SVG).

Generates complete setup kits for all 10 regional channels (`us1`..`us5`, `in1`..`in5`) under `channels/<ch_id>/`:
  - avatar_800x800.png   (reads cleanly even at 36px YouTube/Instagram mobile avatar size)
  - banner_2560x1440.png (YouTube 1546x423 safe-zone centered inside 2560x1440 TV canvas)
  - channel_setup.md     (Region, Monetization Format, Handle, About bio, Keywords, OAuth + IG Graph steps)
  - topics.txt           (15 curated original verifiable topics)
"""
from __future__ import annotations

import base64
import html
from pathlib import Path

from playwright.sync_api import sync_playwright

from .channels import CHANNEL_SPECS, channel_dir, ensure_topics_file, get_channel, save_registry


def _emblem_svg(ch_id: str, accent: str, highlight: str, ink: str) -> str:
    """Distinct bespoke vector emblem for each of the 10 channels."""
    if ch_id == "ch1_ancient_body":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <circle cx="120" cy="120" r="102" fill="none" stroke="{ink}" stroke-width="6" stroke-dasharray="10 6"/>
          <path d="M72 68 C92 98, 148 98, 168 68 M72 172 C92 142, 148 142, 168 172"
                fill="none" stroke="{accent}" stroke-width="14" stroke-linecap="round"/>
          <path d="M72 68 C72 120, 168 120, 168 172" fill="none" stroke="{ink}" stroke-width="12" stroke-linecap="round"/>
          <path d="M168 68 C168 120, 72 120, 72 172" fill="none" stroke="{highlight}" stroke-width="12" stroke-linecap="round"/>
          <line x1="88" y1="95" x2="152" y2="95" stroke="{ink}" stroke-width="6" stroke-linecap="round"/>
          <line x1="88" y1="145" x2="152" y2="145" stroke="{ink}" stroke-width="6" stroke-linecap="round"/>
          <circle cx="120" cy="120" r="14" fill="{accent}"/>
        </svg>"""
    if ch_id == "ch2_evidence_wall":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <rect x="34" y="46" width="84" height="106" rx="4" transform="rotate(-7 76 99)" fill="#EFE6D4" stroke="#111" stroke-width="4"/>
          <rect x="122" y="80" width="86" height="108" rx="4" transform="rotate(6 165 134)" fill="#EFE6D4" stroke="#111" stroke-width="4"/>
          <rect x="46" y="70" width="54" height="10" fill="{highlight}" transform="rotate(-7 76 99)"/>
          <rect x="134" y="106" width="58" height="10" fill="{highlight}" transform="rotate(6 165 134)"/>
          <path d="M78 58 Q126 122 164 88" fill="none" stroke="{accent}" stroke-width="9" stroke-linecap="round"/>
          <circle cx="78" cy="58" r="15" fill="{accent}" stroke="#FFF" stroke-width="3"/>
          <circle cx="164" cy="88" r="15" fill="{accent}" stroke="#FFF" stroke-width="3"/>
          <rect x="64" y="158" width="112" height="36" rx="6" fill="none" stroke="{accent}" stroke-width="6" transform="rotate(-6 120 176)"/>
          <text x="120" y="182" text-anchor="middle" font-family="Impact,Arial Black,sans-serif" font-size="22" fill="{accent}" transform="rotate(-6 120 176)">PROVEN</text>
        </svg>"""
    if ch_id == "ch3_deep_blueprint":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <circle cx="120" cy="120" r="92" fill="none" stroke="{accent}" stroke-width="4" stroke-dasharray="8 6"/>
          <path d="M52 172 L120 46 L188 172 Z" fill="none" stroke="{ink}" stroke-width="8" stroke-linejoin="round"/>
          <path d="M78 172 A42 42 0 0 1 162 172" fill="none" stroke="{accent}" stroke-width="8"/>
          <line x1="120" y1="46" x2="120" y2="172" stroke="{highlight}" stroke-width="5" stroke-dasharray="7 5"/>
          <circle cx="120" cy="46" r="11" fill="{highlight}"/>
          <circle cx="52" cy="172" r="9" fill="{accent}"/>
          <circle cx="188" cy="172" r="9" fill="{accent}"/>
          <line x1="36" y1="192" x2="204" y2="192" stroke="{accent}" stroke-width="4"/>
        </svg>"""
    if ch_id == "ch4_abyss_cosmos":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <circle cx="120" cy="120" r="94" fill="none" stroke="{accent}" stroke-width="3" opacity="0.45"/>
          <circle cx="120" cy="120" r="66" fill="none" stroke="{accent}" stroke-width="5" opacity="0.75"/>
          <ellipse cx="120" cy="120" rx="100" ry="34" transform="rotate(-24 120 120)" fill="none" stroke="{highlight}" stroke-width="7"/>
          <circle cx="120" cy="120" r="32" fill="{accent}"/>
          <circle cx="110" cy="110" r="10" fill="#080D18" opacity="0.35"/>
          <circle cx="190" cy="78" r="10" fill="{highlight}"/>
          <circle cx="54" cy="166" r="7" fill="{ink}"/>
        </svg>"""
    if ch_id == "ch5_ai_saas_lab":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <rect x="44" y="44" width="152" height="152" rx="28" fill="none" stroke="{accent}" stroke-width="10"/>
          <rect x="74" y="74" width="92" height="92" rx="16" fill="{accent}" opacity="0.2" stroke="{highlight}" stroke-width="6"/>
          <path d="M98 120 L114 136 L146 102" fill="none" stroke="{highlight}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>
          <line x1="120" y1="20" x2="120" y2="44" stroke="{highlight}" stroke-width="8" stroke-linecap="round"/>
          <line x1="120" y1="196" x2="120" y2="220" stroke="{highlight}" stroke-width="8" stroke-linecap="round"/>
          <line x1="20" y1="120" x2="44" y2="120" stroke="{highlight}" stroke-width="8" stroke-linecap="round"/>
          <line x1="196" y1="120" x2="220" y2="120" stroke="{highlight}" stroke-width="8" stroke-linecap="round"/>
        </svg>"""
    if ch_id == "in1_neuralvortex_ai":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <rect x="34" y="34" width="172" height="172" rx="34" fill="{accent}" stroke="{ink}" stroke-width="8"/>
          <path d="M132 58 L78 130 L122 130 L108 184 L166 108 L122 108 Z" fill="#FFFFFF" stroke="{ink}" stroke-width="6" stroke-linejoin="round"/>
          <circle cx="176" cy="64" r="14" fill="{highlight}" stroke="{ink}" stroke-width="5"/>
        </svg>"""
    if ch_id == "in2_cyber_shield":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <path d="M120 26 L196 58 L196 122 C196 170 162 200 120 216 C78 200 44 170 44 122 L44 58 Z"
                fill="none" stroke="{accent}" stroke-width="12" stroke-linejoin="round"/>
          <path d="M120 52 L172 74 L172 120 C172 154 148 176 120 189 C92 176 68 154 68 120 L68 74 Z"
                fill="{accent}" opacity="0.22"/>
          <rect x="110" y="78" width="20" height="58" rx="8" fill="{highlight}"/>
          <circle cx="120" cy="158" r="11" fill="{highlight}"/>
        </svg>"""
    if ch_id == "in3_paisa_blueprint":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <rect x="36" y="138" width="36" height="62" rx="8" fill="{accent}" stroke="{ink}" stroke-width="6"/>
          <rect x="92" y="102" width="36" height="98" rx="8" fill="{highlight}" stroke="{ink}" stroke-width="6"/>
          <rect x="148" y="60" width="36" height="140" rx="8" fill="{ink}" stroke="{ink}" stroke-width="6"/>
          <path d="M44 114 L106 78 L188 38" fill="none" stroke="{accent}" stroke-width="10" stroke-linecap="round"/>
          <polygon points="196,34 166,34 184,60" fill="{accent}"/>
        </svg>"""
    if ch_id == "in4_bharat_itihas":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <polygon points="120,26 206,74 206,166 120,214 34,166 34,74" fill="none" stroke="{accent}" stroke-width="8"/>
          <circle cx="120" cy="120" r="46" fill="none" stroke="{highlight}" stroke-width="7"/>
          <path d="M120 74 L120 166 M74 120 L166 120 M88 88 L152 152 M152 88 L88 152" stroke="{accent}" stroke-width="5"/>
          <circle cx="120" cy="120" r="14" fill="{highlight}"/>
        </svg>"""
    if ch_id in ("darkpsych_hi", "darkpsych_en"):
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <circle cx="120" cy="120" r="96" fill="none" stroke="{accent}" stroke-width="6" stroke-dasharray="12 8"/>
          <path d="M36 120 Q120 44 204 120 Q120 196 36 120 Z" fill="none" stroke="{ink}" stroke-width="10" stroke-linejoin="round"/>
          <circle cx="120" cy="120" r="36" fill="{accent}"/>
          <circle cx="120" cy="120" r="15" fill="{highlight}"/>
          <circle cx="132" cy="108" r="6" fill="#FFFFFF"/>
        </svg>"""
    if ch_id == "in7_smart_gadget_deals":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <rect x="44" y="64" width="152" height="124" rx="22" fill="none" stroke="{accent}" stroke-width="10"/>
          <path d="M84 64 L84 44 C84 30 156 30 156 44 L156 64" fill="none" stroke="{ink}" stroke-width="10" stroke-linecap="round"/>
          <circle cx="120" cy="126" r="34" fill="{highlight}" stroke="{ink}" stroke-width="6"/>
          <path d="M106 126 L116 136 L136 114" fill="none" stroke="{ink}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>"""
    if ch_id == "in8_ai_builder_playbook":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <rect x="34" y="46" width="172" height="148" rx="20" fill="none" stroke="{ink}" stroke-width="9"/>
          <line x1="34" y1="82" x2="206" y2="82" stroke="{ink}" stroke-width="7"/>
          <polyline points="72,114 98,138 72,162" fill="none" stroke="{accent}" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>
          <line x1="114" y1="162" x2="164" y2="162" stroke="{highlight}" stroke-width="11" stroke-linecap="round"/>
        </svg>"""
    if ch_id == "ch7_autonomous_wealth":
        return f"""
        <svg viewBox="0 0 240 240" width="240" height="240">
          <circle cx="120" cy="60" r="24" fill="{accent}"/>
          <circle cx="62" cy="168" r="22" fill="{highlight}"/>
          <circle cx="178" cy="168" r="22" fill="{highlight}"/>
          <line x1="120" y1="84" x2="68" y2="148" stroke="{ink}" stroke-width="9"/>
          <line x1="120" y1="84" x2="172" y2="148" stroke="{ink}" stroke-width="9"/>
          <line x1="84" y1="168" x2="156" y2="168" stroke="{accent}" stroke-width="7" stroke-dasharray="10 6"/>
        </svg>"""
    # in5_3d_vigyan / default
    return f"""
    <svg viewBox="0 0 240 240" width="240" height="240">
      <polygon points="120,30 198,74 198,166 120,210 42,166 42,74" fill="none" stroke="{accent}" stroke-width="8" stroke-linejoin="round"/>
      <polyline points="42,74 120,120 198,74" fill="none" stroke="{highlight}" stroke-width="8" stroke-linejoin="round"/>
      <line x1="120" y1="120" x2="120" y2="210" stroke="{highlight}" stroke-width="8"/>
      <circle cx="120" cy="120" r="18" fill="{accent}" stroke="{ink}" stroke-width="5"/>
      <circle cx="120" cy="30" r="9" fill="{ink}"/>
      <circle cx="198" cy="74" r="9" fill="{ink}"/>
      <circle cx="42" cy="74" r="9" fill="{ink}"/>
    </svg>"""


def _avatar_html(ch: dict) -> str:
    p = ch["palette"]
    emblem = _emblem_svg(ch["id"], p["accent"], p["highlight"], p["ink"])
    short = ch["name"].upper().split()
    line1 = " ".join(short[:2])
    line2 = " ".join(short[2:]) if len(short) > 2 else ch["region"]
    grid_css = (
        "background-image: linear-gradient(rgba(56,189,248,.14) 1px, transparent 1px), "
        "linear-gradient(90deg, rgba(56,189,248,.14) 1px, transparent 1px); background-size: 48px 48px;"
        if ch["look"] == "blueprint"
        else "background-image: radial-gradient(circle at 30% 25%, rgba(255,255,255,.07), transparent 62%);"
    )
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{
        width:800px; height:800px; overflow:hidden;
        background:{p['bg']}; {grid_css}
        display:flex; flex-direction:column; align-items:center; justify-content:center;
        font-family:'Impact','Arial Black','Segoe UI',sans-serif;
        position:relative;
      }}
      .ring {{
        position:absolute; inset:34px; border-radius:50%;
        border:10px solid {p['accent']}; opacity:0.9;
      }}
      .emblem {{ transform:scale(1.45); margin-bottom:44px; filter:drop-shadow(0 14px 24px rgba(0,0,0,.35)); }}
      .wordmark {{
        text-align:center; color:{p['ink']}; letter-spacing:3px; line-height:1.0;
        font-size:64px; text-shadow:0 4px 16px rgba(0,0,0,.22);
      }}
      .sub {{
        margin-top:12px; padding:8px 26px; border-radius:999px;
        background:{p['accent']}; color:#FFF; font-family:'Segoe UI',Arial,sans-serif;
        font-weight:900; font-size:26px; letter-spacing:4px;
      }}
    </style></head><body>
      <div class="ring"></div>
      <div class="emblem">{emblem}</div>
      <div class="wordmark">{html.escape(line1)}</div>
      <div class="sub">{html.escape(line2)}</div>
    </body></html>"""


def _banner_html(ch: dict) -> str:
    """2560x1440 YouTube Banner with 1546x423 centered safe zone."""
    p = ch["palette"]
    emblem = _emblem_svg(ch["id"], p["accent"], p["highlight"], p["ink"])
    kicker = (
        "DAILY DOCUMENTARIES + 4 VIRAL SHORTS"
        if ch["region"] == "US"
        else "5 DAILY VIRAL REELS · FREE PDF GUIDES"
    )
    grid_css = (
        "background-image: linear-gradient(rgba(56,189,248,.16) 2px, transparent 2px), "
        "linear-gradient(90deg, rgba(56,189,248,.16) 2px, transparent 2px); background-size: 72px 72px;"
        if ch["look"] == "blueprint"
        else "background-image: radial-gradient(circle at 22% 50%, rgba(255,255,255,.08), transparent 55%), "
             "radial-gradient(circle at 82% 50%, rgba(0,0,0,.18), transparent 55%);"
    )
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{
        width:2560px; height:1440px; overflow:hidden;
        background:{p['bg']}; {grid_css}
        display:flex; align-items:center; justify-content:center;
        font-family:'Segoe UI',Arial,sans-serif; position:relative;
      }}
      .bar-top, .bar-bot {{
        position:absolute; left:0; right:0; height:18px; background:{p['accent']};
      }}
      .bar-top {{ top:0; }} .bar-bot {{ bottom:0; }}
      .safe {{
        width:1460px; height:390px;
        display:flex; align-items:center; gap:64px;
        padding:0 54px;
        border-left:14px solid {p['accent']};
      }}
      .emblem {{ flex:0 0 240px; transform:scale(1.1); filter:drop-shadow(0 16px 26px rgba(0,0,0,.35)); }}
      .copy {{ flex:1; }}
      .kicker {{
        display:inline-block; padding:10px 22px; background:{p['highlight']}; color:#111;
        font-weight:900; font-size:26px; letter-spacing:4px; border-radius:6px; margin-bottom:20px;
      }}
      .title {{
        font-family:'Impact','Arial Black',sans-serif;
        font-size:112px; line-height:0.96; color:{p['ink']}; letter-spacing:3px;
      }}
      .tag {{
        margin-top:20px; font-size:32px; font-weight:700; color:{p['muted']}; letter-spacing:2.5px;
      }}
    </style></head><body>
      <div class="bar-top"></div>
      <div class="safe">
        <div class="emblem">{emblem}</div>
        <div class="copy">
          <div class="kicker">{html.escape(kicker)}</div>
          <div class="title">{html.escape(ch['name'].upper())}</div>
          <div class="tag">{html.escape(ch['tagline'])}</div>
        </div>
      </div>
      <div class="bar-bot"></div>
    </body></html>"""


def _setup_markdown(ch: dict) -> str:
    slots_str = ", ".join(ch["publish_slots_local"])
    fmt_desc = (
        f"**US Hybrid (5 videos/day):** 1 Flagship Long-Form ({int(ch['long_minutes'])} min) + 4 Staggered Shorts/Reels"
        if ch["long_per_day"]
        else "**India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM"
    )
    return f"""# Slot {ch['slot']:02d} ({ch['region']} · `{ch['alias']}`) Setup Pack — {ch['name']}

- **Region / Timezone:** `{ch['region']}` (`{ch['timezone']}`)
- **Daily Schedule ({slots_str} local):** {fmt_desc}
- **Skill Engine Stack:** `{', '.join(ch['skills'])}` (Short Style: `{ch['short_style']}`, Look: `{ch['look']}`)
- **Auto-DM Keyword:** `{ch['dm_keyword']}` (PDF Lead Magnet: `{ch['pdf_guide']}`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`{ch['alias']}`**.
2. Create/rename channel to **`{ch['name']}`** (Handles: `{', '.join(ch['handles'])}`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
{ch['about']}
```

## 3. Channel Keywords
```text
{', '.join(ch['keywords'])}
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\\GAMES\\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth {ch['alias']}

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig {ch['alias']}
```
Isolated token paths: `secrets/yt_{ch['id']}.json` and `secrets/ig_{ch['id']}.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily {ch['alias']} --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily {ch['alias']}
```
"""


def build_all_brand_kits() -> list[Path]:
    """Generate avatar, banner, setup guide, and topic queue for all 10 regional channels."""
    save_registry()
    written: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page()
        for ch in CHANNEL_SPECS:
            cdir = channel_dir(ch["id"])
            ensure_topics_file(ch["id"])

            av = cdir / "avatar_800x800.png"
            page.set_viewport_size({"width": 800, "height": 800})
            page.set_content(_avatar_html(ch))
            page.screenshot(path=str(av), type="png")
            written.append(av)

            bn = cdir / "banner_2560x1440.png"
            page.set_viewport_size({"width": 2560, "height": 1440})
            page.set_content(_banner_html(ch))
            page.screenshot(path=str(bn), type="png")
            written.append(bn)

            md = cdir / "channel_setup.md"
            md.write_text(_setup_markdown(ch), encoding="utf-8")
            written.append(md)
            print(f"[brand_kit] Slot {ch['slot']:02d} ({ch['region']}/{ch['alias']}) {ch['name']} -> {cdir}")
        browser.close()
    return written


def _clean_thumb_lines(headline_lines: list[str] | str) -> list[str]:
    """Build 2-3 punchy whole-word thumbnail lines without truncating or dangling stopwords."""
    if isinstance(headline_lines, (list, tuple)):
        explicit = [str(x).replace("<", "").replace(">", "").strip().upper() for x in headline_lines if str(x).strip()]
        if 2 <= len(explicit) <= 3 and all(len(x) <= 16 for x in explicit):
            return explicit

    raw = [str(x).replace("<", "").replace(">", "").strip() for x in (headline_lines if isinstance(headline_lines, (list, tuple)) else [headline_lines]) if str(x).strip()]
    words = " ".join(raw).upper().split()[:6]
    if not words:
        return ["INSIDE", "THE SECRET"]
    stop = {"THE", "A", "AN", "YOUR", "MY", "TO", "OF", "IN", "ON", "FOR", "WITH", "AND", "WHY"}
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= 14 or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= 2:
                lines.append(cur[:16])
                cur = ""
                break
    if cur and len(lines) < 3:
        lines.append(cur[:16])
    # Never leave a dangling lone stopword on the final line
    if len(lines) >= 2 and lines[-1] in stop:
        lines.pop()
    return lines[:3] or ["INSIDE", "THE SECRET"]


def _ensure_cinema_hero_still(ch_id: str, out_dir: Path) -> Path | None:
    """Render a 1280x720 PBR Blender 3D hero still when available, falling back to cinema_3d_engine."""
    try:
        from . import cinema_visuals

        ch = get_channel(ch_id)
        pal = ch.get("palette") or {}
        blender_jpg = out_dir / "_thumb_3d_bg.jpg"
        res = cinema_visuals.render_blender_hero_still(
            blender_jpg,
            preset=cinema_visuals.preset_for_channel(ch),
            accent_hex=pal.get("accent", "#EF4444"),
            secondary_hex=pal.get("highlight", "#38BDF8"),
            vertical=False,
        )
        if res is not None and res.exists() and res.stat().st_size > 12_000:
            return res
    except Exception as exc:
        print(f"[brand_kit] Blender 3D still fallback ({str(exc)[:90]})", flush=True)

    tools_dir = Path(r"d:\master_studio\tools")
    if not (tools_dir / "cinema_3d_engine.py").exists():
        return None
    try:
        import sys as _sys
        if str(tools_dir) not in _sys.path:
            _sys.path.insert(0, str(tools_dir))
        from cinema_3d_engine import channel_to_scene_type, render_3d_still

        hero_png = out_dir / "_thumb_3d_hero.png"
        render_3d_still(channel_to_scene_type(ch_id), hero_png, width=1280, height=720, camera_angle=1, hero_right_bias=True)
        if hero_png.exists() and hero_png.stat().st_size > 15_000:
            return hero_png
    except Exception as exc:
        print(f"[brand_kit] 3D hero thumbnail render fallback ({str(exc)[:100]})", flush=True)
    return None


def render_episode_thumbnail(
    out_path: Path,
    ch_id: str,
    headline_lines: list[str],
    stat_badge: str,
    sub_stamp: str = "",
    photo_path: Path | None = None,
) -> Path:
    """Render a crisp 1280x720 full-bleed 1M-CTR Blender 3D cinema thumbnail (zero Polaroid clutter / zero truncated text)."""
    ch = get_channel(ch_id)
    p = ch["palette"]
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    clean_lines = _clean_thumb_lines(headline_lines)
    try:
        import os as _os
        from .blender_cinema_engine import find_blender_exe, render_blender_3d_thumbnail

        if _os.getenv("USE_BLENDER_3D", "1").strip() != "0" and find_blender_exe() is not None:
            raw_hero = (
                Path(photo_path)
                if (photo_path and Path(photo_path).exists() and "blender" in Path(photo_path).name.lower())
                else None
            )
            return render_blender_3d_thumbnail(
                out_path=out_path,
                ch=ch,
                thumb_words=clean_lines,
                stat_badge=stat_badge or ch["name"],
                raw_hero_png=raw_hero,
            )
    except Exception as _bl_exc:
        print(f"[brand_kit] Blender 3D thumbnail fallback ({str(_bl_exc)[:90]})", flush=True)

    hero_src = Path(photo_path) if (photo_path and Path(photo_path).exists()) else None
    temp_3d_created = False
    if hero_src is None:
        hero_src = _ensure_cinema_hero_still(ch["id"], out_path.parent)
        temp_3d_created = hero_src is not None

    if hero_src and hero_src.exists():
        b64 = base64.b64encode(hero_src.read_bytes()).decode("ascii")
        ext = hero_src.suffix.lstrip(".").lower()
        mime = "jpeg" if ext in ("jpg", "jpeg") else "png"
        bg_media_html = f'<img class="bg-hero" src="data:image/{mime};base64,{b64}" />'
    else:
        bg_media_html = f'<div class="bg-fallback" style="background:radial-gradient(circle at 72% 45%, {p["accent"]}44 0%, {p["bg"]} 72%);"></div>'

    hl_html = "".join(
        f'<div class="hl {"hl-accent" if i == len(clean_lines) - 1 else ""}">{html.escape(ln)}</div>'
        for i, ln in enumerate(clean_lines)
    )
    badge_clean = str(stat_badge or "").strip().upper()
    ch_name_up = str(ch.get("name") or "").strip().upper()
    badge_html = (
        f'<div class="badge">{html.escape(badge_clean[:18])}</div>'
        if badge_clean and len(badge_clean) <= 18 and badge_clean != ch_name_up
        else ""
    )

    html_doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{
        width:1280px; height:720px; overflow:hidden;
        background:#070B14;
        display:flex; align-items:center;
        padding:52px 68px;
        font-family:'Impact','Arial Black','Segoe UI',sans-serif;
        position:relative;
      }}
      .bg-hero {{
        position:absolute; inset:0; width:100%; height:100%;
        object-fit:cover; object-position:center;
        filter:contrast(1.16) saturate(1.20) brightness(1.04);
        z-index:0;
      }}
      .bg-fallback {{ position:absolute; inset:0; z-index:0; }}
      .scrim {{
        position:absolute; inset:0; z-index:1;
        background:linear-gradient(90deg, rgba(6,10,18,0.90) 0%, rgba(6,10,18,0.68) 46%, rgba(6,10,18,0.12) 78%, rgba(6,10,18,0.02) 100%);
      }}
      .left {{ max-width:740px; z-index:2; display:flex; flex-direction:column; gap:14px; }}
      .badge {{
        align-self:flex-start;
        background:{p['accent']}; color:#FFFFFF;
        font-family:'Segoe UI',Arial,sans-serif; font-weight:900;
        font-size:24px; letter-spacing:2.5px; padding:9px 20px; border-radius:8px;
        margin-bottom:8px; box-shadow:0 8px 24px rgba(0,0,0,.55);
      }}
      .hl {{
        font-size:112px; line-height:0.95; color:#FFFFFF; letter-spacing:1.5px;
        -webkit-text-stroke:3px rgba(0,0,0,0.65);
        text-shadow:0 10px 28px rgba(0,0,0,0.82);
        white-space:nowrap;
      }}
      .hl-accent {{
        color:{p['highlight']};
      }}
    </style></head><body>
      {bg_media_html}
      <div class="scrim"></div>
      <div class="left">
        {badge_html}
        {hl_html}
      </div>
    </body></html>"""

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.set_content(html_doc, wait_until="domcontentloaded", timeout=90000)
            page.screenshot(path=str(out_path), type="jpeg", quality=93, animations="disabled", timeout=90000)
            browser.close()
    except Exception as exc:
        print(f"[brand_kit] Playwright thumbnail timed out ({exc}); rendering native Skia full-bleed 1280x720 thumbnail", flush=True)
        import skia

        def _rgb(hx: str):
            h = hx.lstrip("#")
            return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)

        surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(1280, 720, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        c = surf.getCanvas()
        c.clear(skia.Color(8, 12, 20, 255))
        if hero_src and hero_src.exists():
            try:
                simg = skia.Image.open(str(hero_src))
                c.drawImageRect(simg, skia.Rect.MakeXYWH(0, 0, 1280, 720))
            except Exception:
                pass
        shader = skia.GradientShader.MakeLinear(
            points=[(0.0, 360.0), (960.0, 360.0)],
            colors=[skia.Color(6, 10, 18, 228), skia.Color(6, 10, 18, 20)],
        )
        c.drawRect(skia.Rect.MakeWH(1280, 720), skia.Paint(Shader=shader))
        fm = skia.FontMgr.RefDefault()
        tf_b = fm.matchFamilyStyle("Impact", skia.FontStyle.Bold()) or fm.legacyMakeTypeface("Arial", skia.FontStyle.Bold())
        tf_s = fm.matchFamilyStyle("Segoe UI", skia.FontStyle.Bold()) or tf_b
        if badge_clean and len(badge_clean) <= 18:
            f_bdg = skia.Font(tf_s, 24)
            bw = f_bdg.measureText(badge_clean) + 40
            c.drawRoundRect(skia.Rect.MakeXYWH(68, 128, bw, 46), 8, 8, skia.Paint(Color=_rgb(p["accent"]), AntiAlias=True))
            c.drawString(badge_clean, 88, 160, f_bdg, skia.Paint(Color=skia.Color(255, 255, 255, 255), AntiAlias=True))
        f_hl = skia.Font(tf_b, 104)
        hy = 272.0
        stroke_p = skia.Paint(Color=skia.Color(0, 0, 0, 190), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=8.0)
        for i, ln in enumerate(clean_lines):
            col = _rgb(p["highlight"]) if i == len(clean_lines) - 1 else skia.Color(255, 255, 255, 255)
            c.drawString(ln, 68, hy, f_hl, stroke_p)
            c.drawString(ln, 68, hy, f_hl, skia.Paint(Color=col, AntiAlias=True))
            hy += 112.0
        surf.makeImageSnapshot().save(str(out_path), skia.kJPEG, 93)
    return out_path
