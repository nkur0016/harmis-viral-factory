"""Generate complete YouTube Brand Kits + 30-Day Viral Topic Calendars for BOTH:
  - Hindi Channel:   `channels/darkpsych_hi/` (MindDecode Hindi)
  - English Channel: `channels/darkpsych_en/` (MindDecode 2D)

Produces:
  - avatar_800x800.png   (razor-sharp Death-Note/Core-Mind 2D icon)
  - banner_2560x1440.png (YouTube TV/Desktop/Mobile safe-zone verified)
  - channel_setup.md     (copy-paste YouTube Studio customization sheet)
  - topics_30day.json    (30 high-CTR viral Dark Psychology 2D episode queue)
"""
from __future__ import annotations

import base64
import html
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from ..config import ROOT

CHANNELS_ROOT = ROOT / "channels"
ART_DIR = ROOT / "studio" / "public" / "dark_psych_2d"

TOPICS_HI: list[dict] = [
    {"day": 1, "title": "5 Dark Psychology Tricks Jinse Log Aapko Control Karte Hain (Aur Unhe Kaise Todein!)", "thumb1": "दिमाग़ कंट्रोल", "thumb2": "कैसे करते हैं?", "status": "rendered"},
    {"day": 2, "title": "7 Signs Koi Aapko Silently Manipulate Kar Raha Hai (Body Language Decoded)", "thumb1": "साइलेंट माइंड", "thumb2": "ट्रैप के 7 संकेत", "status": "queued"},
    {"day": 3, "title": "Chup Rehne Ki Power: 3 Second Silence Se Kisi Ka Bhi Jhooth Kaise Pakdein", "thumb1": "3 सेकंड की", "thumb2": "खामोशी का जादू", "status": "queued"},
    {"day": 4, "title": "Narcissist Ki 5 Sabse Khatarnak Chalakiyan (Aur Unka Instant Tod)", "thumb1": "नार्सिसिस्ट के", "thumb2": "5 ज़हरीले जाल", "status": "queued"},
    {"day": 5, "title": "Log Aapki Respect Kyun Nahi Karte? 5 Dark Psychology Mistakes Jo Aap Roz Karte Ho", "thumb1": "इज़्ज़त क्यों", "thumb2": "खत्म हो रही है?", "status": "queued"},
    {"day": 6, "title": "Kisi Ka Bhi Asli Chehra 60 Second Mein Kaise Pehchanein (Fake Friends Exposed)", "thumb1": "नकली दोस्तों को", "thumb2": "60 सेकंड में पकड़ो", "status": "queued"},
    {"day": 7, "title": "Love Bombing Trap: Kaise Log Pehle Dil Jeette Hain Phir Control Karte Hain", "thumb1": "मीठे प्यार के", "thumb2": "पीछे का जाल", "status": "queued"},
    {"day": 8, "title": "Reverse Psychology Kaise Kaam Karti Hai? 5 Real-Life Examples Explained in 2D", "thumb1": "उल्टा बोलकर", "thumb2": "हां कैसे करवाएं?", "status": "queued"},
    {"day": 9, "title": "Gaslighting Kya Hai? Kaise Log Aapko Aapke Hi Dimag Par Shaq Karwate Hain", "thumb1": "अपने दिमाग़ पर", "thumb2": "शक़ कैसे करवाते हैं?", "status": "queued"},
    {"day": 10, "title": "Office Politics Aur Toxic Boss Ki 5 Dark Tricks (Bina Lade Kaise Jeetein)", "thumb1": "ऑफिस पॉलिटिक्स", "thumb2": "का असली तोड़", "status": "queued"},
    {"day": 11, "title": "Eye Contact Dark Psychology: Aankhon Se Dominance Aur Respect Kaise Banayein", "thumb1": "आंखों से कंट्रोल", "thumb2": "करने का राज़", "status": "queued"},
    {"day": 12, "title": "Guilt-Tripping Ka Ant: Emotional Blackmail Karne Walon Ko Ek Line Mein Kaise Rokein", "thumb1": "इमोशनल ब्लैकमेल", "thumb2": "का 1-लाइन तोड़", "status": "queued"},
    {"day": 13, "title": "Why Nice Guys Always Get Used (5 Brutal Human Psychology Truths)", "thumb1": "अच्छे लोगों का", "thumb2": "इस्तेमाल क्यों?", "status": "queued"},
    {"day": 14, "title": "Benjamin Franklin Effect: Dushman Ko Apna Fan Banane Ki Secret Psychology Trick", "thumb1": "दुश्मन को दोस्त", "thumb2": "बनाने की ट्रिक", "status": "queued"},
    {"day": 15, "title": "5 Words Jo Manipulators Har Argument Jeetne Ke Liye Use Karte Hain", "thumb1": "ये 5 शब्द", "thumb2": "दिमाग़ हैक करते हैं", "status": "queued"},
    {"day": 16, "title": "Mirroring Technique: 2 Minute Mein Kisi Ka Bhi Trust Kaise Jeetein (Ethically)", "thumb1": "2 मिनट में", "thumb2": "भरोसा कैसे जीतें?", "status": "queued"},
    {"day": 17, "title": "Door-in-the-Face Trick: Salesmen Aur Negotiators Aapse Haan Kaise Bulwate Hain", "thumb1": "ना को हां में", "thumb2": "कैसे बदलते हैं?", "status": "queued"},
    {"day": 18, "title": "Silent Treatment Toxic Hai Ya Power Move? Psychology Ka Asli Sach", "thumb1": "साइलेंट ट्रीटमेंट", "thumb2": "का असली सच", "status": "queued"},
    {"day": 19, "title": "5 Micro-Expressions Jo Turant Bata Dete Hain Ki Saamne Wala Jhooth Bol Raha Hai", "thumb1": "चेहरे के 5 राज़", "thumb2": "झूठ पकड़ने के", "status": "queued"},
    {"day": 20, "title": "Machiavelli Ke 5 Dark Rules Jo Aaj Bhi Powerful Log Use Karte Hain", "thumb1": "पावर के 5", "thumb2": "सीक्रेट नियम", "status": "queued"},
    {"day": 21, "title": "Scarcity Trap: Kyun Jo Cheez Mushkil Se Milti Hai Uske Peeche Duniya Bhaagti Hai", "thumb1": "कमी का जाल", "thumb2": "दिमाग़ कैसे फंसता है", "status": "queued"},
    {"day": 22, "title": "Emotional Control Kaise Banayein? 5 Stoic & Psychology Hacks Jab Koi Gussa Dilaye", "thumb1": "गुस्से पर कंट्रोल", "thumb2": "5 साइकोलॉजी हैक्स", "status": "queued"},
    {"day": 23, "title": "Trauma Bonding Kya Hai? Kyun Log Toxic Relationships Chhod Nahi Paate", "thumb1": "टॉक्सिक रिश्तों का", "thumb2": "असली माइंड ट्रैप", "status": "queued"},
    {"day": 24, "title": "Overthinking Band Karne Ki 4 Dark Psychology Techniques (Instant Calm)", "thumb1": "ओवरथिंकिंग का", "thumb2": "साइकोलॉजिकल तोड़", "status": "queued"},
    {"day": 25, "title": "Social Engineering: Kaise Log Bina Password Aapki Secrets Nikalwa Lete Hain", "thumb1": "बिना पासवर्ड", "thumb2": "राज़ कैसे निकलवाते हैं?", "status": "queued"},
    {"day": 26, "title": "Halo Effect Trap: Sirf Pehle 7 Second Mein Log Aapke Baare Mein Kya Decide Karte Hain", "thumb1": "पहले 7 सेकंड", "thumb2": "का हेलो इफ़ेक्ट", "status": "queued"},
    {"day": 27, "title": "Pygmalion Effect: Dusron Ki Expectations Kaise Aapki Kismat Badal Deti Hain", "thumb1": "उम्मीदों का", "thumb2": "हिडन साइकोलॉजी", "status": "queued"},
    {"day": 28, "title": "Bystander Effect: Bheed Mein Koi Aapki Madad Kyun Nahi Karta (Aur Kaise Mangni Hai)", "thumb1": "भीड़ में मदद", "thumb2": "क्यों नहीं मिलती?", "status": "queued"},
    {"day": 29, "title": "Sunk Cost Fallacy: Galat Faisle Par Tike Rehne Ka Sabse Bada Mental Trap", "thumb1": "गलत फैसले का", "thumb2": "सबसे बड़ा जाल", "status": "queued"},
    {"day": 30, "title": "Unbreakable Mind: 7 Daily Rules Jinse Koi Bhi Aapko Kabhi Manipulate Nahi Kar Payega", "thumb1": "अनब्रेकेबल माइंड", "thumb2": "के 7 नियम", "status": "queued"},
]

