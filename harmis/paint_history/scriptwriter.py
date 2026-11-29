"""V3 @MackExplains7 Forensic-Matched Viral Hook & 2-3 Second Micro-Beat Scriptwriter.

Directly modeled on @MackExplains7's 1.7M-view #1 video (C27Dd23jZzA) & 97K breakout (37az4NUJgqQ):
  - Wikipedia real-fact grounding BEFORE writing (prevents hallucinated dates/countries!)
  - Unstoppable 0:00-0:25 HOOK SEQUENCE: sensory immersion -> modern comedy contrast ->
    tight close-up reaction smirk -> witty aside joke -> huge open-loop curiosity gap!
  - 2.0 to 3.5 second vocal-locked visual beats (5-11 spoken words per scene!)
  - Every single scene carries its own bespoke `scene_type`, `params`, AND condition-matched `sfx`!
"""
import json
import re
from typing import Any

import requests

from ..llm_router import generate

VALID_SCENES = {
    "closeup_reaction", "action_stride", "campfire_night", "smoke_inhale",
    "sunset_solitary", "bedroom_wakeup", "dotted_mystery", "scale_timeline",
    "annotated_scene", "comedy_gag_x", "savannah_scene", "cave_scene",
    "modern_office", "chalkboard", "world_map", "skeptical_group",
    "impact_statement", "ink_versus", "predator_scene", "artifact_scene",
}

VALID_SFX = {
    "fire_crackle", "wind_night", "alarm_ring", "record_scratch", "chalk",
    "predator", "red_x", "ping", "whoosh", "whoosh_deep", "sub_drop",
    "riser", "paper_flip", "tick", "pop", "click", "zoom", "impact", "bass_hit", "none",
}

VALID_PROPS = {
    "grid_map", "envelope", "cigarette", "rain_clouds", "sun_clock",
    "office_building", "alarm_clock", "smartphone", "tv_netflix", "calendar",
    "bone_flute", "shell_necklace", "cave_painting", "skeleton_pair",
    "tooth_pair", "steak_plate", "stone_tool", "brain", "fire_pit",
    "money_stack", "clock", "magnifying_glass",
}
VALID_ANIMALS = {"mammoth", "cave_lion", "sabertooth", "hyena", "cave_bear", "wolf"}
VALID_POSES = {
    "striding", "standing", "sitting", "sitting_smoke", "kneeling_inhale",
    "poking_fire", "lounging", "running", "chin_stroke", "arms_wide",
    "stop_palm", "shrugging", "arms_crossed", "holding_spear",
    "holding_torch", "roasting", "pointing", "working_laptop",
}
VALID_EXPRS = {
    "determined", "smirk", "squint_smoke", "blissful", "awe_o", "shocked",
    "tired_bags", "skeptical", "peaceful", "smiling", "curious_up",
}
VALID_HAIRS = {"bald", "shaggy", "spiky", "long_female", "modern"}


def fetch_verified_facts(topic: str) -> str:
    """Pull 3 concise verified Wikipedia snippets so the script NEVER hallucinates dates or countries."""
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "query", "list": "search", "srsearch": topic, "srlimit": 3, "format": "json"},
            headers={"User-Agent": "HarmisResearchBot/2.0"},
            timeout=8,
        )
        r.raise_for_status()
        hits = r.json().get("query", {}).get("search", [])
        notes = []
        for h in hits[:3]:
            clean_snip = re.sub(r"<[^>]+>", "", h.get("snippet", ""))
            notes.append(f"- {h['title']}: {clean_snip}")
        if notes:
            print(f"[paint_script] grounded with {len(notes)} Wikipedia references")
            return "\n".join(notes)
    except Exception as e:
        print(f"[paint_script] wiki grounding skipped: {str(e)[:70]}")
    return ""


