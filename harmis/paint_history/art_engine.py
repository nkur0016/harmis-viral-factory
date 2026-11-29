"""V3 @MackExplains7 Forensic-Matched Visual Compositor & Thumbnail Engine (Playwright + Textured SVG).

Implements all 18 visual beats dissected from @MackExplains7's 1.7M-view #1 hit (C27Dd23jZzA)
and 97K-view breakout (37az4NUJgqQ):
  - Tight reaction close-ups (smirking chin-stroke + thought bubble, blissful arms-wide + joy squiggles,
    head-shake stop-palm + double motion arcs, squinting smoke-tears)
  - Textured slate-blue & olive striding shots (exact final_step_156.png look)
  - Night campfire with rising smoke, solitary sunset, bedroom wakeup, smoke inhale w/ burst header
  - Stark #FFFFFF graphic beats: red-X comedy gags, dotted '?' mystery timeline, 18-icon scale timeline,
    annotated in-world arrow callouts ('SUSTAINED' / 'DELIBERATE' / 'CONTAINED'), world map, chalkboard
"""
import html
from pathlib import Path
from typing import Any

from . import paint_svg as svg

W, H = 1920, 1080
THUMB_W, THUMB_H = 1280, 720
INK = svg.INK


def _esc(text: Any) -> str:
    return html.escape(str(text or "").strip())


PAGE_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px; height: 1080px; overflow: hidden;
    font-family: 'Comic Sans MS', 'Comic Neue', 'Segoe Print', 'DejaVu Sans', cursive, sans-serif;
    background: #ffffff; color: #141414;
  }
  .hand { font-family: 'Comic Sans MS', 'Comic Neue', 'Segoe Print', 'DejaVu Sans', cursive, sans-serif; }
  .bold-hand { font-family: 'Arial Rounded MT Bold', 'Trebuchet MS', 'Comic Sans MS', 'Comic Neue', 'DejaVu Sans', sans-serif; font-weight: 900; }
"""


def _wrap(body_svg: str, bg: str = "#ffffff", textured: bool = True) -> str:
    overlay = svg.paper_overlay(textured=textured, brand_letter="H")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{PAGE_CSS}
      body {{ background:{bg}; }}
    </style></head><body>{svg.defs_block()}
    <svg width="1920" height="1080" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
      <rect width="1920" height="1080" fill="{bg}"/>
      {body_svg}
      {overlay}
    </svg></body></html>"""


# ---------------------------------------------------------------------------
# 1. closeup_reaction — Tight head-and-shoulders close-up (@MackExplains7 0:09, 0:24, 0:28, 37az 0:16)
# ---------------------------------------------------------------------------
def _scene_closeup_reaction(p: dict[str, Any]) -> str:
    bg = p.get("bg", "#ffffff")
    textured = bg != "#ffffff"
    pose = p.get("pose", "chin_stroke")
    expr = p.get("expr", "smirk")
    hair = p.get("hair", "shaggy")
    style = p.get("style", "caveman")
    motion = p.get("motion", "")
    bubble = _esc(p.get("bubble", ""))
    prop = p.get("prop", "")
    cross_out = bool(p.get("cross_out", True))
    label = _esc(p.get("label", ""))

    char_x = 680 if (bubble or prop) else 960
    char_el = svg.mack_char(
        char_x, 1280, scale=2.75, pose=pose, expr=expr,
        hair=hair, style=style, motion=motion, look="right" if (bubble or prop) else "center",
    )

    right_el = ""
    if bubble:
        # Wrap short bubble text cleanly into 1-2 lines
        words = bubble.split()
        mid = max(1, len(words) // 2) if len(bubble) > 18 else len(words)
        l1 = " ".join(words[:mid])
        l2 = " ".join(words[mid:])
        txt_y = -18 if l2 else 14
        right_el = f"""
        <g transform="translate(1360,360)" filter="url(#paint)">
          <path d="M-330,60 Q-380,35 -360,-45 Q-340,-135 -215,-135 Q-145,-205 0,-185 Q135,-215 235,-135
                   Q365,-140 390,-45 Q415,50 325,95 Q220,135 85,112 Q-35,145 -165,110 Q-285,125 -330,60 Z"
                fill="#ffffff" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
          <circle cx="-325" cy="135" r="24" fill="#ffffff" stroke="{INK}" stroke-width="5"/>
          <circle cx="-375" cy="188" r="14" fill="#ffffff" stroke="{INK}" stroke-width="4.5"/>
          <text x="10" y="{txt_y}" text-anchor="middle" class="bold-hand" font-size="56" fill="{INK}">{l1}</text>
          {f'<text x="10" y="54" text-anchor="middle" class="bold-hand" font-size="56" fill="{INK}">{l2}</text>' if l2 else ''}
        </g>"""
    elif prop:
        right_el = (
            svg.prop_svg(prop, 1410, 495, scale=2.05, cross_out=cross_out)
            + (f'<text x="1410" y="810" text-anchor="middle" class="bold-hand" font-size="68" fill="{INK}">{label}</text>' if label else "")
        )
    elif label:
        right_el = f'<text x="960" y="155" text-anchor="middle" class="bold-hand" font-size="88" fill="{INK}">{label}</text>'

    return _wrap(char_el + right_el, bg=bg, textured=textured)


# ---------------------------------------------------------------------------
# 2. action_stride — Exact final_step_156.png textured slate sky + olive ground + striding char + floating prop
# ---------------------------------------------------------------------------
def _scene_action_stride(p: dict[str, Any]) -> str:
    sky = p.get("sky", "#8ca2ab")
    ground = p.get("ground", "#7a7838")
    prop = p.get("prop", "grid_map")
    pose = p.get("pose", "striding")
    expr = p.get("expr", "determined")
    hair = p.get("hair", "bald")
    style = p.get("style", "modern")
    cross_out = bool(p.get("cross_out", False))
    label = _esc(p.get("label", ""))

    bg_el = f"""
      <rect width="1920" height="645" fill="{sky}"/>
      <path d="M-20,645 Q480,625 960,648 Q1440,665 1940,636 L1940,1095 L-20,1095 Z"
            fill="{ground}" stroke="{INK}" stroke-width="5.5" filter="url(#paint)"/>
    """
    char_el = svg.mack_char(825, 925, scale=2.05, pose=pose, expr=expr, hair=hair, style=style, look="right")
    prop_el = svg.prop_svg(prop, 1295, 365, scale=1.55, cross_out=cross_out) if prop else ""
    lbl_el = f'<text x="1295" y="590" text-anchor="middle" class="bold-hand" font-size="56" fill="{INK}">{label}</text>' if label else ""
    return _wrap(bg_el + char_el + prop_el + lbl_el, bg=sky, textured=True)


# ---------------------------------------------------------------------------
# 3. campfire_night — Exact @MackExplains7 0:00 dark navy sky, acacias, campfire w/ rising white smoke, 3 cavemen
# ---------------------------------------------------------------------------
def _scene_campfire_night(p: dict[str, Any]) -> str:
    stars = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="{r}" fill="#fef9c3" opacity="0.85"/>'
        for sx, sy, r in ((190, 120, 4), (440, 82, 3.5), (780, 145, 3), (1180, 92, 4), (1510, 140, 3.5), (1760, 88, 4))
    )
    bg_el = f"""
      <rect width="1920" height="610" fill="#132036"/>
      {stars}
      <path d="M1610,105 A54,54 0 1,0 1648,188 A42,42 0 1,1 1610,105 Z" fill="#fef08a"/>
      {svg.acacia_tree(240, 620, 1.35, silhouette=True)}
      {svg.acacia_tree(1690, 615, 1.4, silhouette=True)}
      <path d="M-20,610 Q480,585 960,615 Q1440,590 1940,612 L1940,1095 L-20,1095 Z"
            fill="#8c7355" stroke="{INK}" stroke-width="5"/>
      <ellipse cx="960" cy="915" rx="460" ry="115" fill="#d97706" opacity="0.22"/>
    """
    fire = svg.campfire(960, 895, scale=1.55, smoke=True, smoke_color="#f3f4f6")
    c1 = svg.mack_char(615, 920, scale=1.45, pose="sitting", expr=p.get("expr_left", "curious_up"), hair="shaggy", style="caveman", look="right")
    c2 = svg.mack_char(1305, 920, scale=1.45, pose="sitting", expr=p.get("expr_right", "peaceful"), hair="shaggy", style="caveman", flip=True, look="right")
    c3 = svg.mack_char(430, 835, scale=1.22, pose="standing", expr="curious_up", hair="shaggy", style="caveman", look="right")
    lbl = _esc(p.get("label", ""))
    lbl_el = f'<text x="960" y="135" text-anchor="middle" class="bold-hand" font-size="82" fill="#fef08a" stroke="{INK}" stroke-width="4" paint-order="stroke fill">{lbl}</text>' if lbl else ""
    return _wrap(bg_el + c3 + fire + c1 + c2 + lbl_el, bg="#132036", textured=True)


