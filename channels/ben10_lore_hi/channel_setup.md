# Omnitrix Decode Hindi — Copyright-Safe Ben 10 Explainer Channel Kit

## Channel Identity
- **Channel Name:** Omnitrix Decode Hindi
- **Handle Suggestions:** `@OmnitrixDecodeHI` / `@Ben10LoreHindi` / `@AlienArchiveHI`
- **Format:** 100% Copyright-Safe Hinglish Sci-Fi Lore, Hidden Secrets, "What If", & Episode Breakdowns (YouTube Shorts + Instagram Reels + Long-Form)
- **Daily Schedule (IST):** 1:00 PM IST (`07:30 UTC`) — Zero VPN required!

## Zero-Copyright-Strike Rules (Enforced by Pipeline)
1. **0% Raw Episode Video Clips:** All visuals are 100% original procedural 30fps sci-fi motion graphics (Omnitrix HUD, DNA Helix, Alien Silhouettes, Stat Comparisons, Solar Burst & Breach FX).
2. **0% Original Audio:** 100% Hinglish voiceover + procedural royalty-free sci-fi BGM & SFX, mastered to `-14.0 LUFS` / `<= -1.5 dBTP`.
3. **Every Fact Cited:** Each episode cites the canon Ben 10 episode/lore source in `sources[]`.
4. **No VPN Needed:** Official YouTube Data API v3 (`secrets/yt_ben10_lore_hi.json`) + official Instagram Graph API (`IG_BEN10_USER_ID` / `IG_BEN10_ACCESS_TOKEN`).

## One-Time Setup for Automated Daily Posting
1. **YouTube OAuth (once on your PC):**
   ```bash
   python -m harmis.ben10_explainer.publisher auth-yt
   ```
   Copy the generated `secrets/yt_ben10_lore_hi.json` into GitHub Repo Secret: `YT_TOKEN_BEN10_LORE_HI`.
2. **Instagram Graph API (Optional for IG Auto-Posting):**
   Add GitHub Repo Secrets: `IG_BEN10_USER_ID` and `IG_BEN10_ACCESS_TOKEN`.
3. **Run Manually Anytime:**
   ```bash
   python -m harmis.ben10_explainer.factory --episode ep01_ghostfreak_dna_breach
   ```
   Add `--publish-yt` and/or `--publish-ig` when tokens are configured.
