"""Download verified commercial-free Mixkit SFX & BGM listed in video-shotcraft/assets/audio/ATTRIBUTION.md."""
from pathlib import Path
import requests

OUT = Path(r"C:\GAMES\project harmis\studio\public\audio")
OUT.mkdir(parents=True, exist_ok=True)

FILES = {
    # BGM (Mixkit Stock Music Free License)
    "bgm_hiphop.mp3": "https://assets.mixkit.co/music/403/403.mp3",
    "bgm_tonight.mp3": "https://assets.mixkit.co/music/841/841.mp3",
    # SFX (Mixkit Sound Effects Free License)
    "whoosh_fast.mp3": "https://assets.mixkit.co/active_storage/sfx/1490/1490-preview.mp3",
    "whoosh_deep.mp3": "https://assets.mixkit.co/active_storage/sfx/2604/2604-preview.mp3",
    "snap.mp3": "https://assets.mixkit.co/active_storage/sfx/3115/3115-preview.mp3",
    "impact_deep.mp3": "https://assets.mixkit.co/active_storage/sfx/1143/1143-preview.mp3",
    "impact_epic.mp3": "https://assets.mixkit.co/active_storage/sfx/2908/2908-preview.mp3",
    "bass_hit.mp3": "https://assets.mixkit.co/active_storage/sfx/2299/2299-preview.mp3",
    "click.mp3": "https://assets.mixkit.co/active_storage/sfx/3124/3124-preview.mp3",
    "tick.mp3": "https://assets.mixkit.co/active_storage/sfx/1061/1061-preview.mp3",
    "pop.mp3": "https://assets.mixkit.co/active_storage/sfx/2354/2354-preview.mp3",
    "glitch.mp3": "https://assets.mixkit.co/active_storage/sfx/2595/2595-preview.mp3",
    "paper.mp3": "https://assets.mixkit.co/active_storage/sfx/1530/1530-preview.mp3",
    "shutter.mp3": "https://assets.mixkit.co/active_storage/sfx/1430/1430-preview.mp3",
    "zoom_in.mp3": "https://assets.mixkit.co/active_storage/sfx/2618/2618-preview.mp3",
}

for name, url in FILES.items():
    p = OUT / name
    if p.exists() and p.stat().st_size > 1000:
        print("cached", name)
        continue
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        r.raise_for_status()
        p.write_bytes(r.content)
        print("ok", name, len(r.content))
    except Exception as e:
        print("FAIL", name, e)