# ---------------------------------------------------------------------------
# 4. smoke_inhale — Exact @MackExplains7 0:15 & 0:35 warm tan backdrop + kneeling/sitting caveman + curling smoke + optional burst header
# ---------------------------------------------------------------------------
def _scene_smoke_inhale(p: dict[str, Any]) -> str:
    header = _esc(p.get("header", "")).upper()
    pose = p.get("pose", "sitting_smoke")
    expr = p.get("expr", "squint_smoke")

    bg_el = f"""
      <rect width="1920" height="770" fill="#d6be96"/>
      <rect x="-10" y="765" width="1940" height="325" fill="#9e9b94" stroke="{INK}" stroke-width="5"/>
    """
    # Thick black-outlined curling smoke from right campfire directly into caveman's face!
    smoke_curl = f"""
      <g filter="url(#paint)">
        <path d="M1325,735 Q1235,615 1135,635 Q1025,655 965,545 Q915,470 815,515"
              fill="none" stroke="{INK}" stroke-width="46" stroke-linecap="round"/>
        <path d="M1325,735 Q1235,615 1135,635 Q1025,655 965,545 Q915,470 815,515"
              fill="none" stroke="#967e68" stroke-width="34" stroke-linecap="round"/>
        <path d="M1360,715 Q1410,555 1295,445 Q1210,360 1280,255"
              fill="none" stroke="#b5a391" stroke-width="24" stroke-linecap="round" opacity="0.65"/>
      </g>
    """
    fire = svg.campfire(1345, 865, scale=1.55)
    char = svg.mack_char(675, 925, scale=1.88, pose=pose, expr=expr, hair="shaggy", style="caveman", look="right")

    hdr_el = ""
    if header:
        hdr_el = f"""
        <g transform="translate(960,165)">
          <path d="M-380,-15 L-420,-42 M0,-76 L0,-118 M380,-15 L420,-42" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>
          <text x="0" y="15" text-anchor="middle" class="bold-hand" font-size="108" fill="{INK}">{header}</text>
        </g>"""
    return _wrap(bg_el + smoke_curl + fire + char + hdr_el, bg="#d6be96", textured=True)


# ---------------------------------------------------------------------------
# 5. sunset_solitary — Exact @MackExplains7 0:02 solitary caveman watching setting sun
# ---------------------------------------------------------------------------
def _scene_sunset_solitary(p: dict[str, Any]) -> str:
    bg_el = f"""
      <rect width="1920" height="690" fill="#d9a87e"/>
      <circle cx="1445" cy="675" r="195" fill="#f97316" stroke="{INK}" stroke-width="5.5" filter="url(#paint)"/>
      <circle cx="1445" cy="675" r="135" fill="#fbbf24"/>
      <rect x="-10" y="685" width="1940" height="405" fill="#8f897e" stroke="{INK}" stroke-width="5"/>
    """
    char = svg.mack_char(
        565, 935, scale=1.85,
        pose=p.get("pose", "standing"),
        expr=p.get("expr", "curious_up"),
        hair=p.get("hair", "shaggy"),
        style=p.get("style", "caveman"),
        look="right",
    )
    return _wrap(bg_el + char, bg="#d9a87e", textured=True)


