"""Skill 1: Viral Script & Hook Engine (Shorts 42-52s + Long-Form 8-12m 3-Act Universe).

Enforces:
  - 0:00-0:03 Viral Open-Loop Hook (NEVER slow backstory or bright clock; opens on peak tension).
  - 2.0-3.0s visual cut cadence for Shorts (16-20 distinct shots, zero recycled frames).
  - 4-6s visual cut cadence + 25-30s pattern interrupts for 16:9 Long-Form episodes (8-12 min).
  - Seamless grammatical & visual loop ending + subtle 1s debate overlay (zero end-cards).
  - High-CTR YPP-safe packaging (3 curiosity titles <55 chars, 2-3 word thumbnail spec, zero 'AI' text).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BANNED_OPENERS = (
    "एक साल हो गया",
    "बहुत समय पहले",
    "क्या आपको पता",
    "नमस्ते दोस्तों",
    "आज की कहानी",
    "एक गाँव में",
)

BANNED_ENDINGS = (
    "पार्ट 2 चाहिए",
    "चैनल को सब्सक्राइब",
    "लाइक और शेयर",
    "थैंक्स फॉर वॉचिंग",
)

AI_BANNED_RE = re.compile(r"\b(ai|artificial intelligence|chatgpt|midjourney|generated)\b", re.IGNORECASE)


@dataclass
class ShotBeat:
    shot_id: str
    speaker: str  # narrator | riya | maa_warm | maa_cold | dadi
    text: str
    visual_prompt: str
    hero_end_prompt: str | None = None  # When set, runs Dual-Keyframe I2V motion morph + 3D Depth
    refs: list[str] = field(default_factory=list)  # e.g. ["riya", "haveli"]
    camera_move: str = "dolly_in"  # dolly_in | dolly_out | pan_right | pan_left | tilt_down | whip_in
    sfx: list[str] = field(default_factory=list)
    pause_before: float = 0.10
    pre_twist_silence: float = 0.0  # 0.30s intentional vacuum before climax reveal
    debate_overlay: str | None = None


def validate_horror_script(episode: dict[str, Any]) -> list[str]:
    """Validates a Short or Long-Form script against Step 2 strict viral horror rules."""
    errors: list[str] = []
    fmt = episode.get("format", "short")
    beats = episode.get("beats", [])
    if not beats:
        return ["Script has zero beats."]

    first_text = beats[0]["text"].strip()
    for bad in BANNED_OPENERS:
        if bad in first_text:
            errors.append(f"Banned slow-backstory opener detected in Beat 1: '{bad}'")

    last_text = beats[-1]["text"].strip()
    for bad in BANNED_ENDINGS:
        if bad in last_text or bad in (beats[-1].get("debate_overlay") or ""):
            errors.append(f"Banned CTA end-card phrase detected: '{bad}'")

    if fmt == "short" and len(beats) < 14:
        errors.append(f"Short requires >=14 distinct visual shots for 2-3s cadence; got {len(beats)}.")

    shot_ids = [b["shot_id"] for b in beats]
    if len(shot_ids) != len(set(shot_ids)):
        errors.append("Recycled shot_id detected — every beat must have a unique visual shot.")

    # Zero-AI policy check across titles, description, tags, and script
    blob = json.dumps(episode.get("packaging", {}), ensure_ascii=False) + " " + " ".join(b["text"] for b in beats)
    if AI_BANNED_RE.search(blob):
        errors.append("Zero-AI policy violation: forbidden 'AI' token found in packaging or script.")

    for t in episode.get("packaging", {}).get("titles", []):
        if len(t) > 55:
            errors.append(f"Title exceeds 55 chars ({len(t)}): {t}")

    return errors


def build_dadi_ki_payal_v2_short() -> dict[str, Any]:
    """Returns the V2 benchmark Short ('दादी की पायल', target 45-49s, 17 distinct shots, seamless loop)."""
    return {
        "id": "ep01_v2_dadi_ki_payal",
        "universe": "dadi_ki_payal",
        "format": "short",
        "aspect": "9:16",
        "title_hi": "दादी की पायल",
        "disclaimer": "काल्पनिक कहानी",
        "related_longform_id": "ep01_long_dadi_ki_payal_full",
        "packaging": {
            "titles": [
                "रात 2 बजे दादी ने दरवाज़ा खोलने से क्यों रोका?",
                "माँ के पैरों में मरी हुई दादी की पायल क्यों थी?",
                "दरवाज़े के बाहर दादी थी… तो मेरे पीछे कौन था?",
            ],
            "thumbnail_concept": {
                "headline_hi": "माँ कौन थी?",
                "visual_prompt": (
                    "High-contrast Indian cinematic horror thumbnail: terrified 12-year-old Indian girl Riya "
                    "in crimson kurti on left with a tear rolling down her cheek, looking back in horror as "
                    "a shadowy woman's ankle in emerald saree on right wears a glowing blood-lit silver ghungroo payal."
                ),
            },
            "description": (
                "रात 2 बजे दरवाज़े के बाहर मरी हुई दादी खड़ी थीं… और कमरे के अंदर पीछे माँ।\n"
                "माँ या दादी — आप किसकी बात मानते? कमेंट में लिखो 👇\n\n"
                "पूरी 10 मिनट की कहानी (Full Episode) चैनल के Related Video में देखें।\n\n"
                "नोट: यह एक काल्पनिक हॉरर कहानी है, केवल मनोरंजन के उद्देश्य से बनाई गई है।\n\n"
                "#hindihorror #horrorstory #bhootkikahani"
            ),
            "tags": [
                "hindi horror story",
                "dadi ki payal horror",
                "bhoot ki kahani",
                "indian horror short",
                "darawani kahani",
                "raat 2 baje horror",
            ],
        },
        "beats": [
            {
                "shot_id": "s01_hook_door_slit_eyes",
                "speaker": "narrator",
                "text": "रात दो बजे… मरी हुई दादी ने दरवाज़े के बाहर से कहा —",
                "refs": ["riya", "haveli"],
                "camera_move": "whip_in",
                "sfx": ["hook_riser", "payal_distant"],
                "pause_before": 0.0,
                "visual_prompt": (
                    "Vertical 9:16 extreme cinematic close-up through a narrow 2-inch crack of a weathered dark teak "
                    "wooden Indian bedroom door at 2 AM: 12-year-old Indian girl Riya (matching reference face, two "
                    "braids with red ribbons, crimson block-print kurti) peeking out with wide glistening terrified "
                    "brown eyes, cold blue moonlight cutting across her eyes and trembling fingers gripping the rusted "
                    "iron kundi latch, warm oil-lamp glow dimly behind her, 35mm film grain, zero text."
                ),
                "hero_end_prompt": (
                    "Same exact vertical 9:16 shot 2 seconds later: the wooden door crack widens slightly as Riya's "
                    "terrified eyes widen further in shock, a bead of sweat glistening on her temple under the sharp "
                    "blue moonlight beam, her knuckles whitening on the iron kundi latch, zero text."
                ),
            },
            {
                "shot_id": "s02_hook_dadi_warning_stairs",
                "speaker": "dadi",
                "text": "दरवाज़ा मत खोलना रिया!",
                "refs": ["dadi", "haveli"],
                "camera_move": "dolly_in",
                "sfx": ["wind_gust"],
                "pause_before": 0.06,
                "visual_prompt": (
                    "Vertical 9:16 low-angle POV through a narrow wooden door gap looking onto dark moonlit stone "
                    "stairs of an old Indian house: frail 72-year-old Indian grandmother Dadi (matching reference "
                    "wrinkled face, ash-grey cotton saree ghunghat over silver hair) standing in cold blue moonlight "
                    "mist on the fourth step, eyes filled with desperate fear, raising one frail wrinkled hand "
                    "forward in urgent warning, deep atmospheric shadows, 35mm grain, zero text."
                ),
                "hero_end_prompt": (
                    "Same exact vertical 9:16 low-angle shot 1.8 seconds later: frail elderly Dadi leans forward "
                    "urgently on the moonlit stone stair step, trembling wrinkled palm outstretched closer to the "
                    "door gap in desperate warning as cold fog swirls around the iron railing, zero text."
                ),
            },
            {
                "shot_id": "s03_hook_maa_silhouette_behind",
                "speaker": "narrator",
                "text": "पर मेरे ठीक पीछे तो… मेरी माँ खड़ी थी।",
                "refs": ["riya", "maa", "haveli"],
                "camera_move": "pan_left",
                "sfx": ["sub_thump"],
                "pause_before": 0.08,
                "visual_prompt": (
                    "Vertical 9:16 tense two-layer medium close-up inside a dim Indian bedroom at night: Riya in "
                    "foreground right frozen at the wooden door looking sideways in dread, while out-of-focus in "
                    "the warm flickering diya-lit background behind her stands the dark silhouette of her mother Maa "
                    "in an emerald-teal saree with gold border, dramatic chiaroscuro horror lighting, zero text."
                ),
            },
            {
                "shot_id": "s04_rewind_terrace_stairs",
                "speaker": "narrator",
                "text": "बस दो मिनट पहले, छत की सीढ़ियों से भारी पायल बजती हुई नीचे उतरी थी।",
                "refs": ["haveli"],
                "camera_move": "tilt_down",
                "sfx": ["payal_stair", "payal_stair"],
                "pause_before": 0.12,
                "visual_prompt": (
                    "Vertical 9:16 dramatic high Dutch-angle shot looking down the narrow weathered concrete and "
                    "stone staircase of the old Indian house at 2 AM (matching reference set): cold blue moonlight "
                    "beams through the barred wooden window casting barred shadows across empty wet stone steps, "
                    "tiny brass diya flickering in the wall niche, swirling dust motes, eerie emptiness, zero text."
                ),
            },
            {
                "shot_id": "s05_riya_wakes_in_bed",
                "speaker": "riya",
                "text": "माँ… सुनो ना! बाहर सीढ़ियों पर दादी की पायल बज रही है!",
                "refs": ["riya", "haveli"],
                "camera_move": "dolly_in",
                "sfx": ["cloth_rustle"],
                "pause_before": 0.10,
                "visual_prompt": (
                    "Vertical 9:16 medium close-up of 12-year-old Riya (matching reference face, two braids with red "
                    "ribbons, crimson block-print kurti) sitting bolt upright on a traditional wooden Indian bed at "
                    "night, clutching a patterned cotton razai quilt tightly to her chest, warm flickering brass diya "
                    "light illuminating her frightened face and wide glistening eyes staring toward the door, zero text."
                ),
            },
            {
                "shot_id": "s06_maa_calms_riya",
                "speaker": "maa_warm",
                "text": "चुपचाप सो जा रिया… तेरा वहम है। रात को कुंडी कभी मत खोलना।",
                "refs": ["maa", "riya"],
                "camera_move": "pan_right",
                "sfx": [],
                "pause_before": 0.10,
                "visual_prompt": (
                    "Vertical 9:16 medium close-up of 36-year-old Indian mother Maa (matching reference face, small "
                    "maroon bindi, low bun, emerald-teal cotton saree with gold border and bangles) sitting on the "
                    "edge of the wooden bed in warm dim oil-lamp light, placing a reassuring hand on Riya's shoulder "
                    "while Maa's own eyes glance uneasily toward the latched bedroom door, 35mm cinema grain, zero text."
                ),
            },
            {
                "shot_id": "s07_shadow_under_door_gap",
                "speaker": "narrator",
                "text": "माँ सो गईं… पर वो छन-छन ठीक मेरे दरवाज़े के बाहर आकर रुक गई।",
                "refs": ["haveli"],
                "camera_move": "dolly_in",
                "sfx": ["payal_close_stop", "heartbeat_low"],
                "pause_before": 0.12,
                "visual_prompt": (
                    "Vertical 9:16 floor-level macro horror shot inside the dark Indian bedroom looking at the narrow "
                    "bottom gap beneath the heavy dark teak wooden door: cold blue stair-hall moonlight spilling under "
                    "the door threshold is ominously blocked by two dark motionless foot shadows right outside, "
                    "weathered terracotta-red cement floor, heavy atmosphere, zero text."
                ),
            },
            {
                "shot_id": "s08_trembling_hand_kundi",
                "speaker": "narrator",
                "text": "काँपते हाथों से मैंने लोहे की कुंडी सरकाई… और बाहर झाँका।",
                "refs": ["riya", "haveli"],
                "camera_move": "dolly_in",
                "sfx": ["latch_slide", "door_creak"],
                "pause_before": 0.10,
                "visual_prompt": (
                    "Vertical 9:16 tight macro close-up of Riya's small trembling medium-brown hand and crimson kurti "
                    "sleeve slowly sliding open the heavy rusted iron kundi bolt on the weathered dark teak wooden "
                    "door, cold blue moonlight leaking through the thin opening edge onto her tense fingers, zero text."
                ),
            },
            {
                "shot_id": "s09_single_payal_on_step",
                "speaker": "narrator",
                "text": "चौथी सीढ़ी पर दादी की चाँदी की पायल पड़ी थी… बिल्कुल अकेली।",
                "refs": ["haveli"],
                "camera_move": "dolly_in",
                "sfx": ["metallic_shimmer"],
                "pause_before": 0.12,
                "visual_prompt": (
                    "Vertical 9:16 cinematic macro close-up on the fourth weathered stone step of the dark Indian "
                    "staircase: ONE single antique oxidized silver Indian payal anklet with tiny round ghungroo bells "
                    "lying completely alone in a sharp shaft of cold blue moonlight, tiny dust particles floating "
                    "above the stone step, deep shadows around it, zero text."
                ),
            },
            {
                "shot_id": "s10_dadi_tears_pleading",
                "speaker": "dadi",
                "text": "रिया… कुंडी लगा ले मेरी बच्ची! उसे अंदर मत आने देना!",
                "refs": ["dadi", "haveli"],
                "camera_move": "dolly_in",
                "sfx": ["wind_gust"],
                "pause_before": 0.10,
                "visual_prompt": (
                    "Vertical 9:16 emotional horror close-up of frail 72-year-old Dadi (matching reference wrinkled "
                    "face, ash-grey cotton saree ghunghat over silver hair) standing in the dark moonlit stairwell, "
                    "real glistening tears rolling down her deeply wrinkled cheeks, mouth trembling as she whispers "
                    "a desperate warning toward the door, cold blue rim light, natural shadowy skin, zero text."
                ),
            },
            {
                "shot_id": "s11_dadi_bare_feet_stone",
                "speaker": "riya",
                "text": "दादी… आपके दोनों पैरों में तो पायल है ही नहीं!",
                "refs": ["dadi", "haveli"],
                "camera_move": "tilt_down",
                "sfx": ["heartbeat_mid"],
                "pause_before": 0.08,
                "visual_prompt": (
                    "Vertical 9:16 downward-angled horror close-up on the cold dark stone stair step showing frail "
                    "elderly Dadi's tattered ash-grey cotton saree hem and her two wrinkled bare brown feet and "
                    "ankles — completely bare with NO payal anklets on either ankle, cold blue moonlight, zero text."
                ),
            },
            {
                "shot_id": "s12_dark_figure_behind_riya",
                "speaker": "narrator",
                "text": "तभी मेरे ठीक पीछे… कमरे के अंधेरे से माँ की ठंडी आवाज़ आई।",
                "refs": ["riya", "maa", "haveli"],
                "camera_move": "dolly_out",
                "sfx": ["floor_creak", "breath_neck"],
                "pause_before": 0.12,
                "visual_prompt": (
                    "Vertical 9:16 chilling medium shot inside the dark Indian bedroom: 12-year-old Riya in crimson "
                    "kurti stands frozen at the slightly open wooden door in foreground, while directly behind her "
                    "within arm's reach stands Maa in her emerald-teal saree bathed in deep blood-amber diya shadow, "
                    "her face half-hidden in darkness right behind Riya's head, zero text."
                ),
            },
            {
                "shot_id": "s13_evil_maa_whisper_shoulder",
                "speaker": "maa_cold",
                "text": "रिया… दरवाज़ा पूरा खोल दो। दादी को भी अंदर बुला लो।",
                "refs": ["maa", "riya"],
                "camera_move": "dolly_in",
                "sfx": ["riser_low"],
                "pause_before": 0.10,
                "visual_prompt": (
                    "Vertical 9:16 terrifying close-up over Riya's trembling shoulder: Maa (matching reference woman "
                    "in emerald-teal saree and maroon bindi) leaning dangerously close to Riya's ear from the dark "
                    "bedroom shadows, Maa's eyes unnaturally pitch-black void with an eerie cold motionless half-smile "
                    "lit from below by flickering crimson-amber oil-lamp light, hand gripping Riya's shoulder, zero text."
                ),
            },
            {
                "shot_id": "s14_riya_frozen_looks_down",
                "speaker": "narrator",
                "text": "मेरी साँस जम गई… क्योंकि छन की आवाज़ मेरे ठीक पीछे से आई थी।",
                "refs": ["riya"],
                "camera_move": "tilt_down",
                "sfx": ["payal_single_loud", "heartbeat_fast"],
                "pause_before": 0.08,
                "visual_prompt": (
                    "Vertical 9:16 extreme close-up on 12-year-old Riya's sweating terrified face (matching reference "
                    "girl, braided hair, crimson kurti), a single tear sliding down her cheek, her wide dark eyes "
                    "looking sharply downward toward the floor behind her in pure paralyzed horror, cold blue and "
                    "deep red split lighting, 35mm cinema grain, zero text."
                ),
            },
            {
                "shot_id": "s15_maa_ankle_silver_payal",
                "speaker": "narrator",
                "text": "माँ की साड़ी के नीचे… वही दूसरी चाँदी की पायल चमक रही थी!",
                "refs": ["maa", "haveli"],
                "camera_move": "whip_in",
                "sfx": ["payal_close_jingle"],
                "pause_before": 0.06,
                "visual_prompt": (
                    "Vertical 9:16 floor-level horror reveal close-up on the dark bedroom floor: beneath the dark "
                    "emerald-teal cotton saree with gold zari border, eerie pale feet stand inches behind Riya's "
                    "heels wearing the heavy antique oxidized silver ghungroo payal anklet glinting sharply in "
                    "crimson-amber oil-lamp light, deep shadows, 35mm grain, zero text."
                ),
                "hero_end_prompt": (
                    "Same exact vertical 9:16 floor-level close-up 1.8 seconds later: the foot beneath the emerald-teal "
                    "saree with gold border steps forward aggressively, the heavy silver ghungroo payal anklet shaking "
                    "and glinting bright crimson-silver right in front of the lens, zero text."
                ),
            },
            {
                "shot_id": "s16_climax_scream_and_lunge",
                "speaker": "dadi",
                "text": "वो तेरी माँ नहीं है रिया… दरवाज़ा खोल और भाग!",
                "refs": ["maa", "dadi"],
                "camera_move": "whip_in",
                "sfx": ["sting_climax"],
                "pause_before": 0.0,
                "pre_twist_silence": 0.30,
                "visual_prompt": (
                    "Vertical 9:16 nightmarish horror close-up inside the dark Indian bedroom: the impostor Maa in "
                    "emerald-teal saree and maroon bindi emerges fully into flickering crimson diya light with "
                    "pitch-black soulless eyes and a menacing cold snarl, reaching both hands with glass bangles "
                    "toward the camera, dramatic red and midnight-blue rim light, zero text."
                ),
                "hero_end_prompt": (
                    "Same exact vertical 9:16 horror close-up 1.5 seconds later: the pitch-black-eyed impostor Maa "
                    "in emerald-teal saree lunges violently right toward the camera lens, hands outstretched to grab, "
                    "mouth open in a terrifying shriek under intense crimson-amber lighting, motion tension, zero text."
                ),
            },
            {
                "shot_id": "s17_loop_bridge_latch_trap",
                "speaker": "narrator",
                "text": "पीछे माँ का हाथ था और बाहर दादी की आवाज़… ठीक उसी वक़्त जब",
                "refs": ["riya", "maa", "haveli"],
                "camera_move": "whip_in",
                "sfx": ["heartbeat_fast", "latch_slide"],
                "pause_before": 0.06,
                "debate_overlay": "माँ या दादी — आप किस पर भरोसा करते?",
                "visual_prompt": (
                    "Vertical 9:16 tight suspense close-up at the dark teak wooden bedroom door crack: Riya's wide "
                    "terrified brown eyes and trembling hand on the iron kundi latch in foreground while a dark "
                    "bangled hand in emerald saree grabs her shoulder from behind in crimson shadow, cold blue "
                    "moonlight cutting through the narrow door slit onto her eyes (matching the opening frame "
                    "composition for a seamless visual loop), 35mm grain, zero text."
                ),
            },
        ],
    }


def build_dadi_ki_payal_longform_blueprint() -> dict[str, Any]:
    """Builds the matching 16:9 3-Act Long-Form Episode blueprint (8-12 min) in the exact same universe
    ready to link via YouTube Shorts 'Related Video' for rapid 4,000 watch-hour monetization.
    """
    return {
        "id": "ep01_long_dadi_ki_payal_full",
        "universe": "dadi_ki_payal",
        "format": "long",
        "aspect": "16:9",
        "target_duration_min": 9.5,
        "visual_cut_cadence_sec": [4.0, 6.0],
        "pattern_interrupt_every_sec": 28.0,
        "packaging": {
            "titles": [
                "दादी की पायल: रात 2 बजे उस कमरे में कौन था?",
                "मरी हुई दादी ने दरवाज़ा खोलने से क्यों रोका? | Full",
                "माँ के पैरों में दादी की पायल कहाँ से आई?",
            ],
            "thumbnail_headline_hi": "माँ नहीं थी!",
            "description": (
                "दादी की पायल — पूरी कहानी (3-Act Original Hindi Horror Film).\n"
                "जब रात 2 बजे रिया ने छत की सीढ़ियों पर दादी की एक पायल देखी… तो दूसरी पायल किसके पैरों में थी?\n\n"
                "नोट: यह कहानी पूरी तरह काल्पनिक है और केवल मनोरंजन के लिए बनाई गई है।\n\n"
                "#hindihorror #horrorstory #bhootkikahani"
            ),
        },
        "acts": [
            {
                "act": 1,
                "title": "तेरहवीं की रात और बंद छत का नियम (0:00 – 3:10)",
                "hook_0_30s": (
                    "Cold open on Riya trapped between the iron kundi and the emerald saree behind her, "
                    "then rewind 3 days to Dadi's terahvin when one silver payal vanished from the brass plate."
                ),
                "pattern_interrupts": [
                    "0:28 — Missing left payal from the puja thali",
                    "1:00 — Terrace iron door found unlocked from the inside",
                    "1:30 — Well water mirror reflection shows an extra shadow behind Maa",
                    "2:05 — First 2:00 AM chhan-chhan recorded on the stair landing",
                    "2:45 — Mid-act mini-reveal: Riya finds crimson alta footprints leading INTO Maa's room",
                ],
            },
            {
                "act": 2,
                "title": "चौथी सीढ़ी और दो आवाज़ें (3:10 – 6:40)",
                "pattern_interrupts": [
                    "3:40 — Power cut in the mohalla; only brass oil diyas lit",
                    "4:15 — Maa goes upstairs to shut the terrace door — payal stops mid-step",
                    "4:50 — Maa returns, refuses to cross the threshold tulsi line",
                    "5:25 — Mid-film payoff bump: Riya calls Bua's phone — Real Maa is still locked on the roof!",
                    "6:10 — Footsteps + single-anklet limp descend toward Riya's door",
                ],
            },
            {
                "act": 3,
                "title": "कुंडी के दोनों तरफ़ (6:40 – 9:30)",
                "pattern_interrupts": [
                    "7:05 — Dadi's tearful spirit manifests bare-footed on step 4 to guard the threshold",
                    "7:45 — Impostor Maa whispers behind Riya inside the bedroom; ankle reveal",
                    "8:20 — 0.3s silence drop -> Riya flings the kundi open & escapes past Dadi to the courtyard",
                    "9:00 — Morning twist: police open the roof door — Real Maa is unconscious, wearing NO payal, "
                    "while both silver payals lie linked together around the neem tree outside Riya's window.",
                ],
            },
        ],
    }
