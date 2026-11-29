# Slot 05 (US · `us5`) Setup Pack — AI Systems Lab

- **Region / Timezone:** `US` (`America/New_York`)
- **Daily Schedule (10:00, 13:00, 14:30, 18:00, 21:30 local):** **US Hybrid (5 videos/day):** 1 Flagship Long-Form (10 min) + 4 Staggered Shorts/Reels
- **Skill Engine Stack:** `motionmaxxing, video-shotcraft, cinematic-film` (Short Style: `motionmaxxing_shotcraft`, Look: `charcoal`)
- **Auto-DM Keyword:** `STACK` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`us5`**.
2. Create/rename channel to **`AI Systems Lab`** (Handles: `@AISystemsLabHQ, @SaaSWorkflowLab, @BuildWithAILab`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Stop paying $200/month for stitched-together SaaS tools when open-source AI agents and free developer tiers build cleaner systems in minutes.

AI Systems Lab dissects real AI workflows, live software UIs, and the hidden unit economics of modern tech — built for builders, founders, and engineers.

New deep-dive system breakdown + 4 actionable workflow shorts every single day.
```

## 3. Channel Keywords
```text
ai automation workflow, free ai tools 2026, saas breakdown, ai coding agents, local llm setup, solo founder tech stack, developer productivity ai, tech economics explained
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth us5

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig us5
```
Isolated token paths: `secrets/yt_ch5_ai_saas_lab.json` and `secrets/ig_ch5_ai_saas_lab.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily us5 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily us5
```