# ---------------------------------------------------------------------------
# 6. bedroom_wakeup — Exact 37az4NUJgqQ 0:02 waking beside gray bed + crossed-out phone & alarm
# ---------------------------------------------------------------------------
def _scene_bedroom_wakeup(p: dict[str, Any]) -> str:
    bg_el = f"""
      <rect width="1920" height="745" fill="#859ba8"/>
      <rect x="-10" y="745" width="1940" height="345" fill="#706b5c" stroke="{INK}" stroke-width="5"/>
      <!-- Simple hand-drawn dark gray bed on left -->
      <g transform="translate(360,765)" filter="url(#paint)">
        <rect x="-260" y="-120" width="520" height="115" rx="10" fill="#525a63" stroke="{INK}" stroke-width="5"/>
        <rect x="-260" y="-215" width="38" height="260" rx="6" fill="#3f464e" stroke="{INK}" stroke-width="5"/>
        <rect x="222" y="-120" width="38" height="165" rx="6" fill="#3f464e" stroke="{INK}" stroke-width="5"/>
        <ellipse cx="-165" cy="-138" rx="76" ry="30" fill="#e5e7eb" stroke="{INK}" stroke-width="4.5"/>
      </g>
    """
    char = svg.mack_char(865, 945, scale=1.85, pose="standing", expr=p.get("expr", "tired_bags"), hair=p.get("hair", "bald"), style="modern", look="right")
    p1 = svg.prop_svg("smartphone", 1365, 340, scale=1.28, cross_out=True)
    p2 = svg.prop_svg("alarm_clock", 1635, 340, scale=1.28, cross_out=True)
    return _wrap(bg_el + char + p1 + p2, bg="#859ba8", textured=True)


# ---------------------------------------------------------------------------
# 7. dotted_mystery — Exact @MackExplains7 0:17 "SOMEWHERE. SOME POINT." dotted '?' mystery timeline
# ---------------------------------------------------------------------------
def _scene_dotted_mystery(p: dict[str, Any]) -> str:
    label = _esc(p.get("label", "SOMEWHERE. SOME POINT.")).upper()
    left_lbl = _esc(p.get("left_label", "50,000 BC"))
    right_lbl = _esc(p.get("right_label", "TODAY"))
    body = f"""
      <line x1="250" y1="640" x2="1670" y2="640" stroke="{INK}" stroke-width="6" stroke-dasharray="18 14"/>
      {svg.mack_char(310, 625, scale=0.95, pose="standing", expr="curious_up", hair="shaggy", style="caveman")}
      <text x="310" y="715" text-anchor="middle" class="bold-hand" font-size="44" fill="{INK}">{left_lbl}</text>
      {svg.mack_char(1610, 625, scale=0.95, pose="standing", expr="curious_up", hair="bald", style="modern", flip=True)}
      <text x="1610" y="715" text-anchor="middle" class="bold-hand" font-size="44" fill="{INK}">{right_lbl}</text>
      <!-- Center giant dotted mystery circle + '?' -->
      <circle cx="960" cy="495" r="175" fill="#fffdf5" stroke="{INK}" stroke-width="7" stroke-dasharray="18 14" filter="url(#paint)"/>
      <text x="960" y="565" text-anchor="middle" class="bold-hand" font-size="225" fill="#dc2626" stroke="{INK}" stroke-width="5" paint-order="stroke fill">?</text>
      <text x="960" y="855" text-anchor="middle" class="bold-hand" font-size="84" fill="{INK}">{label}</text>
    """
    return _wrap(body, bg="#ffffff", textured=False)


# ---------------------------------------------------------------------------
# 8. scale_timeline — Exact @MackExplains7 0:40 & 1:08 bracket + 16 repeating mini-icons!
# ---------------------------------------------------------------------------
def _scene_scale_timeline(p: dict[str, Any]) -> str:
    title = _esc(p.get("title", "A VERY. VERY. LONG TIME.")).upper()
    start_lbl = _esc(p.get("start_label", "1,000,000 YEARS AGO")).upper()
    end_lbl = _esc(p.get("end_label", "TODAY")).upper()
    motif = str(p.get("motif", "flame")).lower()

    def _mini_icon(mx: float, my: float) -> str:
        if motif == "skull":
            return f'<g transform="translate({mx},{my})"><circle cx="0" cy="-12" r="14" fill="#f5f5f4" stroke="{INK}" stroke-width="3"/><circle cx="-5" cy="-14" r="2.8" fill="{INK}"/><circle cx="5" cy="-14" r="2.8" fill="{INK}"/></g>'
        if motif == "smoke":
            return f'<path d="M{mx},{my + 10} Q{mx - 10},{my - 14} {mx + 6},{my - 36} Q{mx + 14},{my - 54} {mx - 4},{my - 74}" fill="none" stroke="#6b7280" stroke-width="6" stroke-linecap="round"/>'
        # Default repeating flame motif (exact @MackExplains7 1:08!)
        return (
            f'<g transform="translate({mx},{my})">'
            f'<path d="M-12,0 Q-14,-22 0,-38 Q14,-22 12,0 Z" fill="#f26419" stroke="{INK}" stroke-width="2.5"/>'
            f'<path d="M-6,0 Q-6,-14 0,-22 Q6,-14 6,0 Z" fill="#fde047"/></g>'
        )

    icons = "".join(_mini_icon(370 + i * 74, 595) for i in range(16))
    body = f"""
      <!-- Bracket header -->
      <text x="960" y="210" text-anchor="middle" class="bold-hand" font-size="88" fill="{INK}">{title}</text>
      <path d="M260,335 L260,290 L1660,290 L1660,335" fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round" filter="url(#paint)"/>
      <!-- Repeating mini-icon scale bar -->
      <line x1="220" y1="635" x2="1700" y2="635" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>
      {icons}
      <!-- Start anchor left -->
      {svg.campfire(245, 610, scale=0.88)}
      <text x="260" y="750" text-anchor="middle" class="bold-hand" font-size="44" fill="{INK}">{start_lbl}</text>
      <!-- End anchor right -->
      {svg.mack_char(1665, 622, scale=0.88, pose="standing", expr="curious_up", hair="bald", style="modern", flip=True)}
      <text x="1665" y="750" text-anchor="middle" class="bold-hand" font-size="48" fill="{INK}">{end_lbl}</text>
    """
    return _wrap(body, bg="#ffffff", textured=False)


