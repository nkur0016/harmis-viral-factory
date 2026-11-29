"""V3 @MackExplains7 Forensic-Matched 2D Hand-Drawn Cartoon & MS-Paint SVG Engine.

Directly calibrated to @MackExplains7's 1.7M-view #1 hit (C27Dd23jZzA) & 97K-view breakout (37az4NUJgqQ):
  - Hand-drawn curved pill/bean torso (slate gray modern tunic OR tattered ochre caveman fur tunic)
  - Oversized crisp white round head + WHITE circular black-outlined cartoon mitten hands
  - 3/4 turned expressive faces, bold brows, smirks, smoke-squint tears, blissful closed eyes, awe 'o' mouth
  - Hand-drawn comic motion lines (head-shake arcs, joy squiggles, sweat drops, smoke curls, burst ticks)
  - Subtle painted gouache/canvas paper texture overlay + clean corner channel watermark
"""
from typing import Any

INK = "#141414"


def defs_block() -> str:
    """Organic MS-Paint brush wobble + subtle painted gouache/paper grain overlay."""
    return """
    <svg width="0" height="0" style="position:absolute">
      <defs>
        <filter id="paint" x="-8%" y="-8%" width="116%" height="116%">
          <feTurbulence type="fractalNoise" baseFrequency="0.017" numOctaves="2" seed="11" result="n"/>
          <feDisplacementMap in="SourceGraphic" in2="n" scale="1.7" xChannelSelector="R" yChannelSelector="G"/>
        </filter>
        <filter id="paper-grain" x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="3" seed="5" result="noise"/>
          <feColorMatrix type="saturate" values="0" in="noise" result="gray"/>
          <feComponentTransfer in="gray">
            <feFuncA type="linear" slope="0.065"/>
          </feComponentTransfer>
        </filter>
        <radialGradient id="soft-vig" cx="50%" cy="48%" r="65%">
          <stop offset="62%" stop-color="#000000" stop-opacity="0"/>
          <stop offset="100%" stop-color="#000000" stop-opacity="0.16"/>
        </radialGradient>
      </defs>
    </svg>"""


def paper_overlay(textured: bool = True, brand_letter: str = "H") -> str:
    """Subtle painted gouache grain + corner brand watermark (matches @MackExplains7)."""
    grain = (
        '<rect width="1920" height="1080" filter="url(#paper-grain)" pointer-events="none"/>'
        '<rect width="1920" height="1080" fill="url(#soft-vig)" pointer-events="none"/>'
        if textured else ""
    )
    badge = (
        f'<g transform="translate(1822,982)" opacity="0.82">'
        f'<rect x="0" y="0" width="66" height="66" rx="10" fill="#e5b93c" stroke="{INK}" stroke-width="4"/>'
        f'<text x="33" y="49" text-anchor="middle" font-family="Arial Black, Impact, sans-serif" '
        f'font-size="44" font-weight="900" fill="#ffffff" stroke="{INK}" stroke-width="2">{brand_letter}</text>'
        f'</g>'
    )
    return grain + badge