def _lang_instructions(lang: str) -> str:
    if lang == "hi":
        return (
            "LANGUAGE: Sharp, witty, engaging Indian Hinglish narration (Devanagari Hindi + English nouns in Latin).\n"
            "- Keep visual labels, thought bubbles, and `thumb_text` punchy uppercase English so they pop cleanly."
        )
    return (
        "LANGUAGE: Exact @MackExplains7 American English — hypnotic second-person cold open, wry dry humor, "
        "relatable modern office/phone jokes, punchy short clauses (5–11 words per cut!), zero AI clichés."
    )


SCENE_CATALOG_V3 = """16 BESPOKE @MackExplains7 `scene_type` VALUES (use varied framing: Wide -> Close-Up -> White Gag -> Diagram!):
1. "campfire_night": Dark navy night sky, acacia silhouettes, 3 cavemen around smoking campfire. params: {"label":"optional 2 words"}
2. "sunset_solitary": Warm orange sunset, solitary caveman gazing out. params: {"pose":"standing", "expr":"curious_up", "hair":"shaggy", "style":"caveman"}
3. "bedroom_wakeup": Slate-blue wall, gray bed, groggy waking modern stickman + crossed-out phone & alarm. params: {"expr":"tired_bags"}
4. "comedy_gag_x": Stark white BG — EITHER shrugging caveman between 2 red-X props {"mode":"props","props":["tv_netflix","smartphone"],"labels":["NO NETFLIX","NO PHONE"],"cross_out":true} OR 2-person funny aside gag w/ big red X {"mode":"two_char_gag","top_label":"NOT THIS GUY"}.
5. "closeup_reaction": TIGHT HEAD-AND-SHOULDERS CLOSE-UP! params: {"bg":"#ffffff|#8ca2ab|#d6be96", "pose":"chin_stroke|arms_wide|stop_palm|arms_crossed", "expr":"smirk|blissful|determined|shocked|awe_o", "hair":"shaggy|bald", "style":"caveman|modern", "motion":"shake|joy|sweat|", "bubble":"optional short 4-7 word thought bubble", "prop":"optional envelope|cigarette|smartphone|alarm_clock", "cross_out":true|false, "label":"optional 1-2 words"}
6. "smoke_inhale": Warm tan backdrop, caveman squinting in thick curling fire smoke OR leaning in to inhale! params: {"pose":"sitting_smoke|kneeling_inhale", "expr":"squint_smoke|shocked|curious_up", "header":"optional FIRST TIME"}
7. "action_stride": Textured slate-blue sky + olive ground, stickman striding w/ floating prop (grid_map|rain_clouds|sun_clock|brain|smartphone). params: {"prop":"grid_map", "pose":"striding", "expr":"determined|awe_o", "hair":"bald|shaggy", "style":"modern|caveman", "cross_out":false, "label":"optional"}
8. "dotted_mystery": Pure white BG connecting caveman -> giant dotted '?' circle -> modern guy. params: {"label":"SOMEWHERE. SOME POINT.", "left_label":"50,000 BC", "right_label":"TODAY"}
9. "scale_timeline": Pure white BG w/ top bracket + 16 repeating mini-icons (flame|smoke|skull)! params: {"title":"A VERY. VERY. LONG TIME.", "start_label":"1,000,000 YRS AGO", "end_label":"TODAY", "motif":"flame|smoke|skull"}
10. "annotated_scene": Warm cave hearth interior w/ caveman poking fire + 3 red arrow callouts! params: {"callouts":["SUSTAINED","DELIBERATE","CONTAINED"]}
11. "savannah_scene": Full daylight/sunset savannah w/ campfire & 1-3 stickmen. params: {"time_of_day":"day|sunset", "trees":"acacia|pine", "campfire":true, "animal":"optional mammoth|cave_lion|hyena|cave_bear|sabertooth|wolf", "characters":[{"pose":"roasting|standing|sitting|lounging|holding_spear","expr":"smiling|curious_up|peaceful","hair":"shaggy|bald","style":"caveman|modern"}]}
12. "cave_scene": Cozy cave opening to snowy mammoth or starry night + fire + cavemen. params: {"outside":"snow|night"}
13. "world_map": Pure white BG + olive world map + red pins. params: {"title":"optional", "pins":[{"region":"south africa|botswana|tanzania|france|germany|spain|anatolia|africa|europe|asia","label":"Site"}]}
14. "chalkboard": Cream wall + green chalkboard + magnifying glass. params: {"title":"What we Know", "notes":["short fact 1","short fact 2"]}
15. "skeptical_group": Pure white BG + 3 furrowed skeptical stickmen + thought bubble. params: {"thought":"Wait, how do we know?"}
16. "impact_statement": Warm ochre strata canvas + caveman + HUGE bold impact word! params: {"word":"HARDWIRED", "sub":"3-5 word punchline", "pose":"standing|holding_torch|holding_spear", "expr":"determined|shocked"}
17. "predator_scene": Dramatic sunset/snow savannah w/ caveman + giant prehistoric beast. params: {"env":"sunset|snow|night", "animal":"cave_lion|sabertooth|hyena|cave_bear|mammoth|wolf", "pose":"holding_torch|holding_spear", "expr":"shocked|determined"}
18. "ink_versus": Pure white split comparison. params: {"left_title":"A","left_points":["pt1","pt2"],"left_animal":"optional","right_title":"B","right_points":["pt1","pt2"]}

AVAILABLE `sfx` TAGS (pick the EXACT condition-matched sound for EVERY scene!):
fire_crackle, wind_night, alarm_ring, record_scratch, red_x, ping, whoosh, whoosh_deep, sub_drop, riser, paper_flip, chalk, tick, pop, zoom, predator, bass_hit, none"""

