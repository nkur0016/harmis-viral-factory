"""Writes guides + story scripts for the 5 researched briefs (20 Nov 2026)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from guide_builder import build  # noqa: E402

ANUJ = "7e8cb11d-37af-476b-ab8f-25da99b18644"
COMMON = {"keyword": "ANYTHING", "handle": "@neuralvortex_ai", "voice_id": ANUJ, "emotion": "excited",
          "speed": 1.08, "split": True}


def cta(line="Step-by-step guide चाहिए? Comment करो ANYTHING, मैं DM कर दूँगा. और follow कर लो."):
    return {"voice": line, "bg": "warm", "lines": [{"t": "COMMENT KARO", "c": "black"}, {"t": "\"ANYTHING\"", "c": "orange"}],
            "visual": {"type": "comment"}}


def guide_beat(voice, file, pages=4):
    return {"voice": voice, "bg": "cool", "lines": [], "header": {"t": "MAINE GUIDE BANAI HAI", "pill": f"FREE GUIDE · {pages} PAGES", "c": "blue"},
            "visual": {"type": "phone", "file": file, "meta": f"{pages} pages · neuralvortex_ai", "image": "@guide", "scroll": 0.6}}


VIDEOS = []

# ---------------------------------------------------------------- 1. Digital arrest scam
VIDEOS.append(dict(
    slug="2026-11-21_digital-arrest-scam", music="tension", source_url="https://cybercrime.gov.in",
    guide={"slug": "digital-arrest-scam", "title": "Digital Arrest Scam: Safety Kit", "subtitle": "Kaise pehchano, kya karo, family ko kaise bachao",
           "pages": [
               {"title": "Page 1: Scam kaise chalta hai", "steps": [
                   "Call aata hai: 'Aapke naam ke parcel / Aadhaar se illegal cheez mili hai'",
                   "Video call pe nakli police / CBI officer, uniform aur fake office background ke saath",
                   "'Call mat kaatna, kisi ko mat batana' (isolation)",
                   "'Verification' ke naam pe paise 'safe account' mein bhejne ko bolte hain",
                   "Paise milte hi gayab"]},
               {"title": "Page 2: Red flags", "cards": [
                   {"h": "Video call pe 'arrest' ya 'court'", "p": "Koi bhi agency video call pe arrest ya interrogation nahi karti.", "pill": "SCAM", "tone": "r"},
                   {"h": "Secrecy ki demand", "p": "'Family ko mat batana' = 100% scam.", "pill": "SCAM", "tone": "r"},
                   {"h": "Paise transfer karne ko bolna", "p": "Koi asli officer 'verification' ke liye paise nahi maangta.", "pill": "SCAM", "tone": "r"}]},
               {"title": "Page 3: Turant kya karein", "steps": [
                   "Call turant kaato. Darr ke mare call chalu mat rakho.",
                   "1930 (National Cyber Crime Helpline) pe call karo.",
                   "cybercrime.gov.in pe complaint file karo.",
                   "Paise gaye hain toh bank ko turant call karke account / card block karwao.",
                   "Number, screenshots, transaction ID save karke rakho."]},
               {"title": "Page 4: Family safety", "cards": [
                   {"h": "Parents ko ye guide bhejo", "p": "Scammers sabse zyada senior citizens ko target karte hain.", "pill": "SHARE", "tone": "b"},
                   {"h": "Golden rule", "p": "Darr + jaldi + secrecy = scam. Ruko, call kaato, family se baat karo.", "pill": "RULE", "tone": "g"}],
                "foot": "Helpline 1930 · cybercrime.gov.in · Follow @neuralvortex_ai"}]},
    beats=[
        {"voice": "छह सौ सैंतालीस करोड़ रुपये लुट गए! और ये call तुम्हें भी आ सकती है.", "bg": "pink",
         "lines": [{"t": "₹647 CRORE", "c": "red"}, {"t": "LOOT GAYE", "c": "black"}], "pill": {"t": "REPORTS: JAN–AUG 2026", "c": "black"},
         "visual": {"type": "warning", "items": [
             {"title": "Incoming video call", "sub": "\"CBI Officer\" • Unknown", "icon": "📹", "c": "red"},
             {"title": "Bank alert", "sub": "₹4,80,000 debited", "icon": "₹", "c": "red", "time": "2m"}]}},
        {"voice": "अब सुनो, इसे कहते हैं digital arrest scam.", "bg": "pink",
         "lines": [{"t": "AB SUNO", "c": "black"}, {"t": "DIGITAL ARREST", "c": "red"}], "visual": {"type": "wave", "color": "red"}},
        {"voice": "Call आती है. तुम्हारे नाम के parcel में drugs मिले हैं.", "bg": "warm",
         "lines": [{"t": "FAKE PARCEL", "c": "orange"}, {"t": "FAKE CASE", "c": "black"}],
         "visual": {"type": "chat", "name": "+91 98xxx xxx21", "messages": [
             {"t": "Aapke naam ka parcel customs mein pakda gaya hai."},
             {"t": "Usme drugs mile hain.", "danger": "⚠️"},
             {"t": "Kya?? Maine koi parcel nahi bheja!", "me": True}]}},
        {"voice": "फिर video call पर नकली CBI officer, uniform में. बोलता है, call मत काटना, किसी को मत बताना.", "bg": "warm",
         "lines": [{"t": "NAKLI CBI", "c": "red"}, {"t": "VIDEO CALL PE", "c": "black"}],
         "visual": {"type": "chat", "name": "\"CBI Officer\" (video)", "messages": [
             {"t": "Aap digital arrest mein hain."},
             {"t": "Call mat kaatna. Family ko mat batana.", "danger": "🚫"},
             {"t": "Verification ke liye paise transfer karo.", "danger": "💸"}]}},
        {"voice": "Reports के मुताबिक, सिर्फ आठ महीनों में इक्कीस हज़ार नौ सौ से ज़्यादा complaints.", "bg": "pink",
         "lines": [{"t": "21,900+ CASES", "c": "orange"}, {"t": "SIRF 8 MAHINE", "c": "black"}],
         "visual": {"type": "stat", "label": "Digital arrest complaints (Jan–Aug 2026)", "to": 21900, "suffix": "+", "c": "red", "sub": "Source: media reports of MHA/I4C data"}},
        {"voice": "सच ये है, कोई भी agency video call पर arrest नहीं करती.", "bg": "mint",
         "lines": [{"t": "VIDEO PE ARREST?", "c": "black"}, {"t": "HOTA HI NAHI", "c": "green"}],
         "visual": {"type": "checklist", "items": [{"t": "Police video call arrest", "ok": False}, {"t": "CBI / ED video interrogation", "ok": False}, {"t": "Paise se 'verification'", "ok": False}]}},
        {"voice": "लेकिन रुको! सबसे बड़ी गलती है, डर के मारे call चालू रखना.", "bg": "mint",
         "lines": [{"t": "LEKIN", "c": "black"}, {"t": "RUKO!", "c": "green"}], "size": 230, "visual": {"type": "orb", "color": "green"}},
        {"voice": "तुरंत call काटो. One nine three zero dial करो, और cybercrime dot gov dot in पर report करो.", "bg": "cool",
         "lines": [{"t": "DIAL 1930", "c": "green"}, {"t": "REPORT KARO", "c": "blue"}],
         "visual": {"type": "browser", "domain": "cybercrime.gov.in", "badge": "OFFICIAL · 1930"}},
        guide_beat("मैंने एक free safety kit बनाई है. घर के बड़ों को ज़रूर भेजना.", "Digital Arrest Safety Kit.pdf"),
        cta("Safety kit चाहिए? Comment करो ANYTHING, मैं DM कर दूँगा. और ये video parents को भेजो."),
    ],
    ig_caption="🚨 \"Digital Arrest\" scam: reports ke mutabik Jan–Aug 2026 mein ₹647 crore+ loss!\n\n❌ Koi police/CBI video call pe arrest nahi karti\n📞 Turant call kaato\n☎️ Dial 1930\n🌐 cybercrime.gov.in\n👨‍👩‍👧 Parents ko zaroor share karo\n\n💬 Comment \"ANYTHING\" for the FREE safety kit (PDF) 📩\n\n#DigitalArrest #CyberSafety #ScamAlert #1930 #CyberCrime #OnlineFraud #TechHindi",
    yt_title="Digital Arrest Scam: ₹647 Crore Loot 🚨 Bacho Aise #shorts",
    yt_description="Digital arrest scam kaise hota hai aur kya karein. Reports ke mutabik (MHA/I4C data, Jan–Aug 2026) 21,900+ complaints aur ₹647 crore+ ka loss. Koi agency video call pe arrest nahi karti.\n\nHelpline: 1930 | https://cybercrime.gov.in\n\n#shorts #digitalarrest #cybersafety #scamalert",
    yt_tags=["digital arrest scam", "cyber fraud india", "1930 helpline", "cybercrime.gov.in", "scam se bacho", "fake cbi call", "online scam hindi", "cyber safety tips"],
))

# ---------------------------------------------------------------- 2. Google AI Plus students
VIDEOS.append(dict(
    slug="2026-11-21_google-ai-plus-students", music="tech", source_url="https://gemini.google/students/?hl=en-IN",
    guide={"slug": "google-ai-plus-students", "title": "Google AI Plus FREE for Students: Claim Guide", "subtitle": "1 saal ₹0 · Redeem by 31 Dec 2026 · 18+ university students",
           "pages": [
               {"title": "Page 1: Offer kya hai", "cards": [
                   {"h": "Price", "p": "₹0 for 1 year (normally ₹399/month).", "pill": "FREE", "tone": "g"},
                   {"h": "Included", "p": "2× higher usage limits, 400 GB storage, study tools (notes → quiz, podcast).", "pill": "AI PLUS", "tone": "b"},
                   {"h": "Deadline", "p": "Redeem until 31 December 2026.", "pill": "31 DEC", "tone": "r"},
                   {"h": "Eligibility", "p": "University students aged 18+. Student status re-verified every year.", "pill": "18+", "tone": "o"}]},
               {"title": "Page 2: Claim in 5 steps", "steps": [
                   "Open gemini.google/students", "Sign in with your personal Google account",
                   "Complete student verification", "Add a payment method (required at sign-up)", "Confirm the ₹0 plan"]},
               {"title": "Page 3: Paise mat katwao", "cards": [
                   {"h": "Auto-renew", "p": "After the free year it renews at ₹399/month unless you cancel.", "pill": "WARNING", "tone": "r"},
                   {"h": "Set a reminder", "p": "Add a calendar reminder for month 11 to review or cancel.", "pill": "TIP", "tone": "g"}]},
               {"title": "Page 4: Max use", "steps": [
                   "Notes upload karke quiz banao", "Exam study plan banwao", "Long chapters ka podcast summary",
                   "Homework step-by-step samjho (copy mat karo)"],
                "foot": "Source: gemini.google/students · Offer terms can change · @neuralvortex_ai"}]},
    beats=[
        {"voice": "तुम्हारे पास सिर्फ इकतालीस दिन हैं. Google का AI, पूरे एक साल free!", "bg": "warm",
         "lines": [{"t": "SIRF 41 DIN", "c": "red"}, {"t": "1 SAAL AI FREE", "c": "green"}], "pill": {"t": "STUDENTS ONLY", "c": "black"},
         "visual": {"type": "stat", "label": "Value for 12 months", "to": 4788, "prefix": "₹", "c": "orange", "sub": "₹399/month × 12 — ab ₹0"}},
        {"voice": "अब सुनो. Google students को AI Plus plan दे रहा है.", "bg": "cool",
         "lines": [{"t": "GOOGLE AI PLUS", "c": "blue"}, {"t": "STUDENT OFFER", "c": "black"}],
         "visual": {"type": "official", "title": "Google AI for Students", "sub": "gemini.google/students", "badge": "OFFICIAL", "image": "@shot_00"}},
        {"voice": "Normally तीन सौ निन्यानवे रुपये महीना. Students के लिए पूरे एक साल, ज़ीरो.", "bg": "cool",
         "lines": [{"t": "₹399/MONTH", "c": "red"}, {"t": "AB ₹0", "c": "green"}],
         "visual": {"type": "price", "tags": ["Gemini", "400 GB", "Study tools"], "name": "Google AI Plus", "old": "₹399/mo", "now": "₹0"}},
        {"voice": "Gemini में दो गुना ज़्यादा limits, और चार सौ GB storage.", "bg": "cool",
         "lines": [{"t": "2X LIMITS", "c": "orange"}, {"t": "+ 400 GB", "c": "blue"}],
         "visual": {"type": "toggle", "sub": "Included in AI Plus", "label": "400 GB storage", "old": "₹399/mo", "now": "FREE"}},
        {"voice": "Notes upload करो, और उनसे quiz, study guide, podcast सब बनाओ.", "bg": "warm",
         "lines": [{"t": "NOTES → QUIZ", "c": "green"}, {"t": "STUDY TOOLS", "c": "black"}],
         "visual": {"type": "checklist", "items": [{"t": "Notes → Quiz", "ok": True}, {"t": "Chapter → Podcast", "ok": True}, {"t": "Exam study plan", "ok": True}]}},
        {"voice": "Condition सिर्फ इतनी, university student हो और age अठारह plus.", "bg": "warm",
         "lines": [{"t": "18+ STUDENT", "c": "orange"}, {"t": "VERIFY ZAROORI", "c": "black"}],
         "visual": {"type": "warning", "items": [{"title": "Last date to redeem", "sub": "31 December 2026", "icon": "⏰", "c": "orange", "time": "41 din"}]}},
        {"voice": "लेकिन रुको!", "bg": "mint", "lines": [{"t": "LEKIN", "c": "black"}, {"t": "RUKO!", "c": "green"}], "size": 230,
         "visual": {"type": "orb", "color": "green"}},
        {"voice": "Sign up पर card लगेगा, और एक साल बाद तीन सौ निन्यानवे रुपये auto-cut हो सकते हैं.", "bg": "pink",
         "lines": [{"t": "AUTO-PAY ON", "c": "red"}, {"t": "REMINDER LAGAO", "c": "green"}],
         "visual": {"type": "credit", "brand": "Auto-renew after 12 months", "amount": "₹399", "sub": "per month — cancel before renewal", "stamp": "REMINDER!"}},
        guide_beat("इसलिए मैंने step by step claim guide बनाई है, cancel करने के तरीके के साथ.", "Google AI Plus Claim Guide.pdf"),
        cta("Guide चाहिए? Comment करो ANYTHING, मैं DM कर दूँगा. अपने college दोस्तों को भी भेजो."),
    ],
    ig_caption="🎓 Student ho? Google AI Plus 1 saal FREE!\n\n✅ 2× Gemini limits\n✅ 400 GB storage\n✅ Notes → quiz / podcast\n⏰ Redeem by 31 Dec 2026 (18+ university students)\n⚠️ Card lagega, 12 mahine baad ₹399/month auto-renew. Cancel reminder lagao!\n\n💬 Comment \"ANYTHING\" for my FREE claim guide 📩\n\n#GeminiAI #StudentOffer #FreeAI #GoogleAI #AITools #StudentHacks #TechHindi",
    yt_title="Google AI Plus 1 Saal FREE 🎓 31 Dec Deadline! #shorts",
    yt_description="Students (18+) ke liye Google AI Plus 1 saal ₹0: 2× limits, 400 GB storage, study tools. Redeem by 31 Dec 2026. Card required; renews at ₹399/month after 12 months unless cancelled.\n\nOfficial: https://gemini.google/students\n\n#shorts #gemini #studentoffer #freeai",
    yt_tags=["gemini students free", "google ai plus free", "free ai for students", "gemini offer india", "400gb free", "student freebies 2026", "ai tools hindi", "google one student"],
))

# ---------------------------------------------------------------- 3. Android theft protection
VIDEOS.append(dict(
    slug="2026-11-21_android-theft-protection", music="tension", source_url="https://support.google.com/android/answer/15146908?hl=en",
    guide={"slug": "android-theft-protection", "title": "Phone Chori Safety Checklist (Android)", "subtitle": "Theft protection setup + chori ke baad pehle 30 minute",
           "pages": [
               {"title": "Page 1: Setup (2 minute)", "steps": [
                   "Settings → Google → All services", "'Personal & device safety' → Theft protection",
                   "Theft Detection Lock ON", "Offline Device Lock ON", "Remote Lock setup (verified number)"],
                "foot": "Android 10+ · Not on Android Go, tablets, wearables · Screen lock required"},
               {"title": "Page 2: Features", "cards": [
                   {"h": "Theft Detection Lock", "p": "AI + motion sensors detect a snatch-and-run and lock the screen.", "pill": "AUTO", "tone": "g"},
                   {"h": "Offline Device Lock", "p": "Locks if the phone is kept offline after theft (if it was unlocked when it lost internet).", "pill": "OFFLINE", "tone": "b"},
                   {"h": "Remote Lock", "p": "android.com/lock with your verified number. Needs SIM, Find Hub on, internet.", "pill": "REMOTE", "tone": "o"},
                   {"h": "Failed Authentication Lock", "p": "Locks after repeated wrong unlock attempts.", "pill": "BONUS", "tone": "g"}]},
               {"title": "Page 3: Chori ke baad 30 minute", "steps": [
                   "android.com/lock se phone lock karo", "Find Hub se locate / erase", "SIM block karwao",
                   "Bank / UPI block karwao, fraud ho toh 1930", "Police complaint (FIR)"]},
               {"title": "Page 4: Pehle se taiyaari", "steps": [
                   "Strong screen lock lagao", "IMEI note karo (*#06#)", "UPI apps pe app lock",
                   "Find Hub ON rakho"], "foot": "Source: support.google.com/android/answer/15146908 · @neuralvortex_ai"}]},
    beats=[
        {"voice": "Phone छीना गया? ये एक setting तुम्हारा data बचा सकती है.", "bg": "pink",
         "lines": [{"t": "PHONE CHORI?", "c": "red"}, {"t": "DATA SAFE", "c": "green"}], "pill": {"t": "ANDROID 10+ USERS", "c": "black"},
         "visual": {"type": "warning", "items": [{"title": "Phone snatched!", "sub": "Bike pe chor bhaag gaya", "icon": "📱", "c": "red"},
                                                 {"title": "Screen locked", "sub": "Theft Detection Lock", "icon": "🔒", "c": "green", "time": "1s"}]}},
        {"voice": "अब सुनो. Android में Theft protection नाम का एक hidden section है.", "bg": "cool",
         "lines": [{"t": "THEFT PROTECTION", "c": "blue"}, {"t": "HIDDEN SETTING", "c": "black"}],
         "visual": {"type": "official", "title": "Android Theft Protection", "sub": "support.google.com/android", "badge": "GOOGLE", "image": "@shot_00"}},
        {"voice": "पहला, Theft Detection Lock. कोई phone छीनकर भागे, screen तुरंत lock.", "bg": "cool",
         "lines": [{"t": "SNATCH DETECT", "c": "orange"}, {"t": "AUTO LOCK", "c": "green"}],
         "visual": {"type": "toggle", "sub": "Theft protection", "label": "Theft Detection Lock", "old": "OFF", "now": "ON"}},
        {"voice": "दूसरा, Offline Device Lock. चोर internet बंद करे, फिर भी phone lock.", "bg": "cool",
         "lines": [{"t": "OFFLINE KIYA?", "c": "orange"}, {"t": "PHIR BHI LOCK", "c": "green"}],
         "visual": {"type": "toggle", "sub": "Theft protection", "label": "Offline Device Lock", "old": "OFF", "now": "ON"}},
        {"voice": "तीसरा, Remote Lock. android dot com slash lock पर बस अपना verified number डालो.", "bg": "warm",
         "lines": [{"t": "REMOTE LOCK", "c": "blue"}, {"t": "VERIFIED NUMBER", "c": "black"}],
         "visual": {"type": "browser", "domain": "android.com/lock", "badge": "LOCK FROM ANYWHERE"}},
        {"voice": "Path याद रखो. Settings, Google, All services, फिर Theft protection.", "bg": "cool",
         "lines": [{"t": "SETTINGS > GOOGLE", "c": "blue"}, {"t": "ALL SERVICES", "c": "black"}],
         "visual": {"type": "checklist", "items": [{"t": "Settings → Google", "ok": True}, {"t": "All services", "ok": True}, {"t": "Theft protection", "ok": True}]}},
        {"voice": "लेकिन रुको!", "bg": "mint", "lines": [{"t": "LEKIN", "c": "black"}, {"t": "RUKO!", "c": "green"}], "size": 230,
         "visual": {"type": "orb", "color": "green"}},
        {"voice": "Screen lock नहीं लगाया, तो ये features काम ही नहीं करेंगे. और Find Hub भी on रखो.", "bg": "pink",
         "lines": [{"t": "SCREEN LOCK", "c": "red"}, {"t": "ZAROORI HAI", "c": "black"}],
         "visual": {"type": "checklist", "items": [{"t": "Screen lock nahi", "ok": False}, {"t": "Find Hub OFF", "ok": False}, {"t": "Dono ON = safe", "ok": True}]}},
        guide_beat("मैंने पूरी phone चोरी checklist बनाई है, चोरी के बाद पहले तीस मिनट के steps के साथ.", "Phone Chori Checklist.pdf"),
        cta("Checklist चाहिए? Comment करो ANYTHING, मैं DM कर दूँगा. और ये video family को भेजो."),
    ],
    ig_caption="📱 Android ki anti-theft settings: abhi ON karo!\n\n🔒 Theft Detection Lock: snatch hote hi lock\n📴 Offline Device Lock\n🌐 Remote Lock: android.com/lock (verified number + Find Hub)\n⚙️ Settings → Google → All services → Theft protection (Android 10+)\n⚠️ Screen lock zaroori\n\n💬 Comment \"ANYTHING\" for the FREE phone-chori checklist 📩\n\n#AndroidTips #PhoneSafety #TechHacks #AndroidHindi #MobileSecurity #HiddenFeatures #TechHindi",
    yt_title="Phone Chori Ho Toh Ye Setting Bachayegi 🔒 #shorts",
    yt_description="Theft Detection Lock, Offline Device Lock aur Remote Lock (android.com/lock). Android 10+. Path: Settings > Google > All services > Theft protection. Screen lock required.\n\nSource: https://support.google.com/android/answer/15146908\n\n#shorts #android #phonesafety #techhacks",
    yt_tags=["android theft protection", "theft detection lock", "phone chori settings", "android hidden features", "remote lock android", "mobile safety hindi", "android tips 2026", "offline device lock"],
))

# ---------------------------------------------------------------- 4. Govt free AI certificate
VIDEOS.append(dict(
    slug="2026-11-21_yuva-ai-certificate", music="lofi", source_url="https://www.futureskillsprime.in",
    guide={"slug": "yuva-ai-certificate", "title": "Free Govt AI Certificate: YUVA AI for ALL", "subtitle": "IndiaAI Mission (MeitY) · ~4.5 hours · Free certificate",
           "pages": [
               {"title": "Page 1: Course overview", "cards": [
                   {"h": "Cost", "p": "100% free course + certificate.", "pill": "₹0", "tone": "g"},
                   {"h": "Duration", "p": "About 4.5 hours, self-paced. No coding needed.", "pill": "4.5 HRS", "tone": "b"},
                   {"h": "6 modules", "p": "AI basics · Tech behind AI (CRAFT prompts) · Learn & create · Think & plan · Ethics (FAST) · Future of AI", "pill": "6", "tone": "o"}]},
               {"title": "Page 2: Enroll steps", "steps": [
                   "Open futureskillsprime.in (or iGOT Karmayogi)", "Register / log in", "Search 'YUVA AI for ALL'",
                   "Complete the 6 modules + assessment", "Download your certificate"]},
               {"title": "Page 3: Fake links se bacho", "cards": [
                   {"h": "Fees maange = fake", "p": "The official course is free. Never pay anyone for 'govt AI course' access.", "pill": "SCAM", "tone": "r"}]},
               {"title": "Page 4: Certificate → value", "steps": [
                   "LinkedIn → Licenses & certifications mein add karo", "Ek chhota AI project banao (notes summarizer, prompt library)",
                   "Resume mein project + certificate dono likho"], "foot": "Source: PIB / IndiaAI · Verify on the official portal · @neuralvortex_ai"}]},
    beats=[
        {"voice": "सरकार तुम्हें free AI certificate दे रही है. सिर्फ साढ़े चार घंटे में.", "bg": "warm",
         "lines": [{"t": "FREE AI COURSE", "c": "green"}, {"t": "SIRF 4.5 GHANTE", "c": "orange"}], "pill": {"t": "GOVT OF INDIA CERTIFICATE", "c": "black"},
         "visual": {"type": "stat", "label": "Course fees", "to": 0, "prefix": "₹", "c": "green", "sub": "Course + certificate free"}},
        {"voice": "अब सुनो. नाम है YUVA AI for ALL, IndiaAI Mission के तहत.", "bg": "cool",
         "lines": [{"t": "YUVA AI FOR ALL", "c": "blue"}, {"t": "INDIAAI MISSION", "c": "black"}],
         "visual": {"type": "official", "title": "YUVA AI for ALL", "sub": "FutureSkills Prime · MeitY", "badge": "GOVT", "image": "@shot_00"}},
        {"voice": "Fees? ज़ीरो. पूरा course और certificate, दोनों free.", "bg": "cool",
         "lines": [{"t": "FEES", "c": "red"}, {"t": "₹0", "c": "green"}],
         "visual": {"type": "price", "tags": ["6 Modules", "4.5 hrs", "Certificate"], "name": "YUVA AI for ALL", "old": "PAID?", "now": "₹0"}},
        {"voice": "छह modules. AI basics, prompting का CRAFT formula, AI ethics, और future.", "bg": "warm",
         "lines": [{"t": "6 MODULES", "c": "blue"}, {"t": "CRAFT PROMPTS", "c": "orange"}],
         "visual": {"type": "checklist", "items": [{"t": "AI kya hai", "ok": True}, {"t": "CRAFT prompting", "ok": True}, {"t": "Ethics + Future", "ok": True}]}},
        {"voice": "Coding की ज़रूरत नहीं. Student हो या job वाले, सबके लिए.", "bg": "mint",
         "lines": [{"t": "NO CODING", "c": "green"}, {"t": "SABKE LIYE", "c": "black"}],
         "visual": {"type": "toggle", "sub": "Requirement", "label": "Coding skills", "old": "Zaroori?", "now": "NAHI"}},
        {"voice": "FutureSkills Prime या iGOT Karmayogi पर free enroll करो.", "bg": "cool",
         "lines": [{"t": "FUTURESKILLS", "c": "blue"}, {"t": "PRIME PAR", "c": "black"}],
         "visual": {"type": "browser", "domain": "futureskillsprime.in", "badge": "FREE ENROLL"}},
        {"voice": "लेकिन रुको!", "bg": "mint", "lines": [{"t": "LEKIN", "c": "black"}, {"t": "RUKO!", "c": "green"}], "size": 230,
         "visual": {"type": "orb", "color": "green"}},
        {"voice": "Fake govt AI course links भी घूम रहे हैं. कोई fees माँगे, तो समझो scam.", "bg": "pink",
         "lines": [{"t": "FEES MAANGE?", "c": "red"}, {"t": "= FAKE LINK", "c": "black"}],
         "visual": {"type": "warning", "items": [{"title": "\"Govt AI Course\" ₹999", "sub": "Pay now to get certificate", "icon": "⚠️", "c": "red"}]}},
        guide_beat("मैंने official links और enroll steps की free guide बनाई है.", "Free Govt AI Certificate.pdf"),
        cta("Guide चाहिए? Comment करो ANYTHING, मैं DM कर दूँगा. और follow कर लो."),
    ],
    ig_caption="🇮🇳 Sarkari FREE AI course + certificate!\n\n📘 YUVA AI for ALL (IndiaAI Mission, MeitY)\n⏱️ ~4.5 hours | 6 modules\n💻 No coding needed\n🎓 Free certificate\n🌐 FutureSkills Prime / iGOT Karmayogi\n⚠️ Fees maange toh fake link!\n\n💬 Comment \"ANYTHING\" for the official links + enroll guide 📩\n\n#FreeCertificate #AICourse #IndiaAI #YuvaAI #FreeCourses #StudentFreebies #TechHindi",
    yt_title="Sarkari FREE AI Certificate 🇮🇳 Sirf 4.5 Ghante! #shorts",
    yt_description="YUVA AI for ALL by MeitY under the IndiaAI Mission. Free, self-paced (~4.5 hrs), 6 modules, certificate. Enroll on FutureSkills Prime / iGOT Karmayogi. Beware of paid fake links.\n\n#shorts #indiaai #freecertificate #aicourse",
    yt_tags=["yuva ai for all", "free ai course with certificate", "government ai course", "indiaai mission", "futureskills prime", "free certificate 2026", "ai course hindi", "meity ai course"],
))

# ---------------------------------------------------------------- 5. Oracle free tier halved
VIDEOS.append(dict(
    slug="2026-11-21_oracle-free-tier-halved", music="tech",
    source_url="https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm",
    guide={"slug": "oracle-free-tier-2026", "title": "Oracle Always Free: 2026 Updated Guide", "subtitle": "What's free now · setup · how not to lose your server",
           "pages": [
               {"title": "Page 1: Kya free hai (2026)", "cards": [
                   {"h": "Ampere A1", "p": "1,500 OCPU hours + 9,000 GB hours/month = 2 OCPU + 12 GB RAM for Always Free tenancies.", "pill": "2 / 12GB", "tone": "g"},
                   {"h": "AMD micro VMs", "p": "Up to 2 × VM.Standard.E2.1.Micro (1/8 OCPU, 1 GB RAM).", "pill": "+2 VMs", "tone": "b"},
                   {"h": "Block storage", "p": "200 GB total (boot + block), 5 backups.", "pill": "200 GB", "tone": "o"}]},
               {"title": "Page 2: Sign-up tips", "steps": ["Home region dhyaan se choose karo (baad mein change nahi hota)",
                                                         "Always Free resources sirf home region mein", "Card verification ke liye ready raho"]},
               {"title": "Page 3: Instance create", "steps": ["Shape: VM.Standard.A1.Flex → 2 OCPU / 12 GB", "Boot volume 50 GB",
                                                             "SSH key add karo", "'Out of host capacity' → doosra availability domain try karo"]},
               {"title": "Page 4: Server bachao", "cards": [
                   {"h": "Idle reclaim rule", "p": "7 days with CPU, network (and A1 memory) under 20% → Oracle may reclaim the instance.", "pill": "WARNING", "tone": "r"},
                   {"h": "Budget alert", "p": "Set a budget alert so you never get billed by mistake.", "pill": "TIP", "tone": "g"}],
                "foot": "Source: docs.oracle.com Always Free Resources · @neuralvortex_ai"}]},
    beats=[
        {"voice": "तुम्हारा free twenty four GB server, अब सिर्फ बारह GB है!", "bg": "pink",
         "lines": [{"t": "24 GB SERVER?", "c": "black"}, {"t": "AB SIRF 12 GB", "c": "red"}], "pill": {"t": "ORACLE FREE TIER UPDATE", "c": "black"},
         "visual": {"type": "price", "tags": ["Ampere A1", "Always Free"], "name": "Free RAM", "old": "24 GB", "now": "12 GB"}},
        {"voice": "अब सुनो. Oracle Cloud का Always Free tier अभी भी है.", "bg": "cool",
         "lines": [{"t": "ORACLE CLOUD", "c": "blue"}, {"t": "ALWAYS FREE", "c": "green"}],
         "visual": {"type": "official", "title": "Always Free Resources", "sub": "docs.oracle.com", "badge": "OFFICIAL", "image": "@shot_00"}},
        {"voice": "लेकिन Ampere limit, चार core चौबीस GB से घटकर, दो core बारह GB हो गई.", "bg": "pink",
         "lines": [{"t": "4 CORE → 2", "c": "red"}, {"t": "24 → 12 GB", "c": "red"}],
         "visual": {"type": "receipts", "stamp": "HALVED", "items": [
             {"title": "OCPU", "price": "4 → 2", "sub": "Ampere A1"}, {"title": "RAM", "price": "24 → 12 GB", "sub": "Ampere A1"}]}},
        {"voice": "फिर भी दो OCPU, बारह GB RAM, चौबीस घंटे free. ये बहुत है.", "bg": "mint",
         "lines": [{"t": "2 OCPU • 12 GB", "c": "green"}, {"t": "24x7 ₹0", "c": "black"}],
         "visual": {"type": "toggle", "sub": "Always Free", "label": "Ampere A1 VM", "old": "₹ paid", "now": "FREE"}},
        {"voice": "ऊपर से दो छोटे AMD VMs, और दो सौ GB block storage.", "bg": "cool",
         "lines": [{"t": "+2 AMD VMs", "c": "blue"}, {"t": "200 GB STORAGE", "c": "green"}],
         "visual": {"type": "stat", "label": "Free block storage", "to": 200, "suffix": " GB", "c": "blue", "sub": "boot + block volume"}},
        {"voice": "Website, Discord bot, n8n automation, सब चल जाएगा.", "bg": "warm",
         "lines": [{"t": "BOT • WEBSITE", "c": "blue"}, {"t": "N8N • API", "c": "orange"}],
         "visual": {"type": "checklist", "items": [{"t": "Website hosting", "ok": True}, {"t": "Discord bot", "ok": True}, {"t": "n8n automation", "ok": True}]}},
        {"voice": "लेकिन रुको!", "bg": "mint", "lines": [{"t": "LEKIN", "c": "black"}, {"t": "RUKO!", "c": "green"}], "size": 230,
         "visual": {"type": "orb", "color": "green"}},
        {"voice": "सात दिन तक usage बीस percent से कम रहा, तो Oracle तुम्हारा instance reclaim कर सकता है.", "bg": "pink",
         "lines": [{"t": "7-DAY IDLE", "c": "red"}, {"t": "SERVER GAYA", "c": "black"}],
         "visual": {"type": "warning", "items": [{"title": "Idle instance detected", "sub": "CPU < 20% for 7 days", "icon": "⚠️", "c": "orange", "time": "7d"},
                                                 {"title": "Instance reclaimed", "sub": "Always Free policy", "icon": "🗑️", "c": "red"}]}},
        guide_beat("मैंने 2026 का updated setup guide बनाया है, server बचाने के tips के साथ.", "Oracle Free Tier 2026.pdf"),
        cta("Guide चाहिए? Comment करो ANYTHING, मैं DM कर दूँगा. Developer दोस्तों को भेजो."),
    ],
    ig_caption="☁️ Oracle Always Free 2026 UPDATE\n\n❌ 4 core / 24 GB: purani baat\n✅ Ab 2 OCPU + 12 GB RAM (Ampere A1)\n✅ +2 AMD micro VMs\n✅ 200 GB block storage\n⚠️ 7 din idle (<20% use) = reclaim risk\n\n💬 Comment \"ANYTHING\" for the updated setup guide 📩\n\n#OracleCloud #FreeServer #FreeVPS #CloudComputing #DevTips #FreeHosting #TechHindi",
    yt_title="Oracle Free Server Aadha Ho Gaya! 24GB→12GB #shorts",
    yt_description="Oracle Always Free Ampere A1: 1,500 OCPU-hrs + 9,000 GB-hrs/month = 2 OCPU / 12 GB for Always Free tenancies. Plus 2 AMD micro VMs and 200 GB block storage. Mind the idle reclaim rule.\n\nSource: https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm\n\n#shorts #oraclecloud #freevps",
    yt_tags=["oracle cloud free tier", "oracle always free 2026", "free vps", "free server hindi", "ampere a1", "free hosting", "oracle 12gb", "cloud free tier"],
))

if __name__ == "__main__":
    for v in VIDEOS:
        g = v.pop("guide")
        png = build(g)
        folder = ROOT / "output" / v["slug"]
        folder.mkdir(parents=True, exist_ok=True)
        script = {**COMMON, **v, "guide_image": f"guides/{png.name}"}
        (folder / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
        print("wrote", folder)
