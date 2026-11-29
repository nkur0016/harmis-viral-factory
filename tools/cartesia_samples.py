"""Generate Cartesia voice samples (same hook, several narrators + emotion/speed) for picking the most attractive voice."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harmis.cartesia_tts import tts  # noqa: E402

HOOK = ("College में हो, और coding tools के पैसे दे रहे हो? ये सबसे बड़ी गलती है! "
        "अब सुनो, असली बात क्या है. GitHub हर student को एक official pack देता है.")
VOICES = {
    "1_Nehal_yours": "fb223491-ba26-4700-8b4f-36c2a1f697e3",
    "2_Anuj_engaging_narrator": "7e8cb11d-37af-476b-ab8f-25da99b18644",
    "3_Sagar_energetic": "6303e5fb-a0a7-48f9-bb1a-dd42c216dc5d",
    "4_Neeraj_deep_storyteller": "9b953e7b-86a8-42f0-b625-1434fb15392b",
    "5_Dev_friendly_host": "910fb75e-1d20-4840-ac63-ac6b26a71bdc",
    "6_Samar_engaging_guide": "f5a7e270-a91b-463e-8997-8ed08b6a6a77",
}
out = Path(r"C:\GAMES\project harmis\brand\voice_samples\cartesia")
out.mkdir(parents=True, exist_ok=True)
for name, vid in VOICES.items():
    for tag, emo, spd in (("excited", "excited", 1.08), ("neutral", None, 1.05)):
        p = out / f"{name}_{tag}.wav"
        try:
            tts(HOOK, p, voice_id=vid, speed=spd, emotion=emo)
            print("ok", p.name)
        except Exception as e:
            print("fail", p.name, str(e)[:200])