SYSTEM_V3 = """You are the head scriptwriter and visual director of @MackExplains7 (1.7M views/video).
CRITICAL VIRAL LAWS:
1. HOOK FIRST (0:00-0:25): Grab the viewer in second 1 with vivid second-person sensory immersion, witty modern contrast
   ('No Netflix. No phone. No existential dread about your inbox.'), a funny relatable aside, and an irresistible open loop
   ('Because here is the thing nobody tells you... And the evidence is genuinely insane.').
2. 2-3 SECOND MICRO-BEATS: EVERY `spoken` field MUST be SHORT — 5 to 11 words (~2.0 to 3.5 seconds of narration!) —
   and its `scene_type` + `params` MUST literally visualize the EXACT words spoken in those 2-3 seconds!
3. CONDITION-MATCHED SFX: Every scene MUST pick the exact `sfx` tag matching the visual/vocal moment.
4. NEVER repeat the same `scene_type` twice in a row. Alternate warm scenes, tight close-up reactions, and stark white gags/diagrams!
5. REAL VERIFIED FACTS ONLY: Never invent fake locations/dates or put humans with dinosaurs.
6. Return ONLY valid RFC-8259 JSON. Never put double quotes inside spoken text (use single quotes for inner dialogue)."""


def _generate_hook_and_meta(topic: str, lang: str, facts: str) -> dict[str, Any]:
    """Call 1: Metadata + High-CTR Thumbnail + Unstoppable 9-beat (2.5s/cut) Viral Hook Chapter."""
    prompt = f"""Create the metadata, thumbnail, and OPENING HOOK CHAPTER (exactly 9 rapid 2–3 second beats, 5–11 words each) for:
TOPIC: {topic}
VERIFIED REFERENCE NOTES:
{facts or '(Use only well-established mainstream anthropology & archaeology)'}

{_lang_instructions(lang)}

OPENING HOOK SEQUENCE (9 beats, ~24 seconds total, exact @MackExplains7 1.7M-view rhythm):
- Beat 1 (0:00): Sensory immersion ('You are standing around a fire...' / 'Imagine waking up...') -> scenic opener + ambient SFX (`fire_crackle` or `alarm_ring`)
- Beat 2 (0:02): Mood beat ('The sun just went down.' / 'You step outside barefoot.') -> `sunset_solitary` or `action_stride` + `wind_night`/`whoosh`
- Beat 3 (0:05): Modern contrast red-X gag ('No Netflix. No phone.') -> `comedy_gag_x` + `red_x`
- Beat 4 (0:08): Tight close-up comedic beat ('No existential dread about your inbox.') -> `closeup_reaction` (`arms_wide`, `blissful`, `motion:"joy"`, `prop:"envelope"`) + `ping`
- Beat 5 (0:11): Visceral problem / sensory conflict -> `smoke_inhale` or `predator_scene` or `action_stride` + matching foley SFX
- Beat 6 (0:14): Mystery pivot ('And somewhere, at some point...') -> `dotted_mystery` + `whoosh_deep`
- Beat 7 (0:17): Tight close-up smirk + thought bubble ('One ancestor thought, Wait, what if...') -> `closeup_reaction` (`chin_stroke`, `smirk`, `bubble:"WAIT, WHAT IF?"`) + `record_scratch`
- Beat 8 (0:20): Funny modern disclaimer ('Not the guy outside the office...') -> `comedy_gag_x` (`two_char_gag`) or `closeup_reaction` (`stop_palm`, `motion:"shake"`) + `red_x`
- Beat 9 (0:23): Open-loop twist promise ('And the evidence for this is genuinely insane.') -> `impact_statement` + `sub_drop`

{SCENE_CATALOG_V3}

Return ONLY valid compact JSON:
{{
  "yt_title": "Catchy curiosity question <= 65 chars",
  "thumb_text": "2-3 ALL-CAPS WORDS (e.g. HIGH ALL DAY, SURVIVED HOW?, LOST POWERS?)",
  "yt_description_hook": "2-sentence curiosity hook",
  "yt_tags": ["10 relevant tags"],
  "music_style": "mystery | curious | ambient",
  "thumb_scene": {{"scene_type": "campfire_night|savannah_scene|predator_scene|smoke_inhale|cave_scene", "params": {{...}}}},
  "chapter_title": "Short Hook Chapter Title",
  "paragraphs": [
    {{"scenes": [{{"spoken": "5-11 words", "scene_type": "...", "sfx": "...", "params": {{...}}}}]}}
  ]
}}"""
    raw = generate(prompt, system=SYSTEM_V3, json_mode=True, temperature=0.82)
    return json.loads(raw)