# ---------------------------------------------------------------------------
# 9. annotated_scene — Exact @MackExplains7 1:30 cave/camp + 3 hand-lettered in-world arrow callouts
# ---------------------------------------------------------------------------
def _scene_annotated_scene(p: dict[str, Any]) -> str:
    callouts = [_esc(c).upper() for c in (p.get("callouts") or ["SUSTAINED", "DELIBERATE", "CONTAINED"])[:3]]
    bg_el = f"""
      <rect width="1920" height="1080" fill="#c7a982"/>
      <!-- Hand-drawn cave arch frame -->
      <path d="M0,0 L1920,0 L1920,1080 L1780,1080 Q1760,180 960,140 Q160,180 140,1080 L0,1080 Z"
            fill="#57473a" stroke="{INK}" stroke-width="7" filter="url(#paint)"/>
      <rect x="135" y="795" width="1650" height="290" fill="#8f7a62" stroke="{INK}" stroke-width="5"/>
    """
    fire = svg.campfire(1140, 865, scale=1.55, smoke=True, smoke_color="#d6d3d1")
    char = svg.mack_char(740, 915, scale=1.72, pose="poking_fire", expr="determined", hair="shaggy", style="caveman", look="right")

    coords = [
        (430, 345, 575, 445),
        (960, 265, 1085, 555),
        (1500, 365, 1295, 675),
    ]
    arrows = []
    for i, txt in enumerate(callouts):
        tx, ty, ax, ay = coords[i]
        arrows.append(f"""
          <text x="{tx}" y="{ty}" text-anchor="middle" class="bold-hand" font-size="60" fill="{INK}">{txt}</text>
          <path d="M{tx},{ty + 22} Q{(tx + ax) / 2},{(ty + ay) / 2 - 20} {ax},{ay}"
                fill="none" stroke="#dc2626" stroke-width="8" stroke-linecap="round" filter="url(#paint)"/>
          <circle cx="{ax}" cy="{ay}" r="10" fill="#dc2626"/>
        """)
    return _wrap(bg_el + fire + char + "".join(arrows), bg="#c7a982", textured=True)


# ---------------------------------------------------------------------------
# 10. comedy_gag_x — Exact @MackExplains7 0:04 ("NO NETFLIX / NO PHONE") & 0:31 (office doorway gag)
# ---------------------------------------------------------------------------
def _scene_comedy_gag_x(p: dict[str, Any]) -> str:
    mode = str(p.get("mode", "props")).lower()
    if mode == "two_char_gag":  # Exact 0:31 office-doorway comedy gag w/ giant red X
        lbl = _esc(p.get("top_label", "NOT THIS GUY")).upper()
        body = f"""
          <rect x="260" y="210" width="290" height="690" fill="#60a5fa" stroke="{INK}" stroke-width="6" filter="url(#paint)"/>
          <circle cx="515" cy="560" r="14" fill="#fde047" stroke="{INK}" stroke-width="4"/>
          {svg.prop_svg("clock", 960, 240, scale=0.85)}
          {svg.mack_char(660, 910, scale=1.65, pose="pointing", expr="smiling", hair="modern", style="shirt_green", look="right")}
          <path d="M770,475 L825,455 M775,500 L835,495 M770,525 L825,535" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>
          {svg.mack_char(1285, 910, scale=1.65, pose="shrugging", expr="tired_bags", hair="bald", style="shirt_blue", flip=True, look="right")}
          <path d="M290,190 L1630,930 M1630,190 L290,930" stroke="#dc2626" stroke-width="26" stroke-linecap="round" opacity="0.88" filter="url(#paint)"/>
          <text x="960" y="125" text-anchor="middle" class="bold-hand" font-size="76" fill="{INK}">{lbl}</text>
        """
        return _wrap(body, bg="#ffffff", textured=False)

    # Classic shrugging caveman flanked by 1-2 crossed-out modern props
    props = p.get("props") or ["tv_netflix", "smartphone"]
    labels = p.get("labels") or ["NO NETFLIX", "NO PHONE"]
    cross_out = bool(p.get("cross_out", True))
    parts = []
    if len(props) >= 2:
        parts.append(svg.prop_svg(props[0], 430, 515, scale=1.65, cross_out=cross_out))
        parts.append(svg.prop_svg(props[1], 1490, 515, scale=1.65, cross_out=cross_out))
        parts.append(svg.mack_char(960, 885, scale=1.78, pose=p.get("pose", "shrugging"), expr=p.get("expr", "curious_up"), hair=p.get("hair", "shaggy"), style=p.get("style", "caveman"), look="center"))
        if len(labels) >= 1:
            parts.append(f'<text x="430" y="805" text-anchor="middle" class="bold-hand" font-size="66" fill="{INK}">{_esc(labels[0])}</text>')
        if len(labels) >= 2:
            parts.append(f'<text x="1490" y="805" text-anchor="middle" class="bold-hand" font-size="66" fill="{INK}">{_esc(labels[1])}</text>')
    else:
        parts.append(svg.mack_char(610, 885, scale=1.82, pose=p.get("pose", "shrugging"), expr=p.get("expr", "curious_up"), hair=p.get("hair", "shaggy"), style=p.get("style", "caveman"), look="right"))
        parts.append(svg.prop_svg(props[0], 1300, 500, scale=2.05, cross_out=cross_out))
        if labels:
            parts.append(f'<text x="1300" y="835" text-anchor="middle" class="bold-hand" font-size="74" fill="{INK}">{_esc(labels[0])}</text>')
    return _wrap("".join(parts), bg="#ffffff", textured=False)