TOPICS_EN: list[dict] = [
    {"day": 1, "title": "5 Dark Psychology Tricks People Secretly Use on You (And How to Break Them)", "thumb1": "THEY CONTROL", "thumb2": "YOUR MIND", "status": "rendered"},
    {"day": 2, "title": "7 Subtle Signs Someone Is Silently Manipulating You (2D Breakdown)", "thumb1": "SILENT MIND", "thumb2": "MANIPULATION", "status": "queued"},
    {"day": 3, "title": "The Power of 3-Second Silence: How to Expose Any Lie Without Speaking", "thumb1": "3 SECONDS OF", "thumb2": "DEAD SILENCE", "status": "queued"},
    {"day": 4, "title": "5 Covert Narcissist Tactics You Fall For Every Week (And Instant Counters)", "thumb1": "COVERT NARCISSIST", "thumb2": "TRAPS EXPOSED", "status": "queued"},
    {"day": 5, "title": "Why People Stop Respecting You (5 Brutal Psychology Habits to Fix Today)", "thumb1": "WHY THEY STOP", "thumb2": "RESPECTING YOU", "status": "queued"},
    {"day": 6, "title": "How to Spot a Fake Friend in Under 60 Seconds (Body Language Decoded)", "thumb1": "SPOT FAKE FRIENDS", "thumb2": "IN 60 SECONDS", "status": "queued"},
    {"day": 7, "title": "The Love Bombing Cycle: How Manipulators Hook You Before Changing Completely", "thumb1": "THE LOVE BOMB", "thumb2": "MIND TRAP", "status": "queued"},
    {"day": 8, "title": "Reverse Psychology Explained: 5 Ways People Steer Your Choices Backwards", "thumb1": "REVERSE", "thumb2": "PSYCHOLOGY", "status": "queued"},
    {"day": 9, "title": "Reality Gaslighting: How One Sentence Makes You Doubt Your Own Memory", "thumb1": "THEY ERASE", "thumb2": "YOUR REALITY", "status": "queued"},
    {"day": 10, "title": "5 Workplace Manipulation Tricks Toxic Bosses Use (And How to Win Quietly)", "thumb1": "TOXIC OFFICE", "thumb2": "MIND GAMES", "status": "queued"},
    {"day": 11, "title": "Eye Contact Dark Psychology: The 3-Second Rule That Commands Any Room", "thumb1": "COMMAND ANY", "thumb2": "ROOM SILENTLY", "status": "queued"},
    {"day": 12, "title": "How to Shut Down Guilt-Tripping With One Calm Sentence (Scripts Inside)", "thumb1": "DESTROY GUILT", "thumb2": "TRIPS INSTANTLY", "status": "queued"},
    {"day": 13, "title": "Why Being Too Nice Makes You a Target (And How to Set Cold Boundaries)", "thumb1": "TOO NICE =", "thumb2": "EASY TARGET", "status": "queued"},
    {"day": 14, "title": "The Benjamin Franklin Effect: Turn a Critic Into an Ally Using One Favor", "thumb1": "TURN ENEMIES", "thumb2": "INTO ALLIES", "status": "queued"},
    {"day": 15, "title": "5 Toxic Phrases Manipulators Use to Win Every Argument (Never Fall Again)", "thumb1": "5 PHRASES THAT", "thumb2": "HIJACK ARGUMENTS", "status": "queued"},
    {"day": 16, "title": "The Mirroring Effect: Build Deep Trust in 2 Minutes Using Micro-Cues", "thumb1": "INSTANT TRUST", "thumb2": "IN 2 MINUTES", "status": "queued"},
    {"day": 17, "title": "Door-in-the-Face & Anchoring: How Negotiators Make You Say Yes Twice", "thumb1": "HOW THEY FORCE", "thumb2": "YOUR YES", "status": "queued"},
    {"day": 18, "title": "The Silent Treatment Weapon: Why Withdrawal Triggers Panic in Your Brain", "thumb1": "THE SILENT", "thumb2": "PUNISHMENT", "status": "queued"},
    {"day": 19, "title": "5 Micro-Expressions That Instantly Give Away a Hidden Lie", "thumb1": "5 FACIAL CLUES", "thumb2": "OF A LIAR", "status": "queued"},
    {"day": 20, "title": "5 Timeless Power Laws Strategic Thinkers Still Use in Every Room", "thumb1": "5 LAWS OF", "thumb2": "HIDDEN POWER", "status": "queued"},
    {"day": 21, "title": "The Scarcity Illusion: Why Your Brain Craves What Pulls Away", "thumb1": "WHY WE CHASE", "thumb2": "WHAT RUNS", "status": "queued"},
    {"day": 22, "title": "Stay Ice-Cold Under Provocation: 5 Dark Psychology Emotional Shields", "thumb1": "STAY ICE COLD", "thumb2": "UNDER ATTACK", "status": "queued"},
    {"day": 23, "title": "Trauma Bonding Explained: The Intermittent Reward Loop Trapping Your Brain", "thumb1": "THE TOXIC LOOP", "thumb2": "EXPLAINED 2D", "status": "queued"},
    {"day": 24, "title": "Kill Overthinking in 90 Seconds Using 4 Cognitive Reframing Switches", "thumb1": "SHUT DOWN", "thumb2": "OVERTHINKING", "status": "queued"},
    {"day": 25, "title": "Social Engineering Decoded: How Strangers Extract Secrets Effortlessly", "thumb1": "SOCIAL HACKING", "thumb2": "DECODED 2D", "status": "queued"},
    {"day": 26, "title": "The 7-Second Halo Effect: Why First Impressions Blind Logical Minds", "thumb1": "THE 7-SECOND", "thumb2": "MIND BIAS", "status": "queued"},
    {"day": 27, "title": "The Pygmalion Effect: How Unspoken Labels Secretly Shape Your Performance", "thumb1": "UNSPOKEN LABELS", "thumb2": "SHAPE YOUR MIND", "status": "queued"},
    {"day": 28, "title": "The Bystander Trap: Why Crowds Freeze — And the 1 Trick That Breaks It", "thumb1": "WHY CROWDS", "thumb2": "DO NOTHING", "status": "queued"},
    {"day": 29, "title": "Sunk Cost Fallacy: The Invisible Trap Keeping You Stuck in Bad Deals", "thumb1": "THE SUNK COST", "thumb2": "MIND PRISON", "status": "queued"},
    {"day": 30, "title": "Unmanipulable: 7 Daily Mental Rules That Make Your Mind Bulletproof", "thumb1": "BULLETPROOF", "thumb2": "MIND RULES", "status": "queued"},
]