def _generate_body_chapter(
    topic: str,
    lang: str,
    ch_num: int,
    ch_goal: str,
    prev_line: str,
    facts: str,
    num_beats: int = 8,
) -> dict[str, Any]:
    """Generate one tight, rapid-cut body chapter (every beat 5-11 words = 2-3s, bespoke visual + SFX)."""
    prompt = f"""Write Chapter {ch_num} of the @MackExplains7-style video on: {topic}
Chapter Focus: {ch_goal}
Continue seamlessly right after: '{prev_line}'
VERIFIED FACTS (use ONLY accurate geography & dates):
{facts or '(Use strictly verified mainstream anthropology & archaeology)'}

{_lang_instructions(lang)}

Write EXACTLY {num_beats} rapid visual beats (grouped into 2 paragraphs).
CRITICAL RULES:
- Each `spoken` line MUST be 6 to 12 words (~2.3–3.5 seconds!).
- Each beat MUST literally illustrate the spoken words and include the best condition-matched `sfx` tag.
- Use rich variety: include `scale_timeline`, `world_map`, `annotated_scene`, `closeup_reaction`, `action_stride`, `chalkboard`, `skeptical_group`, `impact_statement`. NEVER repeat the same `scene_type` twice in a row!

{SCENE_CATALOG_V3}

Return ONLY valid compact JSON:
{{
  "chapter_title": "Short Chapter Title",
  "paragraphs": [
    {{"scenes": [{{"spoken": "6-12 words", "scene_type": "...", "sfx": "...", "params": {{...}}}}]}}
  ]
}}"""
    raw = generate(prompt, system=SYSTEM_V3, json_mode=True, temperature=0.8)
    return json.loads(raw)