# ---------------------------------------------------------------------------
# Iconic @MackExplains7 Character Builder (Calibrated to final_step_156.png!)
# Origin (0,0) = center of feet on ground. Total height ~280px at scale=1.0.
# ---------------------------------------------------------------------------
def mack_char(
    x: float,
    y: float,
    scale: float = 1.0,
    pose: str = "striding",
    expr: str = "determined",
    hair: str = "bald",
    style: str = "modern",   # "modern" (slate gray bean torso) | "caveman" (tattered brown fur tunic) | "shirt_blue" | "shirt_green"
    flip: bool = False,
    motion: str = "",        # "shake" | "joy" | "sweat" | "tears" | ""
    look: str = "right",     # "right" | "left" | "up" | "center"
) -> str:
    sx = -scale if flip else scale

    # --- 1. Legs & Feet ---
    if pose == "striding":  # Exact final_step_156.png walking posture
        legs = (
            f'<path d="M-8,-86 L-32,-42 L-54,-4 L-34,4 M10,-86 L34,-36 L44,-2 L64,-8" '
            f'fill="none" stroke="{INK}" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        hip_y, sh_y, head_cy, head_cx = -86, -184, -234, 4
    elif pose in ("sitting", "sitting_smoke"):
        legs = (
            f'<path d="M-12,-46 L-54,-24 L-12,-6 M12,-46 L54,-24 L12,-6" '
            f'fill="none" stroke="{INK}" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        hip_y, sh_y, head_cy, head_cx = -46, -138, -188, 0
    elif pose in ("kneeling_inhale", "poking_fire"):
        legs = (
            f'<path d="M-10,-58 L-48,-36 L-56,0 L-18,0 M10,-58 L28,-16 L-12,0" '
            f'fill="none" stroke="{INK}" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        hip_y, sh_y, head_cy, head_cx = -58, -148, -196, 16
    elif pose == "lounging":
        legs = (
            f'<path d="M-8,-46 L52,-34 L94,-10 M-8,-46 L42,-56 L82,-22" '
            f'fill="none" stroke="{INK}" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        hip_y, sh_y, head_cy, head_cx = -46, -108, -150, -68
    elif pose == "running":
        legs = (
            f'<path d="M-4,-84 L-44,-44 L-72,-54 M8,-84 L48,-46 L62,-2 L80,-6" '
            f'fill="none" stroke="{INK}" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        hip_y, sh_y, head_cy, head_cx = -84, -178, -228, 12
    elif pose in ("closeup", "working_laptop"):
        legs = ""
        hip_y, sh_y, head_cy, head_cx = -70, -170, -222, 0
    else:  # standing / shrugging / chin_stroke / arms_wide / stop_palm / arms_crossed / roasting / spear / torch / peeking
        legs = (
            f'<path d="M-10,-86 L-18,-2 L-34,0 M10,-86 L18,-2 L34,0" '
            f'fill="none" stroke="{INK}" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        hip_y, sh_y, head_cy, head_cx = -86, -184, -234, 0

    # --- 2. Hand-Drawn Bean/Pill Torso or Tattered Caveman Fur Tunic ---
    if pose == "lounging":
        torso = (
            f'<path d="M-56,{sh_y} Q-30,-84 -4,{hip_y} Q-22,-32 -42,-52 Q-66,-72 -56,{sh_y} Z" '
            f'fill="{"#a6703c" if style == "caveman" else "#8f969c"}" stroke="{INK}" stroke-width="4.8" stroke-linejoin="round"/>'
        )
    elif style == "caveman":
        torso = (
            f'<path d="M{head_cx - 24},{sh_y + 2} Q{head_cx},{sh_y - 4} {head_cx + 24},{sh_y + 2} '
            f'Q{head_cx + 32},{(sh_y + hip_y) / 2} {head_cx + 30},{hip_y + 10} '
            f'L{head_cx + 16},{hip_y + 2} L{head_cx + 4},{hip_y + 12} L{head_cx - 10},{hip_y + 3} L{head_cx - 28},{hip_y + 11} '
            f'Q{head_cx - 32},{(sh_y + hip_y) / 2} {head_cx - 24},{sh_y + 2} Z" '
            f'fill="#a8703b" stroke="{INK}" stroke-width="4.8" stroke-linejoin="round"/>'
            f'<path d="M{head_cx - 20},{sh_y + 5} L{head_cx + 22},{hip_y - 26}" stroke="#593518" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M{head_cx - 8},{hip_y - 12} L{head_cx - 4},{hip_y - 22} M{head_cx + 10},{hip_y - 8} L{head_cx + 14},{hip_y - 18}" stroke="#593518" stroke-width="3" stroke-linecap="round"/>'
        )
    else:
        t_fill = {"shirt_blue": "#5c85b8", "shirt_green": "#5d9968"}.get(style, "#92989e")
        torso = (
            f'<path d="M{head_cx - 18},{sh_y + 4} Q{head_cx},{sh_y - 4} {head_cx + 18},{sh_y + 4} '
            f'Q{head_cx + 27},{(sh_y + hip_y) / 2} {head_cx + 22},{hip_y + 6} '
            f'Q{head_cx},{hip_y + 14} {head_cx - 22},{hip_y + 6} '
            f'Q{head_cx - 27},{(sh_y + hip_y) / 2} {head_cx - 18},{sh_y + 4} Z" '
            f'fill="{t_fill}" stroke="{INK}" stroke-width="4.8" stroke-linejoin="round"/>'
        )

    def _hand(hx: float, hy: float) -> str:
        return f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="10.5" fill="#fdfdfc" stroke="{INK}" stroke-width="4.2"/>'

    # --- 3. Arms + White Circular Cartoon Mitten Hands (Exact final_step_156.png!) ---
    if pose == "striding":
        arms = (
            f'<path d="M{head_cx - 18},{sh_y + 16} L{head_cx - 56},{sh_y + 72} '
            f'M{head_cx + 18},{sh_y + 16} L{head_cx + 58},{sh_y + 62}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round"/>'
            + _hand(head_cx - 59, sh_y + 76) + _hand(head_cx + 62, sh_y + 65)
        )
    elif pose == "chin_stroke":  # Exact @MackExplains7 0:24 "Wait, what if I did that on purpose?"
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 46},{sh_y + 74} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 54},{sh_y + 42} L{head_cx + 16},{head_cy + 42}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
            + _hand(head_cx - 47, sh_y + 78) + _hand(head_cx + 12, head_cy + 44)
        )
    elif pose == "arms_wide":  # Exact @MackExplains7 0:09 blissful "no inbox dread!"
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 76},{sh_y - 12} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 76},{sh_y - 12}" '
            f'fill="none" stroke="{INK}" stroke-width="5.4" stroke-linecap="round"/>'
            + _hand(head_cx - 80, sh_y - 15) + _hand(head_cx + 80, sh_y - 15)
        )
    elif pose == "stop_palm":  # Exact @MackExplains7 0:28 "Not cigarettes, not cigars..."
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 46},{sh_y + 74} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 66},{sh_y + 24} L{head_cx + 72},{sh_y - 14}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
            + _hand(head_cx - 47, sh_y + 78)
            + f'<ellipse cx="{head_cx + 72}" cy="{sh_y - 22}" rx="12" ry="16" fill="#fdfdfc" stroke="{INK}" stroke-width="4.2"/>'
        )
    elif pose == "shrugging":  # Exact @MackExplains7 0:04 "No Netflix, no phone"
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 56},{sh_y + 52} L{head_cx - 80},{sh_y + 26} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 56},{sh_y + 52} L{head_cx + 80},{sh_y + 26}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
            + _hand(head_cx - 84, sh_y + 22) + _hand(head_cx + 84, sh_y + 22)
        )
    elif pose == "arms_crossed":  # Exact 37az4NUJgqQ 0:16 smirking without app
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 44},{sh_y + 44} L{head_cx + 16},{sh_y + 40} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 44},{sh_y + 44} L{head_cx - 16},{sh_y + 48}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
            + _hand(head_cx + 20, sh_y + 40) + _hand(head_cx - 20, sh_y + 48)
        )
    elif pose == "kneeling_inhale":  # Exact @MackExplains7 0:35 cupping smoke to nose
        arms = (
            f'<path d="M{head_cx - 18},{sh_y + 14} L{head_cx + 34},{sh_y + 24} L{head_cx + 44},{head_cy + 20} '
            f'M{head_cx + 16},{sh_y + 14} L{head_cx + 58},{sh_y + 28} L{head_cx + 54},{head_cy + 26}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
            + _hand(head_cx + 48, head_cy + 18)
        )
    elif pose == "sitting_smoke":  # Exact @MackExplains7 0:15 waving smoke away from face
        arms = (
            f'<path d="M{head_cx - 20},{sh_y + 14} L{head_cx - 44},{sh_y + 60} '
            f'M{head_cx + 20},{sh_y + 14} L{head_cx + 66},{sh_y - 4} L{head_cx + 48},{head_cy + 14}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
            + _hand(head_cx + 46, head_cy + 14)
            + f'<path d="M{head_cx + 68},{head_cy - 6} Q{head_cx + 82},{head_cy + 12} {head_cx + 68},{head_cy + 30}" fill="none" stroke="{INK}" stroke-width="3.2"/>'
        )
    elif pose == "poking_fire":
        arms = (
            f'<path d="M{head_cx - 18},{sh_y + 16} L{head_cx + 24},{sh_y + 44} '
            f'M{head_cx + 18},{sh_y + 16} L{head_cx + 56},{sh_y + 40}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round"/>'
            f'<line x1="{head_cx + 16}" y1="{sh_y + 40}" x2="{head_cx + 150}" y2="{sh_y + 92}" stroke="#6b4222" stroke-width="7" stroke-linecap="round"/>'
            + _hand(head_cx + 56, sh_y + 42)
        )
    elif pose == "holding_spear":
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 44},{sh_y + 52} L{head_cx - 8},{sh_y + 54} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 54},{sh_y + 34}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<line x1="{head_cx - 56}" y1="{sh_y + 66}" x2="{head_cx + 126}" y2="{sh_y - 24}" stroke="#7c4e24" stroke-width="7" stroke-linecap="round"/>'
            f'<polygon points="{head_cx + 118},{sh_y - 34} {head_cx + 152},{sh_y - 36} {head_cx + 128},{sh_y - 10}" fill="#9ca3af" stroke="{INK}" stroke-width="3.8"/>'
            + _hand(head_cx + 54, sh_y + 34) + _hand(head_cx - 8, sh_y + 54)
        )
    elif pose == "holding_torch":
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 42},{sh_y + 76} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 62},{sh_y - 10}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round"/>'
            f'<line x1="{head_cx + 62}" y1="{sh_y + 14}" x2="{head_cx + 66}" y2="{sh_y - 46}" stroke="#6f451f" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="M{head_cx + 66},{sh_y - 98} Q{head_cx + 90},{sh_y - 68} {head_cx + 76},{sh_y - 44} Q{head_cx + 66},{sh_y - 34} {head_cx + 56},{sh_y - 44} Q{head_cx + 42},{sh_y - 68} {head_cx + 66},{sh_y - 98} Z" fill="#f26419" stroke="{INK}" stroke-width="3.8"/>'
            f'<path d="M{head_cx + 66},{sh_y - 78} Q{head_cx + 76},{sh_y - 60} {head_cx + 66},{sh_y - 46} Q{head_cx + 56},{sh_y - 60} {head_cx + 66},{sh_y - 78} Z" fill="#ffe135"/>'
            + _hand(head_cx - 43, sh_y + 80) + _hand(head_cx + 62, sh_y - 10)
        )
    elif pose == "roasting":
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 38},{sh_y + 62} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 56},{sh_y + 42}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round"/>'
            f'<line x1="{head_cx + 52}" y1="{sh_y + 42}" x2="{head_cx + 138}" y2="{sh_y + 26}" stroke="#6f451f" stroke-width="5" stroke-linecap="round"/>'
            f'<ellipse cx="{head_cx + 126}" cy="{sh_y + 28}" rx="19" ry="13" fill="#a84a32" stroke="{INK}" stroke-width="3.8"/>'
            + _hand(head_cx + 56, sh_y + 42)
        )
    elif pose == "pointing":
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 16} L{head_cx - 42},{sh_y + 74} '
            f'M{head_cx + 22},{sh_y + 16} L{head_cx + 78},{sh_y + 4}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round"/>'
            + _hand(head_cx - 43, sh_y + 78) + _hand(head_cx + 82, sh_y + 4)
        )
    elif pose == "lounging":
        arms = (
            f'<path d="M-54,{sh_y + 6} L-86,{sh_y - 24} L-96,{head_cy + 6}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    else:  # standing / default
        arms = (
            f'<path d="M{head_cx - 22},{sh_y + 14} L{head_cx - 44},{sh_y + 78} '
            f'M{head_cx + 22},{sh_y + 14} L{head_cx + 44},{sh_y + 78}" '
            f'fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round"/>'
            + _hand(head_cx - 45, sh_y + 82) + _hand(head_cx + 45, sh_y + 82)
        )

    # --- 4. Hair ---
    back_hair, front_hair = "", ""
    if hair == "shaggy":
        back_hair = (
            f'<path d="M{head_cx - 48},{head_cy + 8} Q{head_cx - 60},{head_cy - 30} {head_cx - 36},{head_cy - 52} '
            f'L{head_cx - 22},{head_cy - 66} L{head_cx - 6},{head_cy - 52} L{head_cx + 10},{head_cy - 68} '
            f'L{head_cx + 26},{head_cy - 52} L{head_cx + 42},{head_cy - 58} Q{head_cx + 60},{head_cy - 26} {head_cx + 48},{head_cy + 10} '
            f'L{head_cx + 34},{head_cy + 24} L{head_cx - 34},{head_cy + 24} Z" '
            f'fill="#4d321c" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>'
        )
        front_hair = (
            f'<path d="M{head_cx - 42},{head_cy - 18} L{head_cx - 24},{head_cy - 36} L{head_cx - 10},{head_cy - 22} '
            f'L{head_cx + 6},{head_cy - 38} L{head_cx + 22},{head_cy - 22} L{head_cx + 40},{head_cy - 28} '
            f'Q{head_cx + 26},{head_cy - 54} {head_cx},{head_cy - 52} Q{head_cx - 30},{head_cy - 52} {head_cx - 42},{head_cy - 18} Z" '
            f'fill="#4d321c" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
        )
    elif hair == "spiky":
        front_hair = (
            f'<path d="M{head_cx - 34},{head_cy - 32} L{head_cx - 24},{head_cy - 60} L{head_cx - 8},{head_cy - 42} '
            f'L{head_cx + 6},{head_cy - 66} L{head_cx + 18},{head_cy - 42} L{head_cx + 34},{head_cy - 56} '
            f'L{head_cx + 36},{head_cy - 30} Z" fill="#291e14" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
        )
    elif hair == "long_female":
        back_hair = (
            f'<path d="M{head_cx - 46},{head_cy - 20} Q{head_cx - 60},{head_cy + 28} {head_cx - 40},{head_cy + 62} '
            f'L{head_cx + 40},{head_cy + 62} Q{head_cx + 60},{head_cy + 28} {head_cx + 46},{head_cy - 20} '
            f'Q{head_cx + 36},{head_cy - 54} {head_cx},{head_cy - 52} Q{head_cx - 36},{head_cy - 54} {head_cx - 46},{head_cy - 20} Z" '
            f'fill="#452f1e" stroke="{INK}" stroke-width="4.5"/>'
        )
    elif hair == "modern":
        front_hair = (
            f'<path d="M{head_cx - 36},{head_cy - 22} Q{head_cx - 8},{head_cy - 58} {head_cx + 30},{head_cy - 38} '
            f'Q{head_cx + 40},{head_cy - 24} {head_cx + 32},{head_cy - 18} Q{head_cx + 4},{head_cy - 36} {head_cx - 36},{head_cy - 22} Z" '
            f'fill="#2b2119" stroke="{INK}" stroke-width="3.8"/>'
        )

    # --- 5. Head & 3/4 Expressive Face (Exact final_step_156.png!) ---
    dx = {"right": 9, "left": -9, "up": 4, "center": 0}.get(look, 6)
    dy = -8 if look == "up" else 0
    cx, cy = head_cx + dx, head_cy + dy
    head = f'<ellipse cx="{head_cx}" cy="{head_cy}" rx="46" ry="44" fill="#fdfdfc" stroke="{INK}" stroke-width="4.8"/>'

    if expr == "determined":  # Exact final_step_156.png striding furrow!
        face = (
            f'<ellipse cx="{cx - 12}" cy="{cy - 6}" rx="9.5" ry="7.5" fill="#fff" stroke="{INK}" stroke-width="3.8"/>'
            f'<circle cx="{cx - 9}" cy="{cy - 6}" r="3.4" fill="{INK}"/>'
            f'<ellipse cx="{cx + 15}" cy="{cy - 6}" rx="9.5" ry="7.5" fill="#fff" stroke="{INK}" stroke-width="3.8"/>'
            f'<circle cx="{cx + 18}" cy="{cy - 6}" r="3.4" fill="{INK}"/>'
            f'<path d="M{cx - 24},{cy - 19} L{cx - 3},{cy - 11} M{cx + 26},{cy - 19} L{cx + 5},{cy - 11}" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M{cx - 12},{cy + 16} L{cx + 16},{cy + 14}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
        )
    elif expr == "smirk":  # Exact @MackExplains7 0:24 "Wait, what if I did that on purpose?"
        face = (
            f'<ellipse cx="{cx - 12}" cy="{cy - 5}" rx="8.5" ry="8" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx - 9}" cy="{cy - 5}" r="3.4" fill="{INK}"/>'
            f'<ellipse cx="{cx + 15}" cy="{cy - 6}" rx="9.5" ry="9" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx + 18}" cy="{cy - 6}" r="3.4" fill="{INK}"/>'
            f'<path d="M{cx - 22},{cy - 16} L{cx - 4},{cy - 14} M{cx + 6},{cy - 22} Q{cx + 16},{cy - 27} {cx + 26},{cy - 19}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M{cx - 12},{cy + 16} Q{cx + 6},{cy + 24} {cx + 22},{cy + 10}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
        )
    elif expr == "squint_smoke":  # Exact @MackExplains7 0:15 coughing in smoke
        face = (
            f'<path d="M{cx - 22},{cy - 12} L{cx - 6},{cy - 5} L{cx - 22},{cy + 2} '
            f'M{cx + 24},{cy - 12} L{cx + 8},{cy - 5} L{cx + 24},{cy + 2}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M{cx - 12},{cy + 20} Q{cx},{cy + 10} {cx + 14},{cy + 20}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M{cx - 16},{cy + 6} Q{cx - 22},{cy + 18} {cx - 16},{cy + 24} Q{cx - 10},{cy + 18} {cx - 16},{cy + 6} Z" fill="#60a5fa" stroke="{INK}" stroke-width="2.2"/>'
        )
    elif expr == "blissful":  # Exact @MackExplains7 0:09 arms wide eyes closed
        face = (
            f'<path d="M{cx - 23},{cy - 6} Q{cx - 14},{cy - 16} {cx - 5},{cy - 6} '
            f'M{cx + 7},{cy - 6} Q{cx + 16},{cy - 16} {cx + 25},{cy - 6}" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M{cx - 16},{cy + 10} Q{cx},{cy + 28} {cx + 16},{cy + 10} Z" fill="#c93b3b" stroke="{INK}" stroke-width="3.6"/>'
        )
    elif expr == "awe_o":  # Exact 37az4NUJgqQ 0:11 looking up at clouds with 'o' mouth
        face = (
            f'<circle cx="{cx - 12}" cy="{cy - 10}" r="8.5" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx - 10}" cy="{cy - 14}" r="3.4" fill="{INK}"/>'
            f'<circle cx="{cx + 14}" cy="{cy - 10}" r="8.5" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx + 16}" cy="{cy - 14}" r="3.4" fill="{INK}"/>'
            f'<ellipse cx="{cx + 2}" cy="{cy + 16}" rx="8" ry="10" fill="{INK}"/>'
        )
    elif expr == "shocked":
        face = (
            f'<circle cx="{cx - 14}" cy="{cy - 7}" r="11" fill="#fff" stroke="{INK}" stroke-width="3.8"/>'
            f'<circle cx="{cx - 14}" cy="{cy - 7}" r="3" fill="{INK}"/>'
            f'<circle cx="{cx + 14}" cy="{cy - 7}" r="11" fill="#fff" stroke="{INK}" stroke-width="3.8"/>'
            f'<circle cx="{cx + 14}" cy="{cy - 7}" r="3" fill="{INK}"/>'
            f'<ellipse cx="{cx}" cy="{cy + 17}" rx="10" ry="13" fill="#c93b3b" stroke="{INK}" stroke-width="3.8"/>'
        )
    elif expr == "tired_bags":
        face = (
            f'<ellipse cx="{cx - 14}" cy="{cy - 5}" rx="8.5" ry="6.5" fill="#fff" stroke="{INK}" stroke-width="3.4"/>'
            f'<circle cx="{cx - 14}" cy="{cy - 4}" r="3.2" fill="{INK}"/>'
            f'<line x1="{cx - 25}" y1="{cy - 10}" x2="{cx - 4}" y2="{cy - 7}" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M{cx - 22},{cy + 5} Q{cx - 14},{cy + 10} {cx - 6},{cy + 5}" fill="none" stroke="#6b7280" stroke-width="2.8"/>'
            f'<ellipse cx="{cx + 14}" cy="{cy - 5}" rx="8.5" ry="6.5" fill="#fff" stroke="{INK}" stroke-width="3.4"/>'
            f'<circle cx="{cx + 14}" cy="{cy - 4}" r="3.2" fill="{INK}"/>'
            f'<line x1="{cx + 4}" y1="{cy - 7}" x2="{cx + 25}" y2="{cy - 10}" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M{cx + 6},{cy + 5} Q{cx + 14},{cy + 10} {cx + 22},{cy + 5}" fill="none" stroke="#6b7280" stroke-width="2.8"/>'
            f'<path d="M{cx - 13},{cy + 19} Q{cx},{cy + 12} {cx + 13},{cy + 19}" fill="none" stroke="{INK}" stroke-width="3.8" stroke-linecap="round"/>'
        )
    elif expr == "skeptical":
        face = (
            f'<ellipse cx="{cx - 13}" cy="{cy - 5}" rx="8.5" ry="8.5" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx - 10}" cy="{cy - 5}" r="3.4" fill="{INK}"/>'
            f'<ellipse cx="{cx + 14}" cy="{cy - 5}" rx="8.5" ry="8.5" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx + 17}" cy="{cy - 5}" r="3.4" fill="{INK}"/>'
            f'<path d="M{cx - 24},{cy - 19} L{cx - 4},{cy - 14} M{cx + 4},{cy - 14} L{cx + 25},{cy - 21}" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>'
            f'<path d="M{cx - 12},{cy + 17} Q{cx},{cy + 12} {cx + 13},{cy + 18}" fill="none" stroke="{INK}" stroke-width="3.8" stroke-linecap="round"/>'
        )
    elif expr == "peaceful":
        face = (
            f'<path d="M{cx - 22},{cy - 6} Q{cx - 14},{cy + 2} {cx - 6},{cy - 6} M{cx + 6},{cy - 6} Q{cx + 14},{cy + 2} {cx + 22},{cy - 6}" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M{cx - 12},{cy + 12} Q{cx},{cy + 24} {cx + 12},{cy + 12}" fill="none" stroke="{INK}" stroke-width="3.8" stroke-linecap="round"/>'
        )
    elif expr == "smiling":
        face = (
            f'<circle cx="{cx - 13}" cy="{cy - 7}" r="4.5" fill="{INK}"/>'
            f'<circle cx="{cx + 13}" cy="{cy - 7}" r="4.5" fill="{INK}"/>'
            f'<path d="M{cx - 14},{cy + 10} Q{cx},{cy + 24} {cx + 14},{cy + 10}" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
        )
    else:  # curious_up / awkward
        face = (
            f'<ellipse cx="{cx - 12}" cy="{cy - 8}" rx="8.5" ry="9.5" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx - 9}" cy="{cy - 11}" r="3.6" fill="{INK}"/>'
            f'<ellipse cx="{cx + 15}" cy="{cy - 8}" rx="8.5" ry="9.5" fill="#fff" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="{cx + 18}" cy="{cy - 11}" r="3.6" fill="{INK}"/>'
            f'<path d="M{cx - 9},{cy + 15} Q{cx + 2},{cy + 13} {cx + 12},{cy + 16}" fill="none" stroke="{INK}" stroke-width="3.8" stroke-linecap="round"/>'
        )

    # --- 6. Hand-Drawn Comic Motion Lines (Signature @MackExplains7 0:09 & 0:28!) ---
    fx = ""
    if motion == "shake":  # Double-arc head-shake lines on both sides
        fx = (
            f'<path d="M{head_cx - 60},{head_cy - 22} Q{head_cx - 72},{head_cy} {head_cx - 60},{head_cy + 22} '
            f'M{head_cx - 72},{head_cy - 14} Q{head_cx - 82},{head_cy} {head_cx - 72},{head_cy + 14} '
            f'M{head_cx + 60},{head_cy - 22} Q{head_cx + 72},{head_cy} {head_cx + 60},{head_cy + 22} '
            f'M{head_cx + 72},{head_cy - 14} Q{head_cx + 82},{head_cy} {head_cx + 72},{head_cy + 14}" '
            f'fill="none" stroke="{INK}" stroke-width="3.6" stroke-linecap="round"/>'
        )
    elif motion == "joy":  # Celebratory burst/wiggle lines around head
        fx = (
            f'<path d="M{head_cx - 58},{head_cy - 44} L{head_cx - 76},{head_cy - 62} '
            f'M{head_cx},{head_cy - 62} L{head_cx},{head_cy - 86} '
            f'M{head_cx + 58},{head_cy - 44} L{head_cx + 76},{head_cy - 62}" '
            f'stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>'
        )
    elif motion == "sweat":
        fx = f'<path d="M{head_cx + 48},{head_cy - 28} Q{head_cx + 58},{head_cy - 12} {head_cx + 48},{head_cy - 2} Q{head_cx + 38},{head_cy - 12} {head_cx + 48},{head_cy - 28} Z" fill="#60a5fa" stroke="{INK}" stroke-width="2.6"/>'

    return (
        f'<g transform="translate({x:.1f},{y:.1f}) scale({sx:.3f},{scale:.3f})" filter="url(#paint)">'
        f'{back_hair}{legs}{torso}{arms}{head}{front_hair}{face}{fx}</g>'
    )


# Keep backwards-compatible alias
def stickman(x, y, scale=1.0, pose="standing", expr="curious_up", hair="shaggy", tunic=False, flip=False, skin="#fdfdfc"):
    return mack_char(x, y, scale=scale, pose=pose, expr=expr, hair=hair, style="caveman" if tunic else "modern", flip=flip)


# ---------------------------------------------------------------------------
# Landscape, Fire, Smoke & Prehistoric Beasts
# ---------------------------------------------------------------------------
def cloud(x: float, y: float, scale: float = 1.0, dark: bool = False) -> str:
    fill = "#94a3b8" if dark else "#ffffff"
    return (
        f'<g transform="translate({x},{y}) scale({scale})" filter="url(#paint)">'
        f'<path d="M-95,22 Q-112,20 -106,-2 Q-98,-20 -72,-16 Q-56,-44 -20,-42 Q12,-46 28,-22 '
        f'Q58,-34 80,-12 Q108,-6 100,18 Q92,28 70,26 L-82,26 Q-92,26 -95,22 Z" '
        f'fill="{fill}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/></g>'
    )


def pine_tree(x: float, y: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({x},{y}) scale({scale})" filter="url(#paint)">'
        f'<rect x="-14" y="-58" width="28" height="62" fill="#6d482a" stroke="{INK}" stroke-width="4.2"/>'
        f'<polygon points="0,-240 -66,-54 66,-54" fill="#3a6b43" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/></g>'
    )


def acacia_tree(x: float, y: float, scale: float = 1.0, silhouette: bool = False) -> str:
    tr_f = "#141c2b" if silhouette else "#704a2b"
    lv_f = "#141c2b" if silhouette else "#4c7a42"
    return (
        f'<g transform="translate({x},{y}) scale({scale})" filter="url(#paint)">'
        f'<rect x="-11" y="-150" width="22" height="150" fill="{tr_f}" stroke="{INK}" stroke-width="4"/>'
        f'<path d="M-118,-156 Q-132,-196 -82,-206 Q-36,-228 18,-212 Q78,-224 114,-196 Q134,-166 96,-150 L-102,-150 Z" '
        f'fill="{lv_f}" stroke="{INK}" stroke-width="4.2" stroke-linejoin="round"/></g>'
    )


def berry_bush(x: float, y: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({x},{y}) scale({scale})" filter="url(#paint)">'
        f'<path d="M-56,0 Q-66,-34 -34,-42 Q-12,-66 22,-46 Q62,-44 58,-10 Q56,4 42,4 L-44,4 Z" '
        f'fill="#3e7349" stroke="{INK}" stroke-width="4.2" stroke-linejoin="round"/>'
        f'<circle cx="-26" cy="-16" r="5" fill="#c93b3b"/><circle cx="2" cy="-30" r="5" fill="#c93b3b"/>'
        f'<circle cx="28" cy="-14" r="5" fill="#c93b3b"/></g>'
    )


def campfire(x: float, y: float, scale: float = 1.0, smoke: bool = False, smoke_color: str = "#e5e7eb") -> str:
    smk = (
        f'<path d="M0,-122 Q-38,-185 18,-245 Q65,-305 -12,-375 Q-52,-430 14,-495" '
        f'fill="none" stroke="{INK}" stroke-width="34" stroke-linecap="round" opacity="0.28"/>'
        f'<path d="M0,-122 Q-38,-185 18,-245 Q65,-305 -12,-375 Q-52,-430 14,-495" '
        f'fill="none" stroke="{smoke_color}" stroke-width="24" stroke-linecap="round" opacity="0.82"/>'
        if smoke else ""
    )
    return (
        f'<g transform="translate({x},{y}) scale({scale})" filter="url(#paint)">'
        f'{smk}'
        f'<ellipse cx="-44" cy="14" rx="16" ry="9" fill="#9ca3af" stroke="{INK}" stroke-width="3.6"/>'
        f'<ellipse cx="44" cy="14" rx="16" ry="9" fill="#9ca3af" stroke="{INK}" stroke-width="3.6"/>'
        f'<ellipse cx="0" cy="22" rx="18" ry="9" fill="#9ca3af" stroke="{INK}" stroke-width="3.6"/>'
        f'<rect x="-46" y="-2" width="92" height="14" rx="5" fill="#8b5a34" stroke="{INK}" stroke-width="3.5" transform="rotate(14)"/>'
        f'<rect x="-46" y="-2" width="92" height="14" rx="5" fill="#704523" stroke="{INK}" stroke-width="3.5" transform="rotate(-16)"/>'
        f'<path d="M-38,2 Q-46,-46 -18,-68 Q-12,-96 0,-118 Q22,-84 26,-64 Q48,-42 36,2 Z" fill="#f26419" stroke="{INK}" stroke-width="3.5"/>'
        f'<path d="M-24,2 Q-28,-30 -8,-52 Q0,-74 6,-82 Q16,-54 22,-32 Q28,-12 20,2 Z" fill="#f6ae2d"/>'
        f'<path d="M-11,2 Q-10,-22 0,-38 Q12,-20 11,2 Z" fill="#fff3b0"/></g>'
    )


def log_pile(x: float, y: float, scale: float = 1.0) -> str:
    return (
        f'<g transform="translate({x},{y}) scale({scale})" filter="url(#paint)">'
        f'<rect x="-62" y="-12" width="124" height="22" rx="8" fill="#7d5634" stroke="{INK}" stroke-width="3.8"/>'
        f'<rect x="-54" y="-32" width="118" height="22" rx="8" fill="#8d623b" stroke="{INK}" stroke-width="3.8"/>'
        f'<rect x="-42" y="-50" width="106" height="20" rx="8" fill="#704a2b" stroke="{INK}" stroke-width="3.8"/>'
        f'<ellipse cx="-58" cy="-1" rx="7" ry="11" fill="#c29b70" stroke="{INK}" stroke-width="3.2"/></g>'
    )


def grass_tufts(coords: list[tuple[int, int]]) -> str:
    return "".join(
        f'<path d="M{x - 8},{y} L{x - 14},{y - 16} M{x},{y} L{x + 2},{y - 20} M{x + 8},{y} L{x + 15},{y - 14}" '
        f'stroke="{INK}" stroke-width="3.2" stroke-linecap="round"/>'
        for x, y in coords
    )


def animal_svg(kind: str, x: float, y: float, scale: float = 1.0, flip: bool = False) -> str:
    sx = -scale if flip else scale
    k = (kind or "mammoth").lower()
    if "mammoth" in k or "elephant" in k:
        body = (
            f'<path d="M-120,-60 Q-140,-180 -40,-215 Q60,-230 120,-165 Q165,-145 170,-80 '
            f'Q168,-25 130,-10 L130,60 L92,60 L92,-5 L-25,-5 L-25,60 L-62,60 L-62,-10 '
            f'Q-110,-15 -120,-60 Z" fill="#6b4423" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round"/>'
            f'<path d="M142,-95 Q195,-55 182,12 Q176,34 156,28 Q168,-14 134,-54" fill="#6b4423" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>'
            f'<path d="M135,-60 Q220,-55 248,-128 Q232,-70 132,-38 Z" fill="#fefce8" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>'
            f'<circle cx="118" cy="-136" r="10" fill="#fff" stroke="{INK}" stroke-width="3.5"/><circle cx="121" cy="-136" r="4" fill="{INK}"/>'
        )
    elif "bear" in k:
        body = (
            f'<path d="M-95,60 L-95,-125 Q-95,-215 0,-225 Q95,-215 95,-125 L95,60 L52,60 L52,-8 L-52,-8 L-52,60 Z" '
            f'fill="#5c4033" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round"/>'
            f'<circle cx="-55" cy="-215" r="24" fill="#5c4033" stroke="{INK}" stroke-width="4.5"/>'
            f'<circle cx="55" cy="-215" r="24" fill="#5c4033" stroke="{INK}" stroke-width="4.5"/>'
            f'<ellipse cx="0" cy="-148" rx="42" ry="30" fill="#8b6b52" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="0" cy="-156" rx="16" ry="11" fill="{INK}"/>'
            f'<circle cx="-28" cy="-178" r="8" fill="#fff" stroke="{INK}" stroke-width="3"/><circle cx="-28" cy="-178" r="3.5" fill="{INK}"/>'
            f'<circle cx="28" cy="-178" r="8" fill="#fff" stroke="{INK}" stroke-width="3"/><circle cx="28" cy="-178" r="3.5" fill="{INK}"/>'
        )
    elif "hyena" in k or "wolf" in k or "dog" in k:
        fill_c = "#8a8178" if "hyena" in k else "#70757a"
        body = (
            f'<path d="M-115,-45 Q-105,-115 -25,-125 L68,-132 Q115,-138 132,-102 L152,-88 L138,-68 L102,-64 '
            f'L86,58 L54,58 L58,-28 L-52,-20 L-62,58 L-94,58 L-96,-14 Q-118,-22 -115,-45 Z" '
            f'fill="{fill_c}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<polygon points="62,-132 76,-168 96,-132" fill="{fill_c}" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="105" cy="-108" r="9" fill="#fde047" stroke="{INK}" stroke-width="3.2"/><circle cx="108" cy="-108" r="3.5" fill="{INK}"/>'
        )
    else:  # cave_lion / sabertooth
        fangs = (
            f'<polygon points="122,-78 134,-34 140,-78" fill="#ffffff" stroke="{INK}" stroke-width="3.5"/>'
            f'<polygon points="140,-78 150,-38 156,-78" fill="#ffffff" stroke="{INK}" stroke-width="3.5"/>'
            if "saber" in k else
            f'<polygon points="126,-78 132,-60 138,-78" fill="#ffffff" stroke="{INK}" stroke-width="3"/>'
        )
        body = (
            f'<path d="M-128,-52 Q-118,-130 -25,-136 L72,-142 Q122,-152 152,-112 L168,-92 L154,-72 L106,-68 '
            f'L94,58 L60,58 L62,-26 L-56,-22 L-64,58 L-98,58 L-100,-12 Q-128,-22 -128,-52 Z" '
            f'fill="#c89652" stroke="{INK}" stroke-width="5.2" stroke-linejoin="round"/>'
            f'<circle cx="88" cy="-148" r="18" fill="#c89652" stroke="{INK}" stroke-width="4.2"/>'
            f'<circle cx="120" cy="-112" r="10" fill="#fde047" stroke="{INK}" stroke-width="3.4"/><circle cx="123" cy="-112" r="4" fill="{INK}"/>'
            f'{fangs}'
        )
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({sx:.3f},{scale:.3f})" filter="url(#paint)">{body}</g>'


# ---------------------------------------------------------------------------
# Props Library (Expanded with Exact @MackExplains7 Props from final_step_156.png & C27Dd23jZzA!)
# ---------------------------------------------------------------------------
def prop_svg(kind: str, x: float, y: float, scale: float = 1.0, cross_out: bool = False) -> str:
    k = (kind or "office_building").lower().strip()
    if k == "grid_map":  # Exact crumpled yellow grid map from final_step_156.png!
        inner = (
            f'<path d="M-86,-66 L-28,-78 L32,-64 L92,-76 L76,68 L18,56 L-36,74 L-94,62 Z" '
            f'fill="#e8d282" stroke="{INK}" stroke-width="4.8" stroke-linejoin="round"/>'
            f'<path d="M-28,-78 L-36,74 M32,-64 L18,56 M-88,-20 L86,-28 M-90,22 L80,14" '
            f'stroke="{INK}" stroke-width="3.4"/>'
        )
    elif k == "envelope":  # Exact @MackExplains7 0:09 "inbox" envelope
        inner = (
            f'<rect x="-96" y="-64" width="192" height="128" rx="8" fill="#ffffff" stroke="{INK}" stroke-width="5.2"/>'
            f'<polyline points="-94,-62 0,12 94,-62" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<circle cx="82" cy="-56" r="24" fill="#ef4444" stroke="{INK}" stroke-width="3.8"/>'
            f'<text x="82" y="-47" text-anchor="middle" font-size="26" font-weight="900" fill="#fff">99</text>'
        )
    elif k == "cigarette":  # Exact @MackExplains7 0:28 "Not cigarettes..."
        inner = (
            f'<rect x="-112" y="-18" width="160" height="36" fill="#ffffff" stroke="{INK}" stroke-width="4.8"/>'
            f'<rect x="-112" y="-18" width="54" height="36" fill="#d97706" stroke="{INK}" stroke-width="4.8"/>'
            f'<rect x="48" y="-18" width="18" height="36" fill="#ef4444" stroke="{INK}" stroke-width="4.2"/>'
            f'<path d="M68,-26 Q86,-56 64,-82 Q88,-106 72,-130" fill="none" stroke="#9ca3af" stroke-width="8" stroke-linecap="round"/>'
        )
    elif k == "rain_clouds":  # 37az4NUJgqQ 0:11 reading storm clouds
        inner = (
            f'<path d="M-95,10 Q-112,8 -106,-14 Q-98,-32 -72,-28 Q-56,-56 -20,-54 Q12,-58 28,-34 Q58,-46 80,-24 Q108,-18 100,6 Q92,16 70,14 L-82,14 Z" fill="#94a3b8" stroke="{INK}" stroke-width="4.8"/>'
            f'<path d="M-52,32 L-62,64 M-12,32 L-22,64 M28,32 L18,64 M64,32 L54,64" stroke="#3b82f6" stroke-width="6" stroke-linecap="round"/>'
        )
    elif k == "sun_clock":
        inner = (
            f'<circle cx="0" cy="0" r="62" fill="#fde68a" stroke="{INK}" stroke-width="4.8"/>'
            + "".join(
                f'<line x1="0" y1="-78" x2="0" y2="-102" stroke="{INK}" stroke-width="5" stroke-linecap="round" transform="rotate({a})"/>'
                for a in range(0, 360, 45)
            )
        )
    elif k == "office_building":
        inner = (
            f'<rect x="-82" y="-118" width="164" height="226" fill="#9ca3af" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-24" y="54" width="48" height="54" fill="#4b5563" stroke="{INK}" stroke-width="4.2"/>'
            + "".join(f'<rect x="{wx}" y="{wy}" width="32" height="30" fill="#4b5563" stroke="{INK}" stroke-width="3.6"/>' for wy in (-94, -48, -2) for wx in (-62, -16, 30))
        )
    elif k == "alarm_clock":
        inner = (
            f'<circle cx="-58" cy="-74" r="24" fill="#dc2626" stroke="{INK}" stroke-width="4.5"/>'
            f'<circle cx="58" cy="-74" r="24" fill="#dc2626" stroke="{INK}" stroke-width="4.5"/>'
            f'<circle cx="0" cy="0" r="82" fill="#ffffff" stroke="{INK}" stroke-width="6"/>'
            f'<line x1="0" y1="0" x2="0" y2="-46" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
            f'<line x1="0" y1="0" x2="38" y2="14" stroke="#dc2626" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="0" cy="0" r="7" fill="{INK}"/>'
        )
    elif k == "smartphone":
        inner = (
            f'<rect x="-54" y="-96" width="108" height="192" rx="16" fill="#f59e0b" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-42" y="-76" width="84" height="142" fill="#e0f2fe" stroke="{INK}" stroke-width="3.6"/>'
            f'<circle cx="0" cy="80" r="8" fill="{INK}"/>'
            f'<rect x="-28" y="-56" width="56" height="18" rx="4" fill="#ef4444" stroke="{INK}" stroke-width="2.5"/>'
            f'<rect x="-28" y="-26" width="56" height="18" rx="4" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>'
        )
    elif k == "tv_netflix":
        inner = (
            f'<rect x="-98" y="-70" width="196" height="132" rx="12" fill="#3b82f6" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-82" y="-54" width="164" height="98" fill="#1e293b" stroke="{INK}" stroke-width="3.8"/>'
            f'<line x1="-22" y1="62" x2="-42" y2="94" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
            f'<line x1="22" y1="62" x2="42" y2="94" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
            f'<text x="0" y="14" text-anchor="middle" font-family="Arial Black, sans-serif" font-size="68" fill="#ef4444">N</text>'
        )
    elif k == "calendar":
        inner = (
            f'<rect x="-82" y="-72" width="164" height="156" rx="10" fill="#ffffff" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-82" y="-72" width="164" height="44" rx="8" fill="#dc2626" stroke="{INK}" stroke-width="5"/>'
            f'<text x="0" y="42" text-anchor="middle" font-size="66" font-weight="900" fill="{INK}">31</text>'
        )
    elif k == "bone_flute":
        inner = (
            f'<path d="M-128,-12 Q-144,-26 -136,-42 Q-122,-48 -114,-30 L114,-30 Q124,-48 138,-40 Q146,-22 128,-10 '
            f'Q146,6 136,22 Q122,28 114,12 L-114,12 Q-122,28 -138,20 Q-146,4 -128,-12 Z" '
            f'fill="#f5f0dc" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            + "".join(f'<circle cx="{hx}" cy="-9" r="9" fill="#292524" stroke="{INK}" stroke-width="3"/>' for hx in (-64, -32, 0, 32, 64))
        )
    elif k == "shell_necklace":
        inner = (
            f'<path d="M-96,-58 Q0,78 96,-58" fill="none" stroke="#854d0e" stroke-width="6" stroke-linecap="round"/>'
            + "".join(f'<ellipse cx="{bx}" cy="{by}" rx="16" ry="20" fill="#fde68a" stroke="{INK}" stroke-width="3.8"/><circle cx="{bx}" cy="{by - 6}" r="4" fill="{INK}"/>' for bx, by in ((-62, -16), (-32, 6), (0, 14), (32, 6), (62, -16)))
        )
    elif k == "cave_painting":
        inner = (
            f'<rect x="-125" y="-88" width="250" height="176" rx="14" fill="#c9a87c" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-78,24 Q-72,-32 -12,-38 L52,-36 Q84,-42 92,-16 L76,4 L64,46 M44,4 L36,44 M-38,2 L-46,46 M-62,6 L-72,44" '
            f'fill="none" stroke="#6b2116" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    elif k == "skeleton_pair":
        inner = (
            f'<g transform="translate(-58,0)"><circle cx="0" cy="-76" r="24" fill="#f5f5f4" stroke="{INK}" stroke-width="4.2"/>'
            f'<line x1="0" y1="-52" x2="0" y2="26" stroke="{INK}" stroke-width="6"/>'
            f'<line x1="-22" y1="-34" x2="22" y2="-34" stroke="{INK}" stroke-width="4.5"/><line x1="-18" y1="-12" x2="18" y2="-12" stroke="{INK}" stroke-width="4.5"/>'
            f'<path d="M0,26 L-18,86 M0,26 L18,86" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/></g>'
            f'<g transform="translate(58,18) scale(0.84)"><circle cx="0" cy="-76" r="24" fill="#e7e5e4" stroke="{INK}" stroke-width="4.2"/>'
            f'<path d="M0,-52 Q16,-12 0,26" fill="none" stroke="{INK}" stroke-width="6"/>'
            f'<path d="M0,26 L-18,86 M0,26 L18,86" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/></g>'
        )
    elif k == "tooth_pair":
        inner = (
            f'<path d="M-86,-56 Q-62,-78 -36,-56 Q-18,-36 -28,16 L-40,68 L-58,28 L-74,68 L-90,16 Q-100,-36 -86,-56 Z" fill="#ffffff" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M32,-56 Q56,-78 82,-56 Q100,-36 90,16 L78,68 L60,28 L44,68 L28,16 Q18,-36 32,-56 Z" fill="#fef08a" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="64" cy="-18" r="14" fill="#3f3f46" stroke="{INK}" stroke-width="3.5"/>'
        )
    elif k == "steak_plate":
        inner = (
            f'<ellipse cx="0" cy="24" rx="108" ry="52" fill="#ffffff" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-54,18 Q-62,-24 -12,-28 Q48,-32 62,14 Q52,44 -14,42 Q-48,40 -54,18 Z" fill="#b45309" stroke="{INK}" stroke-width="4.5"/>'
            f'<ellipse cx="14" cy="4" rx="14" ry="9" fill="#fef3c7" stroke="{INK}" stroke-width="3"/>'
        )
    elif k == "stone_tool":
        inner = (
            f'<path d="M0,-96 L56,-22 L42,74 Q0,98 -42,74 L-56,-22 Z" fill="#9ca3af" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M0,-96 L10,-12 L-16,44 M10,-12 L42,22" fill="none" stroke="#4b5563" stroke-width="3.5"/>'
        )
    elif k == "brain":
        inner = (
            f'<path d="M-74,10 Q-96,-34 -56,-64 Q-26,-88 10,-72 Q58,-86 82,-42 Q102,4 66,38 Q36,64 -8,48 Q-58,62 -74,10 Z" fill="#fda4af" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-42,-28 Q-12,-42 14,-22 M-28,12 Q8,-4 38,16" fill="none" stroke="#9f1239" stroke-width="4" stroke-linecap="round"/>'
        )
    elif k == "fire_pit":
        return campfire(x, y + 36, scale=scale * 1.1)
    elif k == "money_stack":
        inner = (
            f'<rect x="-86" y="-42" width="172" height="84" rx="8" fill="#4ade80" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-26" y="-42" width="52" height="84" fill="#fef08a" stroke="{INK}" stroke-width="4"/>'
            f'<text x="0" y="18" text-anchor="middle" font-size="56" font-weight="900" fill="{INK}">$</text>'
        )
    elif k == "clock":
        inner = (
            f'<circle cx="0" cy="0" r="82" fill="#ffffff" stroke="{INK}" stroke-width="5.5"/>'
            f'<line x1="0" y1="0" x2="0" y2="-48" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
            f'<line x1="0" y1="0" x2="40" y2="16" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
        )
    else:
        inner = (
            f'<circle cx="-14" cy="-18" r="64" fill="#e0f2fe" stroke="{INK}" stroke-width="6"/>'
            f'<line x1="34" y1="30" x2="94" y2="90" stroke="#7c4a1e" stroke-width="18" stroke-linecap="round"/>'
        )

    red_x = (
        f'<path d="M-108,-108 L108,108 M108,-108 L-108,108" stroke="#dc2626" stroke-width="17" stroke-linecap="round"/>'
        if cross_out else ""
    )
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.3f})" filter="url(#paint)">{inner}{red_x}</g>'


WORLD_MAP_PATHS = """
  <path d="M180,220 L310,185 L445,210 L495,295 L435,380 L385,435 L395,485 L340,468 L280,395 L230,360 L195,295 Z" fill="#6b8e57" stroke="#141414" stroke-width="4" stroke-linejoin="round"/>
  <path d="M510,145 L625,130 L650,210 L555,240 Z" fill="#6b8e57" stroke="#141414" stroke-width="4" stroke-linejoin="round"/>
  <path d="M405,495 L505,525 L565,615 L525,755 L465,865 L425,840 L420,695 L375,585 Z" fill="#6b8e57" stroke="#141414" stroke-width="4" stroke-linejoin="round"/>
  <path d="M775,205 L915,180 L985,235 L955,325 L865,355 L780,340 L745,285 Z" fill="#6b8e57" stroke="#141414" stroke-width="4" stroke-linejoin="round"/>
  <path d="M770,378 L925,368 L1045,455 L1030,575 L965,735 L895,775 L845,675 L830,555 L745,495 Z" fill="#6b8e57" stroke="#141414" stroke-width="4" stroke-linejoin="round"/>
  <path d="M975,185 L1295,165 L1540,215 L1565,335 L1455,445 L1365,515 L1285,475 L1220,530 L1145,445 L1055,435 L965,355 Z" fill="#6b8e57" stroke="#141414" stroke-width="4" stroke-linejoin="round"/>
  <path d="M1395,625 L1565,615 L1615,715 L1545,795 L1415,775 L1375,705 Z" fill="#6b8e57" stroke="#141414" stroke-width="4" stroke-linejoin="round"/>
"""

REGION_COORDS = {
    "north america": (330, 310), "usa": (335, 325), "south america": (470, 640),
    "paraguay": (485, 685), "europe": (855, 275), "france": (815, 290),
    "germany": (860, 265), "spain": (785, 322), "africa": (910, 535),
    "botswana": (925, 685), "south africa": (920, 735), "tanzania": (975, 585),
    "ethiopia": (985, 515), "kenya": (980, 555), "middle east": (1065, 385),
    "anatolia": (985, 345), "asia": (1260, 320), "india": (1220, 445),
    "china": (1360, 345), "siberia": (1290, 215), "australia": (1495, 705),
}