def _render_avatar(hero_img: Path, out_png: Path, badge: str) -> None:
    b64 = base64.b64encode(hero_img.read_bytes()).decode("ascii")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:800px; height:800px; overflow:hidden; position:relative; background:#06070B; }}
      .bg {{
        position:absolute; top:-20px; left:-680px; width:1520px; height:855px;
        object-fit:cover; filter:contrast(1.18) saturate(1.18);
      }}
      .vignette {{ position:absolute; inset:0; background:radial-gradient(circle at 50% 44%, rgba(6,7,11,0.02) 38%, rgba(6,7,11,0.88) 94%); }}
      .ring {{ position:absolute; inset:22px; border-radius:50%; border:12px solid #E11D48; box-shadow:0 0 46px rgba(225,29,72,0.8), inset 0 0 36px rgba(225,29,72,0.45); }}
      .pill {{
        position:absolute; bottom:58px; left:50%; transform:translateX(-50%);
        background:rgba(6,8,14,0.94); border:4px solid #F59E0B; border-radius:16px;
        padding:10px 34px; color:#FFFFFF; font-family:'Impact','Arial Black',sans-serif;
        font-size:46px; letter-spacing:4px; white-space:nowrap;
        box-shadow:0 10px 30px rgba(0,0,0,0.95);
      }}
    </style></head><body>
      <img class="bg" src="data:image/jpeg;base64,{b64}" />
      <div class="vignette"></div>
      <div class="ring"></div>
      <div class="pill">{html.escape(badge)}</div>
    </body></html>"""
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 800, "height": 800})
        pg.set_content(doc)
        pg.screenshot(path=str(out_png), type="png")
        br.close()


def _render_banner(hero_img: Path, eye_img: Path, out_png: Path, title: str, sub: str, tag: str) -> None:
    b_hero = base64.b64encode(hero_img.read_bytes()).decode("ascii")
    b_eye = base64.b64encode(eye_img.read_bytes()).decode("ascii")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:2560px; height:1440px; overflow:hidden; position:relative; background:#05060A; }}
      .left {{
        position:absolute; left:0; top:0; width:56%; height:100%; object-fit:cover; opacity:0.38;
        filter:contrast(1.2) grayscale(0.15);
        -webkit-mask-image:linear-gradient(90deg, #000 40%, transparent 98%);
      }}
      .right {{
        position:absolute; right:0; top:0; width:56%; height:100%; object-fit:cover; opacity:0.58;
        filter:contrast(1.15);
        -webkit-mask-image:linear-gradient(270deg, #000 45%, transparent 98%);
      }}
      .scrim {{ position:absolute; inset:0; background:radial-gradient(ellipse at center, rgba(6,8,14,0.86) 0%, rgba(6,8,14,0.68) 48%, rgba(5,6,10,0.92) 100%); }}
      /* YouTube Safe Zone: 1546x423 centered inside 2560x1440 */
      .safe {{
        position:absolute; left:507px; top:508px; width:1546px; height:423px;
        display:flex; flex-direction:column; justify-content:center; align-items:center;
        text-align:center; z-index:2;
        border-top:3px solid rgba(225,29,72,0.55); border-bottom:3px solid rgba(225,29,72,0.55);
      }}
      .kicker {{
        background:#E11D48; color:#FFFFFF; font-family:'Segoe UI',Arial,sans-serif; font-weight:900;
        font-size:30px; letter-spacing:5px; padding:10px 28px; border-radius:10px;
        margin-bottom:24px; box-shadow:0 0 36px rgba(225,29,72,0.65);
      }}
      .title {{
        font-family:'Impact','Arial Black','Nirmala UI',sans-serif; font-size:138px; line-height:1.0;
        color:#FFFFFF; letter-spacing:4px; text-shadow:0 12px 38px rgba(0,0,0,0.95);
      }}
      .sub {{
        margin-top:22px; font-family:'Nirmala UI','Segoe UI',Arial,sans-serif; font-size:40px; font-weight:900;
        color:#F59E0B; letter-spacing:2.5px; text-shadow:0 0 28px rgba(245,158,11,0.5);
      }}
    </style></head><body>
      <img class="left" src="data:image/jpeg;base64,{b_eye}" />
      <img class="right" src="data:image/jpeg;base64,{b_hero}" />
      <div class="scrim"></div>
      <div class="safe">
        <div class="kicker">{html.escape(tag)}</div>
        <div class="title">{html.escape(title)}</div>
        <div class="sub">{html.escape(sub)}</div>
      </div>
    </body></html>"""
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 2560, "height": 1440})
        pg.set_content(doc)
        pg.screenshot(path=str(out_png), type="png")
        br.close()