# ---------------------------------------------------------------------------
# 11-18. Upgraded Core Scenic & Explainer Scenes (All using V3 mack_char + paper grain)
# ---------------------------------------------------------------------------
def _scene_savannah(p: dict[str, Any]) -> str:
    tod = str(p.get("time_of_day", "day")).lower()
    if tod == "night":
        sky, hill, ground = "#1d2d44", "#3d332c", "#5e503f"
        sky_deco = '<path d="M1590,110 A56,56 0 1,0 1630,196 A44,44 0 1,1 1590,110 Z" fill="#fef08a"/>'
    elif tod == "sunset":
        sky, hill, ground = "#df9a5e", "#8a5a44", "#c2996a"
        sky_deco = '<circle cx="1520" cy="390" r="115" fill="#fde047" stroke="#141414" stroke-width="4"/>' + svg.cloud(260, 150, 1.05)
    else:
        sky, hill, ground = "#7fb2cf", "#856c52", "#bca584"
        sky_deco = svg.cloud(190, 165, 1.2) + svg.cloud(1735, 165, 1.15)

    trees = (
        svg.acacia_tree(255, 590, 1.12) + svg.acacia_tree(1685, 585, 1.15)
        if str(p.get("trees", "acacia")).lower() == "acacia" else
        svg.pine_tree(155, 610, 1.2) + svg.pine_tree(560, 580, 0.8) + svg.pine_tree(1610, 600, 1.1)
    )
    landscape = f"""
      <rect width="1920" height="585" fill="{sky}"/>{sky_deco}
      <path d="M-20,585 Q240,460 540,545 Q960,475 1380,535 Q1690,465 1940,540 L1940,600 L-20,600 Z" fill="{hill}" stroke="{INK}" stroke-width="4.5" filter="url(#paint)"/>
      <rect x="-10" y="575" width="1940" height="515" fill="{ground}" stroke="{INK}" stroke-width="4.5"/>
      <path d="M390,576 Q490,635 350,705 Q175,785 265,865 Q360,945 585,1085 L220,1085 Q75,950 115,835 Q150,730 290,665 Q365,625 325,576 Z" fill="#7b5e42" stroke="{INK}" stroke-width="4.2" filter="url(#paint)"/>
      {trees}{svg.berry_bush(205, 675, 0.78)}{svg.grass_tufts([(85, 760), (655, 670), (1380, 645), (1795, 765), (1540, 995), (710, 995)])}
    """
    chars = p.get("characters") or [{"pose": "standing", "expr": "curious_up", "hair": "shaggy", "style": "caveman"}]
    n = min(3, len(chars))
    has_ani = bool(p.get("animal"))
    fire_x, fire_y = (1310, 915) if n == 1 else (770, 925)
    fire_html = svg.campfire(fire_x, fire_y, 1.25, smoke=True) + (svg.log_pile(1715, 855, 1.0) if not has_ani else "") if p.get("campfire", True) else ""
    ani_html = svg.animal_svg(p["animal"], 1585, 765, scale=1.15, flip=True) if has_ani else ""
    slots = {1: [(865, 955, 1.65)], 2: [(555, 935, 1.42), (1105, 945, 1.42)], 3: [(535, 935, 1.28), (1085, 945, 1.28), (1495, 960, 1.22)]}[n]
    char_html = ""
    for i, ch in enumerate(chars[:3]):
        cx, cy, sc = slots[i]
        pose = ch.get("pose", "standing")
        if pose == "roasting" and n >= 2:
            cx, cy = fire_x - 210, fire_y + 10
        if pose == "lounging" and n >= 2:
            cx, cy = (1505 if not has_ani else 1275), 965
        st = ch.get("style") or ("caveman" if ch.get("tunic", True) else "modern")
        char_html += svg.mack_char(cx, cy, scale=sc, pose=pose, expr=ch.get("expr", "curious_up"), hair=ch.get("hair", "shaggy"), style=st, flip=bool(ch.get("flip", False)))
    return _wrap(landscape + ani_html + fire_html + char_html, bg=sky, textured=True)


def _scene_cave(p: dict[str, Any]) -> str:
    outside = str(p.get("outside", "snow")).lower()
    out_sky = "#2b4570" if outside == "snow" else "#162238"
    out_art = (
        '<rect x="1150" y="540" width="700" height="220" fill="#dbeafe"/>' + svg.animal_svg("mammoth", 1560, 560, scale=0.58, flip=True)
        if outside == "snow" else
        '<path d="M1550,230 A44,44 0 1,0 1585,305 A35,35 0 1,1 1550,230 Z" fill="#fef08a"/>'
    )
    bg = f"""
      <rect width="1920" height="1080" fill="#3b2f28"/>
      <path d="M1200,720 Q1210,180 1520,170 Q1810,180 1830,720 Z" fill="{out_sky}" stroke="{INK}" stroke-width="6" filter="url(#paint)"/>
      <clipPath id="cw"><path d="M1200,720 Q1210,180 1520,170 Q1810,180 1830,720 Z"/></clipPath>
      <g clip-path="url(#cw)">{out_art}</g>
      <path d="M0,0 L1920,0 L1920,760 L1825,720 Q1810,180 1520,170 Q1210,180 1200,720 L0,760 Z" fill="#4d3d33" stroke="{INK}" stroke-width="6"/>
      <ellipse cx="620" cy="830" rx="540" ry="260" fill="#7c5432" opacity="0.45"/>
      <path d="M-20,745 Q960,705 1940,750 L1940,1095 L-20,1095 Z" fill="#5e4c3f" stroke="{INK}" stroke-width="5"/>
      <ellipse cx="760" cy="955" rx="340" ry="72" fill="#8b6343" stroke="{INK}" stroke-width="4.5"/>
      {svg.campfire(420, 925, 1.48, smoke=True)}
    """
    chars = p.get("characters") or [
        {"pose": "roasting", "expr": "smiling", "hair": "shaggy", "style": "caveman"},
        {"pose": "sitting", "expr": "peaceful", "hair": "shaggy", "style": "caveman", "flip": True},
    ]
    slots = [(695, 955), (1015, 955), (1320, 965)]
    ch_html = "".join(
        svg.mack_char(slots[i][0], slots[i][1], scale=1.38, pose=c.get("pose", "sitting"), expr=c.get("expr", "peaceful"), hair=c.get("hair", "shaggy"), style="caveman", flip=bool(c.get("flip", i > 0)))
        for i, c in enumerate(chars[:3])
    )
    return _wrap(bg + ch_html, bg="#3b2f28", textured=True)