def _clean_text(s: Any, default: str = "") -> str:
    txt = str(s or default).strip()
    txt = re.sub(r"^(?:timeline|annotated|diagram|visual|scene\s*\d+|beat\s*\d+|narration)\s*:\s*", "", txt, flags=re.I)
    for bad in ("delve into ", "in conclusion, ", "it is important to note that "):
        txt = re.sub(re.escape(bad), "", txt, flags=re.I)
    return txt.strip()


def _pick(val: Any, valid: set[str], default: str) -> str:
    s = str(val or default).lower().strip()
    return s if s in valid else default


def _sanitize_scene(sc: dict[str, Any], idx: int) -> dict[str, Any] | None:
    spoken = _clean_text(sc.get("spoken"))
    if not spoken:
        return None
    st = _pick(sc.get("scene_type"), VALID_SCENES, "action_stride")
    sfx = _pick(sc.get("sfx"), VALID_SFX, "")
    rp = sc.get("params") if isinstance(sc.get("params"), dict) else {}
    p: dict[str, Any] = {}

    if st == "closeup_reaction":
        p["bg"] = rp.get("bg") if rp.get("bg") in ("#ffffff", "#8ca2ab", "#d6be96", "#f3efe6") else "#ffffff"
        p["pose"] = _pick(rp.get("pose"), VALID_POSES, "chin_stroke")
        p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "smirk")
        p["hair"] = _pick(rp.get("hair"), VALID_HAIRS, "shaggy")
        p["style"] = "modern" if str(rp.get("style", "")).lower() == "modern" else "caveman"
        p["motion"] = str(rp.get("motion", "")).lower() if str(rp.get("motion", "")).lower() in ("shake", "joy", "sweat") else ""
        if rp.get("bubble"):
            bub = _clean_text(rp.get("bubble"))[:42].upper()
            p["bubble"] = "WAIT... WHAT IF?" if bub in (".", "..", "...") else bub
        if rp.get("prop"):
            p["prop"] = _pick(rp.get("prop"), VALID_PROPS, "envelope")
            p["cross_out"] = bool(rp.get("cross_out", True))
        if rp.get("label"):
            p["label"] = _clean_text(rp.get("label"))[:26].upper()
    elif st == "action_stride":
        p["prop"] = _pick(rp.get("prop"), VALID_PROPS, "grid_map") if rp.get("prop", "grid_map") else ""
        p["pose"] = _pick(rp.get("pose"), VALID_POSES, "striding")
        p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "determined")
        p["hair"] = _pick(rp.get("hair"), VALID_HAIRS, "bald")
        p["style"] = "caveman" if str(rp.get("style", "")).lower() == "caveman" else "modern"
        p["cross_out"] = bool(rp.get("cross_out", False))
        p["label"] = _clean_text(rp.get("label"), "")[:24].upper()
    elif st == "campfire_night":
        p["label"] = _clean_text(rp.get("label"), "")[:24].upper()
    elif st == "smoke_inhale":
        p["pose"] = "kneeling_inhale" if "kneel" in str(rp.get("pose", "")).lower() else "sitting_smoke"
        p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "squint_smoke")
        p["header"] = _clean_text(rp.get("header"), "")[:24].upper()
    elif st == "sunset_solitary":
        p["pose"] = _pick(rp.get("pose"), VALID_POSES, "standing")
        p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "curious_up")
        p["hair"] = _pick(rp.get("hair"), VALID_HAIRS, "shaggy")
        p["style"] = "modern" if str(rp.get("style", "")).lower() == "modern" else "caveman"
    elif st == "bedroom_wakeup":
        p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "tired_bags")
        p["hair"] = _pick(rp.get("hair"), VALID_HAIRS, "bald")
    elif st == "dotted_mystery":
        p["label"] = _clean_text(rp.get("label"), "SOMEWHERE. SOME POINT.")[:30].upper()
        p["left_label"] = _clean_text(rp.get("left_label"), "50,000 BC")[:16].upper()
        p["right_label"] = _clean_text(rp.get("right_label"), "TODAY")[:14].upper()
    elif st == "scale_timeline":
        p["title"] = _clean_text(rp.get("title"), "A VERY. VERY. LONG TIME.")[:32].upper()
        p["start_label"] = _clean_text(rp.get("start_label"), "1,000,000 YRS AGO")[:22].upper()
        p["end_label"] = _clean_text(rp.get("end_label"), "TODAY")[:14].upper()
        p["motif"] = str(rp.get("motif", "flame")).lower() if str(rp.get("motif", "flame")).lower() in ("flame", "smoke", "skull") else "flame"
    elif st == "annotated_scene":
        cs = rp.get("callouts") if isinstance(rp.get("callouts"), list) else []
        p["callouts"] = [_clean_text(c)[:16].upper() for c in cs[:3] if _clean_text(c)] or ["SUSTAINED", "DELIBERATE", "CONTAINED"]
    elif st == "comedy_gag_x":
        if str(rp.get("mode", "")).lower() == "two_char_gag":
            p["mode"] = "two_char_gag"
            p["top_label"] = _clean_text(rp.get("top_label"), "NOT THIS GUY")[:26].upper()
        else:
            p["mode"] = "props"
            props = rp.get("props") if isinstance(rp.get("props"), list) else []
            p["props"] = [_pick(x, VALID_PROPS, "tv_netflix") for x in props[:2]] or ["tv_netflix", "smartphone"]
            lbls = rp.get("labels") if isinstance(rp.get("labels"), list) else []
            p["labels"] = [_clean_text(x)[:18].upper() for x in lbls[:2]]
            p["cross_out"] = bool(rp.get("cross_out", True))
            p["pose"] = _pick(rp.get("pose"), VALID_POSES, "shrugging")
            p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "curious_up")
            p["hair"] = _pick(rp.get("hair"), VALID_HAIRS, "shaggy")
            p["style"] = "modern" if str(rp.get("style", "")).lower() == "modern" else "caveman"
    elif st == "savannah_scene":
        p["time_of_day"] = str(rp.get("time_of_day", "day")).lower() if str(rp.get("time_of_day", "day")).lower() in ("day", "sunset", "night") else "day"
        p["trees"] = "pine" if str(rp.get("trees", "acacia")).lower() == "pine" else "acacia"
        p["campfire"] = bool(rp.get("campfire", True))
        ani = str(rp.get("animal", "")).lower()
        for a in VALID_ANIMALS:
            if a in ani:
                p["animal"] = a
                break
        chars = rp.get("characters") if isinstance(rp.get("characters"), list) else []
        p["characters"] = [
            {
                "pose": _pick(c.get("pose"), VALID_POSES, "standing"),
                "expr": _pick(c.get("expr"), VALID_EXPRS, "curious_up"),
                "hair": _pick(c.get("hair"), VALID_HAIRS, "shaggy"),
                "style": "modern" if str(c.get("style", "")).lower() == "modern" else "caveman",
            }
            for c in chars[:3] if isinstance(c, dict)
        ] or [{"pose": "standing", "expr": "curious_up", "hair": "shaggy", "style": "caveman"}]
    elif st == "cave_scene":
        p["outside"] = "night" if str(rp.get("outside", "snow")).lower() == "night" else "snow"
    elif st == "world_map":
        p["title"] = _clean_text(rp.get("title"), "")[:36]
        pins = rp.get("pins") if isinstance(rp.get("pins"), list) else []
        p["pins"] = [
            {"region": str(x.get("region", "africa")).lower().strip(), "label": _clean_text(x.get("label"), "Site")[:22]}
            for x in pins[:5] if isinstance(x, dict)
        ] or [{"region": "south africa", "label": "South Africa"}]
    elif st == "chalkboard":
        p["title"] = _clean_text(rp.get("title"), "What we Know")[:34]
        notes = rp.get("notes") if isinstance(rp.get("notes"), list) else []
        p["notes"] = [_clean_text(x)[:48] for x in notes[:3] if _clean_text(x)]
    elif st == "skeptical_group":
        p["thought"] = _clean_text(rp.get("thought"), "Wait, how do we know?")[:34]
    elif st == "impact_statement":
        p["word"] = _clean_text(rp.get("word"), "HARDWIRED")[:16].upper()
        p["sub"] = _clean_text(rp.get("sub"), "")[:42]
        p["pose"] = _pick(rp.get("pose"), VALID_POSES, "standing")
        p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "determined")
        p["hair"] = _pick(rp.get("hair"), VALID_HAIRS, "shaggy")
    elif st == "predator_scene":
        p["env"] = str(rp.get("env", "sunset")).lower() if str(rp.get("env", "sunset")).lower() in ("sunset", "snow", "night") else "sunset"
        p["animal"] = _pick(rp.get("animal"), VALID_ANIMALS, "cave_lion")
        p["pose"] = _pick(rp.get("pose"), VALID_POSES, "holding_torch")
        p["expr"] = _pick(rp.get("expr"), VALID_EXPRS, "shocked")
    elif st == "ink_versus":
        p["left_title"] = _clean_text(rp.get("left_title"), "ANCIENT")[:20].upper()
        p["right_title"] = _clean_text(rp.get("right_title"), "MODERN")[:20].upper()
        p["left_points"] = [_clean_text(x)[:32] for x in (rp.get("left_points") or [])[:3]]
        p["right_points"] = [_clean_text(x)[:32] for x in (rp.get("right_points") or [])[:3]]
    elif st == "artifact_scene":
        p["title"] = _clean_text(rp.get("title"), "")[:32].upper()
        p["subtitle"] = _clean_text(rp.get("subtitle"), "")[:44]
        p["prop"] = _pick(rp.get("prop"), VALID_PROPS, "cave_painting")

    out: dict[str, Any] = {"id": f"sc_{idx:03d}", "spoken": spoken, "scene_type": st, "params": p}
    if sfx:
        out["sfx"] = sfx
    return out


