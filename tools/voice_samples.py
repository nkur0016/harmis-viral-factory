import asyncio
from pathlib import Path
import edge_tts

TEXT = ("एक student ID... और सत्तर हज़ार रुपये के tools, बिल्कुल FREE! "
        "GitHub Student Developer Pack में मिलता है AI coding assistant Copilot, "
        "PyCharm और IntelliJ जैसे pro IDEs, और एक साल का free domain. "
        "और last वाला offer सबसे crazy है.")
ROMAN = ("Ek student ID... aur sattar hazaar rupaye ke tools, bilkul FREE! "
         "GitHub Student Developer Pack mein milta hai AI coding assistant Copilot, "
         "PyCharm aur IntelliJ jaise pro IDEs, aur ek saal ka free domain. "
         "Aur last wala offer sabse crazy hai.")
VOICES = {
    "A_Madhur_hindi_male": ("hi-IN-MadhurNeural", "+8%", "+0Hz", TEXT),
    "B_Andrew_multilingual_male": ("en-US-AndrewMultilingualNeural", "+6%", "+0Hz", ROMAN),
    "C_Prabhat_indian_english_male": ("en-IN-PrabhatNeural", "+8%", "+0Hz", ROMAN),
    "D_Swara_hindi_female": ("hi-IN-SwaraNeural", "+8%", "+0Hz", TEXT),
}
out = Path(r"C:\GAMES\project harmis\brand\voice_samples")
out.mkdir(parents=True, exist_ok=True)


async def main():
    for name, (v, rate, pitch, txt) in VOICES.items():
        try:
            await edge_tts.Communicate(txt, v, rate=rate, pitch=pitch).save(str(out / f"{name}.mp3"))
            print("ok", name)
        except Exception as e:
            print("fail", name, e)

asyncio.run(main())