def _scene_modern_office(p: dict[str, Any]) -> str:
    cal = _esc(p.get("calendar_text", "Calender"))
    body = f"""
      <rect width="1920" height="1080" fill="#c7cbd1"/>
      <rect x="85" y="75" width="760" height="515" fill="#9bd0ea" stroke="{INK}" stroke-width="6" filter="url(#paint)"/>
      <rect x="135" y="255" width="130" height="335" fill="#7c8794" stroke="{INK}" stroke-width="4.5"/>
      <rect x="295" y="165" width="165" height="425" fill="#6b7685" stroke="{INK}" stroke-width="4.5"/>
      <rect x="495" y="220" width="145" height="370" fill="#8893a1" stroke="{INK}" stroke-width="4.5"/>
      <line x1="85" y1="335" x2="845" y2="335" stroke="{INK}" stroke-width="6"/>
      <line x1="465" y1="75" x2="465" y2="590" stroke="{INK}" stroke-width="6"/>
      {svg.mack_char(1020, 890, scale=1.95, pose="working_laptop", expr=p.get("expr", "tired_bags"), hair="bald", style="modern", look="center")}
      <rect x="-10" y="745" width="1940" height="345" fill="#9a6b43" stroke="{INK}" stroke-width="6"/>
      <g transform="translate(290,715)" filter="url(#paint)">
        <polygon points="-105,65 -75,-95 105,-95 135,65" fill="#ffffff" stroke="{INK}" stroke-width="5"/>
        <text x="15" y="-32" text-anchor="middle" class="hand" font-size="36" font-weight="700" fill="{INK}">{cal}</text>
      </g>
      <g transform="translate(565,710)" filter="url(#paint)">
        <rect x="-36" y="-42" width="72" height="84" rx="10" fill="#7c4a2a" stroke="{INK}" stroke-width="4.5"/>
        <path d="M-12,-58 Q-22,-84 -6,-108 M14,-58 Q4,-84 20,-108" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>
      </g>
      <g transform="translate(1020,745)" filter="url(#paint)">
        <rect x="-185" y="-165" width="370" height="225" rx="12" fill="#4b5563" stroke="{INK}" stroke-width="5.5"/>
        <circle cx="0" cy="-52" r="22" fill="#9ca3af"/>
        <polygon points="-225,60 225,60 250,86 -250,86" fill="#374151" stroke="{INK}" stroke-width="5"/>
      </g>
    """
    return _wrap(body, bg="#c7cbd1", textured=True)


def _scene_chalkboard(p: dict[str, Any]) -> str:
    title = _esc(p.get("title", "What we Know"))
    notes = [_esc(n) for n in (p.get("notes") or [])[:3]]
    note_svg = "".join(f'<text x="960" y="{360 + i * 92}" text-anchor="middle" class="hand" font-size="50" fill="#f3f4f6">• {n}</text>' for i, n in enumerate(notes))
    ty, tsz = (248, 76) if notes else (380, 96)
    body = f"""
      <rect width="1920" height="1080" fill="#ece6d8"/>
      <rect x="330" y="95" width="1260" height="585" rx="8" fill="#4d6e53" stroke="#7c5230" stroke-width="26" filter="url(#paint)"/>
      <rect x="317" y="82" width="1286" height="611" rx="8" fill="none" stroke="{INK}" stroke-width="5"/>
      <text x="960" y="{ty}" text-anchor="middle" class="hand" font-size="{tsz}" font-weight="700" fill="#f8fafc">{title}</text>
      {note_svg}
      <rect x="-10" y="755" width="1940" height="335" fill="#9c7046" stroke="{INK}" stroke-width="6"/>
      <rect x="190" y="795" width="290" height="175" fill="#ffffff" stroke="{INK}" stroke-width="4.5"/>
      <rect x="710" y="800" width="500" height="200" fill="#fffdf7" stroke="{INK}" stroke-width="4.5"/>
      <line x1="960" y1="800" x2="960" y2="1000" stroke="{INK}" stroke-width="4.5"/>
      {svg.prop_svg("magnifying_glass", 1495, 865, scale=0.95)}
    """
    return _wrap(body, bg="#ece6d8", textured=True)


def _scene_world_map(p: dict[str, Any]) -> str:
    pins = p.get("pins") or [{"region": "south africa", "label": "Wonderwerk Cave"}]
    title = _esc(p.get("title", ""))
    pin_svg = "".join(
        f'<circle cx="{svg.REGION_COORDS.get(str(it.get("region","africa")).lower(), (910, 535))[0]}" '
        f'cy="{svg.REGION_COORDS.get(str(it.get("region","africa")).lower(), (910, 535))[1]}" r="18" fill="#dc2626" stroke="{INK}" stroke-width="4.2"/>'
        f'<text x="{svg.REGION_COORDS.get(str(it.get("region","africa")).lower(), (910, 535))[0]}" '
        f'y="{svg.REGION_COORDS.get(str(it.get("region","africa")).lower(), (910, 535))[1] - 30}" text-anchor="middle" class="bold-hand" font-size="38" fill="{INK}">{_esc(it.get("label",""))}</text>'
        for it in pins[:5]
    )
    hdr = f'<text x="960" y="102" text-anchor="middle" class="bold-hand" font-size="68" fill="{INK}">{title}</text>' if title else ""
    return _wrap(f'<g filter="url(#paint)">{svg.WORLD_MAP_PATHS}</g>{pin_svg}{hdr}', bg="#ffffff", textured=False)


