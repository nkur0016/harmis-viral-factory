"""Upgraded 1M-View Niche Positioning, DaVinci .cube LUTs, Blender 3D Archetypes & Curated Scripts."""
from __future__ import annotations

from pathlib import Path
from typing import Any

LUT_DIR = Path(r"D:\yt_empire\assets\luts")
CHANNELS_ROOT = Path(r"C:\GAMES\project harmis\channels")


def _lut_path(name: str) -> Path:
    p = LUT_DIR / name
    if p.exists():
        return p
    fb = LUT_DIR / "universal_cinema.cube"
    return fb if fb.exists() else p


CHANNEL_STRATEGIES: dict[str, dict[str, Any]] = {
    "us1": {
        "channel_id": "ch1_ancient_body",
        "niche_code": "ch01_visual_curiosity",
        "benchmark": "Zack D. Films (3D Body, Organ Cutaways & Extreme Survival Biophysics)",
        "archetype": "anatomy_cutaway",
        "lut": "kodak_2383.cube",
        "lang": "en",
        "accent_rgb": (250, 204, 21),
        "default_queries": ["heartbeat", "runner", "underwater", "human-eye", "medical-lab"],
        "curated_topics_1m": [
            "What Happens If Your Heart Stops For 4 Seconds",
            "What Happens If You Stop Blinking For 10 Minutes",
            "How Cold Water Hijacks Your Heart Rate in 2 Seconds",
            "Why Swallowing Wrong Could Instantly Block Your Airway",
        ],
    },
    "us5": {
        "channel_id": "ch5_ai_saas_lab",
        "niche_code": "ch03_fast_tech_ai",
        "benchmark": "Fern x Real Engineering (3D Mega-Tech, Chips, Cables & Infrastructure)",
        "archetype": "euv_lithography_core",
        "lut": "fuji_eterna_250d.cube",
        "lang": "en",
        "accent_rgb": (34, 211, 238),
        "default_queries": ["microchip", "server-room", "fiber-optic", "ocean-waves", "supercomputer"],
        "curated_topics_1m": [
            "How One Machine Controls Every AI Chip on Earth",
            "The Single $380M Machine Holding the Entire AI Industry Hostage",
            "Inside the 800-Volt Power Grids Feeding Billion-Dollar AI Clusters",
            "How One Severed Ocean Fiber Cable Can Darken Continents",
        ],
    },
    "in1": {
        "channel_id": "in1_neuralvortex_ai",
        "niche_code": "ch03_fast_tech_ai",
        "benchmark": "Cleo Abram x Zack D. India (3D AI Hardware & Extreme Physics Hinglish)",
        "archetype": "euv_lithography_core",
        "lut": "universal_cinema.cube",
        "lang": "hi",
        "accent_rgb": (250, 204, 21),
        "default_queries": ["futuristic-tech", "data-center", "laser-light", "robotics", "space-earth"],
        "curated_topics_1m": [
            "Ek Chhota Microchip 1000 Supercomputers Ko Kaise Chalata Hai",
            "AI Data Centers Ek Din Mein Kitni Bijli Aur Paani Peete Hain",
            "Laser Se Silicon Par 2nm Transistors Kaise Chhape Jaate Hain",
        ],
    },
    "in2": {
        "channel_id": "in2_cyber_shield",
        "niche_code": "ch03_fast_tech_ai",
        "benchmark": "Fern x Neo Cyber Heist Noir (3D Phone & Vault Digital Crime Reconstruction)",
        "archetype": "cyber_vault_intercept",
        "lut": "fuji_reala_500d.cube",
        "lang": "hi",
        "accent_rgb": (248, 113, 113),
        "default_queries": ["hacker-screen", "smartphone-dark", "cyber-security", "bank-vault", "night-city"],
        "curated_topics_1m": [
            "Fake Tower Stingray Se Bina OTP Call Interception Kaise Hota Hai",
            "Public USB Charging Port Juice Jacking Phone Data Kaise Chori Karta Hai",
            "SIM Cloning Mafia 90 Second Mein Bank App Kaise Hijack Karta Hai",
        ],
    },
    "in4": {
        "channel_id": "in4_bharat_itihas",
        "niche_code": "ch03_fast_tech_ai",
        "benchmark": "LEMMiNO x Fern India (3D-Noir Declassified Defence, Space & Economy Ops)",
        "archetype": "iron_pillar_monolith",
        "lut": "kodak_2383.cube",
        "lang": "hi",
        "accent_rgb": (251, 191, 36),
        "default_queries": ["ancient-temple", "blacksmith-metal", "monsoon-rain", "gold-sparks", "microscope"],
        "curated_topics_1m": [
            "Delhi Iron Pillar: 1,600 Saal Baarish Aur Dhoop Ke Baad Bhi Jung Kyun Nahi Laga",
            "Ellora Ka Kailasa Temple: 2 Lakh Ton Chhattan Upar Se Neeche Kaise Kaati Gayi",
            "Chola Empire Ki Blue-Water Navy Jisne Southeast Asia Tak Trade Routes Control Kiye",
        ],
    },
}


def get_channel_1m_strategy(slot_or_id: str) -> dict[str, Any]:
    key = str(slot_or_id).strip().lower()
    if key in CHANNEL_STRATEGIES:
        cfg = dict(CHANNEL_STRATEGIES[key])
        cfg["slot"] = key
        cfg["lut_path"] = _lut_path(cfg["lut"])
        return cfg
    for s, cfg in CHANNEL_STRATEGIES.items():
        if cfg["channel_id"].lower() == key:
            out = dict(cfg)
            out["slot"] = s
            out["lut_path"] = _lut_path(out["lut"])
            return out
    raise KeyError(f"Unknown 1M cinema channel strategy: {slot_or_id}")


def ensure_1m_topics_queued(slot_or_id: str) -> Path:
    """Prepend high-ceiling 1M topics above unused entries in `topics.txt`, keeping `[DONE]` intact."""
    cfg = get_channel_1m_strategy(slot_or_id)
    tf = CHANNELS_ROOT / cfg["channel_id"] / "topics.txt"
    tf.parent.mkdir(parents=True, exist_ok=True)
    existing = tf.read_text(encoding="utf-8").splitlines() if tf.exists() else []
    done_norm = {
        ln.replace("[DONE]", "", 1).strip().lower()
        for ln in existing
        if ln.strip().startswith("[DONE]")
    }
    raw_existing_norm = {ln.strip().lower() for ln in existing if ln.strip() and not ln.strip().startswith("[DONE]")}
    add_lines = [
        t for t in cfg["curated_topics_1m"]
        if t.strip().lower() not in done_norm and t.strip().lower() not in raw_existing_norm
    ]
    if not add_lines:
        return tf
    done_part = [ln for ln in existing if ln.strip().startswith("[DONE]")]
    todo_part = [ln for ln in existing if ln.strip() and not ln.strip().startswith("[DONE]")]
    new_lines = done_part + add_lines + todo_part
    tf.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    return tf