def build_all_brand_kits() -> None:
    specs = [
        {
            "id": "darkpsych_hi",
            "name": "MindDecode Hindi",
            "handles": ["@MindDecodeHindi", "@DarkMindHindi2D", "@ShadowPsychHindi"],
            "avatar_badge": "MD HINDI",
            "banner_title": "MINDDECODE HINDI",
            "banner_sub": "डार्क साइकोलॉजी • माइंड कंट्रोल 2D EXPLAINED",
            "banner_tag": "DAILY 2D PSYCHOLOGY BREAKDOWNS",
            "about": (
                "Kya aap jaante hain ki roz log bina aawaz uthaye dark psychology tricks se aapke decisions control karte hain?\n\n"
                "MindDecode Hindi har roz anime-noir 2D graphic-novel style mein human psychology, manipulation tactics, "
                "body language aur unke real-world counter-moves simple Hindi mein expose karta hai.\n\n"
                "Subscribe karein taaki koi bhi aapko kabhi manipulate na kar sake!\n"
                "(100% educational psychology & self-defense awareness.)"
            ),
            "keywords": "dark psychology hindi, manipulation tricks in hindi, human psychology facts hindi, how to read anyone in hindi, gaslighting explained hindi, 2d psychology animation hindi, body language hindi, minddecode hindi",
            "topics": TOPICS_HI,
        },
        {
            "id": "darkpsych_en",
            "name": "MindDecode 2D",
            "handles": ["@MindDecode2D", "@ShadowMindLab2D", "@MindDecodeDocs"],
            "avatar_badge": "MINDDECODE",
            "banner_title": "MINDDECODE 2D",
            "banner_sub": "DARK PSYCHOLOGY • MANIPULATION DECODED IN 2D",
            "banner_tag": "NEW 2D BREAKDOWN + SHORT DAILY",
            "about": (
                "Every single day, skilled manipulators steer choices, manufacture guilt, and bend conversations — without raising their voice.\n\n"
                "MindDecode 2D breaks down covert psychology tactics, body-language tells, and calm, real-world counter-moves in high-contrast 2D graphic-novel animation.\n\n"
                "Subscribe daily so nobody pulls your strings again.\n"
                "(Strictly educational psychology & mental self-defense.)"
            ),
            "keywords": "dark psychology, manipulation techniques explained, how to spot manipulation, gaslighting explained, psychology 2d animation, how to read anyone, dark psychology defense, minddecode 2d",
            "topics": TOPICS_EN,
        },
    ]

    hero = ART_DIR / "dp_16.jpg"
    eye = ART_DIR / "dp_01.jpg"
    for s in specs:
        out = CHANNELS_ROOT / s["id"]
        out.mkdir(parents=True, exist_ok=True)
        _render_avatar(hero, out / "avatar_800x800.png", s["avatar_badge"])
        _render_banner(hero, eye, out / "banner_2560x1440.png", s["banner_title"], s["banner_sub"], s["banner_tag"])
        (out / "topics_30day.json").write_text(json.dumps(s["topics"], indent=2, ensure_ascii=False), encoding="utf-8")
        setup_md = (
            f"# {s['name']} — YouTube Channel Setup Kit\n\n"
            f"- **Recommended Handles:** {', '.join(s['handles'])}\n"
            f"- **Avatar:** `avatar_800x800.png`\n"
            f"- **Banner:** `banner_2560x1440.png` (1546x423 mobile-safe zone verified)\n"
            f"- **Category:** Education (`27`)\n\n"
            f"## Channel Description (About)\n\n{s['about']}\n\n"
            f"## Channel Keywords (YouTube Studio -> Settings -> Channel -> Basic Info)\n\n`{s['keywords']}`\n\n"
            f"## 30-Day Viral Content Queue\n\nSee `topics_30day.json` (30 researched 1-2L/day dark psychology 2D topics).\n"
        )
        (out / "channel_setup.md").write_text(setup_md, encoding="utf-8")
        print(f"[BRAND-KIT DONE] {out} (avatar + banner + setup_md + 30 topics)", flush=True)


if __name__ == "__main__":
    build_all_brand_kits()
