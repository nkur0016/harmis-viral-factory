"""Auto-replenishing viral topic queue for Paint-History long-form explainers."""
import json
import re
from pathlib import Path

from ..config import ROOT
from ..llm_router import generate

TOPICS_FILE = ROOT / "paint_topics.txt"
USED_FILE = ROOT / "paint_topics_used.txt"

SEED_TOPICS = [
    "The Craziest Survival Methods Early Humans Used Against Giant Predators",
    "Why Ancient Humans Had Better Teeth Than Modern Humans",
    "What Did Cavemen Actually Do All Day?",
    "How Did Ancient Humans Survive Freezing Ice Age Winters Without Clothes?",
    "Why Humans Are The Only Animals That Drink Another Species Milk",
    "When Did Humans Start Sleeping 8 Hours Straight?",
    "How Did Ancient Humans Cut Their Hair and Nails Before Scissors?",
    "The Weirdest Medical Treatments Ancient Humans Actually Survived",
    "Why Humans Lost Almost All Their Body Hair",
    "Why Did Humans Start Eating Three Meals a Day?",
]


def slug_of(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "paint-history"


def _read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def ensure_seed():
    if not TOPICS_FILE.exists() or not _read_lines(TOPICS_FILE):
        TOPICS_FILE.write_text("\n".join(SEED_TOPICS) + "\n", encoding="utf-8")


def unused_topics() -> list[str]:
    ensure_seed()
    all_t = _read_lines(TOPICS_FILE)
    used = set(_read_lines(USED_FILE))
    return [t for t in all_t if t not in used]


def replenish_topics(min_left: int = 8) -> list[str]:
    """Generate 15 fresh viral topics in the @MackExplains7 / @AxenCool / @PastTense01 style when queue is low."""
    left = unused_topics()
    if len(left) >= min_left:
        return left

    existing = _read_lines(TOPICS_FILE)
    prompt = (
        "You are a viral YouTube strategist for faceless MS-Paint / stickman history explainer channels "
        "like Mack (@MackExplains7), Axen (@AxenCool), and Past Tense (@PastTense01).\n"
        "Generate 15 fresh, high-CTR, curiosity-gap video topics about prehistoric humans, human evolution, "
        "weird ancient daily life, ancient survival hacks, or quirky origins of everyday modern habits.\n"
        "Rules:\n"
        "- Each topic must spark instant curiosity ('Why...', 'How Did Ancient Humans...', 'What Happened When...').\n"
        "- Broad mainstream appeal (every viewer immediately relates to sleep, teeth, food, cold, predators, hygiene, body quirks).\n"
        "- Grounded in real anthropology/history/evolutionary science.\n"
        f"- Do NOT repeat or closely paraphrase any of these existing topics: {existing[-30:]}\n"
        'Return ONLY valid JSON: {"topics": ["Topic 1", "Topic 2", ...]}'
    )
    try:
        data = json.loads(generate(prompt, json_mode=True, temperature=0.9))
        added = []
        existing_lower = {x.lower() for x in existing}
        for item in data.get("topics", []):
            t = str(item).strip()
            if t and t.lower() not in existing_lower:
                added.append(t)
                existing_lower.add(t.lower())
        if added:
            with open(TOPICS_FILE, "a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(added) + "\n")
            left.extend(added)
            print(f"[paint_topics] replenished +{len(added)} viral topics")
    except Exception as e:
        print(f"[paint_topics] replenish skipped: {str(e)[:120]}")
    return left


def pick_topic(topic_override: str | None = None) -> str:
    if topic_override and topic_override.strip():
        return topic_override.strip()
    left = replenish_topics(min_left=8)
    if not left:
        ensure_seed()
        left = _read_lines(TOPICS_FILE)
    return left[0]


def mark_used(topic: str):
    used = set(_read_lines(USED_FILE))
    if topic not in used:
        with open(USED_FILE, "a", encoding="utf-8") as f:
            f.write(topic + "\n")