def generate_script(topic: str, lang: str = "en", preview: bool = False) -> dict[str, Any]:
    """Generate a V3 @MackExplains7 hook-first, 2-3s micro-beat script with verified facts & condition SFX."""
    print(f"[paint_script] V3 planning ({'preview' if preview else 'full'}, lang={lang}): {topic}")
    facts = fetch_verified_facts(topic)

    # Chapter 1: Metadata + High-CTR Thumbnail + Unstoppable 9-Beat Viral Hook
    ch1_bundle = _generate_hook_and_meta(topic, lang, facts)
    raw_chapters = [{
        "chapter_title": ch1_bundle.get("chapter_title", "The Hook"),
        "paragraphs": ch1_bundle.get("paragraphs", []),
    }]

    def _last_spoken(ch_obj: dict[str, Any]) -> str:
        for para in reversed(ch_obj.get("paragraphs", [])):
            scs = para.get("scenes", []) if isinstance(para, dict) else []
            if scs and isinstance(scs[-1], dict) and scs[-1].get("spoken"):
                return scs[-1]["spoken"]
        return ""

    prev = _last_spoken(raw_chapters[0])
    body_goals = (
        [("Hard Archaeological Proof & Mind-Blowing Payoff", 8)]
        if preview else
        [
            ("The Oldest Hard Archaeological Evidence (Dates, Sites & Scale Timeline)", 12),
            ("The Viewer's Skepticism & Surprising Science Twist ('Now some of you are thinking...')", 12),
            ("How Ancient Humans Actually Did It Step-by-Step (Annotated Scenes & Vivid Contrast)", 12),
            ("Why It's Still Hardwired Into Us Today & Punchy Closing Loop", 10),
        ]
    )

    for idx, (goal, n_beats) in enumerate(body_goals, 2):
        print(f"[paint_script] writing chapter {idx}: {goal[:48]}")
        ch_data = _generate_body_chapter(topic, lang, idx, goal, prev, facts, num_beats=n_beats)
        raw_chapters.append(ch_data)
        nxt = _last_spoken(ch_data)
        if nxt:
            prev = nxt

    # Sanitize & guarantee zero consecutive duplicate scene types
    norm_chapters = []
    sc_idx = 0
    prev_st = None
    alt_cycle = [
        "closeup_reaction", "action_stride", "comedy_gag_x", "smoke_inhale",
        "dotted_mystery", "scale_timeline", "annotated_scene", "world_map",
        "chalkboard", "skeptical_group", "impact_statement", "campfire_night",
    ]
    for c_i, ch in enumerate(raw_chapters, 1):
        norm_paras = []
        for para in (ch.get("paragraphs") or []):
            norm_scenes = []
            for sc in (para.get("scenes", []) if isinstance(para, dict) else []):
                if not isinstance(sc, dict):
                    continue
                sc_idx += 1
                clean = _sanitize_scene(sc, sc_idx)
                if not clean:
                    sc_idx -= 1
                    continue
                if clean["scene_type"] == prev_st:
                    alt = alt_cycle[sc_idx % len(alt_cycle)]
                    if alt == prev_st:
                        alt = alt_cycle[(sc_idx + 1) % len(alt_cycle)]
                    clean = _sanitize_scene({"spoken": clean["spoken"], "scene_type": alt, "sfx": clean.get("sfx", ""), "params": {}}, sc_idx)
                prev_st = clean["scene_type"]
                norm_scenes.append(clean)
            if norm_scenes:
                norm_paras.append({"scenes": norm_scenes})
        if norm_paras:
            norm_chapters.append({
                "chapter_title": _clean_text(ch.get("chapter_title"), f"Part {c_i}"),
                "paragraphs": norm_paras,
            })

    raw_ts = ch1_bundle.get("thumb_scene")
    thumb_scene = None
    if isinstance(raw_ts, dict) and raw_ts.get("scene_type") in VALID_SCENES:
        ct = _sanitize_scene({"spoken": "thumb", **raw_ts}, 0)
        if ct:
            thumb_scene = {"scene_type": ct["scene_type"], "params": ct["params"]}

    tags = [str(t).strip() for t in (ch1_bundle.get("yt_tags") or []) if str(t).strip()]
    plan = {
        "format": "paint_history",
        "version": 3,
        "topic": topic,
        "lang": lang,
        "preview": preview,
        "yt_title": _clean_text(ch1_bundle.get("yt_title"), topic)[:95],
        "thumb_text": _clean_text(ch1_bundle.get("thumb_text"), "HIGH ALL DAY").upper()[:20],
        "thumb_scene": thumb_scene,
        "yt_description_hook": _clean_text(ch1_bundle.get("yt_description_hook"), f"The untold story of {topic}."),
        "yt_tags": tags[:18] or ["ancient humans", "history", "human evolution", "prehistoric", "animation"],
        "music_style": ch1_bundle.get("music_style") if ch1_bundle.get("music_style") in ("mystery", "curious", "ambient", "tension") else "mystery",
        "chapters": norm_chapters,
        "status": "planned",
    }

    words = sum(len(sc["spoken"].split()) for ch in norm_chapters for p in ch["paragraphs"] for sc in p["scenes"])
    utypes = len({sc["scene_type"] for ch in norm_chapters for p in ch["paragraphs"] for sc in p["scenes"]})
    print(f"[paint_script] V3 done: {len(norm_chapters)} chapters, {sc_idx} micro-beats ({utypes} visual types), ~{words} words")
    return plan