def _scene_skeptical_group(p: dict[str, Any]) -> str:
    thought = _esc(p.get("thought", "Wait... how do we know?"))
    body = f"""
      <g transform="translate(960,260)" filter="url(#paint)">
        <path d="M-295,30 Q-345,15 -325,-45 Q-305,-105 -205,-105 Q-135,-165 -20,-150 Q85,-175 175,-115
                 Q295,-120 325,-45 Q355,25 275,60 Q190,95 85,78 Q0,105 -115,78 Q-235,95 -295,30 Z"
              fill="#ffffff" stroke="{INK}" stroke-width="5.5"/>
        <circle cx="-25" cy="118" r="18" fill="#ffffff" stroke="{INK}" stroke-width="4.5"/>
        <text x="0" y="-8" text-anchor="middle" class="bold-hand" font-size="52" fill="{INK}">{thought[:34]}</text>
      </g>
      {svg.mack_char(640, 960, scale=1.55, pose="standing", expr="skeptical", hair="bald", style="modern", look="right")}
      {svg.mack_char(1280, 960, scale=1.55, pose="standing", expr="skeptical", hair="modern", style="modern", flip=True, look="right")}
      {svg.mack_char(960, 995, scale=1.75, pose="chin_stroke", expr="skeptical", hair="bald", style="modern", look="center")}
    """
    return _wrap(body, bg="#ffffff", textured=False)


def _scene_impact_statement(p: dict[str, Any]) -> str:
    word = _esc(p.get("word", "HARDWIRED")).upper()
    sub = _esc(p.get("sub", ""))
    bg = p.get("bg") if p.get("bg") in ("#d6b376", "#f3efe6", "#ffffff", "#8ca2ab") else "#d6b376"
    strata = (
        f'<path d="M-20,835 Q480,795 960,840 Q1440,875 1940,825 L1940,1095 L-20,1095 Z" fill="#b38c4f" stroke="{INK}" stroke-width="4.5"/>'
        f'<path d="M-20,945 Q640,910 1280,955 Q1620,975 1940,930 L1940,1095 L-20,1095 Z" fill="#94703b" stroke="{INK}" stroke-width="4.5"/>'
        if bg == "#d6b376" else ""
    )
    body = f"""
      {strata}
      <path d="M510,275 L460,235 M960,205 L960,155 M1410,275 L1460,235" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>
      <text x="960" y="340" text-anchor="middle" class="bold-hand" font-size="140" fill="{INK}">{word}</text>
      {f'<text x="960" y="425" text-anchor="middle" class="hand" font-size="48" fill="#292524">{sub}</text>' if sub else ''}
      {svg.mack_char(960, 945, scale=1.78, pose=p.get("pose", "standing"), expr=p.get("expr", "determined"), hair=p.get("hair", "shaggy"), style="caveman", look="center")}
    """
    return _wrap(body, bg=bg, textured=True)


def _scene_ink_versus(p: dict[str, Any]) -> str:
    lt, rt = _esc(p.get("left_title", "ANCIENT")), _esc(p.get("right_title", "MODERN"))
    l_pts = "".join(f'<text x="485" y="{745 + i * 76}" text-anchor="middle" class="hand" font-size="46" font-weight="700" fill="{INK}">— {_esc(x)}</text>' for i, x in enumerate((p.get("left_points") or [])[:3]))
    r_pts = "".join(f'<text x="1435" y="{745 + i * 76}" text-anchor="middle" class="hand" font-size="46" font-weight="700" fill="{INK}">— {_esc(x)}</text>' for i, x in enumerate((p.get("right_points") or [])[:3]))
    lf = svg.animal_svg(p["left_animal"], 485, 520, scale=1.18) if p.get("left_animal") else svg.mack_char(485, 645, scale=1.42, pose=p.get("left_pose", "holding_spear"), expr="determined", hair="shaggy", style="caveman")
    rf = svg.animal_svg(p["right_animal"], 1435, 520, scale=1.18, flip=True) if p.get("right_animal") else svg.mack_char(1435, 645, scale=1.42, pose="standing", expr="tired_bags", hair="bald", style="modern", flip=True)
    body = f"""
      <line x1="960" y1="85" x2="960" y2="995" stroke="{INK}" stroke-width="5" stroke-dasharray="18 14"/>
      <text x="485" y="165" text-anchor="middle" class="bold-hand" font-size="68" fill="{INK}">{lt}</text>
      <line x1="210" y1="190" x2="760" y2="190" stroke="{INK}" stroke-width="5"/>
      <text x="1435" y="165" text-anchor="middle" class="bold-hand" font-size="68" fill="{INK}">{rt}</text>
      <line x1="1160" y1="190" x2="1710" y2="190" stroke="{INK}" stroke-width="5"/>
      {lf}{rf}{l_pts}{r_pts}
    """
    return _wrap(body, bg="#ffffff", textured=False)


def _scene_predator(p: dict[str, Any]) -> str:
    env = str(p.get("env", "sunset")).lower()
    sky, ground = ("#93b7d4", "#e5eef5") if env == "snow" else (("#1f2d46", "#584a3b") if env == "night" else ("#e4985a", "#c79f6b"))
    body = f"""
      <rect width="1920" height="635" fill="{sky}"/>
      <circle cx="960" cy="540" r="145" fill="#fde68a" opacity="0.72"/>
      <path d="M-20,635 Q480,560 960,615 Q1440,565 1940,625 L1940,1095 L-20,1095 Z" fill="{ground}" stroke="{INK}" stroke-width="5"/>
      {svg.acacia_tree(210, 625, 0.95)}
      {svg.mack_char(445, 945, scale=1.55, pose=p.get("pose", "holding_torch"), expr=p.get("expr", "shocked"), hair="shaggy", style="caveman", motion="sweat", look="right")}
      {svg.animal_svg(p.get("animal", "cave_lion"), 1345, 845, scale=2.15, flip=True)}
    """
    return _wrap(body, bg=sky, textured=True)


def _scene_artifact(p: dict[str, Any]) -> str:
    title, sub = _esc(p.get("title", "")), _esc(p.get("subtitle", ""))
    body = (
        (f'<text x="960" y="165" text-anchor="middle" class="bold-hand" font-size="76" fill="{INK}">{title}</text>' if title else "")
        + svg.prop_svg(p.get("prop", "cave_painting"), 960, 520, scale=2.35)
        + (f'<text x="960" y="885" text-anchor="middle" class="hand" font-size="52" font-weight="700" fill="#374151">{sub}</text>' if sub else "")
    )
    return _wrap(body, bg="#f5f0e4", textured=True)


