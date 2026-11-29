"""CLI bridge so cinematic-skill's tts_say.py can use our Cartesia voice:
  tts_say.py --cmd 'python "C:/GAMES/project harmis/tools/cartesia_cli.py" --in {txt} --out {out}'
Reads one paragraph per line (cinematic-skill take format) and voices the whole take in ONE call."""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
ap = argparse.ArgumentParser()
ap.add_argument("--in", dest="inp", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--voice", default=os.getenv("HARMIS_VOICE_ID", "7e8cb11d-37af-476b-ab8f-25da99b18644"))
ap.add_argument("--speed", type=float, default=1.0)
ap.add_argument("--emotion", default=None)
ap.add_argument("--lang", default="hi")
a = ap.parse_args()
from harmis.cartesia_tts import tts  # noqa: E402

paras = [p.strip() for p in Path(a.inp).read_text(encoding="utf-8").split("\n") if p.strip()]
# a short pause marker between lines so split_takes.py can find the boundaries
text = " ... ".join(paras)
tts(text, Path(a.out), voice_id=a.voice, language=a.lang, speed=a.speed, emotion=a.emotion)
print("ok", a.out)