def render_scene_html(scene: dict[str, Any]) -> str:
    st = str(scene.get("scene_type") or "action_stride").lower().strip()
    params = scene.get("params") if isinstance(scene.get("params"), dict) else {}
    return {
        "closeup_reaction": _scene_closeup_reaction,
        "action_stride": _scene_action_stride,
        "campfire_night": _scene_campfire_night,
        "smoke_inhale": _scene_smoke_inhale,
        "sunset_solitary": _scene_sunset_solitary,
        "bedroom_wakeup": _scene_bedroom_wakeup,
        "dotted_mystery": _scene_dotted_mystery,
        "scale_timeline": _scene_scale_timeline,
        "annotated_scene": _scene_annotated_scene,
        "comedy_gag_x": _scene_comedy_gag_x,
        "white_prop_x": _scene_comedy_gag_x,
        "clean_timeline": _scene_scale_timeline,
        "savannah_scene": _scene_savannah,
        "cave_scene": _scene_cave,
        "modern_office": _scene_modern_office,
        "chalkboard": _scene_chalkboard,
        "world_map": _scene_world_map,
        "skeptical_group": _scene_skeptical_group,
        "impact_statement": _scene_impact_statement,
        "ink_versus": _scene_ink_versus,
        "predator_scene": _scene_predator,
        "artifact_scene": _scene_artifact,
    }.get(st, _scene_action_stride)(params)


# ---------------------------------------------------------------------------
# Exact @MackExplains7 Viral Thumbnails (1280x720)
# Top-anchored bright yellow bold ALL-CAPS question w/ heavy black outline over iconic cartoon scene.
# ---------------------------------------------------------------------------
def _html_thumbnail(scene_html: str, thumb_text: str, text_color: str = "#ffe135") -> str:
    s_i = scene_html.find('<svg width="1920"')
    e_i = scene_html.rfind("</svg>") + len("</svg>")
    scene_svg = scene_html[s_i:e_i].replace('width="1920" height="1080"', 'width="1280" height="720"')
    t_esc = _esc(thumb_text).upper()
    font_sz = 152 if len(t_esc) <= 13 else (124 if len(t_esc) <= 18 else 102)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      html, body {{ width:1280px; height:720px; overflow:hidden; background:#132036; }}
      .thumb-title {{
        font-family: 'Arial Rounded MT Bold', 'Impact', 'Trebuchet MS', 'DejaVu Sans', sans-serif;
        font-weight: 900; font-size: {font_sz}px; line-height: 1.0;
        color: {text_color}; -webkit-text-stroke: 12px #0f0f0f; paint-order: stroke fill;
        text-shadow: 0 7px 0 #0f0f0f; letter-spacing: 1px; text-align: center;
      }}
    </style></head><body>{svg.defs_block()}
      <div style="width:1280px; height:720px; position:relative; overflow:hidden;">
        {scene_svg}
        <div style="position:absolute; top:20px; left:24px; right:24px; z-index:10;">
          <div class="thumb-title">{t_esc}</div>
        </div>
      </div>
    </body></html>"""


def _pick_thumb_scene(script: dict[str, Any]) -> dict[str, Any]:
    tc = script.get("thumb_scene")
    chosen = None
    if isinstance(tc, dict) and tc.get("scene_type"):
        chosen = tc
    else:
        for ch in script.get("chapters", []):
            for para in ch.get("paragraphs", []):
                for sc in para.get("scenes", []):
                    if sc.get("scene_type") in ("campfire_night", "savannah_scene", "predator_scene", "cave_scene", "smoke_inhale"):
                        chosen = sc
                        break
                if chosen:
                    break
            if chosen:
                break
    chosen = chosen or {"scene_type": "campfire_night", "params": {}}
    # Strip any in-scene top label/header so the big yellow thumbnail headline never collides with scene text
    clean_p = {k: v for k, v in (chosen.get("params") or {}).items() if k not in ("label", "header", "title")}
    return {"scene_type": chosen["scene_type"], "params": clean_p}


def generate_all_assets(script: dict[str, Any], work_dir: Path) -> dict[str, Path]:
    frames_dir = work_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright

    scene_paths: dict[str, Path] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for ch in script.get("chapters", []):
            for para in ch.get("paragraphs", []):
                for sc in para.get("scenes", []):
                    sid = sc["id"]
                    out = frames_dir / f"{sid}.png"
                    if out.exists() and out.stat().st_size > 10000:
                        scene_paths[sid] = out
                        continue
                    page.set_content(render_scene_html(sc), wait_until="load")
                    page.screenshot(path=str(out), type="png")
                    scene_paths[sid] = out

        page.set_viewport_size({"width": THUMB_W, "height": THUMB_H})
        t_text = script.get("thumb_text", "WHY SMOKE?")
        t_html = render_scene_html(_pick_thumb_scene(script))
        page.set_content(_html_thumbnail(t_html, t_text, "#ffe135"), wait_until="load")
        page.screenshot(path=str(work_dir / "thumb_01.jpg"), type="jpeg", quality=93)

        page.set_content(_html_thumbnail(t_html, t_text, "#ffffff"), wait_until="load")
        page.screenshot(path=str(work_dir / "thumb_02.jpg"), type="jpeg", quality=93)

        alt_html = render_scene_html({"scene_type": "savannah_scene", "params": {"time_of_day": "sunset", "trees": "acacia", "campfire": True, "characters": [
            {"pose": "roasting", "expr": "smiling", "hair": "shaggy", "style": "caveman"},
            {"pose": "standing", "expr": "smirk", "hair": "shaggy", "style": "caveman"},
            {"pose": "lounging", "expr": "peaceful", "hair": "bald", "style": "modern"},
        ]}})
        page.set_content(_html_thumbnail(alt_html, t_text, "#ffe135"), wait_until="load")
        page.screenshot(path=str(work_dir / "thumb_03.jpg"), type="jpeg", quality=93)
        (work_dir / "thumbnail.jpg").write_bytes((work_dir / "thumb_01.jpg").read_bytes())
        browser.close()

    print(f"[art] rendered {len(scene_paths)} @MackExplains7 V3 frames + 3 thumbnails in {work_dir}")
    return scene_paths
